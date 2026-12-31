"""Record a cheap 24 MHz / 8 channel logic analyser that refuses the firmware of sigrok. Windows only, no packages.

    python tools/record_analyser.py FILE.raw [--mhz 2] [--seconds 40] [--wait-for BITS] [--patience 900]

Made for one device: USB 0925:3881, which calls itself "Saleae LLC, Logic". sigrok-cli 0.7.2 could not start it
(LIBUSB_ERROR_PIPE while loading its own firmware). The device already runs firmware that speaks the old protocol of
the first Saleae Logic: the command 01 <divider> to endpoint 0x01, then a stream of bytes from endpoint 0x82, one byte
per sample, bit 0 = CH1. The driver must be WinUSB (install it with Zadig). Nothing is written into the device.

This is a translation of the script that made the recordings of docs/MEASUREMENT.md. The English copy itself has only been
started without the device: if something is off, please open an issue.

--wait-for 0x0C  start the file when CH3 or CH4 goes high after at least a second of silence; two seconds before are kept
--patience       how many seconds to wait for that

Decode the file afterwards, for example clock on CH3 and data on CH4:
    sigrok-cli -i FILE.raw -I binary:numchannels=8:samplerate=2000000 -P i2c:scl=2:sda=3:address_format=unshifted -A i2c
"""
import argparse
import collections
import ctypes as C
import re
import subprocess
import time
from ctypes import wintypes as W

BLOCK, IN_FLIGHT = 65536, 32
if not hasattr(C, "WinDLL"):
    raise SystemExit("this script works only on Windows")
k, w = C.WinDLL("kernel32", use_last_error=True), C.WinDLL("winusb", use_last_error=True)


class OVERLAPPED(C.Structure):
    _fields_ = [("a", C.c_void_p), ("b", C.c_void_p), ("o", C.c_ulonglong), ("hEvent", W.HANDLE)]


k.CreateFileW.restype = W.HANDLE
k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
k.CreateEventW.restype = W.HANDLE
k.CreateEventW.argtypes = [C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
k.ResetEvent.argtypes = [W.HANDLE]
k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
k.CloseHandle.argtypes = [W.HANDLE]
w.WinUsb_Initialize.argtypes = [W.HANDLE, C.POINTER(C.c_void_p)]
w.WinUsb_WritePipe.argtypes = w.WinUsb_ReadPipe.argtypes = [C.c_void_p, C.c_ubyte, C.c_void_p, W.ULONG, C.c_void_p, C.c_void_p]
w.WinUsb_GetOverlappedResult.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, W.BOOL]
w.WinUsb_AbortPipe.argtypes = w.WinUsb_ResetPipe.argtypes = [C.c_void_p, C.c_ubyte]
w.WinUsb_SetPipePolicy.argtypes = [C.c_void_p, C.c_ubyte, W.ULONG, W.ULONG, C.c_void_p]
w.WinUsb_Free.argtypes = [C.c_void_p]


def open_device():
    branch = r"HKLM\SYSTEM\CurrentControlSet\Enum\USB\VID_0925&PID_3881"
    r = subprocess.run(["reg", "query", branch, "/s"], capture_output=True, text=True, errors="replace").stdout
    for q in set(re.findall(r"DeviceInterfaceGUIDs?\s+REG_\w+\s+(\{[^}]+\})", r)):
        for i in set(re.findall(r"VID_0925&PID_3881\\([^\\\r\n]+)", r)):
            h = k.CreateFileW("\\\\?\\usb#vid_0925&pid_3881#" + i.lower() + "#" + q, 0xC0000000, 3, None, 3, 0x40000080, None)
            if h not in (None, W.HANDLE(-1).value):
                u = C.c_void_p()
                if w.WinUsb_Initialize(h, C.byref(u)):
                    return h, u
    raise SystemExit("the analyser did not open: is it plugged in, is its driver WinUSB, is another program using it?")


def stream(u, mhz):
    """Blocks of 64 KB one after another. 32 requests are always in flight, so pauses of Python do not tear the recording."""
    divider = round(48 / mhz) - 1
    if not 1 <= divider <= 255 or abs(48 / (divider + 1) - mhz) > 1e-6:
        raise SystemExit("the rate must divide 48 without a remainder, from 0.1875 to 24")
    yes = C.c_ubyte(1)
    w.WinUsb_ResetPipe(u, 0x82)
    w.WinUsb_SetPipePolicy(u, 0x82, 7, 1, C.byref(yes))                # RAW_IO
    queue = []
    for _ in range(IN_FLIGHT):
        o = OVERLAPPED()
        o.hEvent = k.CreateEventW(None, True, False, None)
        queue.append(((C.c_ubyte * BLOCK)(), o))

    def submit(block, o):
        k.ResetEvent(o.hEvent)
        if not w.WinUsb_ReadPipe(u, 0x82, block, BLOCK, None, C.byref(o)) and C.get_last_error() != 997:
            raise SystemExit(f"a read request failed, error {C.get_last_error()}")

    for block, o in queue:
        submit(block, o)
    command, n = (C.c_ubyte * 2)(1, divider), W.ULONG()
    if not w.WinUsb_WritePipe(u, 1, command, 2, C.byref(n), None):
        raise SystemExit(f"the command was refused, error {C.get_last_error()}")
    try:
        while True:
            for block, o in queue:
                if k.WaitForSingleObject(o.hEvent, 3000):
                    raise SystemExit("the data stopped: the analyser was unplugged or could not keep up")
                if not w.WinUsb_GetOverlappedResult(u, C.byref(o), C.byref(n), False) or n.value != BLOCK:
                    raise SystemExit(f"incomplete block: {n.value}, error {C.get_last_error()}")
                yield bytes(block)
                submit(block, o)
    finally:
        w.WinUsb_AbortPipe(u, 0x82)
        for block, o in queue:
            k.WaitForSingleObject(o.hEvent, 500)


def main():
    p = argparse.ArgumentParser(description="Record a cheap 24 MHz / 8 channel logic analyser (USB 0925:3881, WinUSB)")
    p.add_argument("file", help="must not exist yet")
    p.add_argument("--mhz", type=float, default=2)
    p.add_argument("--seconds", type=float, default=40)
    p.add_argument("--wait-for", type=lambda s: int(s, 0), default=0)
    p.add_argument("--patience", type=float, default=900)
    a = p.parse_args()
    h, u = open_device()
    per_second = a.mhz * 1e6 / BLOCK
    before, wanted = collections.deque(maxlen=round(2 * per_second)), round(a.seconds * per_second)
    low_values = bytes(x for x in range(256) if not x & a.wait_for)
    began, total, written, started, quiet = time.perf_counter(), 0, 0, None, 0
    print("recording" if not a.wait_for else f"waiting for a high level on bits {a.wait_for:#04x}", flush=True)
    with open(a.file, "xb") as f:
        for block in stream(u, a.mhz):
            total += 1
            if started is None:
                is_low = a.wait_for and len(block.translate(None, low_values)) < BLOCK // 2
                if is_low or a.wait_for and quiet < per_second:     # a second of silence first, then the rise
                    if is_low and quiet < per_second <= quiet + 1:
                        print("no power on the board, waiting for it", flush=True)
                    quiet = quiet + 1 if is_low else 0
                    before.append(block)
                    if time.perf_counter() - began > a.patience:
                        print("nothing came")
                        break
                    continue
                started = time.perf_counter() - began
                f.write(b"".join(before))
                print(f"started at {started:.1f} s, the file holds {len(before) * BLOCK / a.mhz / 1e6:.3f} s before that", flush=True)
            f.write(block)
            written += 1
            if written >= wanted:
                break
        t = time.perf_counter() - began
    w.WinUsb_Free(u)
    k.CloseHandle(h)
    print(f"done: {written * BLOCK / a.mhz / 1e6:.2f} s after the start; {total * BLOCK / t / 1e6:.3f} million samples per second by the clock, {a.mhz:g} requested")


if __name__ == "__main__":
    main()

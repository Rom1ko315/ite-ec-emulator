"""Put the UEFI program on a USB stick. Python 3.10+, no packages.

    python make_usb.py probe   E:\\        step 1: the read-only test, before any flashing
    python make_usb.py game    E:\\        the program that shows the game
    python make_usb.py restore E:\\        put back the BOOTX64.EFI that was on the stick before

The stick must already be FAT32. Nothing is formatted and nothing is deleted: a boot file that was there is renamed.
On Linux and macOS give the folder where the stick is mounted.
"""
import ctypes
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = 'BOOTX64_BEFORE_PROGAR.EFI'


def digest(path):
    with open(path, 'rb') as file:
        return hashlib.sha256(file.read()).hexdigest()


def look(root):
    if not os.path.isdir(root):
        sys.exit(f'STOP: {root} is not a disk or a folder')
    if os.name == 'nt':
        drive = os.path.splitdrive(os.path.abspath(root))[0] + '\\'
        if os.path.abspath(root) != drive:
            sys.exit('STOP: give the letter of the stick itself, for example E:\\')
        if ctypes.windll.kernel32.GetDriveTypeW(drive) != 2:
            sys.exit(f'STOP: {drive} is not a removable disk')
        name = ctypes.create_unicode_buffer(64)
        ctypes.windll.kernel32.GetVolumeInformationW(drive, None, 0, None, None, None, name, 64)
        if name.value != 'FAT32':
            sys.exit(f'STOP: the stick is {name.value or "not readable"}, and UEFI needs FAT32')


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('probe', 'game', 'restore'):
        sys.exit(__doc__)
    what, root = sys.argv[1:]
    look(root)
    folder = os.path.join(root, 'EFI', 'BOOT')
    target, old = os.path.join(folder, 'BOOTX64.EFI'), os.path.join(folder, OLD)
    ours = {digest(os.path.join(HERE, 'usb', kind, 'BOOTX64.EFI')) for kind in ('probe', 'game')}
    mine = os.path.exists(target) and digest(target) in ours
    if what == 'restore':
        if not os.path.exists(old):
            sys.exit('STOP: there is nothing to restore on this stick')
        if os.path.exists(target) and not mine:
            sys.exit('STOP: BOOTX64.EFI on the stick is not ours, it was not touched')
        os.replace(old, target)
        print('The previous boot file is back.')
        return
    os.makedirs(folder, exist_ok=True)
    if os.path.exists(target) and not mine:
        if os.path.exists(old):
            sys.exit(f'STOP: both BOOTX64.EFI and {OLD} are on the stick, sort them out by hand')
        os.replace(target, old)
        print(f'There was a boot file already: it is now called {OLD}. "restore" brings it back.')
    source = os.path.join(HERE, 'usb', what, 'BOOTX64.EFI')
    shutil.copyfile(source, target)
    if digest(source) != digest(target):
        sys.exit('STOP: the copy differs from the original, the stick may be bad')
    print(f'{what}: written and checked. Eject the stick safely.')


if __name__ == '__main__':
    main()

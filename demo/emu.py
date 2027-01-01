"""Run the Dhrystone of Micro Claude OS in the controller (NDS32) emulator of this repository.

    python emu.py

It rebuilds the blob from the sources (so it needs ziglang, see build.py), checks that the blob matches the flashed
fingerprint, runs the benchmark twice and confirms every answer is the one Dhrystone prescribes. Nothing touches a chip.
This is the check that the on-screen instruction count rests on: the Core i3 only holds the stopwatch.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_demo as build


def main():
    import tempfile
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    with tempfile.TemporaryDirectory() as folder:
        r = build.bench(folder)
    print(f'instructions per Dhrystone loop: {r["per_run"]:.2f}  (same on two runs, answers all correct)')
    print(f'blob: {len(r["code"])} bytes, fingerprint matches the flashed one')
    print('OK')


if __name__ == '__main__':
    main()

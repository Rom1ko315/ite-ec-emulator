"""Where the firmware image is. Added for this repository; the implementations used a file next to them."""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def path():
    chosen = os.environ.get('EC_FIRMWARE') or os.path.join(_ROOT, 'firmware', 'ec.bin')
    if not os.path.isfile(chosen):
        sys.exit(f'No firmware at {chosen}. From the root of the repository run:  python -m ec_emulator fetch')
    return chosen


def read():
    with open(path(), 'rb') as file:
        return file.read()

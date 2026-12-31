"""Getting the EC firmware: download, extraction, identification.

The firmware belongs to ASUS and ITE. It is not part of this repository and is
never uploaded anywhere. It is taken either from the BIOS update on the ASUS
website or from a dump of your own chip.
"""
import hashlib
import http.client
import io
import os
import re
import urllib.request
import zipfile

from . import versions
from .versions import FirmwareError

EC_SIZE = 0x20000
DEFAULT_PATH = os.path.join('firmware', 'ec.bin')
ENVIRONMENT = 'EC_FIRMWARE'

# Where the EC image starts, by the size of the file it sits in
UPDATE_FILE_OFFSET, CHIP_DUMP_OFFSET = 0x800, 0x900000
UPDATE_FILE_SIZE, CHIP_DUMP_SIZE = 16_779_264, 0x1000000

# Text at offset 0x90 of every image of this family; used when the offset is not known
EC_NAME = re.compile(rb'ITE8\d{3}-EC-V')
EC_NAME_OFFSET = 0x90


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def extract(data):
    """Find the EC image in a file of any supported kind. Returns (image, description)."""
    if data[:4] == b'PK\x03\x04':
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            inside = max(archive.infolist(), key=lambda item: item.file_size)
            image, where = extract(archive.read(inside))
            return image, f'{inside.filename} inside the ZIP: {where}'
    if len(data) == EC_SIZE:
        candidates = [(0, 'the file is an EC image already')]
    else:
        candidates = []
        if len(data) == UPDATE_FILE_SIZE:
            candidates.append((UPDATE_FILE_OFFSET, 'ASUS BIOS update file'))
        if len(data) == CHIP_DUMP_SIZE:
            candidates.append((CHIP_DUMP_OFFSET, 'full 16 MB chip dump'))
        candidates += [(match.start() - EC_NAME_OFFSET, 'found by the ITE name string')
                       for match in EC_NAME.finditer(data)]
    for offset, kind in candidates:
        image = data[offset:offset + EC_SIZE] if offset >= 0 else b''
        if len(image) == EC_SIZE and EC_NAME.match(image, EC_NAME_OFFSET):
            return image, f'{kind}, offset {offset:#x}, length {EC_SIZE:#x}'
    raise FirmwareError('No ITE EC image was found in this file. Expected a ZIP or a BIOS file from asus.com, '
                        'a full 16 MB dump of the BIOS chip, or a 128 KB EC image.')


def download(bios='300', show=print):
    """Download one BIOS ZIP from ASUS and check it."""
    release = versions.RELEASES[bios]
    show(f'Downloading from ASUS: {release.url}')
    show(f'Size: {release.size:,} bytes (about 5 MB)')
    request = urllib.request.Request(release.url, headers={'User-Agent': 'Mozilla/5.0 (ite-ec-emulator)'})
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            data = reply.read(release.size * 4)
    except (OSError, http.client.HTTPException) as error:
        raise FirmwareError(f'Download failed: {error}\nDownload the file in a browser instead, then run:\n'
                            f'  python -m ec_emulator extract {release.file}') from None
    if sha256(data) != release.sha256:
        raise FirmwareError(f'The downloaded file is not the expected one ({len(data):,} bytes, SHA-256 {sha256(data)}).\n'
                            'ASUS may have replaced it, or the network returned something else. Nothing was saved.')
    show('SHA-256 of the ZIP: matches')
    return data


def default_path(bios):
    return DEFAULT_PATH if bios == '300' else os.path.join('firmware', f'ec{bios}.bin')


def save(image, path):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    if os.path.exists(path):
        with open(path, 'rb') as file:
            if file.read() == image:
                return False
        raise FirmwareError(f'{path} already exists and is different. Choose another name with --out.')
    with open(path, 'wb') as file:
        file.write(image)
    return True


def find(path=None):
    """Path of the image to run: argument, then EC_FIRMWARE, then firmware/ec.bin."""
    chosen = path or os.environ.get(ENVIRONMENT) or DEFAULT_PATH
    if not os.path.isfile(chosen):
        raise FirmwareError(
            f'No firmware at {chosen}\n'
            'It belongs to ASUS and ITE and is not included in this repository. Get it with one command:\n'
            '  python -m ec_emulator fetch\n'
            'or cut it out of a file you already have (BIOS ZIP from asus.com, or a dump of your own chip):\n'
            '  python -m ec_emulator extract YOUR_FILE')
    return chosen


def load(path=None):
    with open(find(path), 'rb') as file:
        image = file.read()
    if len(image) != EC_SIZE:
        raise FirmwareError(f'The file is {len(image):,} bytes, an EC image is {EC_SIZE:,}. '
                            'Cut it out first:  python -m ec_emulator extract YOUR_FILE')
    return image


def stored(folder='firmware'):
    """EC images lying in the firmware folder and in EC_FIRMWARE: SHA-256 -> path."""
    names = [os.environ.get(ENVIRONMENT)]
    if os.path.isdir(folder):
        names += [os.path.join(folder, name) for name in sorted(os.listdir(folder))]
    found = {}
    for name in names:
        if name and os.path.isfile(name) and os.path.getsize(name) == EC_SIZE:
            with open(name, 'rb') as file:
                found.setdefault(sha256(file.read()), name)
    return found


def title(image):
    build, _, keyboard, sibling = versions.recognise(image)
    if sibling:
        return f'EC {sibling.ec}, written for the ASUS {sibling.board}'
    if build is None:
        return 'unknown image' + (f', with the {keyboard} key table' if keyboard else '')
    if keyboard == 'X515':
        return f'ASUS X409JA, EC {build.ec}, with the X515 key table'
    return f'ASUS X409JA, EC {build.ec}, factory image (in BIOS {" and ".join(build.bios)} from asus.com)'


def advice(image):
    """A warning about how far the results can be trusted, or None."""
    build, addresses, _, sibling = versions.recognise(image)
    if build:
        return None
    if sibling:
        return ('This firmware is not for the X409JA. The laptop around it in most commands is still the invented X409JA.\n'
                '  What was compared with a real board: python -m ec_emulator measured')
    missing = addresses.missing()
    if missing:
        return ('This is not one of the five known versions, and these places were not found in its code:\n  '
                + ', '.join(missing) + '.\n  Commands that need them will refuse to run. The rest is not verified.')
    return ('This is not one of the five known versions. The addresses were found by searching its code,\n'
            '  but nobody has checked the results. Treat them as a hint, not as an answer.')

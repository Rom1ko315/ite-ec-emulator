"""Put the X515 keyboard table into an X409JA image: the repair described in docs/REPAIR_STORY.md.

Works only on files the user supplies, writes only a new file, checks every
table by SHA-256, and never talks to a programmer or to a chip.
"""
import re

from . import firmware, versions
from .firmware import FirmwareError, sha256

TABLE_SIZE = 128
# Bytes that follow the table in every image of this family seen so far
AFTER_TABLE = re.compile(rb'[\x24\x25]\x00\x00\x00\x95\xC9[\x77\x97]\x7E')
X409JA_TABLE_SHA256 = 'bf54656c2c675b6179505daccfd65f7764b767dc64434e101a223821e3493f3b'
X515_TABLE_SHA256 = '14ec7ea52c8b403ef5c92e05a9db537f979666fc6357e37af1a061feec323f40'
F_WITH_FN, F_PLAIN = 0xE4, 0x2B     # the X409JA firmware does not know code E4


def find_table(data, wanted):
    """Offset of the 128-byte table with the given SHA-256."""
    for match in AFTER_TABLE.finditer(data):
        start = match.start() - TABLE_SIZE
        if start >= 0 and sha256(data[start:match.start()]) == wanted:
            return start
    return None


def swap(target, donor):
    """Return (new image, number of changed bytes, offset of the table in the target)."""
    if len(target) not in (firmware.EC_SIZE, firmware.CHIP_DUMP_SIZE):
        raise FirmwareError('The X409JA file must be a 128 KB EC image or a full 16 MB chip dump.')
    if firmware.sha256(firmware.extract(target)[0]) != versions.FACTORY.sha256:
        raise FirmwareError('The X409JA file does not contain the factory EC 30A (BIOS 203 or 300). Nothing was written.')
    base = 0 if len(target) == firmware.EC_SIZE else firmware.CHIP_DUMP_OFFSET
    offset = base + versions.FACTORY.addresses.key_table
    if sha256(target[offset:offset + TABLE_SIZE]) != X409JA_TABLE_SHA256:
        raise FirmwareError('The factory X409JA key table is not where it should be. Nothing was written.')
    source = find_table(donor, X515_TABLE_SHA256)
    if source is None:
        raise FirmwareError('The X515 key table was not found in the second file. It was seen in the X515EA BIOS\n'
                            'update 316 from ASUS and in dumps of X515EA 307 and X515EAU.')
    table = donor[source:source + TABLE_SIZE].replace(bytes([F_WITH_FN]), bytes([F_PLAIN]))
    result = target[:offset] + table + target[offset + TABLE_SIZE:]
    if sha256(result[base:base + firmware.EC_SIZE]) != versions.X515_KEYS_SHA256:
        raise FirmwareError('Internal check failed: the result is not the expected image. Nothing was written.')
    return result, sum(a != b for a, b in zip(target, result)), offset

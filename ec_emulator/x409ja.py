"""Facts about the ASUS X409JA that are the same in all five known versions of its EC firmware.

Addresses differ from version to version and live in versions.py.
"""
import struct

NO_KEY = 0xBF                   # empty place in the key table; its index = KSI * 16 + KSO
POWER_RATING_INPUT = 2          # logical analogue input that tells the board's adapter rating
# Two places of the matrix whose "pressed" codes are held back until the PC reports with 93 00
QUIET_KEYS = ((8, 0), (0, 5))

STAGES = {0x50: 'waiting for I4 (first standby rail)', 0x51: 'waiting for I1 (second standby rail)',
          0x15: 'waiting for eSPI', 0x54: 'waiting for SLP_S4# from the chipset',
          0x55: 'waiting for SLP_S3# from the chipset', 0x56: 'waiting for I2 (main rails good)',
          0x57: 'waiting for I3 (processor rail good)', 0x52: 'waiting for PLTRST# from the chipset',
          0x00: 'power-up finished'}

# What the pins probably do. The names come from the behaviour of the firmware in the
# emulator. None of them has been probed on the real X409JA board.
PINS = {'B3': 'power button (input, active low)', 'B0': 'adapter present (input, active low)',
        'C6': 'battery present (input, active low)',
        'I1': 'second standby rail good (input)', 'I2': 'main rails good (input)',
        'I3': 'processor rail good (input)', 'I4': 'first standby rail good (input)',
        'A0': 'power LED', 'A1': 'charging LED (active low)', 'A2': 'battery full LED (active low)',
        'B4': 'keeps the standby supply on (guess)',
        'B5': 'power button to the chipset (active low)', 'D1': 'adapter present, to the chipset',
        'D5': 'speaker amplifier enable (guess)', 'E0': 'main rails enable (S3 level)',
        'E1': 'memory rail enable (S4 level)', 'E2': 'memory rail enable, second',
        'E3': 'first standby rail enable', 'E4': 'second standby rail enable', 'E5': 'first standby rail enable, second',
        'H3': 'RSMRST# to the chipset', 'H4': 'DPWROK to the chipset', 'H5': 'PCH_PWROK to the chipset',
        'H6': 'SYS_PWROK to the chipset', 'H7': 'backlight enable', 'J0': 'unknown', 'J6': 'unknown'}

# (KSO, KSI) of the X515 keyboard that was plugged into the X409JA board, and what the
# laptop printed before the table was replaced. See docs/REPAIR_STORY.md.
HARDWARE_CHECK = (('R', (6, 6), 'G'), ('5', (6, 4), 'T'), ('4', (6, 5), 'Y'), ('8', (10, 5), 'W'), ('9', (8, 5), 'U'))
# The same prediction, but these keys were not pressed on the laptop
PREDICTED_ONLY = (('L', (8, 7), 'H'), ('G', (6, 2), '6'), ('E', (4, 2), '0'), ('N', (7, 1), None), ('J', (7, 7), None),
                  ('0', (13, 4), None), ('Num 7', (1, 4), None), ('Num 9', (1, 2), None))


def adc_registers(firmware, addresses, logical_input):
    """I/O offsets of the high and low result bytes for a logical ADC input."""
    mask = firmware[addresses.adc_masks + logical_input]
    channel = (mask & -mask).bit_length() - 1
    _, high, low, _, _ = struct.unpack_from('<5I', firmware, addresses.adc_channels + 20 * channel)
    return high & 0xFFFF, low & 0xFFFF

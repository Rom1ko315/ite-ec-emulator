"""PS/2 scan code set 1 -> names of keys on a US keyboard."""

_PLAIN = {0x01: 'Esc', 0x0E: 'Backspace', 0x0F: 'Tab', 0x1C: 'Enter', 0x1D: 'Left Ctrl', 0x2A: 'Left Shift',
          0x36: 'Right Shift', 0x38: 'Left Alt', 0x39: 'Space', 0x3A: 'Caps Lock', 0x45: 'Num Lock',
          0x46: 'Scroll Lock', 0x56: '<> (102nd key)', 0x2B: '\\', 0x29: '`', 0x37: 'Num *', 0x4A: 'Num -',
          0x4E: 'Num +', 0x53: 'Num .', 0x57: 'F11', 0x58: 'F12', 0x70: 'Kana', 0x73: 'Ro',
          0x79: 'Henkan', 0x7B: 'Muhenkan', 0x7D: 'Yen', 0x7E: 'Brazil .'}
_PLAIN.update((0x02 + i, c) for i, c in enumerate('1234567890-='))
_PLAIN.update((0x10 + i, c) for i, c in enumerate('QWERTYUIOP[]'))
_PLAIN.update((0x1E + i, c) for i, c in enumerate("ASDFGHJKL;'"))
_PLAIN.update((0x2C + i, c) for i, c in enumerate('ZXCVBNM,./'))
_PLAIN.update((0x3B + i, f'F{i + 1}') for i in range(10))
_PLAIN.update(zip((0x47, 0x48, 0x49, 0x4B, 0x4C, 0x4D, 0x4F, 0x50, 0x51, 0x52), ('Num ' + c for c in '7894561230')))

_EXTENDED = {0x1D: 'Right Ctrl', 0x38: 'Right Alt', 0x5B: 'Left Win', 0x5C: 'Right Win', 0x5D: 'Menu',
             0x47: 'Home', 0x48: 'Up', 0x49: 'Page Up', 0x4B: 'Left', 0x4D: 'Right', 0x4F: 'End', 0x50: 'Down',
             0x51: 'Page Down', 0x52: 'Insert', 0x53: 'Delete', 0x1C: 'Num Enter', 0x35: 'Num /'}


def key_name(make, release=b''):
    """Name of the key from the bytes sent when pressed (or, failing that, released)."""
    codes = bytes(make) or bytes(release)
    if not codes:
        return None
    if codes[0] == 0xE1:
        return 'Pause'
    if codes[:2] in (b'\xE0\x2A', b'\xE0\xB7'):
        return 'Print Screen'
    if codes[0] == 0xE0:
        return _EXTENDED.get(codes[1] & 0x7F, f'E0 {codes[1] & 0x7F:02X}')
    return _PLAIN.get(codes[0] & 0x7F, f'{codes[0] & 0x7F:02X}')

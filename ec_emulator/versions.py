"""Which build of the firmware is this, and where are its tables?

The five known builds are recognised by SHA-256. In any other image the addresses are searched for
in the code itself. What is not found stays unknown, and everything that needs it refuses to run:
an old address in a new build does not crash, it gives believable wrong words (docs/VERSIONS.md).
"""
import functools
import hashlib
import re
from typing import NamedTuple, Optional

from . import nds32


class FirmwareError(Exception):
    """A message for the person at the keyboard, not a bug."""


TITLES = {'main_loop': 'the main loop', 'wait_for_pin': 'the function that waits for a pin',
          'key_table': 'the key table', 'adc_channels': 'the table of analogue channels',
          'adc_masks': 'the table of analogue inputs', 'power_state': 'the power state variable',
          'stage_code': 'the stage code variable', 'adapter_watts': 'the power rating variable'}


class Addresses:
    """Addresses of one build. Asking for one that was not found raises FirmwareError.

    ``stage_register``: which argument of "the function that waits for a pin" is the stage code. In the X409JA it is
    the third one (R2); in the X415EA and X515 builds the third is a function and the stage code is the fourth (R3).
    """

    def __init__(self, stage_register=2, **found):
        self.stage_register = stage_register
        self.found = {name: found.get(name) for name in TITLES}

    def __getattr__(self, name):
        if name not in TITLES:
            raise AttributeError(name)
        if self.found[name] is None:
            raise FirmwareError(f'In this firmware {TITLES[name]} was not found, so this command would have to guess.\n'
                                'Nothing was concluded. AGENTS.md explains how to find the address by hand.')
        return self.found[name]

    def __eq__(self, other):
        return isinstance(other, Addresses) and (self.found, self.stage_register) == (other.found, other.stage_register)

    def missing(self):
        return [TITLES[name] for name, address in self.found.items() if address is None]


# --- the known builds --------------------------------------------------------------------

J6_EARLY = 'A0=1 B5=0 B5=1 E1=1 J6=0 E2=1 E0=1 H5=1 H6=1 H7=1 D5=1 J0=1'
J6_LATE = 'A0=1 B5=0 B5=1 E1=1 E2=1 E0=1 J6=0 H5=1 H6=1 H7=1 D5=1 J0=1'
J6_LATE_LED = J6_LATE + ' A2=0'     # and a second later the "battery full" LED starts to blink


class Build(NamedTuple):
    ec: str                 # as in the version text inside the image
    bios: tuple             # BIOS releases that contain it
    sha256: str
    addresses: Addresses
    boot_instructions: int  # from reset to the main loop, in this emulator
    button: str             # outputs after the power button


def _build(ec, bios, sha256, wait_for_pin, key_table, adc_channels, adc_masks, instructions, button):
    return Build(ec, bios, sha256, Addresses(
        main_loop=0x3036, wait_for_pin=wait_for_pin, key_table=key_table, adc_channels=adc_channels, adc_masks=adc_masks,
        power_state=0x80410, stage_code=0x80419, adapter_watts=0x8056E), instructions, button)


BUILDS = (
    _build('30A', ('203', '300'), '70c4522b67ca5341685df5362e6f179e7becef31167617668014892e94d9c024',
           0x12A62, 0x16B58, 0x13720, 0x15FBC, 247340, J6_EARLY),
    _build('30B', ('301', '303'), '654822fb74cebbee9cca0d796ab58aab12b115845f0ec05713ed9f83d77255c3',
           0x12A62, 0x16B58, 0x13720, 0x15FBC, 247340, J6_LATE),
    _build('30C', ('305', '306'), '7240dd490a1c400469bed4b62e370c7bb3610111880f9de4e27493a59831bcbc',
           0x12A6A, 0x16B60, 0x13728, 0x15FC4, 247343, J6_LATE_LED),
    _build('30E', ('308',), '87a024e005318c4158fe7b0e4a58c471ed47d3ccd14a74ecc80f9985a1c56ffd',
           0x12A92, 0x16B88, 0x13750, 0x15FEC, 247343, J6_LATE_LED),
    _build('30F', ('310',), 'ab55f5fcd7f7881521f5b01b4dec41b9a931802f4fa62de6a405a4eee61884d7',
           0x10C9C, 0x167DC, 0x13750, 0x15C40, 247359, J6_LATE_LED),
)
FACTORY = BUILDS[0]


# --- sibling boards ------------------------------------------------------------------------
# Same controller family, other laptops. The addresses were found by comparing the code with the X409JA and
# reading it. On asus.com X415EA.307 is in BIOS 300 and 305, X415EA.308 in 307 and 308, X415EA.309 in 311, 315 and 316.
# The last one stood in the X415EA whose bus was recorded on 31 December 2026 (docs/MEASUREMENT.md).

class Sibling(NamedTuple):
    board: str              # the laptop this firmware was written for
    ec: str                 # as in the version text inside the image
    sha256: str
    addresses: Addresses
    boot_instructions: int


def _sibling(board, ec, sha256, main_loop, wait_for_pin, key_table, adc_channels, adc_masks, instructions):
    return Sibling(board, ec, sha256, Addresses(
        main_loop=main_loop, wait_for_pin=wait_for_pin, key_table=key_table, adc_channels=adc_channels, adc_masks=adc_masks,
        power_state=0x80410, stage_code=0x80419, adapter_watts=0x8056E, stage_register=3), instructions)


SIBLINGS = (
    _sibling('X415EA', 'X415EA.307', '27d0a8692e2845876183075730343ef613b65a39b57a27a9fed41cb57dcee866',
             0x3036, 0x138E6, 0x17DE8, 0x14928, 0x17204, 248101),
    _sibling('X415EA', 'X415EA.308', 'c7fc003b5aa0c78f0925eec68ac18f8b25ab5ad1d37dcced9dc029abf03018e9',
             0x3036, 0x13946, 0x17E48, 0x14988, 0x17264, 248101),
    _sibling('X415EA', 'X415EA.309', 'bc39c3a95ed1c969b75c9dc857ff6c5f5ad42a328229426752ff8788afd12e98',
             0x3036, 0x13A2C, 0x17F40, 0x14A70, 0x1735C, 248137),
    _sibling('X515EA', 'X515EA.307', 'c3bf5c905614931a9fdb0dd091d4279727ed3a6412a47866de769923ef53893c',
             0x3036, 0x138E6, 0x16348, 0x14928, 0x172D4, 248101),
    _sibling('X515EA', 'X515EA.309', '008fd2c8a1397dd9ea62e7f511dd402ab535475d790a13d4a398cdd326ca20c4',
             0x3036, 0x13A2C, 0x164A0, 0x14A70, 0x1742C, 248137),
    _sibling('X515EAU', 'X515EAU.204', '5018a6dc401fe6c50aab1af7e316746f4eb225ca09a13acdd29c50c51f6cf519',
             0x1836, 0x1227E, 0x14D9C, 0x13368, 0x15D28, 248290),
)
# The factory 30A image with the key table of the X515: what the repaired laptop runs
X515_KEYS_SHA256 = '214dffa8a69967f6d11659ae5247e8c231eb4b31161a694003e22545457e2352'

KEY_TABLE_SIZE = 128
KEYBOARDS = {'bf54656c2c675b6179505daccfd65f7764b767dc64434e101a223821e3493f3b': 'X409JA',
             'b683e928926fc06634c684947ceed3a17247ceeda4b8e0a94caa1a1411e5e0f4': 'X515'}


# --- BIOS releases on the ASUS website ------------------------------------------------------

class Release(NamedTuple):
    bios: str
    path: str
    size: int
    sha256: str             # of the ZIP

    @property
    def url(self):
        return f'https://dlcdnets.asus.com/pub/ASUS/nb/{self.path}/{self.file}'

    @property
    def file(self):
        return f'X409JAAS{self.bios}.zip'


RELEASES = {release.bios: release for release in (
    Release('203', 'X409JA', 5_234_994, 'db2441ac8eea3e60e15b782881a1231a63a2f84c394f8af0608b5166200d1be6'),
    Release('300', 'X409JA', 5_244_481, 'aac4543621cb69ec4ab4999c163d58dc28712398fcf401447356b2939dbfa9d6'),
    Release('301', 'X409JA', 5_292_237, '4f464776f0a5bfbf4f2fa14af244cbefd8d064f5a392ea322482155a20004f74'),
    Release('303', 'X409JA', 5_293_397, '2ea72138fad9e09ab7d89a0f6f1a78ea5b8c6ee56f940f3abe94e080b7d5dbd1'),
    Release('305', 'X409JA', 5_299_416, '36a00c1d76cf5cf1c7eb88ad06db9e2095fdcd839fee44951e98001e859ec68a'),
    Release('306', 'Image/BIOS/100232', 5_354_157, 'b92e271181e6615173c2ff628780807c881c32b7a89d1d3c4ce7c8eb4a910e9c'),
    Release('308', 'Image/BIOS/101601', 5_354_448, 'f3427ad4ae526f8fa3246500797d399241b7fa54ce1b51a4d6de1f1f9356e96d'),
    Release('310', 'Image/BIOS/102206', 5_379_503, 'c469e519ad68e4c2c45faa689a5edc9add4f3f228690c25dfc0247aa2ead8ec3'),
)}


def build_of_release(bios):
    return next(build for build in BUILDS if bios in build.bios)


# --- search in the code ------------------------------------------------------------------------

class Landmark(NamedTuple):
    """A stretch of code that looks the same in every known build once the numbers are blanked out.

    Only a fingerprint of the blanked text is kept here, no firmware bytes.
    """
    length: int             # instructions
    fingerprint: str
    found: dict             # name -> instructions whose last numbers add up to the address; () = the stretch itself
    stage_register: int = 2 # see Addresses; matters only for wait_for_pin


LANDMARKS = (
    Landmark(16, '05349c1ff4922e59', {'main_loop': ()}),
    Landmark(10, '4d2a12af427061d8', {'wait_for_pin': ()}),
    Landmark(10, '0acb556d81de7ebc', {'key_table': (7,)}),
    Landmark(9, '80a8f9033ea160bf', {'adc_channels': (2,)}),
    Landmark(8, '1cd25aae4adec13b', {'adc_masks': (5,)}),
    Landmark(31, 'f4798082c9ce7ee1', {'power_state': (0, 1), 'stage_code': (24, 25)}),
    Landmark(8, '14beb4b31abe12c7', {'adapter_watts': (0, 1)}),
    # The X415EA and X515 builds keep these three elsewhere. The stretches come from the known siblings, one place in each
    Landmark(12, 'e41f73a01288bf52', {'wait_for_pin': ()}, stage_register=3),
    Landmark(31, '2aae3dda5fde6297', {'power_state': (0, 1)}),
    Landmark(12, '16bbef6fb8ef73c8', {'stage_code': (0, 1)}),
)
CODE_RANGE = (0x3000, 0x18000)
VARIABLES, RAM = ('power_state', 'stage_code', 'adapter_watts'), range(0x80000, 0x90000)
_NUMBER = re.compile(r'-?0x[0-9a-f]+')


def _fingerprint(texts):
    return hashlib.sha256('\n'.join(_NUMBER.sub('#', text) for text in texts).encode()).hexdigest()[:16]


def _code(image):
    """Every address that could start an instruction -> (size, text)."""
    code = {}
    for address in range(*CODE_RANGE, 2):
        try:
            code[address] = nds32.decode(image.__getitem__, address)[:2]
        except (nds32.UnknownInstruction, IndexError):
            pass
    return code


def _stretch(code, address, length):
    texts = []
    for _ in range(length):
        if address not in code:
            return None
        size, text = code[address]
        texts.append(text)
        address += size
    return texts


def search(image):
    """Find the addresses in the code. A landmark must occur exactly once, otherwise it does not count."""
    code, found, stage_register = _code(image), {}, 2
    for landmark in LANDMARKS:
        places = []
        for address in code:
            texts = _stretch(code, address, landmark.length)
            if texts and _fingerprint(texts) == landmark.fingerprint:
                places.append((address, texts))
        if len(places) != 1:
            continue
        address, texts = places[0]
        for name, parts in landmark.found.items():
            value = sum(int(_NUMBER.findall(texts[part])[-1], 16) for part in parts) if parts else address
            if value not in (RAM if name in VARIABLES else range(len(image))) or name in found:
                continue                        # a variable outside the memory, a table outside the image: a wrong find
            found[name] = value
            if name == 'wait_for_pin':
                stage_register = landmark.stage_register
    return Addresses(stage_register, **found)


# --- the answer ------------------------------------------------------------------------------------

class Version(NamedTuple):
    build: Optional[Build]          # None = not one of the known images
    addresses: Addresses
    keyboard: Optional[str]         # whose key table is inside
    sibling: Optional[Sibling] = None


def _keyboard(image, addresses):
    start = addresses.found['key_table']
    if start is None:
        return None
    return KEYBOARDS.get(hashlib.sha256(image[start:start + KEY_TABLE_SIZE]).hexdigest())


@functools.lru_cache(maxsize=16)
def recognise(image):
    digest = hashlib.sha256(image).hexdigest()
    if digest == X515_KEYS_SHA256:
        return Version(FACTORY, FACTORY.addresses, 'X515')
    for build in BUILDS:
        if digest == build.sha256:
            return Version(build, build.addresses, 'X409JA')
    for sibling in SIBLINGS:
        if digest == sibling.sha256:
            return Version(None, sibling.addresses, _keyboard(image, sibling.addresses), sibling)
    addresses = search(image)
    return Version(None, addresses, _keyboard(image, addresses))

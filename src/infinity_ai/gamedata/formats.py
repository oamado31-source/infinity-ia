# SPDX-License-Identifier: Apache-2.0
"""Parsers for Infinity Engine (Enhanced Edition) file formats used by the area inventory.

KEY V1, BIFF V1, TLK V1, WMP V1.0, ARE V1.0 actors and CRE V1.0 identity/social fields, following the
community documentation (IESDP). Pure functions over bytes, strict bounds checks, no writes. Only
uncompressed BIFF V1 is supported (the format used by the EE games); anything else raises
GameDataError.
"""
from __future__ import annotations

import re
import struct
from dataclasses import dataclass

from .source import GameDataError

CRE_TYPE = 0x3F1
AREA_TYPE = 0x3F2
WMP_TYPE = 0x3F7
NO_STRREF = 0xFFFFFFFF
_MAX_ENTRIES = 1_000_000


def _resref(raw: bytes) -> str:
    return raw.split(b'\0', 1)[0].decode('latin-1').strip().upper()


def _need(data: bytes, offset: int, length: int, what: str) -> None:
    if offset < 0 or length < 0 or offset + length > len(data):
        raise GameDataError(f'{what} out of bounds ({offset}+{length} > {len(data)})')


# ---- KEY V1 ----------------------------------------------------------------------------------

@dataclass(frozen=True)
class BifEntry:
    index: int
    path: str
    length: int


@dataclass(frozen=True)
class KeyResource:
    resref: str
    type: int
    bif_index: int
    file_index: int
    tileset_index: int = 0      # TIS live in the BIF's tileset table (locator bits 14-19)


@dataclass(frozen=True)
class KeyFile:
    bifs: tuple[BifEntry, ...]
    resources: tuple[KeyResource, ...]

    def find(self, resref: str, type_: int) -> KeyResource | None:
        resref = resref.upper()
        return next((r for r in self.resources if r.type == type_ and r.resref == resref), None)

    def of_type(self, type_: int) -> list[KeyResource]:
        return [r for r in self.resources if r.type == type_]


def parse_key(data: bytes) -> KeyFile:
    _need(data, 0, 24, 'KEY header')
    if data[:8] != b'KEY V1  ':
        raise GameDataError('not a KEY V1 file')
    n_bif, n_res, off_bif, off_res = struct.unpack_from('<4I', data, 8)
    if n_bif > 10_000 or n_res > _MAX_ENTRIES:
        raise GameDataError('implausible KEY counts')
    _need(data, off_bif, 12 * n_bif, 'KEY bif table')
    _need(data, off_res, 14 * n_res, 'KEY resource table')
    bifs = []
    for i in range(n_bif):
        length, name_off, name_len, _location = struct.unpack_from('<IIHH', data, off_bif + 12 * i)
        _need(data, name_off, name_len, 'KEY bif name')
        name = data[name_off:name_off + name_len].split(b'\0', 1)[0].decode('latin-1')
        bifs.append(BifEntry(i, name.replace('\\', '/').lstrip(':/'), length))
    resources = []
    for i in range(n_res):
        raw, type_, locator = struct.unpack_from('<8sHI', data, off_res + 14 * i)
        resources.append(KeyResource(_resref(raw), type_, locator >> 20, locator & 0x3FFF,
                                     (locator >> 14) & 0x3F))
    return KeyFile(tuple(bifs), tuple(resources))


# ---- BIFF V1 ---------------------------------------------------------------------------------

BIFF_HEADER_SIZE = 20
BIFF_FILE_ENTRY_SIZE = 16
BIFF_TILESET_ENTRY_SIZE = 20
TIS_TYPE = 0x3EB


@dataclass(frozen=True)
class BiffHeader:
    file_count: int
    tileset_count: int
    files_offset: int


@dataclass(frozen=True)
class BiffFile:
    file_index: int
    offset: int
    size: int
    type: int


def parse_biff_header(data: bytes) -> BiffHeader:
    _need(data, 0, BIFF_HEADER_SIZE, 'BIFF header')
    if data[:8] != b'BIFFV1  ':
        raise GameDataError('not an uncompressed BIFF V1 file')
    n_files, n_tiles, off_files = struct.unpack_from('<3I', data, 8)
    if n_files > _MAX_ENTRIES:
        raise GameDataError('implausible BIFF file count')
    return BiffHeader(n_files, n_tiles, off_files)


def parse_biff_files(data: bytes, count: int) -> dict[int, BiffFile]:
    _need(data, 0, BIFF_FILE_ENTRY_SIZE * count, 'BIFF file table')
    files = {}
    for i in range(count):
        locator, offset, size, type_, _unknown = struct.unpack_from('<IIIHH', data,
                                                                     BIFF_FILE_ENTRY_SIZE * i)
        files[locator & 0x3FFF] = BiffFile(locator & 0x3FFF, offset, size, type_)
    return files


@dataclass(frozen=True)
class BiffTileset:
    tileset_index: int
    offset: int
    tile_count: int
    tile_size: int


def parse_biff_tilesets(data: bytes, count: int) -> dict[int, BiffTileset]:
    """The BIF's tileset table (right after the file table): where each TIS's tiles are. A TIS
    in a BIF has no header; `tile_size` is 12 for the EE's PVRZ-based TIS (V2)."""
    _need(data, 0, BIFF_TILESET_ENTRY_SIZE * count, 'BIFF tileset table')
    out = {}
    for i in range(count):
        locator, offset, n, size, _type = struct.unpack_from('<IIIIH', data,
                                                              BIFF_TILESET_ENTRY_SIZE * i)
        out[(locator >> 14) & 0x3F] = BiffTileset((locator >> 14) & 0x3F, offset, n, size)
    return out


# ---- TLK V1 ----------------------------------------------------------------------------------

TLK_HEADER_SIZE = 18
TLK_ENTRY_SIZE = 26


@dataclass(frozen=True)
class TlkHeader:
    language_id: int
    count: int
    strings_offset: int


def parse_tlk_header(data: bytes) -> TlkHeader:
    _need(data, 0, TLK_HEADER_SIZE, 'TLK header')
    if data[:8] != b'TLK V1  ':
        raise GameDataError('not a TLK V1 file')
    lang, count, off = struct.unpack_from('<HII', data, 8)
    if count > 10 * _MAX_ENTRIES:
        raise GameDataError('implausible TLK count')
    return TlkHeader(lang, count, off)


def tlk_entry_offset(strref: int) -> int:
    return TLK_HEADER_SIZE + TLK_ENTRY_SIZE * strref


def parse_tlk_entry(data: bytes) -> tuple[int, int]:
    """(offset relative to the string data, length) of one 26-byte entry."""
    _need(data, 0, TLK_ENTRY_SIZE, 'TLK entry')
    _flags, _sound, _volume, _pitch, offset, length = struct.unpack('<H8sIIII', data)
    return offset, length


def decode_tlk_string(raw: bytes) -> str:
    return raw.decode('utf-8', errors='replace').replace('\r\n', '\n').strip()


# ---- WMP V1.0 --------------------------------------------------------------------------------

WMP_MAP_SIZE = 0xB8
WMP_AREA_SIZE = 0xF0
WMP_LINK_SIZE = 0xD8
WMP_MAX_MAPS = 64
WMP_MAX_AREAS = 10_000
WMP_MAX_LINKS = 100_000


@dataclass(frozen=True)
class WorldMapLinkRange:
    direction: str
    first_index: int
    count: int


@dataclass(frozen=True)
class WorldMapLink:
    target_area_index: int
    target_entrance: str
    travel_time_div4: int
    default_entrance: int
    random_encounter_resrefs: tuple[str, ...]
    random_encounter_probability: int


@dataclass(frozen=True)
class WorldMapArea:
    # The first four fields are kept in their original order for existing inventory callers.
    resref: str
    caption_strref: int | None
    tooltip_strref: int | None
    flags: int
    short_name_resref: str = ''
    long_name: str = ''
    icon_index: int = 0
    x: int = 0
    y: int = 0
    loading_screen_resref: str = ''
    link_ranges: tuple[WorldMapLinkRange, ...] = ()


@dataclass(frozen=True)
class WorldMap:
    # The first three fields are kept in their original order for existing inventory callers.
    number: int
    name_strref: int | None
    areas: tuple[WorldMapArea, ...]
    background_mos_resref: str = ''
    width: int = 0
    height: int = 0
    start_center_x: int = 0
    start_center_y: int = 0
    map_icons_bam_resref: str = ''
    flags: int = 0
    links: tuple[WorldMapLink, ...] = ()


def _strref(value: int) -> int | None:
    return None if value in (NO_STRREF, 0xFFFFFFFE) else value


def _fixed_text(raw: bytes) -> str:
    return raw.split(bytes(1), 1)[0].decode('latin-1').strip()


def parse_wmp(data: bytes) -> tuple[WorldMap, ...]:
    """Read all named WMP V1.0 map, area and travel-link fields without mutating source bytes.

    Link ranges are stored on each area and index the map-level links tuple. Coordinates are
    pixel positions in that map's own image, not Faerûn/geographic coordinates.
    """
    _need(data, 0, 16, 'WMP header')
    if data[:8] != b'WMAPV1.0':
        raise GameDataError('not a WMP V1.0 file')
    n_maps, off_maps = struct.unpack_from('<2I', data, 8)
    if n_maps > WMP_MAX_MAPS:
        raise GameDataError('implausible WMP map count')
    _need(data, off_maps, WMP_MAP_SIZE * n_maps, 'WMP map table')

    maps = []
    for m in range(n_maps):
        base = off_maps + WMP_MAP_SIZE * m
        background = _resref(data[base:base + 8])
        (width, height, number, name_strref, center_x, center_y, n_areas, off_areas,
         off_links, n_links) = struct.unpack_from('<10I', data, base + 0x08)
        icons = _resref(data[base + 0x30:base + 0x38])
        map_flags, = struct.unpack_from('<I', data, base + 0x38)

        if n_areas > WMP_MAX_AREAS:
            raise GameDataError('implausible WMP area count')
        if n_links > WMP_MAX_LINKS:
            raise GameDataError('implausible WMP area link count')
        _need(data, off_areas, WMP_AREA_SIZE * n_areas, 'WMP area table')
        _need(data, off_links, WMP_LINK_SIZE * n_links, 'WMP area link table')

        links = []
        for link_index in range(n_links):
            lb = off_links + WMP_LINK_SIZE * link_index
            target, = struct.unpack_from('<I', data, lb)
            if target >= n_areas:
                raise GameDataError(
                    f'WMP link target area index out of range ({target} >= {n_areas})')
            entrance = _fixed_text(data[lb + 0x04:lb + 0x24])
            travel_time, default_entrance = struct.unpack_from('<2I', data, lb + 0x24)
            encounters = tuple(
                _resref(data[lb + 0x2C + 8 * i:lb + 0x34 + 8 * i]) for i in range(5))
            probability, = struct.unpack_from('<I', data, lb + 0x54)
            links.append(WorldMapLink(target, entrance, travel_time, default_entrance,
                                      encounters, probability))

        areas = []
        for area_index in range(n_areas):
            ab = off_areas + WMP_AREA_SIZE * area_index
            resref = _resref(data[ab:ab + 8])
            short_name = _resref(data[ab + 0x08:ab + 0x10])
            long_name = _fixed_text(data[ab + 0x10:ab + 0x30])
            (area_flags, icon_index, x, y, caption, tooltip) = struct.unpack_from(
                '<6I', data, ab + 0x30)
            loading_screen = _resref(data[ab + 0x48:ab + 0x50])

            ranges = []
            for direction, first_offset, count_offset in (
                ('north', 0x50, 0x54),
                ('west', 0x58, 0x5C),
                ('south', 0x60, 0x64),
                ('east', 0x68, 0x6C),
            ):
                first, = struct.unpack_from('<I', data, ab + first_offset)
                count, = struct.unpack_from('<I', data, ab + count_offset)
                if count and first + count > n_links:
                    raise GameDataError(
                        f'WMP {direction} link range out of bounds '
                        f'({first}+{count} > {n_links})')
                ranges.append(WorldMapLinkRange(direction, first, count))

            areas.append(WorldMapArea(
                resref, _strref(caption), _strref(tooltip), area_flags,
                short_name, long_name, icon_index, x, y, loading_screen, tuple(ranges)))

        maps.append(WorldMap(
            number, _strref(name_strref), tuple(areas), background, width, height,
            center_x, center_y, icons, map_flags, tuple(links)))
    return tuple(maps)


def wmp_area_flags_offsets(data: bytes, map_index: int = 0) -> dict[str, int]:
    """ADR-0159: upper-case area resref -> byte offset of that area's flags in the WMP."""
    maps = parse_wmp(data)                       # validates every table first
    if not 0 <= map_index < len(maps):
        raise GameDataError('no such WMP map')
    _, off_maps = struct.unpack_from('<2I', data, 8)
    n_areas, off_areas = struct.unpack_from('<2I', data, off_maps + WMP_MAP_SIZE * map_index + 0x20)
    out = {}
    for i in range(n_areas):
        ab = off_areas + WMP_AREA_SIZE * i
        out.setdefault(_resref(data[ab:ab + 8]).upper(), ab + 0x30)
    return out


def patch_wmp_area_flags(data: bytes, flags: dict[str, int], map_index: int = 0) -> bytes:
    """The WMP with the given areas' flags replaced (resref in any case); same size, every other
    byte kept."""
    offsets = wmp_area_flags_offsets(data, map_index)
    out = bytearray(data)
    for resref, value in flags.items():
        key = resref.upper()
        if key not in offsets:
            raise GameDataError(f'{resref} is not on the WMP map')
        if not 0 <= value <= 0xFFFFFFFF:
            raise GameDataError(f'bad flags for {resref}')
        struct.pack_into('<I', out, offsets[key], value)
    return bytes(out)


# ---- ARE V1.0 (actors) and CRE V1.0 (identity) -------------------------------------------------

ARE_ACTOR_SIZE = 0x110
CRE_IDENTITY_SIZE = 0x2D4
ACTOR_CRE_ATTACHED = 0x1


@dataclass(frozen=True)
class AreaActor:
    actor_name: str
    cre_resref: str
    flags: int
    embedded: bytes | None = None   # CRE stored inside the ARE (flag bit 0), if any
    x: int = 0                      # SPEC-012 census: where the actor stands in the area
    y: int = 0
    schedule: int = 0               # bit n = present at hour n (0..23)


@dataclass(frozen=True)
class CreatureIdentity:
    name_strref: int | None
    script_name: str      # death variable; '' when unset
    allegiance: int       # EA byte (2 = PC ... 255 = enemy)
    general: int = 1      # GENERAL.IDS (1 = humanoid, 2 = animal, 255 = monster)
    race: int = 0         # RACE.IDS
    klass: int = 0        # CLASS.IDS
    gender: int = 0       # GENDER.IDS (1 = male, 2 = female)
    alignment: int = 0    # ALIGNMEN.IDS (0x11 LG ... 0x33 CE)
    wisdom: int = 0       # ability score (0 = not read)
    intelligence: int = 0  # ability score (0 = not read)
    charisma_base: int = 0  # raw CRE byte at 0x23E; 0 is preserved as source data
    morale_default: int = 0  # raw CRE byte at 0x23F; not runtime current morale or AD&D check target
    morale_break_base: int = 0  # raw CRE byte at 0x240; engine threshold, not AD&D Morale


def parse_are_actors(data: bytes) -> tuple[AreaActor, ...]:
    _need(data, 0, 0x5C, 'ARE header')
    if data[:8] != b'AREAV1.0':
        raise GameDataError('not an ARE V1.0 file')
    offset, = struct.unpack_from('<I', data, 0x54)
    count, = struct.unpack_from('<H', data, 0x58)
    _need(data, offset, ARE_ACTOR_SIZE * count, 'ARE actor table')
    actors = []
    for i in range(count):
        base = offset + ARE_ACTOR_SIZE * i
        name = data[base:base + 32].split(b'\0', 1)[0].decode('latin-1').strip()
        flags, = struct.unpack_from('<I', data, base + 0x28)
        cre = _resref(data[base + 0x80:base + 0x88])
        embedded = None
        if flags & ACTOR_CRE_ATTACHED:
            cre_off, cre_size = struct.unpack_from('<2I', data, base + 0x88)
            if cre_size >= CRE_IDENTITY_SIZE and cre_off + cre_size <= len(data):
                embedded = data[cre_off:cre_off + cre_size]
        x, y = struct.unpack_from('<HH', data, base + 0x20)
        schedule, = struct.unpack_from('<I', data, base + 0x40)
        actors.append(AreaActor(name, cre, flags, embedded, x, y, schedule & 0xFFFFFF))
    return tuple(actors)


def parse_are_entrances(data: bytes) -> tuple[str, ...]:
    """The names of an area's entrances, in file order (IESDP ARE V1.0: offset 0x68, count 0x6C,
    0x68 bytes each, the name in the first 32)."""
    _need(data, 0, 0x70, 'ARE header')
    if data[:8] != b'AREAV1.0':
        raise GameDataError('not an ARE V1.0 file')
    offset, count = struct.unpack_from('<2I', data, 0x68)
    if count > 512:
        raise GameDataError('implausible ARE entrance count')
    _need(data, offset, 0x68 * count, 'ARE entrance table')
    return tuple(_fixed_text(data[offset + 0x68 * i:offset + 0x68 * i + 32]) for i in range(count))


def parse_cre_identity(data: bytes) -> CreatureIdentity:
    _need(data, 0, CRE_IDENTITY_SIZE, 'CRE header')
    if data[:8] != b'CRE V1.0':
        raise GameDataError('not a CRE V1.0 file')
    name, = struct.unpack_from('<I', data, 0x08)
    script = data[0x280:0x2A0].split(b'\0', 1)[0].decode('latin-1').strip()
    if script.lower() == 'none':
        script = ''
    return CreatureIdentity(_strref(name), script, data[0x270], data[0x271], data[0x272],
                            data[0x273], data[0x275], data[0x27B], data[0x23B], data[0x23A],
                            data[0x23E], data[0x23F], data[0x240])


# ADR-0132: what a person sells comes from the store its dialogue opens (STO), read locally.
ITM_TYPE = 0x3ED
DLG_TYPE = 0x3F3
STO_TYPE = 0x3F6
CRE_DIALOG_OFFSET = 0x2CC
STORE_KINDS = {0: 'STORE', 1: 'TAVERN', 2: 'INN', 3: 'TEMPLE', 4: 'STORE', 5: 'CONTAINER'}
ROOM_TIERS = ('PEASANT', 'MERCHANT', 'NOBLE', 'ROYAL')
STO_SELLS, STO_CURES, STO_DRINKS = 0x01, 0x20, 0x40   # what the store does (flags)
_START_STORE = re.compile(r'StartStore\(\s*"([^"]{1,8})"', re.I)


@dataclass(frozen=True)
class StoreData:
    kind: str                                   # STORE, TAVERN, INN, TEMPLE, CONTAINER
    name: int | None                            # strref of the store's name
    sell_markup: int                            # percent of an item's base price
    rooms: tuple[tuple[str, int], ...]          # (tier, price) of the rooms it rents
    drinks: tuple[tuple[int | None, int], ...]  # (name strref, price)
    items: tuple[str, ...]                      # ITM resrefs for sale
    cures: tuple[tuple[str, int], ...]          # (SPL resref, price)


@dataclass(frozen=True)
class ItemSummary:
    name: int | None        # identified name strref (unidentified when there is none)
    price: int              # base price, before the store's markup
    item_type: int          # ITM item category


def parse_cre_dialog(data: bytes) -> str:
    """The dialogue resref of a CRE V1.0 creature ('' when none)."""
    _need(data, 0, CRE_DIALOG_OFFSET + 8, 'CRE header')
    if data[:8] != b'CRE V1.0':
        raise GameDataError('not a CRE V1.0 file')
    ref = _resref(data[CRE_DIALOG_OFFSET:CRE_DIALOG_OFFSET + 8])
    return '' if ref.lower() == 'none' else ref


def parse_dlg_store_refs(data: bytes) -> tuple[str, ...]:
    """Stores a dialogue opens (StartStore actions), in order, without repeats."""
    _need(data, 0, 0x30, 'DLG header')
    if data[:8] != b'DLG V1.0':
        raise GameDataError('not a DLG V1.0 file')
    offset, count = struct.unpack_from('<II', data, 0x28)
    _need(data, offset, 8 * count, 'DLG actions')
    found: list[str] = []
    for i in range(count):
        start, length = struct.unpack_from('<II', data, offset + 8 * i)
        _need(data, start, length, 'DLG action text')
        text = data[start:start + length].decode('latin-1', 'replace')
        found += [m.upper() for m in _START_STORE.findall(text)]
    return tuple(dict.fromkeys(found))


def parse_sto(data: bytes) -> StoreData:
    """A STOR V1.0 store: kind, name, markup, rooms, drinks, items for sale and cures. Items,
    drinks and cures count only when the store's flags say it sells them."""
    _need(data, 0, 0x9C, 'STO header')
    if data[:8] != b'STORV1.0':
        raise GameDataError('not a STOR V1.0 file')
    kind, name, flags, sell = struct.unpack_from('<IiII', data, 0x08)
    sale_off, sale_n = struct.unpack_from('<II', data, 0x34)
    drink_off, drink_n = struct.unpack_from('<II', data, 0x4C)
    room_flags, *prices = struct.unpack_from('<IIIII', data, 0x5C)
    cure_off, cure_n = struct.unpack_from('<II', data, 0x70)
    _need(data, sale_off, 28 * sale_n, 'STO items')
    _need(data, drink_off, 20 * drink_n, 'STO drinks')
    _need(data, cure_off, 12 * cure_n, 'STO cures')
    items = tuple(_resref(data[sale_off + 28 * i:sale_off + 28 * i + 8]) for i in range(sale_n))
    drinks = tuple((_strref(struct.unpack_from('<I', data, drink_off + 20 * i + 8)[0]),
                    struct.unpack_from('<i', data, drink_off + 20 * i + 12)[0])
                   for i in range(drink_n))
    cures = tuple((_resref(data[cure_off + 12 * i:cure_off + 12 * i + 8]),
                   struct.unpack_from('<i', data, cure_off + 12 * i + 8)[0]) for i in range(cure_n))
    rooms = tuple((tier, price) for bit, (tier, price) in enumerate(zip(ROOM_TIERS, prices))
                  if room_flags & (1 << bit))
    return StoreData(STORE_KINDS.get(kind, 'STORE'), _strref(name & 0xFFFFFFFF), sell, rooms,
                     drinks if flags & STO_DRINKS else (),
                     tuple(i for i in items if i) if flags & STO_SELLS else (),
                     cures if flags & STO_CURES else ())


def parse_itm_summary(data: bytes) -> ItemSummary:
    """Name, base price and category of an ITM V1 item."""
    _need(data, 0, 0x38, 'ITM header')
    if data[:4] != b'ITM ':
        raise GameDataError('not an ITM file')
    unidentified, identified = struct.unpack_from('<II', data, 0x08)
    item_type, = struct.unpack_from('<H', data, 0x1C)
    price, = struct.unpack_from('<I', data, 0x34)
    name = _strref(identified) if _strref(identified) is not None else _strref(unidentified)
    return ItemSummary(name, price, item_type)

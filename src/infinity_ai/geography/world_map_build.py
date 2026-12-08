# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 3a: the generated world map (D1).

From the build's `worldmap.wmp` (the BP-BGT map of the single build), the curated area classes
(slice 1) and the curated corrections (`knowledge/geography/1369-DR/correcoes-mapa.v1.json`), this
writes a new WMP for the lab's override:

- areas marked for removal leave the map (a link still pointing at one is refused);
- the corrected areas move to their new coordinates;
- every quest place starts without bit 4 (reachable): its quest opens it (ADR-0158, items 7, 8);
- the areas are ordered bottom to top (y, largest first). The engine draws the areas in index
  order, the icon and then the label, so each label is drawn after the icons below it (S3e);
- each named locality gets its pt-BR label strref (from the lab's dialog.tlk) as its caption;
- one place, one icon: an area that is the same place as another (`same_place`, hidden -> shown)
  stays in the file, so the map still works while the party is inside it, but under the icon of
  the place it shares, with no state bits and no label (S3f, 2026-12-08).

It works on the raw area (0xF0) and link (0xD8) records, so fields this code does not read are kept
byte for byte. Only one map per file is supported, as in the build. The output never enters the
repository: it is game data.
"""
from __future__ import annotations

import hashlib
import struct

from infinity_ai.gamedata.formats import (
    WMP_AREA_SIZE, WMP_LINK_SIZE, WMP_MAP_SIZE, parse_wmp,
)
from infinity_ai.gamedata.source import GameDataError

SCHEMA = 'infinity-ai.map-corrections.v1'
REACHABLE = 0x4
STATE_BITS = 0x1 | 0x2 | 0x4 | 0x8
NO_LABEL = 0xFFFFFFFF
# (first index, count) of each direction's links in an area record, in the order the engine reads.
DIRECTIONS = ((0x50, 0x54), (0x58, 0x5C), (0x60, 0x64), (0x68, 0x6C))
ORDERS = ('y_desc', 'keep')


class MapBuildError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def _resref(raw: bytes) -> str:
    return raw.split(b'\0', 1)[0].decode('latin-1').upper()


def hidden_areas(corrections: dict) -> set[str]:
    """The areas kept under the icon of the place they share: never shown, never labelled."""
    return {str(r).upper() for r in corrections.get('same_place', {})}


def build_world_map(base: bytes, classes: dict, corrections: dict,
                    captions: dict[str, int] | None = None) -> tuple[bytes, dict]:
    """Return (the new WMP, a summary). `captions`: upper resref -> caption strref."""
    if corrections.get('schema') != SCHEMA:
        raise MapBuildError('not a map corrections file')
    if sha256(base) != corrections.get('base_wmp_sha256'):
        raise MapBuildError('the base world map is not the one the corrections were made for')
    order = corrections.get('order', 'keep')
    if order not in ORDERS:
        raise MapBuildError(f'unknown order {order!r}')
    try:
        maps = parse_wmp(base)                       # validates every table first
    except GameDataError as exc:
        raise MapBuildError(f'unreadable base world map: {exc}') from exc
    if len(maps) != 1:
        raise MapBuildError('only a world map file with one map is supported')

    n_maps, off_map = struct.unpack_from('<2I', base, 8)
    head = bytearray(base[off_map:off_map + WMP_MAP_SIZE])
    n_areas, off_areas, off_links, n_links = struct.unpack_from('<4I', head, 0x20)
    areas = [bytearray(base[off_areas + WMP_AREA_SIZE * i:off_areas + WMP_AREA_SIZE * (i + 1)])
             for i in range(n_areas)]
    links = [base[off_links + WMP_LINK_SIZE * i:off_links + WMP_LINK_SIZE * (i + 1)]
             for i in range(n_links)]
    resrefs = [_resref(a[0:8]) for a in areas]
    index = {}
    for i, r in enumerate(resrefs):
        index.setdefault(r, i)

    classes_of = {str(e['resref']).upper(): e['class'] for e in classes['areas']}
    remove = {str(r).upper() for r in corrections.get('remove', [])}
    move = {str(r).upper(): xy for r, xy in corrections.get('move', {}).items()}
    same = {str(h).upper(): str(s).upper() for h, s in corrections.get('same_place', {}).items()}
    captions = {str(r).upper(): v for r, v in (captions or {}).items()}
    unknown = sorted((remove | set(move) | set(same) | set(same.values())) - set(index))
    if unknown:
        raise MapBuildError(f'areas not on the base map: {unknown}')
    if remove & set(move):
        raise MapBuildError('an area cannot be both moved and removed')
    if (set(same) | set(same.values())) & remove or set(same) & (set(move) | set(same.values())) \
            or any(h == s for h, s in same.items()):
        raise MapBuildError('a hidden area must be on the map, not moved, and under a shown one')

    def ranges(rec: bytes):
        for first_off, count_off in DIRECTIONS:
            first, count = struct.unpack_from('<2I', rec, first_off)
            yield range(first, first + count)

    for i, rec in enumerate(areas):
        if resrefs[i] in remove:
            continue
        for rng in ranges(rec):
            for k in rng:
                target, = struct.unpack_from('<I', links[k], 0)
                if resrefs[target] in remove:
                    raise MapBuildError(f'{resrefs[i]} still links to {resrefs[target]}')

    keep = [i for i in range(n_areas) if resrefs[i] not in remove]
    for r, (x, y) in move.items():
        if not (isinstance(x, int) and isinstance(y, int) and 0 <= x < 1 << 31 and 0 <= y < 1 << 31):
            raise MapBuildError(f'bad coordinates for {r}')
        struct.pack_into('<2I', areas[index[r]], 0x38, x, y)
    for h, s in same.items():                       # under the icon of the place it shares
        xy = struct.unpack_from('<2I', areas[index[s]], 0x38)
        struct.pack_into('<2I', areas[index[h]], 0x38, *xy)
        flags, = struct.unpack_from('<I', areas[index[h]], 0x30)
        struct.pack_into('<I', areas[index[h]], 0x30, flags & ~STATE_BITS)
        struct.pack_into('<I', areas[index[h]], 0x40, NO_LABEL)
    if order == 'y_desc':
        keep.sort(key=lambda i: -struct.unpack_from('<I', areas[i], 0x3C)[0])   # stable
    new_index = {old: new for new, old in enumerate(keep)}

    closed, labelled = [], []
    out_areas, out_links = [], []
    for old in keep:
        rec = bytearray(areas[old])
        r = resrefs[old]
        if corrections.get('close_quest_places') and classes_of.get(r) == 'QUEST_PLACE':
            flags, = struct.unpack_from('<I', rec, 0x30)
            if flags & REACHABLE:
                closed.append(r)
            struct.pack_into('<I', rec, 0x30, flags & ~REACHABLE)
        if r in captions and classes_of.get(r) == 'LOCALITY' and r not in same:
            struct.pack_into('<I', rec, 0x40, captions[r])
            labelled.append(r)
        for (first_off, count_off), rng in zip(DIRECTIONS, list(ranges(areas[old]))):
            struct.pack_into('<2I', rec, first_off, len(out_links) if len(rng) else 0, len(rng))
            for k in rng:
                link = bytearray(links[k])
                target, = struct.unpack_from('<I', link, 0)
                struct.pack_into('<I', link, 0, new_index[target])
                out_links.append(bytes(link))
        out_areas.append(bytes(rec))

    off_areas = 16 + WMP_MAP_SIZE
    off_links = off_areas + WMP_AREA_SIZE * len(out_areas)
    struct.pack_into('<4I', head, 0x20, len(out_areas), off_areas, off_links, len(out_links))
    out = (b'WMAPV1.0' + struct.pack('<2I', 1, 16) + bytes(head)
           + b''.join(out_areas) + b''.join(out_links))
    check = parse_wmp(out)[0]
    if [a.resref.upper() for a in check.areas] != [resrefs[i] for i in keep]:
        raise MapBuildError('the written map does not read back')
    summary = {
        'base_sha256': sha256(base), 'generated_sha256': sha256(out),
        'areas': len(out_areas), 'links': len(out_links), 'removed': sorted(remove),
        'moved': sorted(move), 'hidden': sorted(same), 'closed': sorted(closed), 'labelled': len(labelled),
        'order': order,
    }
    return out, summary

# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 3a: the generated world map (D1).

From the build's `worldmap.wmp` (the BP-BGT map of the single build), the curated area classes
(slice 1) and the curated corrections (`knowledge/geography/1369-DR/correcoes-mapa.v1.json`), this
writes a new WMP for the lab's override:

- areas marked for removal leave the map (a link still pointing at one is refused);
- the corrected areas move to their new coordinates;
- every quest place starts without bit 4 (reachable): its quest opens it (ADR-0158, items 7, 8);
- every sea crossing starts without bit 4 too: the route from its port is on the map, and a
  purchase (SPEC-017 F5) or a quest opens it (the sea slice, item 6);
- the areas are ordered bottom to top (y, largest first). The engine draws the areas in index
  order, the icon and then the label, so each label is drawn after the icons below it (S3e);
- each named locality and sea crossing gets its pt-BR label strref (from the lab's dialog.tlk) as its caption;
- one place, one icon: an area that is the same place as another (`same_place`, hidden -> shown)
  stays in the file, so the map still works while the party is inside it, but under the icon of
  the place it shares, with no state bits and no label (S3f, 2026-12-08). Its links move to the
  shown area, with the game's hours;
- new roads (`links`, slice 3b) join the islands of localities, with hours from canonical miles
  curated by the maintainer (ADR-0158, item 5 and D5); the direction comes from the coordinates and
  the arrival entrance from a link that already reaches the area, or from the area's own entrances;
- `retime` changes the hours of existing links the canon shows far off (item 5, by CR);
- `reverse` adds the way back of a one-way road of the game: a copy of the game's link, with its
  hours and its encounters, arriving by the entrance the game's links into its origin use (the
  one-way review, 2026-12-08);
- `add` puts new places of ours on the map (CR-2026-050): an area record copied from the area
  whose icon it borrows (`icon_like`), under our own resref, name label and coordinates, without
  that area's links. An `OPEN` place is a locality with its own roads; a `CLOSED` one shows its
  icon and label but is not reachable and has no road, and may name an area that has no files
  yet, because the engine loads an area only to travel there.

It works on the raw area (0xF0) and link (0xD8) records, so fields this code does not read are kept
byte for byte. Only one map per file is supported, as in the build. The output never enters the
repository: it is game data.
"""
from __future__ import annotations

import hashlib
import re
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
# The engine's default entry when the named entrance is missing: north, east, south, west.
ENTRY = {'north': 0x1, 'east': 0x2, 'south': 0x4, 'west': 0x8}
DIRECTION_NAMES = ('north', 'west', 'south', 'east')
OPPOSITE = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
WALKABLE = ('LOCALITY', 'SEA_CROSSING')
ACCESS = ('OPEN', 'CLOSED')
OUR_PLACE = re.compile(r'^IA\d{4}$')
OPEN_BITS = 0x1 | 0x2 | 0x4          # visible, visible from a linked area, reachable
CLOSED_BITS = 0x1                    # visible only
NO_LINKS = b'\0' * (0x70 - 0x50)     # the four (first, count) pairs


class MapBuildError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def _resref(raw: bytes) -> str:
    return raw.split(b'\0', 1)[0].decode('latin-1').upper()


def hidden_areas(corrections: dict) -> set[str]:
    """The areas kept under the icon of the place they share: never shown, never labelled."""
    return {str(r).upper() for r in corrections.get('same_place', {})}


def added_places(corrections: dict) -> list[dict]:
    """The `add` items, checked for their own shape (the map checks the rest): our resref, a
    name, integer coordinates, the class, the access, and roads only for an open place."""
    out, seen = [], set()
    for item in corrections.get('add', []):
        if not isinstance(item, dict):
            raise MapBuildError(f'bad place {item!r}')
        r = str(item.get('resref', '')).upper()
        if not OUR_PLACE.match(r) or r in seen:
            raise MapBuildError(f'a new place needs a resref of ours, once: {item.get("resref")!r}')
        seen.add(r)
        name = item.get('name')
        if not isinstance(name, str) or not name.strip():
            raise MapBuildError(f'{r} needs a name')
        x, y = item.get('x'), item.get('y')
        if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in (x, y)):
            raise MapBuildError(f'bad coordinates for {r}')
        if item.get('class') != 'LOCALITY':
            raise MapBuildError(f'{r}: a new place is a LOCALITY')
        access = item.get('access')
        if access not in ACCESS:
            raise MapBuildError(f'{r}: access must be OPEN or CLOSED')
        links = item.get('links', [])
        if not isinstance(links, list) or (access == 'CLOSED') != (not links):
            raise MapBuildError(f'{r}: an open place needs a road, a closed one has none')
        for link in links:
            hours = link.get('hours') if isinstance(link, dict) else None
            if not isinstance(hours, int) or isinstance(hours, bool) or hours < 0 or hours % 4 \
                    or not isinstance(link.get('evidence'), dict):
                raise MapBuildError(f'{r}: road hours must be a multiple of 4, with evidence: {link!r}')
        if not isinstance(item.get('evidence'), dict) or not item.get('icon_like'):
            raise MapBuildError(f'{r} needs evidence and an icon_like area')
        out.append({**item, 'resref': r, 'name': name.strip(), 'links': links,
                    'icon_like': str(item['icon_like']).upper()})
    return out


def with_added(classes: dict, corrections: dict) -> dict:
    """The curated classes plus the new places, for the label and state tools: a new place is a
    locality, with its name; `closed` marks the ones that are not reachable."""
    extra = [{'resref': p['resref'], 'class': 'LOCALITY', 'name': p['name'],
              'closed': p['access'] == 'CLOSED'} for p in added_places(corrections)]
    known = {str(e['resref']).upper() for e in classes['areas']}
    clash = sorted(e['resref'] for e in extra if e['resref'] in known)
    if clash:
        raise MapBuildError(f'new places already classified: {clash}')
    return {**classes, 'areas': list(classes['areas']) + extra}


def _direction(src: tuple[int, int], dst: tuple[int, int]) -> str:
    dx, dy = dst[0] - src[0], dst[1] - src[1]
    if abs(dx) >= abs(dy):
        return 'east' if dx > 0 else 'west'
    return 'south' if dy > 0 else 'north'


def _components(names: list[str], pairs: set[tuple[str, str]]) -> list[int]:
    """Sizes of the groups of `names` joined by `pairs`, largest first."""
    parent = {n: n for n in names}

    def find(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    for a, b in pairs:
        if a in parent and b in parent:
            parent[find(a)] = find(b)
    sizes: dict[str, int] = {}
    for n in names:
        sizes[find(n)] = sizes.get(find(n), 0) + 1
    return sorted(sizes.values(), reverse=True)


def build_world_map(base: bytes, classes: dict, corrections: dict,
                    captions: dict[str, int] | None = None,
                    entrances: dict[str, list[str]] | None = None) -> tuple[bytes, dict]:
    """Return (the new WMP, a summary). `captions`: upper resref -> caption strref;
    `entrances`: upper resref -> the entrance names of its ARE, for a new link into an area that
    no link reaches yet."""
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
    # New places of ours (CR-2026-050): appended, then ordered with the rest.
    places = added_places(corrections)
    width, height = struct.unpack_from('<2I', head, 0x08)
    added_places_ = []
    for p in places:
        r = p['resref']
        if r in index:
            raise MapBuildError(f'{r} is already on the map')
        like = p['icon_like']
        if like not in index or like in remove:
            raise MapBuildError(f'{r}: icon_like {like} is not on the map')
        if p['x'] >= width or p['y'] >= height:
            raise MapBuildError(f'{r} is outside the map picture ({width}x{height})')
        rec = bytearray(areas[index[like]])
        name8 = r.encode('latin-1').ljust(8, b'\0')
        rec[0:8] = name8
        rec[0x08:0x10] = name8
        rec[0x10:0x30] = r.encode('latin-1').ljust(32, b'\0')
        flags, = struct.unpack_from('<I', rec, 0x30)
        bits = OPEN_BITS if p['access'] == 'OPEN' else CLOSED_BITS
        struct.pack_into('<I', rec, 0x30, (flags & ~STATE_BITS) | bits)
        struct.pack_into('<2I', rec, 0x38, p['x'], p['y'])
        struct.pack_into('<2I', rec, 0x40, captions.get(r, NO_LABEL), NO_LABEL)
        rec[0x50:0x70] = NO_LINKS
        new = len(areas)
        areas.append(rec)
        resrefs.append(r)
        index[r] = new
        keep.append(new)
        classes_of[r] = 'LOCALITY' if p['access'] == 'OPEN' else 'CLOSED_PLACE'
        added_places_.append([r, p['access']])
    if order == 'y_desc':
        keep.sort(key=lambda i: -struct.unpack_from('<I', areas[i], 0x3C)[0])   # stable
    new_index = {old: new for new, old in enumerate(keep)}

    # Each kept area's links, by direction, as raw records whose target is still an old index.
    table = {old: [[bytearray(links[k]) for k in rng] for rng in ranges(areas[old])] for old in keep}
    shown_of = {index[h]: index[s] for h, s in same.items()}
    entrance_names = {str(r).upper(): list(v) for r, v in (entrances or {}).items()}

    def target(rec) -> int:
        return struct.unpack_from('<I', rec, 0)[0]

    def linked(a: int, b: int) -> bool:
        return any(target(rec) == b for lst in table[a] for rec in lst)

    def entrance_into(t: int, wanted: str | None = None) -> tuple[bytes, int]:
        """(32-byte entrance name, default entry) for a link arriving at old index t: the one
        most links into t use, else the first of its ARE's entrances."""
        if wanted:
            return wanted.encode('latin-1')[:31].ljust(32, b'\0'), 0
        seen: dict[tuple[bytes, int], int] = {}
        for a in keep:
            for lst in table[a]:
                for rec in lst:
                    if target(rec) == t and _resref(bytes(rec[4:0x24])):
                        key = (bytes(rec[4:0x24]), struct.unpack_from('<I', rec, 0x28)[0])
                        seen[key] = seen.get(key, 0) + 1
        if seen:
            return max(seen.items(), key=lambda kv: (kv[1], kv[0]))[0]
        names = entrance_names.get(resrefs[t]) or []
        if names:
            return names[0].encode('latin-1')[:31].ljust(32, b'\0'), 0
        raise MapBuildError(f'no entrance known for {resrefs[t]}: give one in the correction')

    def xy(i: int) -> tuple[int, int]:
        return struct.unpack_from('<2I', areas[i], 0x38)

    def add(a: int, b: int, hours: int, entrance: str | None = None):
        d = _direction(xy(a), xy(b))
        name, entry = entrance_into(b, entrance)
        rec = bytearray(WMP_LINK_SIZE)
        struct.pack_into('<I', rec, 0, b)
        rec[4:0x24] = name
        struct.pack_into('<2I', rec, 0x24, hours // 4, entry or ENTRY[OPPOSITE[d]])
        table[a][DIRECTION_NAMES.index(d)].append(rec)

    # The links of a hidden area move to the area shown in its place, with the game's hours.
    transferred = set()
    for h_old, s_old in shown_of.items():
        for d_index, lst in enumerate(table[h_old]):
            for rec in list(lst):
                t = shown_of.get(target(rec), target(rec))
                if t in (s_old, h_old) or linked(s_old, t):
                    continue
                copy = bytearray(rec)
                if t != target(rec):
                    copy[4:0x24] = entrance_into(t)[0]
                struct.pack_into('<I', copy, 0, t)
                table[s_old][d_index].append(copy)
                transferred.add((resrefs[s_old], resrefs[t]))
        for a in keep:
            if a in shown_of or a == s_old:
                continue
            for lst in table[a]:
                for rec in list(lst):
                    if target(rec) == h_old and not linked(a, s_old):
                        copy = bytearray(rec)
                        struct.pack_into('<I', copy, 0, s_old)
                        copy[4:0x24] = entrance_into(s_old)[0]
                        lst.append(copy)
                        transferred.add((resrefs[a], resrefs[s_old]))

    # The hours of existing links the canon shows far off (ADR-0158, item 5, by CR).
    retimed = []
    for item in corrections.get('retime', []):
        a, b, hours = str(item['from']).upper(), str(item['to']).upper(), item['hours']
        if a not in index or b not in index or not isinstance(hours, int) or hours < 0 or hours % 4:
            raise MapBuildError(f'bad retime {item!r}')
        hit = 0
        for x, y in ((index[a], index[b]), (index[b], index[a])):
            for rec in (rec for lst in table.get(x, []) for rec in lst):
                if target(rec) == y:
                    struct.pack_into('<I', rec, 0x24, hours // 4)
                    hit += 1
        if not hit:
            raise MapBuildError(f'no link between {a} and {b} to retime')
        retimed.append([a, b, hours])

    # The way back of a one-way road of the game: the same road, so the same hours and the same
    # encounters, arriving by the entrance the game's links into `from` use (one-way review).
    reversed_ = []
    for item in corrections.get('reverse', []):
        a, b = str(item['from']).upper(), str(item['to']).upper()
        if a not in index or b not in index or a == b:
            raise MapBuildError(f'bad reverse {item!r}')
        for r in (a, b):
            if r in remove or r in same or classes_of.get(r) not in WALKABLE:
                raise MapBuildError(f'{r} cannot take a road (removed, hidden or not a locality)')
        ia, ib = index[a], index[b]
        if linked(ib, ia):
            raise MapBuildError(f'{b} already links to {a}')
        road = [rec for lst in table[ia] for rec in lst if target(rec) == ib]
        if not road:
            raise MapBuildError(f'no game link from {a} to {b} to reverse')
        rec = bytearray(min(road, key=lambda x: struct.unpack_from('<I', x, 0x24)[0]))
        d = _direction(xy(ib), xy(ia))
        name, entry = entrance_into(ia, item.get('entrance_from'))
        struct.pack_into('<I', rec, 0, ia)
        rec[4:0x24] = name
        struct.pack_into('<I', rec, 0x28, entry or ENTRY[OPPOSITE[d]])
        table[ib][DIRECTION_NAMES.index(d)].append(rec)
        reversed_.append([b, a, struct.unpack_from('<I', rec, 0x24)[0] * 4])

    # New roads between localities (slice 3b).
    added = []
    for item in corrections.get('links', []):
        a, b, hours = str(item['from']).upper(), str(item['to']).upper(), item['hours']
        if a not in index or b not in index or a == b:
            raise MapBuildError(f'bad link {item!r}')
        if not isinstance(hours, int) or hours < 0 or hours % 4:
            raise MapBuildError(f'link hours must be a multiple of 4: {item!r}')
        for r in (a, b):
            if r in remove or r in same or classes_of.get(r) not in WALKABLE:
                raise MapBuildError(f'{r} cannot take a road (removed, hidden or not a locality)')
        ia, ib = index[a], index[b]
        two_way = item.get('two_way', True)
        if linked(ia, ib) or (two_way and linked(ib, ia)):
            raise MapBuildError(f'{a} and {b} are already linked')      # a missing direction may be added one-way
        add(ia, ib, hours, item.get('entrance_to'))
        if two_way:
            add(ib, ia, hours, item.get('entrance_from'))
        added.append([a, b, hours])

    for p in places:
        for item in p.get('links', []):
            b = str(item['to']).upper()
            if b not in index or b in remove or b in same or classes_of.get(b) not in WALKABLE:
                raise MapBuildError(f'{p["resref"]}: no road to {b} (not a locality on the map)')
            ia, ib = index[p['resref']], index[b]
            add(ia, ib, item['hours'], item.get('entrance_to'))
            add(ib, ia, item['hours'], item.get('entrance_from'))
            added.append([p['resref'], b, item['hours']])

    walkable = [resrefs[i] for i in keep
                if classes_of.get(resrefs[i]) in WALKABLE and resrefs[i] not in same]
    pairs = {(resrefs[a], resrefs[target(rec)]) for a in keep for lst in table[a] for rec in lst}
    components = _components(walkable, pairs)
    land = [r for r in walkable if classes_of.get(r) == 'LOCALITY']
    land_components = _components(land, pairs)          # without the sea routes

    index_added = {r for r, _ in added_places_}
    closed, closed_sea, labelled = [], [], []
    out_areas, out_links = [], []
    for old in keep:
        rec = bytearray(areas[old])
        r = resrefs[old]
        if corrections.get('close_quest_places') and classes_of.get(r) == 'QUEST_PLACE':
            flags, = struct.unpack_from('<I', rec, 0x30)
            if flags & REACHABLE:
                closed.append(r)
            struct.pack_into('<I', rec, 0x30, flags & ~REACHABLE)
        if corrections.get('close_sea_crossings') and classes_of.get(r) == 'SEA_CROSSING' \
                and r not in same:
            flags, = struct.unpack_from('<I', rec, 0x30)
            if flags & REACHABLE:
                closed_sea.append(r)
            struct.pack_into('<I', rec, 0x30, flags & ~REACHABLE)
        if r in captions and (classes_of.get(r) in WALKABLE or r in index_added) and r not in same:
            struct.pack_into('<I', rec, 0x40, captions[r])
            labelled.append(r)
        for (first_off, count_off), lst in zip(DIRECTIONS, table[old]):
            struct.pack_into('<2I', rec, first_off, len(out_links) if lst else 0, len(lst))
            for link in lst:
                link = bytearray(link)
                struct.pack_into('<I', link, 0, new_index[target(link)])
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
        'moved': sorted(move), 'hidden': sorted(same), 'closed': sorted(closed), 'closed_sea': sorted(closed_sea),
        'labelled': len(labelled), 'order': order, 'added': added, 'retimed': retimed,
        'reversed': reversed_, 'new_places': added_places_,
        'transferred': sorted(transferred), 'components': components,
        'land_components': land_components,
    }
    return out, summary

# SPDX-License-Identifier: Apache-2.0
"""ADR-0159: a saved game's world map moved to the build's map, keeping each area's state.

A save keeps its own `WORLDMAP.wmp`. A save written before the map changed (the old EET map, 125
areas; the build's BP-BGT map, 298) draws the old coordinates over the new picture. The migration
takes the build's map and copies, for every area on both maps (matched by resref, any case), the
save's state bits: visible, visible from a linked area, reachable and visited. Areas only on the
build's map keep the build's bits; areas only on the old map are listed. The lab tool writes the
result into a copy of the save, never into the original. A save on the map the generated one was
made from (ADR-0158 slice 3a) moves only what its campaign changed against that map. An area the
generated map hides under another (`reset`) keeps the generated map's bits.
"""
from __future__ import annotations

import hashlib

from infinity_ai.gamedata.formats import parse_wmp, patch_wmp_area_flags
from infinity_ai.gamedata.sav import SavError, find_entry, parse_sav, build_sav, replace_entry

STATE_BITS = 0x1 | 0x2 | 0x4 | 0x8
WORLDMAP_FILE = 'WORLDMAP.wmp'


class MigrationError(ValueError):
    pass


def map_fingerprint(wmp: bytes, map_index: int = 0) -> str:
    """Count, resrefs and coordinates of one map (the module checks the same before writing)."""
    m = parse_wmp(wmp)[map_index]
    text = ';'.join(f'{a.resref.upper()}:{a.x}:{a.y}' for a in m.areas)
    return 'sha256:' + hashlib.sha256(f'{len(m.areas)}|{text}'.encode()).hexdigest()


def links_fingerprint(wmp: bytes, map_index: int = 0) -> str:
    """Every link of one map: area, direction, target, entrance and hours (slice 3b adds roads
    without moving any area, so a save can have the build's areas and not its links)."""
    m = parse_wmp(wmp)[map_index]
    parts = []
    for i, a in enumerate(m.areas):
        for rng in a.link_ranges:
            for link in m.links[rng.first_index:rng.first_index + rng.count]:
                parts.append(f'{i}:{rng.direction}:{link.target_area_index}:'
                             f'{link.target_entrance}:{link.travel_time_div4}')
    return 'sha256:' + hashlib.sha256(';'.join(parts).encode()).hexdigest()


def plan_migration(old_wmp: bytes, new_wmp: bytes, map_index: int = 0,
                   base_wmp: bytes | None = None, reset=frozenset()) -> dict:
    """`base_wmp`: the map the generated one was made from (slice 3a). When the save's map is that
    map, only the state bits the campaign changed against it move to the new map: a quest place
    the build left reachable does not reopen, and one the campaign opened stays open."""
    old = {a.resref.upper(): a for a in parse_wmp(old_wmp)[map_index].areas}
    new = parse_wmp(new_wmp)[map_index].areas
    base = None
    if base_wmp is not None and map_fingerprint(old_wmp, map_index) == map_fingerprint(base_wmp, map_index):
        base = {a.resref.upper(): a for a in parse_wmp(base_wmp)[map_index].areas}
    reset = {str(r).upper() for r in reset}
    flags, changed = {}, []
    for a in new:
        key = a.resref.upper()
        if key not in old:
            continue
        if key in reset:
            value = a.flags
        elif base is not None:
            added = old[key].flags & ~base[key].flags & STATE_BITS
            dropped = base[key].flags & ~old[key].flags & STATE_BITS
            value = (a.flags | added) & ~dropped
        else:
            value = (a.flags & ~STATE_BITS) | (old[key].flags & STATE_BITS)
        flags[key] = value
        if value != a.flags:
            changed.append(key)
    new_keys = {a.resref.upper() for a in new}
    return {
        'old_areas': len(old), 'new_areas': len(new),
        'matched': len(flags), 'changed': sorted(changed),
        'only_old': sorted(set(old) - new_keys),
        'only_new': sorted(new_keys - set(old)),
        'flags': flags,
        'delta_from_base': base is not None,
        'same_map': (map_fingerprint(old_wmp, map_index) == map_fingerprint(new_wmp, map_index)
                     and links_fingerprint(old_wmp, map_index) == links_fingerprint(new_wmp, map_index)),
    }


def migrate_sav(sav: bytes, build_wmp: bytes, map_index: int = 0,
                base_wmp: bytes | None = None, reset=frozenset()) -> tuple[bytes, dict]:
    """The save archive with the build's world map and the save's state bits, and the plan."""
    try:
        entries = parse_sav(sav)
    except SavError as exc:
        raise MigrationError(str(exc)) from exc
    i = find_entry(entries, WORLDMAP_FILE)
    if i < 0:
        raise MigrationError('the save has no WORLDMAP.wmp')
    plan = plan_migration(entries[i].data, build_wmp, map_index, base_wmp, reset)
    if plan['same_map']:
        raise MigrationError('the save already has the build map')
    wmp = patch_wmp_area_flags(build_wmp, plan['flags'], map_index)
    out = build_sav(replace_entry(entries, WORLDMAP_FILE, wmp))
    check = parse_sav(out)[find_entry(parse_sav(out), WORLDMAP_FILE)].data
    if check != wmp or map_fingerprint(check, map_index) != map_fingerprint(build_wmp, map_index):
        raise MigrationError('the migrated save does not read back')
    return out, plan

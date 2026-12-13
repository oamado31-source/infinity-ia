# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 2: what the game module writes on the world map in memory (items 9 and 10, D2).

From the curated area classes (slice 1), the build's world map and the label strrefs created in
the lab's dialog.tlk, this renders `override/INFAIWMS.lua`, data only:

- the map's fingerprint (count, then resref, x and y of every area, in order): the module writes
  nothing on a map that does not match it, such as a save from before the map changed (ADR-0159);
- for each locality, the bits it gets (visible, visible from a linked area, reachable: 1, 2 and 4,
  the same as the P6 arrival) and its two labels, the name and "Nome (Desconhecida)";
- for each sea crossing, visible only: the route from its port is on the map, and a purchase
  (SPEC-017 F5) or a quest opens it, never this module (the sea slice); it has the two labels of a
  locality when the maintainer named it;
- the areas the party already knows (besides the ones it has visited, bit 8, which the module
  reads itself);
- a new place of ours that is still closed (CR-2026-050, `closed` in the classes the map tool
  extends): visible only, with the two labels of a locality, until its campaign opens it.

The labels show only under the cursor (maintainer, 2026-12-08; S3e). The engine places each label
when the map opens, so the module keeps every label it knows lit while the map is closed, empties
them all but the one under the cursor when it opens, and lights them again when it closes. Quest
places, sea crossings and the area marked for removal carry their caption from the build's map for
that, and nothing else: the module never writes their bits. An area kept under the icon of the
place it shares (slice 3a, `same_place`) is left out: no bits, no label.

A locality the mod later swaps for another version of the same place (`versions` in the corrections,
2026-12-09) names the versions it gives way to (`gives_way`): once the game shows any of them (bit 1,
which only the mod's own script or dialogue sets on a quest place), the module stops writing the
first version's bits, and the map keeps the version the mod chose.
"""
from __future__ import annotations

import hashlib
import re

from infinity_ai.gamedata.formats import WorldMap

SCHEMA = 'infinity-ai.world-state.v1'
RESREF = 'INFAIWMS'
LOCALITY_BITS = 1 | 2 | 4
SEA_BITS = 1
UNKNOWN_SUFFIX = ' (Desconhecida)'
TEXTS = {
    'old_map': 'Este save tem o mapa antigo de Faerûn, e o atlas não mexe nele. '
               'Feche o jogo e migre o save com a ferramenta do laboratório.',
}


def _resref(value: str) -> str:
    value = str(value).upper()
    if not re.fullmatch(r'[A-Z0-9_#-]{1,8}', value):
        raise ValueError(f'unsafe resref {value!r}')
    return value


def _int(value, lo: int = 0, hi: int = 0x7FFFFFFF) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not lo <= value <= hi:
        raise ValueError(f'bad number {value!r}')
    return value


def _lua_string(text: str) -> str:
    if any(ord(c) < 32 for c in text):
        raise ValueError('control character in a text')
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'


def unknown_label(name: str) -> str:
    return name + UNKNOWN_SUFFIX


def label_texts(name: str) -> tuple[str, str]:
    """The two labels of a locality: (known, unknown). A locality the maintainer left without a
    name shows nothing when known (a space: the map needs a string) and "(Desconhecida)" when not."""
    name = name.strip()
    if not name:
        return ' ', UNKNOWN_SUFFIX.strip()
    return name, unknown_label(name)


def map_entries(world: WorldMap) -> list[tuple[str, int, int]]:
    return [(_resref(a.resref), _int(a.x), _int(a.y)) for a in world.areas]


def map_captions(world: WorldMap) -> dict[str, int]:
    """resref -> caption strref of the areas that have one on the build's map."""
    return {_resref(a.resref): _int(a.caption_strref) for a in world.areas
            if a.caption_strref is not None}


def state_areas(classes: dict, labels: dict[str, dict],
                captions: dict[str, int] | None = None) -> dict[str, dict]:
    """resref -> {'add': bits?, 'known': strref?, 'unknown': strref?, 'label': strref?} for the
    areas the module writes. A locality, and a named sea crossing, has two labels (known, unknown);
    any other area keeps its caption from the build's map ('label'). Only localities get bit 4: a
    sea crossing is visible (bit 1) and the rest gets no bits."""
    captions = captions or {}
    out: dict[str, dict] = {}
    for e in classes['areas']:
        key = _resref(e['resref'])
        lab = labels.get(key) or {}
        named = 'known' in lab and 'unknown' in lab
        if e['class'] == 'LOCALITY':
            item = {'add': SEA_BITS if e.get('closed') else LOCALITY_BITS}
        else:
            item = {'add': SEA_BITS} if e['class'] == 'SEA_CROSSING' else {}
        if named and e['class'] in ('LOCALITY', 'SEA_CROSSING'):
            item['known'], item['unknown'] = _int(lab['known']), _int(lab['unknown'])
        elif e['class'] != 'LOCALITY' and key in captions:
            item['label'] = _int(captions[key])
        if item:
            out[key] = item
    return out


def render_state(classes: dict, world: WorldMap, labels: dict[str, dict],
                 known: list[str] | tuple[str, ...] = (), world_map: str = 'WORLDMAP',
                 hidden: set[str] | frozenset[str] = frozenset(),
                 versions: dict[str, list[str]] | None = None) -> str:
    entries = map_entries(world)
    on_map = {r for r, _, _ in entries}
    areas = state_areas(classes, labels, map_captions(world))
    removed = {_resref(e['resref']) for e in classes['areas'] if e['class'] == 'REMOVE'}
    for key in (set(areas) - on_map) & removed:      # already off the generated map (slice 3a)
        del areas[key]
    for key in {_resref(k) for k in hidden} & set(areas):    # under the icon of another area
        del areas[key]
    missing = sorted(set(areas) - on_map)
    if missing:
        raise ValueError(f'classified areas not on the map: {missing[:5]}')
    gives_way: dict[str, list[str]] = {}
    for first, later in (versions or {}).items():
        key = _resref(first)
        later = [_resref(r) for r in later]
        if areas.get(key, {}).get('add') != LOCALITY_BITS:
            raise ValueError(f'{key} is not a locality the module opens')
        bad = [r for r in later if r not in on_map or 'add' in areas.get(r, {}) or r == key]
        if not later or bad:
            raise ValueError(f'{key}: later versions must be on the map and closed: {bad or later}')
        gives_way[key] = later
    flat = ', '.join(f'"{r}", {x}, {y}' for r, x, y in entries)
    revision = 'sha256:' + hashlib.sha256(flat.encode()).hexdigest()
    lines = [f'-- {SCHEMA}: generated, data only (ADR-0158 slice 2, ADR-0159)',
             'INFAI_WMS_Data = {',
             f'  schema = {_lua_string(SCHEMA)},',
             f'  worldmap = {_lua_string(_resref(world_map))},',
             f'  revision = {_lua_string(revision)},',
             f'  count = {len(entries)},',
             f'  map = {{ {flat} }},',
             '  areas = {']
    for key in sorted(areas):
        item = areas[key]
        parts = [f'add = {item["add"]}'] if 'add' in item else []
        if 'known' in item:
            parts += [f'known = {item["known"]}', f'unknown = {item["unknown"]}']
        if 'label' in item:
            parts.append(f'label = {item["label"]}')
        if key in gives_way:
            parts.append('gives_way = { ' + ', '.join(f'"{r}"' for r in gives_way[key]) + ' }')
        lines.append(f'    ["{key}"] = {{ {", ".join(parts)} }},')
    lines.append('  },')
    lines.append('  known = {')
    for key in sorted({_resref(k) for k in known}):
        if 'known' not in areas.get(key, {}) and areas.get(key, {}).get('add') != LOCALITY_BITS:
            raise ValueError(f'{key} is not a locality')
        lines.append(f'    ["{key}"] = true,')
    lines.append('  },')
    for k, v in TEXTS.items():
        lines.append(f'  {k} = {_lua_string(v)},')
    lines.append('}')
    return '\n'.join(lines) + '\n'

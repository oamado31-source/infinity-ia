# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2r (ADR-0156): the world map, a tabletop map of Faerûn drawn by the project.

The world map is the third map layer: regions, settlements, landmarks and roads of Faerûn, never
quest points. Each region is coloured when it has a region map (the game's own world map, such as
BG2's WORLDMAP for Amn) with at least one homologated area, grey otherwise.

Positions live in the frame of our own drawing (D5). The SPEC forbids invented coordinates, so the
maintainer chose schematic positions with evidence: every position has precision SCHEMATIC (not to
scale) and at least one relation taken from a canon entry and one of its sources (on the coast, by a
lake, south of a region, on a road...). Directional relations are checked against the positions.
"""
from __future__ import annotations

import re

from infinity_ai.canon.pack import CanonPack
from ..gamedata.area_audit import _digest
from .routes import offered_routes

SCHEMA = 'infinity-ai.world-map.v1'
VIEW_SCHEMA = 'infinity-ai.world-map-view.v1'
STATE_SCHEMA = 'infinity-ai.atlas-state.v2'
PLACE_KINDS = frozenset({'CITY', 'TOWN', 'LANDMARK', 'MOUNTAINS', 'FOREST', 'HILLS'})
DIRECTIONS = {'NORTH_OF', 'SOUTH_OF', 'EAST_OF', 'WEST_OF'}
NEEDS_TARGET = DIRECTIONS | {'NEAR', 'ON_ROAD', 'SIDE_OF', 'IN_REGION', 'IN_MOUNTAINS', 'IN_FOREST'}
RELATIONS = NEEDS_TARGET | {'COAST', 'RIVER', 'LAKE'}
SIDES = frozenset({'NORTH', 'SOUTH', 'EAST', 'WEST', 'CENTER'})
GAMES = frozenset({'BG2EE'})
_ID = re.compile(r'^(region|place):[a-z0-9-]+$')
_ROAD = re.compile(r'^road:[a-z0-9-]+$')
_RESREF = re.compile(r'^[A-Z0-9_#-]{1,8}$')


class WorldMapError(ValueError):
    def __init__(self, problems: list[str]):
        super().__init__('; '.join(problems))
        self.problems = problems


def _point(value, frame) -> tuple[int, int] | None:
    if (isinstance(value, dict) and set(value) == {'x', 'y'}
            and all(isinstance(value[k], int) for k in ('x', 'y'))
            and 0 <= value['x'] <= frame[0] and 0 <= value['y'] <= frame[1]):
        return value['x'], value['y']
    return None


def _ancestors(pack: CanonPack, entry_id: str) -> set[str]:
    out, current = set(), entry_id
    while current and current not in out:
        out.add(current)
        entry = pack.entries.get(current)
        current = entry.region_id if entry else None
    return out


def check_world_map(doc: dict, pack: CanonPack) -> list[str]:
    """Every problem of a world map manifest, by name; empty when it is valid."""
    p: list[str] = []
    if doc.get('schema') != SCHEMA:
        return [f'schema must be {SCHEMA}']
    if doc.get('year_dr') != pack.year_dr:
        p.append('year_dr does not match the canon pack')
    f = doc.get('frame') or {}
    frame = (f.get('width'), f.get('height'))
    if not all(isinstance(v, int) and 100 <= v <= 10000 for v in frame) \
            or f.get('projection') != 'SCHEMATIC' or f.get('north') != 'UP':
        return p + ['frame must have integer width/height, projection SCHEMATIC and north UP']

    where: dict[str, tuple[int, int]] = {}
    regions = {}
    for r in doc.get('regions', []):
        rid = r.get('id', '')
        if not _ID.match(rid) or rid in regions:
            p.append(f'region {rid!r}: invalid or duplicate id')
            continue
        regions[rid] = r
        entry = pack.entries.get(rid)
        if entry is None or entry.kind != 'REGION':
            p.append(f'{rid}: not a region of the canon pack')
        label = _point(r.get('label'), frame)
        if label is None:
            p.append(f'{rid}: label outside the frame')
        else:
            where[rid] = label
        for m in r.get('area_maps', []):
            if m.get('game') not in GAMES or not _RESREF.match(m.get('worldmap', '')):
                p.append(f'{rid}: invalid region map {m!r}')
    places = {}
    for pl in doc.get('places', []):
        pid = pl.get('id', '')
        if not _ID.match(pid) or pid in places or pid in regions:
            p.append(f'place {pid!r}: invalid or duplicate id')
            continue
        places[pid] = pl
        entry = pack.entries.get(pid)
        if entry is None:
            p.append(f'{pid}: not in the canon pack')
        if pl.get('kind') not in PLACE_KINDS:
            p.append(f'{pid}: unknown kind {pl.get("kind")!r}')
        if pl.get('region_id') not in regions:
            p.append(f'{pid}: region {pl.get("region_id")!r} is not on the map')
        elif entry is not None and pl['region_id'] not in _ancestors(pack, pid):
            p.append(f'{pid}: the canon does not place it in {pl["region_id"]}')
        pos = pl.get('position') or {}
        point = _point({k: pos.get(k) for k in ('x', 'y')}, frame) if isinstance(pos, dict) else None
        if point is None:
            p.append(f'{pid}: position outside the frame')
        else:
            where[pid] = point
        if (pos or {}).get('precision') != 'SCHEMATIC':
            p.append(f'{pid}: precision must be SCHEMATIC')
    roads = {}
    for rd in doc.get('roads', []):
        rid = rd.get('id', '')
        if not _ROAD.match(rid) or rid in roads:
            p.append(f'road {rid!r}: invalid or duplicate id')
            continue
        roads[rid] = rd
        through = rd.get('through', [])
        if len(through) < 2 or any(t not in places for t in through):
            p.append(f'{rid}: a road runs through at least two places of the map')

    # Directions about a region are checked against the centre of its places (its label is only
    # where its name is drawn); a region with no places stands at its label.
    for rid in regions:
        pts = [where[pid] for pid, pl in places.items() if pl.get('region_id') == rid and pid in where]
        if pts:
            where[rid] = (sum(x for x, _ in pts) // len(pts), sum(y for _, y in pts) // len(pts))

    def check_evidence(owner: str, evidence) -> None:
        if not evidence:
            p.append(f'{owner}: a position needs at least one piece of evidence')
            return
        for ev in evidence:
            rel, entry_id, source = ev.get('relation'), ev.get('entry'), ev.get('source_id')
            entry = pack.entries.get(entry_id)
            if rel not in RELATIONS:
                p.append(f'{owner}: unknown relation {rel!r}')
                continue
            if entry is None:
                p.append(f'{owner}: evidence entry {entry_id!r} is not in the canon pack')
            elif source not in {s.source_id for s in entry.source_refs}:
                p.append(f'{owner}: {source!r} is not a source of {entry_id}')
            target = ev.get('target')
            if rel in NEEDS_TARGET:
                if not target or (target not in where and target not in roads
                                  and target not in pack.entries):
                    p.append(f'{owner}: {rel} needs a known target')
                    continue
            if rel == 'ON_ROAD' and target not in roads:
                p.append(f'{owner}: ON_ROAD needs a road of the map')
            if rel == 'SIDE_OF' and (ev.get('side') not in SIDES or target not in regions):
                p.append(f'{owner}: SIDE_OF needs a side and a region of the map')
            here, there = where.get(owner), where.get(target)
            if here is None or there is None:
                continue
            side = rel if rel in DIRECTIONS else ev.get('side') if rel == 'SIDE_OF' else None
            wrong = {'NORTH_OF': here[1] >= there[1], 'NORTH': here[1] >= there[1],
                     'SOUTH_OF': here[1] <= there[1], 'SOUTH': here[1] <= there[1],
                     'EAST_OF': here[0] <= there[0], 'EAST': here[0] <= there[0],
                     'WEST_OF': here[0] >= there[0], 'WEST': here[0] >= there[0]}.get(side, False)
            if wrong:
                p.append(f'{owner}: position contradicts {rel} {target}'
                         + (f' ({ev["side"]})' if rel == 'SIDE_OF' else ''))

    for rid, r in regions.items():
        check_evidence(rid, r.get('evidence'))
    for pid, pl in places.items():
        check_evidence(pid, pl.get('evidence'))
    for rid, rd in roads.items():
        check_evidence(rid, rd.get('evidence'))
    return p


def build_world_view(doc: dict, pack: CanonPack, state: dict | None = None,
                     routes: dict | None = None) -> dict:
    """What the world map screen shows: each region coloured or grey, with its places and roads.

    A region is coloured (PARTIAL or ACTIVE) only when it has a region map and the atlas state of a
    build has at least one homologated area in it; with no state, every region is grey (PLANNED).
    """
    problems = check_world_map(doc, pack)
    if problems:
        raise WorldMapError(problems)
    if state is not None and (state.get('schema') != STATE_SCHEMA
                              or state.get('state_revision') != _digest(
                                  {k: v for k, v in state.items() if k != 'state_revision'})):
        raise WorldMapError(['atlas state schema or revision mismatch'])
    # The homologated areas of each region: with a region map shared by several regions (EET,
    # P5.1 D1), the game module tells the party's region by the area it stands in.
    region_of_locality = {loc['locality_id']: loc.get('region_id')
                          for loc in (state or {}).get('localities', [])}
    region_areas: dict[str, list[str]] = {}
    for sub in (state or {}).get('subareas', []):
        region = region_of_locality.get(sub.get('locality_id'))
        if sub.get('atlas_status') == 'ACTIVE' and sub.get('resref') and region:
            region_areas.setdefault(region, []).append(sub['resref'])
    region_areas = {k: sorted(set(v)) for k, v in region_areas.items()}
    by_region: dict[str, list[str]] = {}
    for loc in (state or {}).get('localities', []):
        if loc.get('region_id'):
            by_region.setdefault(loc['region_id'], []).append(loc['atlas_status'])
    regions = []
    for r in doc['regions']:
        states = by_region.get(r['id'], [])
        explorable = bool(r.get('area_maps')) and any(s in ('ACTIVE', 'PARTIAL') for s in states)
        status = ('ACTIVE' if explorable and all(s == 'ACTIVE' for s in states) else
                  'PARTIAL' if explorable else 'PLANNED')
        regions.append({'id': r['id'], 'status': status, 'coloured': explorable,
                        'label': r['label'], 'area_maps': r.get('area_maps', []),
                        'areas': region_areas.get(r['id'], [])})
    coloured = {r['id'] for r in regions if r['coloured']}
    places = [{'id': pl['id'], 'kind': pl['kind'], 'region_id': pl['region_id'],
               'x': pl['position']['x'], 'y': pl['position']['y'],
               'coloured': pl['region_id'] in coloured} for pl in doc['places']]
    region_of = {pl['id']: pl['region_id'] for pl in doc['places']}
    roads = [{'id': rd['id'], 'through': rd['through'],
              'coloured': all(region_of[t] in coloured for t in rd['through'])}
             for rd in doc.get('roads', [])]
    offered = offered_routes(routes, regions, state) if routes is not None else []
    view = {'schema': VIEW_SCHEMA, 'map_id': doc['map_id'], 'year_dr': doc['year_dr'],
            'frame': doc['frame'],
            'state_revision': state['state_revision'] if state else None,
            'regions': regions, 'places': places, 'roads': roads, 'routes': offered,
            'summary': {'regions': len(regions), 'coloured_regions': len(coloured),
                        'places': len(places), 'roads': len(roads), 'routes': len(offered)}}
    view['view_revision'] = _digest(view)
    return view

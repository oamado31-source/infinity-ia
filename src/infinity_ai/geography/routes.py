# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P6.3 (ADR-0157): routes between regions of the world map.

A route goes from one region to another, through a junction area that exists in both region maps
(BG2: Watcher's Keep, AR3000). Its duration is the game's own travel times (game-data-local): from
the departure area to the junction on the origin map, plus from the junction to the arrival area on
the destination map. Without both, the route does not exist (CR-2026-044, D2).

The world map offers a route only when both regions are coloured, the arrival area is a homologated
subarea of the destination region on its region map, and the departure areas are homologated
subareas of the origin region. Everything else stays out of the view.
"""
from __future__ import annotations

import re

SCHEMA = 'infinity-ai.world-routes.v1'
MODES = frozenset({'ROAD'})
_ROUTE = re.compile(r'^route:[a-z0-9-]+$')
_REGION = re.compile(r'^region:[a-z0-9-]+$')
_SUBAREA = re.compile(r'^subarea:[a-z0-9-]+$')
_RESREF = re.compile(r'^[A-Z0-9_#-]{1,8}$')
_ENTRANCE = re.compile(r'^[A-Za-z0-9_]{1,32}$')
MAX_HOURS = 24 * 60


class RouteError(ValueError):
    def __init__(self, problems: list[str]):
        super().__init__('; '.join(problems))
        self.problems = problems


def _hours(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= MAX_HOURS


def check_routes(doc: dict) -> list[str]:
    """Structural problems of a routes manifest (empty when valid)."""
    p: list[str] = []
    if doc.get('schema') != SCHEMA:
        return ['unsupported routes document']
    if set(doc) - {'schema', 'year_dr', 'note', 'routes'} or not isinstance(doc.get('routes'), list):
        return ['routes document fields']
    seen, pairs = set(), set()
    for r in doc['routes']:
        rid = r.get('id', '?')
        need = {'id', 'from_region', 'to_region', 'mode', 'via', 'arrival', 'departures',
                'hours_via_to_arrival', 'evidence', 'restrictions'}
        if set(r) != need:
            p.append(f'{rid}: route fields')
            continue
        if not _ROUTE.match(rid) or rid in seen:
            p.append(f'{rid}: invalid or repeated id')
        seen.add(rid)
        if not (_REGION.match(r['from_region']) and _REGION.match(r['to_region'])) \
                or r['from_region'] == r['to_region']:
            p.append(f'{rid}: regions')
        pair = (r['from_region'], r['to_region'])
        if pair in pairs:
            p.append(f'{rid}: second route between the same regions')
        pairs.add(pair)
        if r['mode'] not in MODES:
            p.append(f'{rid}: mode')
        if not _RESREF.match(str(r['via'])):
            p.append(f'{rid}: via')
        a = r['arrival']
        if (set(a) != {'subarea_id', 'resref', 'worldmap', 'entrance', 'x', 'y', 'facing'}
                or not _SUBAREA.match(str(a.get('subarea_id'))) or not _RESREF.match(str(a.get('resref')))
                or not _RESREF.match(str(a.get('worldmap'))) or not _ENTRANCE.match(str(a.get('entrance')))
                or not all(isinstance(a.get(k), int) and 0 <= a[k] <= 65535 for k in ('x', 'y'))
                or not (isinstance(a.get('facing'), int) and 0 <= a['facing'] <= 15)):
            p.append(f'{rid}: arrival')
        deps = r['departures']
        if not deps or not isinstance(deps, list):
            p.append(f'{rid}: no departures')
        else:
            refs = [d.get('resref') for d in deps]
            if len(set(refs)) != len(refs):
                p.append(f'{rid}: repeated departure')
            for d in deps:
                if set(d) != {'resref', 'hours_to_via'} or not _RESREF.match(str(d.get('resref'))) \
                        or not _hours(d.get('hours_to_via')):
                    p.append(f'{rid}: departure {d.get("resref")}')
            if a.get('resref') in refs:
                p.append(f'{rid}: arrival is also a departure')
        if not _hours(r['hours_via_to_arrival']):
            p.append(f'{rid}: hours_via_to_arrival')
        if not r['evidence'] or any(set(e) != {'source_id', 'locator'} or not e['locator']
                                    for e in r['evidence']):
            p.append(f'{rid}: evidence')        # the duration needs a source (D2)
        if not isinstance(r['restrictions'], list):
            p.append(f'{rid}: restrictions')
    for frm, to in pairs:
        if (to, frm) not in pairs:
            p.append(f'{frm} -> {to}: no way back')
    return p


def offered_routes(doc: dict, regions: list[dict], state: dict | None) -> list[dict]:
    """The routes the world map offers, for the view: only between coloured regions, to a
    homologated arrival on the destination's region map, from homologated departures."""
    problems = check_routes(doc)
    if problems:
        raise RouteError(problems)
    if state is None:
        return []
    coloured = {r['id']: r for r in regions if r['coloured']}
    region_of = {loc['locality_id']: loc['region_id'] for loc in state.get('localities', [])}
    active = {}                                  # resref -> (subarea, region) of homologated areas
    for s in state.get('subareas', []):
        if s.get('atlas_status') == 'ACTIVE' and s.get('resref'):
            active[s['resref']] = (s['subarea_id'], region_of.get(s.get('locality_id')))
    out = []
    for r in doc['routes']:
        frm, to, a = coloured.get(r['from_region']), coloured.get(r['to_region']), r['arrival']
        if frm is None or to is None:
            continue
        if active.get(a['resref']) != (a['subarea_id'], r['to_region']):
            continue
        if a['worldmap'] not in {m['worldmap'] for m in to.get('area_maps', [])}:
            continue
        deps = {d['resref']: d['hours_to_via'] + r['hours_via_to_arrival'] for d in r['departures']
                if active.get(d['resref'], (None, None))[1] == r['from_region']}
        if not deps:
            continue
        out.append({'id': r['id'], 'from_region': r['from_region'], 'to_region': r['to_region'],
                    'worldmap': a['worldmap'], 'via': r['via'],
                    'hours_from_via': r['hours_via_to_arrival'],
                    'arrival': {'resref': a['resref'], 'x': a['x'], 'y': a['y'], 'facing': a['facing']},
                    'departures': dict(sorted(deps.items()))})
    return out

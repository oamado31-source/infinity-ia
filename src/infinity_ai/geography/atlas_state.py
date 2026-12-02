# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2: the atlas state of each subarea and locality, and how it meets the campaign map.

Two separate things live here (SPEC-015 §6, REQ-WORLD-010):

1. The technical state, for the game master: a subarea is ACTIVE when its binding is BOUND and
   homologated in the game, PLANNED otherwise; a locality is ACTIVE when every declared subarea is,
   PARTIAL when some are, PLANNED when none are. This never changes what the player can reach.

2. The composition with the campaign's world map (ADR-0155, CR-2026-043 D1 and D2). The engine
   keeps one copy of the map per campaign, in the save; the atlas only ever greys an area the
   campaign has not revealed, and never degrades or liberates anything:
   - D1: an area the campaign revealed is left exactly as the campaign has it.
   - D2 (grey policy, the default): an area the campaign has not revealed shows as visible only
     (grey, no route, no click). Each greying is marked in the save (INFAI_ATL_<area>) so that only
     what the atlas did is ever undone.
   The same rule runs inside the game (P4.3); this module is its reference and its test oracle.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import NamedTuple

from ..gamedata.area_audit import _digest
from ..gamedata.area_dependencies import _verified
from ..gamedata.inventory import REPO_ROOT
from ..gamedata.source import GameDataError

SCHEMA = 'infinity-ai.atlas-state.v1'
BINDINGS_SCHEMA = 'infinity-ai.atlas-bindings.v1'
HOMOLOGATIONS_SCHEMA = 'infinity-ai.atlas-homologations.v1'

# World map area bits (WMAP V1.0, confirmed in the game by S2r).
VISIBLE, VISIBLE_ADJACENT, REACHABLE, VISITED = 0x1, 0x2, 0x4, 0x8
CAMPAIGN_REVEALED = REACHABLE | VISITED

POLICY_GREY, POLICY_CLASSIC = 'GREY_UNREVEALED', 'CLASSIC'
MODE_GREY, MODE_KEEP = 'GREY', 'KEEP'
MARK_PREFIX = 'INFAI_ATL_'


class Composed(NamedTuple):
    flags: int
    marked: bool
    changed: bool
    reason: str


def mark_name(resref: str) -> str:
    """The campaign variable that records that the atlas greyed this area (32 chars at most)."""
    if not re.fullmatch(r'[A-Z0-9_#-]{1,8}', resref):
        raise GameDataError(f'invalid area resref: {resref!r}')
    return MARK_PREFIX + resref


def compose(campaign_flags: int, mode: str, marked: bool) -> Composed:
    """The area bits after applying the atlas, from the bits the campaign has and our mark.

    `campaign_flags` is what the save holds now (it may already include a grey of ours). Only
    bits 0-3 are understood; an area with any other bit is left alone (not tested in S2r).
    """
    if not 0 <= campaign_flags <= 0xFFFFFFFF or mode not in (MODE_GREY, MODE_KEEP):
        raise ValueError('invalid flags or mode')
    if campaign_flags & ~0xF:
        return Composed(campaign_flags, marked, False, 'UNKNOWN_BITS_LEFT_ALONE')
    revealed = bool(campaign_flags & CAMPAIGN_REVEALED)
    if marked and revealed:
        # The campaign revealed an area we had greyed: it is the campaign's now (D1).
        return Composed(campaign_flags, False, True, 'CAMPAIGN_REVEALED')
    if mode == MODE_GREY:
        if marked:
            return Composed(campaign_flags | VISIBLE, True, not campaign_flags & VISIBLE,
                            'STILL_GREY')
        if not revealed and not campaign_flags & VISIBLE:
            # Not shown and not revealed (0, or 2: "visible from adjacent" alone): grey it.
            # A hidden area with "reachable" or "visited" is left alone: showing it would open a
            # route the campaign has not shown (ADR-0155 §4).
            return Composed(campaign_flags | VISIBLE, True, True, 'GREYED')
        return Composed(campaign_flags, False, False, 'CAMPAIGN_STATE_KEPT')
    # KEEP (atlas off for this area, or classic policy): undo only our own grey.
    if marked:
        return Composed(campaign_flags & ~VISIBLE, False, True, 'GREY_UNDONE')
    return Composed(campaign_flags, False, False, 'CAMPAIGN_STATE_KEPT')


def _homologated(homologations: dict | None, build_fingerprint: str) -> dict[tuple[str, str], dict]:
    if not homologations:
        return {}
    if homologations.get('schema') != HOMOLOGATIONS_SCHEMA:
        raise GameDataError('unsupported homologations document')
    out = {}
    for h in homologations.get('homologations', []):
        if h.get('build_fingerprint') != build_fingerprint:
            continue            # a homologation belongs to the build it was made on
        if not (h.get('subarea_id') and h.get('resref') and h.get('evidence')):
            raise GameDataError('homologation without subarea, area or evidence')
        out[(h['subarea_id'], h['resref'])] = h
    return out


def derive_state(bindings: dict, registry: dict, worldmaps: dict, *,
                 homologations: dict | None = None, policy: str = POLICY_GREY) -> dict:
    """The technical atlas state and the per-area modes for the campaign map of one build."""
    _verified(bindings, BINDINGS_SCHEMA, 'bindings_revision')
    _verified(registry, 'infinity-ai.geographic-registry.v2', 'registry_revision')
    fp = bindings['build_fingerprint']
    if registry['build_fingerprint'] != fp or worldmaps.get('build_fingerprint') != fp:
        raise GameDataError('reports are from different builds')
    if bindings['inputs']['registry_revision'] != registry['registry_revision']:
        raise GameDataError('bindings were made from another registry')
    if policy not in (POLICY_GREY, POLICY_CLASSIC):
        raise GameDataError(f'unknown policy: {policy}')
    done = _homologated(homologations, fp)

    by_subarea = {b['subarea_id']: b for b in bindings['bindings']}
    subareas = []
    for sub in sorted(registry['subareas'], key=lambda s: s['id']):
        b = by_subarea.get(sub['id'])
        homologated = bool(b and b['binding_status'] == 'BOUND' and (sub['id'], b['resref']) in done)
        subareas.append({'subarea_id': sub['id'], 'parent_id': sub['parent_id'],
                         'resref': b['resref'] if b else None,
                         'binding_status': b['binding_status'] if b else 'UNBOUND',
                         'homologated': homologated,
                         'evidence': done[(sub['id'], b['resref'])]['evidence'] if homologated else None,
                         'atlas_status': 'ACTIVE' if homologated else 'PLANNED'})
    # Roll each subarea up to its LOCALITY (curated roles, P2.2): districts and sites of Athkatla
    # count for Athkatla. A subarea with no LOCALITY above it stands for itself.
    nodes = {n['canonical_id']: n for n in registry.get('nodes', [])}

    def locality_of(node_id):
        seen, current = set(), node_id
        while current and current not in seen:
            seen.add(current)
            node = nodes.get(current)
            if node is None:
                break
            if node.get('role') == 'LOCALITY':
                return current
            current = node.get('geographic_parent_id') or node.get('parent_id')
        return node_id

    localities = {}
    for s in subareas:
        s['locality_id'] = locality_of(s['parent_id'])
        localities.setdefault(s['locality_id'], []).append(s['atlas_status'])
    locality_rows = [{'locality_id': loc,
                      'subareas': len(states),
                      'active': states.count('ACTIVE'),
                      'atlas_status': ('ACTIVE' if all(x == 'ACTIVE' for x in states) else
                                       'PARTIAL' if 'ACTIVE' in states else 'PLANNED')}
                     for loc, states in sorted(localities.items())]

    # Every area of the build's world maps gets a mode; the in-game module touches only these.
    mode = MODE_GREY if policy == POLICY_GREY else MODE_KEEP
    areas = {}
    for res in worldmaps.get('resources', []):
        for m in res.get('maps', []):
            for a in m.get('areas', []):
                mark_name(a['resref'])
                areas.setdefault(a['resref'], {'resref': a['resref'], 'mode': mode,
                                               'worldmaps': []})['worldmaps'].append(
                    res['resource_resref'])
    report = {'schema': SCHEMA, 'build_fingerprint': fp, 'language': registry['language'],
              'policy': policy,
              'inputs': {'bindings_revision': bindings['bindings_revision'],
                         'registry_revision': registry['registry_revision'],
                         'homologations': len(done)},
              'subareas': subareas, 'localities': locality_rows,
              'map_areas': sorted(areas.values(), key=lambda a: a['resref']),
              'summary': {'subareas': len(subareas),
                          'active_subareas': sum(s['atlas_status'] == 'ACTIVE' for s in subareas),
                          'localities_by_status': {
                              st: sum(r['atlas_status'] == st for r in locality_rows)
                              for st in ('ACTIVE', 'PARTIAL', 'PLANNED')},
                          'map_areas': len(areas)}}
    report['state_revision'] = _digest(report)
    return report


def render_game_file(state: dict) -> str:
    """override\\INFAIATL.lua: one data table, no code. Read by the in-game module (P4.3)."""
    _verified(state, SCHEMA, 'state_revision')
    lines = ['-- Infinity AI, SPEC-015 atlas state (generated; do not edit).',
             'INFAI_ATLAS_State = {',
             f'\trevision = "{state["state_revision"][7:23]}",',
             f'\tpolicy = "{state["policy"]}",',
             '\tareas = {']
    for a in state['map_areas']:
        if not re.fullmatch(r'[A-Z0-9_#-]{1,8}', a['resref']) or a['mode'] not in (MODE_GREY, MODE_KEEP):
            raise GameDataError('refusing to render an unsafe value')
        lines.append(f'\t\t{{ area = "{a["resref"]}", mode = "{a["mode"]}" }},')
    lines += ['\t},', '}', '']
    return '\n'.join(lines)


def write_state(state: dict, directory: Path, *, repo_root=REPO_ROOT) -> tuple[Path, Path]:
    _verified(state, SCHEMA, 'state_revision')
    rev = state['state_revision'][7:23]
    root = Path(repo_root).resolve()
    out = (directory / f'atlas-state.{rev}.json').resolve()
    lua = (directory / f'INFAIATL.{rev}.lua').resolve()
    for path in (out, lua):
        if path == root or root in path.parents:
            raise GameDataError('refusing output inside repository')
    for path, text in ((out, json.dumps(state, ensure_ascii=False, indent=2) + '\n'),
                       (lua, render_game_file(state))):
        if path.exists():
            if path.read_text(encoding='utf-8') != text:
                raise GameDataError(f'existing file differs: {path.name}')
            continue
        with path.open('x', encoding='utf-8') as f:
            f.write(text)
    return out, lua

# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2: the technical atlas state of each subarea, locality and region, for the game master.

A subarea is ACTIVE when its binding is BOUND and homologated in the game on the same build, PLANNED
otherwise; a locality is ACTIVE when every declared subarea is, PARTIAL when some are, PLANNED when
none are; each locality also names the REGION above it, which the world map (ADR-0156) colours.

This state never changes what the player can reach and never touches the game's maps. The rule
that greyed areas inside the game's own world map (CR-2026-043 D1 and D2) and its INFAIATL.lua were
retired by ADR-0156: the game's world map is now the region map, and only the campaign reveals its
points.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ..gamedata.area_audit import _digest
from ..gamedata.area_dependencies import _verified
from ..gamedata.inventory import REPO_ROOT
from ..gamedata.source import GameDataError

SCHEMA = 'infinity-ai.atlas-state.v2'
BINDINGS_SCHEMA = 'infinity-ai.atlas-bindings.v1'
HOMOLOGATIONS_SCHEMA = 'infinity-ai.atlas-homologations.v1'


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


def merge_homologations(docs: list[dict]) -> dict | None:
    """One homologations document from several (one file per curation); none gives None."""
    if not docs:
        return None
    seen, merged = set(), []
    for doc in docs:
        if doc.get('schema') != HOMOLOGATIONS_SCHEMA:
            raise GameDataError('unsupported homologations document')
        for h in doc.get('homologations', []):
            key = (h.get('subarea_id'), h.get('resref'), h.get('build_fingerprint'))
            if key in seen:
                raise GameDataError(f'subarea homologated twice: {key[0]}')
            seen.add(key)
            merged.append(h)
    return {'schema': HOMOLOGATIONS_SCHEMA, 'homologations': merged}


def derive_state(bindings: dict, registry: dict, *, homologations: dict | None = None) -> dict:
    """The technical atlas state of one build, from its bindings and the homologations."""
    _verified(bindings, BINDINGS_SCHEMA, 'bindings_revision')
    _verified(registry, 'infinity-ai.geographic-registry.v2', 'registry_revision')
    fp = bindings['build_fingerprint']
    if registry['build_fingerprint'] != fp:
        raise GameDataError('reports are from different builds')
    if bindings['inputs']['registry_revision'] != registry['registry_revision']:
        raise GameDataError('bindings were made from another registry')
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
    # Roll each subarea up to its LOCALITY, and each locality up to its REGION (curated roles,
    # P2.2): districts and sites of Athkatla count for Athkatla, and Athkatla for Amn.
    nodes = {n['canonical_id']: n for n in registry.get('nodes', [])}

    def ancestor(node_id, role):
        seen, current = set(), node_id
        while current and current not in seen:
            seen.add(current)
            node = nodes.get(current)
            if node is None:
                break
            if node.get('role') == role:
                return current
            current = node.get('geographic_parent_id') or node.get('parent_id')
        return None

    localities = {}
    for s in subareas:
        s['locality_id'] = ancestor(s['parent_id'], 'LOCALITY') or s['parent_id']
        localities.setdefault(s['locality_id'], []).append(s['atlas_status'])
    locality_rows = [{'locality_id': loc,
                      'region_id': ancestor(loc, 'REGION'),
                      'subareas': len(states),
                      'active': states.count('ACTIVE'),
                      'atlas_status': ('ACTIVE' if all(x == 'ACTIVE' for x in states) else
                                       'PARTIAL' if 'ACTIVE' in states else 'PLANNED')}
                     for loc, states in sorted(localities.items())]
    report = {'schema': SCHEMA, 'build_fingerprint': fp, 'language': registry['language'],
              'inputs': {'bindings_revision': bindings['bindings_revision'],
                         'registry_revision': registry['registry_revision'],
                         'homologations': len(done)},
              'subareas': subareas, 'localities': locality_rows,
              'summary': {'subareas': len(subareas),
                          'active_subareas': sum(s['atlas_status'] == 'ACTIVE' for s in subareas),
                          'localities_by_status': {
                              st: sum(r['atlas_status'] == st for r in locality_rows)
                              for st in ('ACTIVE', 'PARTIAL', 'PLANNED')}}}
    report['state_revision'] = _digest(report)
    return report


def write_state(state: dict, directory: Path, *, repo_root=REPO_ROOT) -> Path:
    _verified(state, SCHEMA, 'state_revision')
    rev = state['state_revision'][7:23]
    if not re.fullmatch(r'[a-f0-9]{16}', rev):
        raise GameDataError('invalid revision')
    root = Path(repo_root).resolve()
    out = (directory / f'atlas-state.{rev}.json').resolve()
    if out == root or root in out.parents:
        raise GameDataError('refusing output inside repository')
    text = json.dumps(state, ensure_ascii=False, indent=2) + '\n'
    if out.exists():
        if out.read_text(encoding='utf-8') != text:
            raise GameDataError(f'existing file differs: {out.name}')
        return out
    with out.open('x', encoding='utf-8') as f:
        f.write(text)
    return out

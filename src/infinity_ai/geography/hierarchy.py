# SPDX-License-Identifier: Apache-2.0
"""P2.2: explicit geographic hierarchy overlay; no installed or playable bindings."""
from __future__ import annotations

import copy
import re

from infinity_ai.canon.pack import CanonPack, WORLD_REGION
from .registry import SCHEMA, _digest, _records, _require, _resref

HIERARCHY_SCHEMA = 'infinity-ai.geographic-registry.v2'
CURATION_SCHEMA = 'infinity-ai.geographic-curation.v1'
ROLE_PARENTS = {
    'REGION': {'WORLD', 'REGION'},
    'LOCALITY': {'REGION'},
    'DISTRICT': {'LOCALITY'},
    'SITE': {'LOCALITY', 'DISTRICT', 'SITE'},
}
SUBAREA_KINDS = {'EXTERIOR', 'INTERIOR', 'DUNGEON', 'FLOOR', 'DISTRICT'}


def _fields(row: dict, fields: set[str], label: str) -> None:
    _require(set(row) == fields, f'invalid {label} fields')


def _evidence(pack: CanonPack, value: object, owner: str) -> list[dict]:
    refs = _records(value, 'curation evidence')
    _require(bool(refs), 'missing curation evidence')
    pairs = set()
    for ref in refs:
        _fields(ref, {'canonical_id', 'source_id'}, 'evidence')
        key, source = ref['canonical_id'], ref['source_id']
        _require(isinstance(key, str) and isinstance(source, str), 'invalid evidence ID')
        entry = pack.entries.get(key)
        _require(entry is not None and entry.kind in ('REGION', 'PLACE')
                 and entry.verification_status in ('SOURCE_CHECKED', 'CAMPAIGN_CANON')
                 and source in pack.sources
                 and any(r.source_id == source for r in entry.source_refs),
                 f'unsupported evidence for {key}: {source}')
        _require((key, source) not in pairs, 'duplicate evidence')
        pairs.add((key, source))
    _require(any(key == owner for key, _ in pairs), 'evidence must include owner')
    return sorted(refs, key=lambda r: (r['canonical_id'], r['source_id']))


def merge_curations(docs: list[dict]) -> dict:
    """One curation manifest from several (one per region), for the registry to read together.

    Same schema and year; a role declared twice must be identical; a subarea or a resref belongs
    to one manifest only. The merged ID joins the IDs in order (e.g. 'amn-tethyr').
    """
    _require(len(docs) > 0, 'no curation manifest')
    if len(docs) == 1:
        return docs[0]
    for doc in docs:
        _fields(doc, {'schema', 'year_dr', 'curation_id', 'roles', 'subareas'}, 'curation')
    _require(len({(d['schema'], d['year_dr']) for d in docs}) == 1, 'curations of different schema/year')
    roles, subareas, resrefs = {}, {}, set()
    for doc in docs:
        for role in doc['roles']:
            prior = roles.setdefault(role['canonical_id'], role)
            _require(prior == role, f"role declared differently twice: {role['canonical_id']}")
        for sub in doc['subareas']:
            _require(sub['id'] not in subareas, f"subarea in two curations: {sub['id']}")
            for ref in sub.get('candidate_resrefs', []):
                _require(ref not in resrefs, f'area in two curations: {ref}')
                resrefs.add(ref)
            subareas[sub['id']] = sub
    return {'schema': docs[0]['schema'], 'year_dr': docs[0]['year_dr'],
            'curation_id': '-'.join(d['curation_id'] for d in docs),
            'roles': list(roles.values()), 'subareas': list(subareas.values())}


def apply_hierarchy(pack: CanonPack, base: dict, curation: dict) -> dict:
    """Return a v2 projection of v1 and an explicit, versioned curation manifest.

    The canon parent and geographic parent are distinct. An overlay may refine
    containment below the original canonical parent, never relocate a node to
    another canonical branch. Every curated reference remains a candidate.
    """
    _require(base.get('schema') == SCHEMA and base.get('canon_revision') == pack.revision
             and base.get('year_dr') == pack.year_dr, 'base/canon mismatch')
    base_revision = base.get('registry_revision')
    _require(base_revision == _digest({k: v for k, v in base.items()
                                       if k != 'registry_revision'}), 'base revision mismatch')
    _fields(curation, {'schema', 'year_dr', 'curation_id', 'roles', 'subareas'}, 'curation')
    _require(curation['schema'] == CURATION_SCHEMA and curation['year_dr'] == pack.year_dr,
             'curation schema/year mismatch')
    _require(isinstance(curation['curation_id'], str)
             and bool(re.fullmatch(r'[a-z0-9-]{1,64}', curation['curation_id'])),
             'invalid curation ID')
    result = copy.deepcopy(base)
    nodes = {n['canonical_id']: n for n in result['nodes']}
    candidates = {c['resref']: c for c in result['candidates']}
    for node in nodes.values():
        node['geographic_parent_id'] = node['parent_id']
        node['role_evidence'] = []

    def descends_from(key: str | None, ancestor: str | None) -> bool:
        seen = set()
        while key is not None and key in nodes and key not in seen:
            if key == ancestor:
                return True
            seen.add(key)
            key = nodes[key]['parent_id']
        return False

    curated = set()
    for row in _records(curation['roles'], 'roles'):
        _fields(row, {'canonical_id', 'role', 'geographic_parent_id', 'evidence'}, 'role')
        key, role, parent = row['canonical_id'], row['role'], row['geographic_parent_id']
        _require(isinstance(key, str) and key in nodes and key != WORLD_REGION
                 and key not in curated, 'invalid/duplicate curated node')
        _require(isinstance(role, str) and role in ROLE_PARENTS, 'invalid geographic role')
        _require(isinstance(parent, str) and parent in nodes and parent != key,
                 'invalid geographic parent')
        node = nodes[key]
        _require(descends_from(parent, node['parent_id']), 'geographic parent outside canon branch')
        evidence = _evidence(pack, row['evidence'], key)
        if parent != node['parent_id']:
            _require(any(e['canonical_id'] == parent for e in evidence),
                     'refined parent requires evidence from parent')
        node.update(role=role, geographic_parent_id=parent, role_evidence=evidence)
        curated.add(key)

    for key, node in nodes.items():
        parent = node['geographic_parent_id']
        if key in curated:
            _require(nodes[parent]['role'] in ROLE_PARENTS[node['role']],
                     f'invalid parent role for {key}')
        seen = set()
        current = key
        while current != WORLD_REGION:
            _require(current not in seen and current in nodes, 'geographic cycle/disconnection')
            seen.add(current)
            current = nodes[current]['geographic_parent_id']

    subareas, used_ids, used_refs = [], set(), set()
    for row in _records(curation['subareas'], 'subareas'):
        _fields(row, {'id', 'parent_id', 'kind', 'candidate_resrefs', 'evidence'}, 'subarea')
        key, parent, kind = row['id'], row['parent_id'], row['kind']
        _require(isinstance(key, str)
                 and bool(re.fullmatch(r'subarea:[a-z][a-z0-9-]{1,95}', key))
                 and key not in used_ids, 'invalid/duplicate subarea ID')
        _require(isinstance(parent, str) and parent in curated
                 and nodes[parent]['role'] in {'LOCALITY', 'DISTRICT', 'SITE'},
                 'subarea parent must be a curated locality/district/site')
        _require(isinstance(kind, str) and kind in SUBAREA_KINDS, 'invalid subarea kind')
        evidence = _evidence(pack, row['evidence'], parent)
        _require(isinstance(row['candidate_resrefs'], list), 'invalid candidate references')
        refs = []
        for raw in row['candidate_resrefs']:
            ref = _resref(raw)
            _require(ref in pack.entries[parent].area_resrefs,
                     f'{ref} not referenced by canonical parent')
            _require(ref not in used_refs, f'duplicate candidate assignment: {ref}')
            used_refs.add(ref)
            refs.append({'resref': ref, 'status': 'LISTED' if ref in candidates else 'NOT_LISTED',
                         'evidence_status': 'CANON_REFERENCE_ONLY'})
        used_ids.add(key)
        subareas.append({'id': key, 'parent_id': parent, 'kind': kind, 'evidence': evidence,
                         'candidate_refs': sorted(refs, key=lambda r: r['resref']),
                         'atlas_position': None, 'position_status': 'UNKNOWN',
                         'coverage_status': 'UNKNOWN' if refs else 'PLANNED',
                         'playable': False})

    result['schema'] = HIERARCHY_SCHEMA
    result['inputs']['base_registry_revision'] = base_revision
    result['inputs']['curation_digest'] = _digest(curation)
    result['curation_id'] = curation['curation_id']
    result['subareas'] = sorted(subareas, key=lambda r: r['id'])
    result['summary'].update(
        curated_nodes=len(curated), declared_subareas=len(subareas),
        subarea_candidate_refs=len(used_refs),
        listed_subarea_candidates=sum(ref in candidates for ref in used_refs),
    )
    # No bindings, availability, coordinates, or changes to the underlying canon.
    result.pop('registry_revision')
    result['registry_revision'] = _digest(result)
    return result

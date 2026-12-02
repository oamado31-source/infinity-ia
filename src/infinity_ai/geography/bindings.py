# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.1: bind curated subareas to the areas of one build, from the local evidence.

A binding joins a curated subarea of the registry to the area RESREF of one build, and lists the
evidence collected for it: the ARE read and hashed (P2.3a), the WED/TIS chain (P2.3b), the PVRZ
pages and auxiliary maps (P4.1) and, when present, the world map entry. A binding is BOUND when
every piece of evidence is clean, REVIEW_REQUIRED otherwise. Neither is a homologation: an area
becomes homologated only after it is inspected in the game (P4.3). Nothing is inferred by name.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ..gamedata.area_audit import SCHEMA as ARE_SCHEMA, _digest
from ..gamedata.area_dependencies import SCHEMA as DEPENDENCY_SCHEMA, _verified
from ..gamedata.area_pages import SCHEMA as PAGES_SCHEMA
from ..gamedata.inventory import REPO_ROOT
from ..gamedata.source import GameDataError

SCHEMA = 'infinity-ai.atlas-bindings.v1'
REGISTRY_SCHEMA = 'infinity-ai.geographic-registry.v2'


def _worldmap_entries(worldmaps: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for res in worldmaps.get('resources', []):
        for m in res.get('maps', []):
            for a in m.get('areas', []):
                out.setdefault(a['resref'], []).append(
                    {'worldmap': res['resource_resref'], 'map_number': m['number'],
                     'template_flags': a['flags'], 'x': a['x'], 'y': a['y']})
    return out


def bind_subareas(registry: dict, audit: dict, dependencies: dict, pages: dict,
                  worldmaps: dict, *, build_fingerprint: str) -> dict:
    _verified(registry, REGISTRY_SCHEMA, 'registry_revision')
    _verified(audit, ARE_SCHEMA, 'audit_revision')
    _verified(dependencies, DEPENDENCY_SCHEMA, 'dependency_revision')
    _verified(pages, PAGES_SCHEMA, 'pages_revision')
    if not re.fullmatch(r'sha256:[a-f0-9]{64}', build_fingerprint):
        raise GameDataError('invalid build fingerprint')
    for name, doc in (('registry', registry), ('audit', audit), ('dependencies', dependencies),
                      ('pages', pages), ('worldmaps', worldmaps)):
        if doc.get('build_fingerprint') != build_fingerprint:
            raise GameDataError(f'{name} is from another build')
    if (dependencies['inputs'].get('registry_revision') != registry['registry_revision']
            or dependencies['inputs'].get('are_audit_revision') != audit['audit_revision']
            or pages['inputs'].get('dependency_revision') != dependencies['dependency_revision']):
        raise GameDataError('the reports do not form one chain')

    records = {r['resref']: r for r in audit['records']}
    chains = {a['resref']: a for a in dependencies['areas']}
    checked = {a['resref']: a for a in pages['areas']}
    on_map = _worldmap_entries(worldmaps)
    bindings = []
    for candidate in sorted(dependencies['candidate_bindings'],
                            key=lambda b: (b['subarea_id'], b['resref'])):
        ref = candidate['resref']
        issues = []
        are = records.get(ref)
        if not are or are.get('status') != 'SELECTED_FIELDS_PARSED' or not are.get('sha256'):
            issues.append('ARE_NOT_READ')
        elif are['sha256'] != candidate['are_sha256']:
            issues.append('ARE_HASH_CHANGED')
        chain = chains.get(ref)
        if not chain or chain['visual_chain_status'] != 'REFERENCES_OBSERVED':
            issues.append('VISUAL_CHAIN_REVIEW')
        page = checked.get(ref)
        if not page:
            issues.append('PAGES_NOT_VALIDATED')
        elif page['status'] != 'PAGES_AND_MAPS_READ':
            issues.append('PAGES_REVIEW')
        bindings.append({
            'subarea_id': candidate['subarea_id'], 'resref': ref,
            'build_fingerprint': build_fingerprint,
            'are_sha256': are.get('sha256') if are else None,
            'evidence': {
                'are': are.get('status') if are else 'NOT_LISTED',
                'visual_chain': chain['visual_chain_status'] if chain else 'NOT_LISTED',
                'pages': (f"{page['pages_ok']}/{len(page['pages'])}" if page else None),
                'auxiliary_maps': ({m['kind']: m['status'] for m in page['auxiliary_maps']}
                                   if page else None),
                'worldmap': on_map.get(ref, []),
            },
            'issues': issues,
            'binding_status': 'BOUND' if not issues else 'REVIEW_REQUIRED',
            'homologated': False, 'playable': False,
        })
    report = {'schema': SCHEMA, 'build_fingerprint': build_fingerprint,
              'language': registry['language'], 'curation_id': registry.get('curation_id'),
              'inputs': {'registry_revision': registry['registry_revision'],
                         'are_audit_revision': audit['audit_revision'],
                         'dependency_revision': dependencies['dependency_revision'],
                         'pages_revision': pages['pages_revision']},
              'bindings': bindings,
              'summary': {'subareas': len(registry['subareas']),
                          'bindings': len(bindings),
                          'bound': sum(b['binding_status'] == 'BOUND' for b in bindings),
                          'review_required': sum(b['binding_status'] != 'BOUND' for b in bindings),
                          'on_worldmap': sum(bool(b['evidence']['worldmap']) for b in bindings),
                          'homologated': 0}}
    report['bindings_revision'] = _digest(report)
    return report


def write_bindings(report: dict, directory: Path, *, repo_root=REPO_ROOT) -> Path:
    _verified(report, SCHEMA, 'bindings_revision')
    rev = report['bindings_revision']
    path = (directory / f'atlas-bindings.{rev[7:23]}.json').resolve()
    root = Path(repo_root).resolve()
    if path == root or root in path.parents:
        raise GameDataError('refusing output inside repository')
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8')) != report:
            raise GameDataError('existing report differs')
        return path
    with path.open('x', encoding='utf-8') as out:
        json.dump(report, out, ensure_ascii=False, indent=2)
        out.write('\n')
    return path

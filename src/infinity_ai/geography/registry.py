# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P2.1: local, read-only geographic registry projection.

Canon entries remain the authority for identity and hierarchy. Inventory records are
candidates, not certified areas. WMP pixels are never atlas coordinates.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from infinity_ai.canon.pack import CanonPack, WORLD_REGION
from infinity_ai.gamedata.inventory import INVENTORY_SCHEMA, WORLD_MAPS_SCHEMA

SCHEMA = 'infinity-ai.geographic-registry.v1'
ROOT = Path(__file__).resolve().parents[3]


class RegistryError(ValueError):
    pass


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RegistryError(message)


def _digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                     allow_nan=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _resref(value: object) -> str:
    _require(isinstance(value, str) and bool(re.fullmatch(r'[A-Z0-9_#-]{1,8}', value)),
             'invalid area resref')
    return value


def _records(value: object, label: str) -> list[dict]:
    _require(isinstance(value, list) and all(isinstance(x, dict) for x in value),
             f'invalid {label} records')
    return value


def _integer(value: object) -> bool:
    return type(value) is int


def build_registry(pack: CanonPack, inventory: dict, worldmaps: dict) -> dict:
    """Build a private diagnostic projection from a single pinned canon and build.

    No inference by name or proximity, no playable bindings, no player-facing visibility.
    The caller supplies the two previously collected local reports.
    """
    _require(inventory.get('schema') == INVENTORY_SCHEMA, 'unsupported area inventory schema')
    _require(worldmaps.get('schema') == WORLD_MAPS_SCHEMA, 'unsupported worldmap schema')
    fingerprint = inventory.get('build_fingerprint')
    _require(isinstance(fingerprint, str) and
             bool(re.fullmatch(r'sha256:[a-f0-9]{64}', fingerprint)),
             'invalid build fingerprint')
    _require(fingerprint == worldmaps.get('build_fingerprint'), 'build fingerprint mismatch')
    language = inventory.get('language')
    _require(isinstance(language, str) and bool(re.fullmatch(r'[A-Za-z0-9_-]+', language))
             and language == worldmaps.get('language'), 'language mismatch or invalid language')
    _require(isinstance(pack.revision, str) and
             bool(re.fullmatch(r'sha256:[a-f0-9]{64}', pack.revision)), 'unpinned canon')
    entries = {key: e for key, e in pack.entries.items() if e.kind in ('REGION', 'PLACE')}
    _require(WORLD_REGION in entries and entries[WORLD_REGION].kind == 'REGION'
             and entries[WORLD_REGION].region_id is None, 'missing/invalid world root')

    # Do not silently attach disconnected or cyclic canon nodes to Faerun.
    def below_root(key: str) -> bool:
        seen = set()
        while key != WORLD_REGION:
            if key in seen or key not in entries:
                return False
            seen.add(key)
            key = entries[key].region_id
        return True

    inside = {key for key in entries if below_root(key)}
    nodes = []
    references: dict[str, list[str]] = {}
    for key in sorted(inside):
        e = entries[key]
        for resref in sorted(set(e.area_resrefs)):
            references.setdefault(_resref(resref), []).append(key)
        nodes.append({
            'canonical_id': key, 'canonical_kind': e.kind, 'parent_id': e.region_id,
            'role': 'WORLD' if key == WORLD_REGION else 'UNCLASSIFIED',
            'valid_from_dr': e.valid_from_dr, 'valid_to_dr': e.valid_to_dr,
            'access_scope': e.access_scope,
            'talk_only': key in pack.talk_only or e.region_id in pack.talk_only,
            'atlas_position': None, 'position_status': 'UNKNOWN',
            # Canonical existence, including area_resrefs, is not engine homologation.
            'coverage_status': 'UNKNOWN' if key == WORLD_REGION or e.area_resrefs else 'PLANNED',
            'playable': False,
        })

    candidates = {}
    for row in _records(inventory.get('areas'), 'area inventory'):
        resref = _resref(row.get('resref'))
        _require(resref not in candidates, 'duplicate inventory area')
        _require(type(row.get('on_worldmap')) is bool, 'invalid worldmap membership')
        candidates[resref] = {
            'resref': resref, 'inventory_listed': True, 'on_worldmap': row['on_worldmap'],
            # P1 inventory unions KEY/override with WMP references. Cannot infer ARE existence.
            'are_presence': 'UNKNOWN', 'canon_candidate_ids': references.get(resref, []),
            'wmp_observations': [], 'subarea_id': None, 'homologated': False,
        }

    map_count = area_count = link_count = 0
    seen_resources = set()
    for resource in _records(worldmaps.get('resources'), 'WMP resources'):
        name = _resref(resource.get('resource_resref'))
        _require(name not in seen_resources, 'duplicate WMP resource')
        seen_resources.add(name)
        _require(resource.get('status') == 'PARSED', 'unparsed WMP resource')
        digest = resource.get('sha256')
        _require(isinstance(digest, str) and bool(re.fullmatch(r'[a-f0-9]{64}', digest)),
                 'invalid WMP hash')
        for map_index, wm in enumerate(_records(resource.get('maps'), 'WMP maps')):
            number, width, height = (wm.get(k) for k in ('number', 'width', 'height'))
            _require(all(_integer(v) for v in (number, width, height)) and
                     number >= 0 and width > 0 and height > 0, 'invalid WMP dimensions')
            areas = _records(wm.get('areas'), 'WMP areas')
            links = _records(wm.get('links'), 'WMP links')
            map_count += 1
            area_count += len(areas)
            link_count += len(links)
            for i, area in enumerate(areas):
                resref = _resref(area.get('resref'))
                _require(resref in candidates and candidates[resref]['on_worldmap'],
                         'WMP area missing from corresponding inventory')
                x, y = area.get('x'), area.get('y')
                _require(_integer(x) and _integer(y) and 0 <= x < 2 ** 32 and 0 <= y < 2 ** 32,
                         'invalid WMP pixel position')
                # P5.1 (EET): the merged map keeps BG2's header size (1470x700) on a taller image,
                # so a position past the header is real; a negative one, stored unsigned (BD0120
                # at -20,-20), is an area hidden off the map.
                off_map = x >= 2 ** 31 or y >= 2 ** 31
                candidates[resref]['wmp_observations'].append({
                    'resource_resref': name, 'resource_sha256': digest,
                    'map_index': map_index, 'map_number': number, 'area_index': i,
                    'coordinate_space': 'WMP_IMAGE_PIXELS',
                    'width': width, 'height': height,
                    'x': None if off_map else x, 'y': None if off_map else y,
                    'off_map': off_map,
                    'in_declared_bounds': (not off_map) and x < width and y < height,
                })
    for candidate in candidates.values():
        _require(candidate['on_worldmap'] == bool(candidate['wmp_observations']),
                 'inconsistent WMP membership across inventories')

    summary = worldmaps.get('summary', {})
    _require(isinstance(summary, dict) and
             all(summary.get(k) == v for k, v in {
                 'resource_count': len(seen_resources),
                 'parsed_resource_count': len(seen_resources),
                 'map_count': map_count, 'area_count': area_count,
                 'link_count': link_count}.items()), 'WMP summary mismatch')

    result = {
        'schema': SCHEMA, 'year_dr': pack.year_dr, 'canon_revision': pack.revision,
        'build_fingerprint': fingerprint, 'language': language,
        'inputs': {'area_inventory_digest': _digest(inventory),
                   'worldmap_inventory_digest': _digest(worldmaps)},
        'root_id': WORLD_REGION, 'nodes': nodes,
        'unresolved_canon_ids': sorted(set(entries) - inside),
        'candidates': [candidates[k] for k in sorted(candidates)],
        'unobserved_canon_area_refs': [
            {'resref': ref, 'canon_candidate_ids': ids}
            for ref, ids in sorted(references.items()) if ref not in candidates],
        # Stable geographic subareas and bindings will be explicitly curated, not invented
        # from resource names. No promotion in this first cut.
        'subareas': [], 'bindings': [],
        'summary': {'canon_nodes': len(nodes), 'inventory_candidates': len(candidates),
                    'wmp_observations': area_count,
                    'candidates_with_canon_refs': sum(bool(v['canon_candidate_ids'])
                                                     for v in candidates.values()),
                    'homologated_subareas': 0},
    }
    result['registry_revision'] = _digest(result)
    return result


def write_registry(report: dict, output: Path, *, repo_root: Path = ROOT) -> Path:
    """Persist private derived metadata outside the repository, never overwrite inputs."""
    _require(report.get('schema') in (SCHEMA, 'infinity-ai.geographic-registry.v2'),
             'invalid registry schema')
    target, repo = output.resolve(), repo_root.resolve()
    _require(target != repo and repo not in target.parents, 'refusing output inside repository')
    _require(target.name.startswith('atlas-registry.') and target.suffix == '.json',
             'invalid registry output filename')
    target.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive write: preserve prior evidence rather than clobbering an existing report.
    with target.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return target

# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P2.3a: read-only audit of ARE candidates; no engine homologation."""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from .formats import AREA_TYPE, _need, _resref
from .inventory import INVENTORY_SCHEMA, _Resources, REPO_ROOT
from .source import ByteSource, GameDataError

SCHEMA = 'infinity-ai.area-resource-audit.v1'
MAX_ARE = 16 * 1024 * 1024


def _text(data: bytes) -> str:
    return data.split(bytes(1), 1)[0].decode('latin-1').strip()


def parse_are_geography(data: bytes) -> dict:
    """Limited ARE V1.0 structural inspection, not a full ARE validator.

    Header, entrances and travel regions follow IESDP ARE V1.0. Door counts
    are raw metadata; scripts and other transition mechanisms are not resolved.
    """
    _need(data, 0, 0x11C, 'ARE header')
    if data[:8] != b'AREAV1.0':
        raise GameDataError('not ARE V1.0')
    w = lambda offset: struct.unpack_from('<H', data, offset)[0]
    d = lambda offset: struct.unpack_from('<I', data, offset)[0]
    def table(offset, count, size, label):
        if count:
            if offset < 0x11C:
                raise GameDataError(f'{label} overlaps ARE header')
            _need(data, offset, count * size, label)
        return range(offset, offset + count * size, size)
    wed = _resref(data[8:16])
    entrances = []
    for b in table(d(0x68), d(0x6C), 0x68, 'entrances'):
        x, y, facing = struct.unpack_from('<HHH', data, b + 32)
        entrances.append({'name': _text(data[b:b+32]), 'x': x, 'y': y, 'facing': facing})
    travels = []
    for b in table(d(0x5C), w(0x5A), 0xC4, 'regions'):
        if w(b + 0x20) == 2:
            travels.append({'region_index': (b-d(0x5C)) // 0xC4,
                            'destination_resref': _resref(data[b+0x38:b+0x40]),
                            'destination_entrance': _text(data[b+0x40:b+0x60]),
                            'script_resref': _resref(data[b+0x7C:b+0x84]),
                            'flags_raw': d(b+0x60)})
    return {'wed_resref': wed, 'area_type_raw': w(0x48), 'area_flags_raw': d(0x14),
            'area_script_resref': _resref(data[0x94:0x9C]),
            'actor_count': w(0x58), 'region_count': w(0x5A),
            'door_count': d(0xA4), 'ambient_count': w(0x82),
            'entrances': entrances, 'travel_regions': travels}


def _digest(doc):
    return 'sha256:' + hashlib.sha256(json.dumps(
        doc, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def audit_areas(source: ByteSource, inventory: dict, *, build_fingerprint: str) -> dict:
    if (inventory.get('schema') != INVENTORY_SCHEMA
            or inventory.get('build_fingerprint') != build_fingerprint
            or not re.fullmatch(r'sha256:[a-f0-9]{64}', build_fingerprint)):
        raise GameDataError('inventory/build mismatch')
    rows = inventory.get('areas')
    if not isinstance(rows, list):
        raise GameDataError('invalid inventory areas')
    candidates = {}
    for row in rows:
        ref = row.get('resref')
        if (not isinstance(ref, str) or not re.fullmatch(r'[A-Z0-9_#-]{1,8}', ref)
                or ref in candidates):
            raise GameDataError('invalid or duplicate area resref')
        candidates[ref] = row
    resources = _Resources(source)
    key = {}
    for entry in resources.key.of_type(AREA_TYPE):
        if entry.resref in key:
            raise GameDataError(f'duplicate KEY ARE: {entry.resref}')
        key[entry.resref] = entry
    overrides = {}
    for name in source.list_dir('override', '.are'):
        ref = name.rsplit('.', 1)[0].upper()
        if ref in overrides:
            raise GameDataError(f'duplicate override ARE: {ref}')
        overrides[ref] = name
    actual = set(key) | set(overrides)
    if actual - set(candidates):
        raise GameDataError('ARE catalogue changed; regenerate the P1 inventory')
    sizes = {}
    records, pending = [], []
    for ref in sorted(candidates):
        record = {'resref': ref, 'on_worldmap': candidates[ref]['on_worldmap'],
                  'key_listed': ref in key, 'override_listed': ref in overrides,
                  'origin': 'NONE', 'status': 'NOT_LISTED', 'sha256': None,
                  'source_path': None, 'source_offset': None, 'source_size': None,
                  'metadata': None, 'error': None, 'homologated': False}
        records.append(record)
        if ref in overrides:
            path, offset = 'override/' + overrides[ref], 0
            size = source.size(path)
            record['origin'] = 'OVERRIDE'
        elif ref in key:
            record['origin'] = 'KEY_BIF'
            entry = key[ref]
            if entry.bif_index >= len(resources.key.bifs):
                record.update(status='INVALID_LOCATION', error='invalid BIF index')
                continue
            path = resources.key.bifs[entry.bif_index].path
            if path not in sizes:
                sizes[path] = source.size(path)
            if sizes[path] is None:
                record.update(status='INVALID_LOCATION', source_path=path, error='BIF absent')
                continue
            # A malformed BIF table is a hard collection failure, not missing ARE evidence.
            file = resources._bif_table(entry.bif_index).get(entry.file_index)
            if file is None or file.type != AREA_TYPE:
                record.update(status='INVALID_LOCATION', source_path=path, error='invalid BIF entry')
                continue
            offset, size = file.offset, file.size
            if offset + size > sizes[path]:
                record.update(status='INVALID_LOCATION', source_path=path, error='BIF span outside file')
                continue
        else:
            continue
        record.update(source_path=path, source_offset=offset, source_size=size)
        if size is None:
            record.update(status='INVALID_LOCATION', error='override absent')
        elif size <= 0 or size > MAX_ARE:
            record.update(status='INVALID_LOCATION', error='unsupported resource size')
        else:
            pending.append((record, (path, offset, size)))

    # Bounded batches reduce SSH round trips; transport failures abort the report.
    def consume(batch):
        blobs = source.read_many([request for _, request in batch])
        if len(blobs) != len(batch):
            raise GameDataError('short batch response')
        for (record, request), data in zip(batch, blobs):
            if len(data) != request[2]:
                raise GameDataError('short resource read')
            record['sha256'] = hashlib.sha256(data).hexdigest()
            try:
                record['metadata'] = parse_are_geography(data)
                record['status'] = 'SELECTED_FIELDS_PARSED'
            except GameDataError as exc:
                record.update(status='READ_UNSUPPORTED_OR_INVALID', error=str(exc))

    batch, size = [], 0
    for item in pending:
        n = item[1][2]
        if batch and (len(batch) >= 24 or size+n > 8*1024*1024):
            consume(batch)
            batch, size = [], 0
        batch.append(item)
        size += n
    if batch:
        consume(batch)

    indexed = {r['resref']: r for r in records}
    # Cross-reference static travel regions only. No inference of travel availability.
    for record in records:
        if record['metadata'] is None:
            continue
        for travel in record['metadata']['travel_regions']:
            target = indexed.get(travel['destination_resref'])
            travel['target_status'] = target['status'] if target else 'NOT_IN_INVENTORY'
            name = travel['destination_entrance'].casefold()
            if target and target['metadata'] is not None and name:
                count = sum(e['name'].casefold() == name for e in target['metadata']['entrances'])
                travel['entrance_status'] = ('MATCH' if count == 1 else
                                             'AMBIGUOUS' if count > 1 else 'NOT_FOUND')
            else:
                travel['entrance_status'] = 'UNKNOWN'
    statuses = {r['status'] for r in records}
    result = {'schema': SCHEMA, 'build_fingerprint': build_fingerprint,
              'language': inventory.get('language'), 'inventory_digest': _digest(inventory),
              'scope': 'ARE_SELECTED_FIELDS_ONLY', 'records': records,
              'summary': {'candidates': len(records),
                          'read_and_hashed': sum(r['sha256'] is not None for r in records),
                          'statuses': {s: sum(r['status'] == s for r in records)
                                       for s in sorted(statuses)},
                          'origins': {o: sum(r['origin'] == o for r in records)
                                      for o in ('KEY_BIF', 'OVERRIDE', 'NONE')},
                          'static_travel_regions': sum(len(r['metadata']['travel_regions'])
                                                       for r in records if r['metadata']),
                          'homologated': 0}}
    result['audit_revision'] = _digest(result)
    return result


def write_audit(report: dict, directory: Path, *, repo_root: Path = REPO_ROOT) -> Path:
    if report.get('schema') != SCHEMA:
        raise GameDataError('wrong audit schema')
    revision = report.get('audit_revision', '')
    if not re.fullmatch(r'sha256:[a-f0-9]{64}', revision):
        raise GameDataError('invalid revision')
    target = (directory / f'area-resource-audit.{revision[7:23]}.json').resolve()
    repo = repo_root.resolve()
    if target == repo or repo in target.parents:
        raise GameDataError('refusing output inside repository')
    if target.exists():
        if json.loads(target.read_text(encoding='utf-8')) != report:
            raise GameDataError('existing report differs')
        return target
    with target.open('x', encoding='utf-8') as out:
        json.dump(report, out, ensure_ascii=False, indent=2)
        out.write('\n')
    return target

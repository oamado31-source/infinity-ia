# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P2.3b: selected visual dependency observations, not integration approval."""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from .formats import TIS_TYPE, _need, _resref
from .inventory import _Resources, REPO_ROOT
from .source import ByteSource, GameDataError
from .area_audit import SCHEMA as ARE_SCHEMA, _digest

SCHEMA = 'infinity-ai.area-dependencies.v2'
WED, PVRZ, BMP, BCS, MOS = 0x3E9, 0x404, 1, 0x3EF, 0x3EC
EXT = {WED:'wed', TIS_TYPE:'tis', PVRZ:'pvrz', BMP:'bmp', BCS:'bcs', MOS:'mos'}
LIMIT = 16 * 1024 * 1024


def parse_wed_dependencies(data: bytes) -> dict:
    _need(data, 0, 32, 'WED header')
    if data[:8] != b'WED V1.3':
        raise GameDataError('unsupported WED')
    count, doors, start, sec, doors_offset, door_cells_offset = struct.unpack_from('<6I', data, 8)
    if not 1 <= count <= 64 or start < 32 or doors > 4096:
        raise GameDataError('invalid overlay/door count or offset')
    _need(data, start, count*24, 'WED overlays')
    _need(data, sec, 20, 'WED secondary header')

    headers = []
    for i in range(count):
        w, h, raw, unique, movement, tilemap, lookup = struct.unpack_from(
            '<HH8sHHII', data, start+i*24)
        ref = _resref(raw)
        cells = w*h
        if i == 0 and (not cells or not ref):
            raise GameDataError('missing base overlay')
        if cells > 1000000:
            raise GameDataError('implausible overlay size')
        if cells:
            _need(data, tilemap, cells*10, 'WED tilemap')
        headers.append((w,h,ref,unique,movement,tilemap,lookup,cells))

    # Door tile-cell indices point into the base overlay's tilemap. A secondary
    # tile is active for these cells even when the overlay flags byte is zero.
    door_cells = set()
    if doors:
        if doors_offset < start + count*24 or door_cells_offset < 32:
            raise GameDataError('invalid WED door offsets')
        _need(data, doors_offset, doors*26, 'WED doors')
        for i in range(doors):
            first, n = struct.unpack_from('<HH', data, doors_offset+i*26+10)
            if n:
                _need(data, door_cells_offset+first*2, n*2, 'WED door tile cells')
                cells = struct.unpack_from(f'<{n}H', data, door_cells_offset+first*2)
                if any(cell >= headers[0][7] for cell in cells):
                    raise GameDataError('door tile cell outside base overlay')
                door_cells.update(cells)

    overlays = []
    for i,(w,h,ref,unique,movement,tilemap,lookup,cells) in enumerate(headers):
        max_primary = -1
        max_active_secondary = -1
        max_inactive_secondary = -1
        primary_refs = active_secondary_refs = inactive_secondary_refs = 0
        overlay_flag_cells = 0
        for k in range(cells):
            pos = tilemap+k*10
            first, n, alternate = struct.unpack_from('<HHH', data, pos)
            flags = data[pos+6]
            if n:
                _need(data, lookup+2*first, n*2, 'WED tile lookup')
                values = struct.unpack_from(f'<{n}H', data, lookup+2*first)
                max_primary = max(max_primary, *values)
                primary_refs += n
            if flags:
                overlay_flag_cells += 1
            secondary_is_active = bool(flags) or (i == 0 and k in door_cells)
            if alternate != 65535:
                if secondary_is_active:
                    max_active_secondary = max(max_active_secondary, alternate)
                    active_secondary_refs += 1
                else:
                    # Preserve raw values for diagnostics, but they are not selected
                    # when no overlay flag or door state applies.
                    max_inactive_secondary = max(max_inactive_secondary, alternate)
                    inactive_secondary_refs += 1
        overlays.append({
            'index': i, 'width_tiles': w, 'height_tiles': h, 'tis_resref': ref,
            'max_primary_tile': max_primary,
            'max_active_secondary_tile': max_active_secondary,
            'max_inactive_secondary_tile': max_inactive_secondary,
            'max_referenced_tile': max(max_primary, max_active_secondary),
            'primary_tile_ref_count': primary_refs,
            'active_secondary_tile_ref_count': active_secondary_refs,
            'inactive_secondary_tile_ref_count': inactive_secondary_refs,
            'overlay_flag_cell_count': overlay_flag_cells,
            'door_tile_cell_count': len(door_cells) if i == 0 else 0,
            'unique_tile_count_raw': unique, 'movement_raw': movement
        })
    return {'overlays': overlays, 'door_count_raw': doors,
            'door_tile_cells_count': len(door_cells)}


def pvrz_name(tis: str, page: int) -> str | None:
    # EE convention: remove second character, append zero-padded decimal page.
    # For unusual lengths, leave unresolved instead of truncating the RESREF.
    if not re.fullmatch(r'[A-Z0-9_#-]{2,7}', tis) or not 0 <= page <= 999:
        return None
    name = tis[0] + tis[2:] + f'{page:02d}'
    return name if len(name) <= 8 else None


def parse_tis_dependencies(data: bytes, ref: str, *, bif_info=None) -> dict:
    if bif_info is None:
        _need(data, 0, 24, 'TIS header')
        if data[:8] != b'TIS V1  ':
            raise GameDataError('unsupported TIS')
        n, size, offset, dimension = struct.unpack_from('<4I', data, 8)
        if dimension != 64 or offset < 24:
            raise GameDataError('invalid TIS header')
    else:
        n, size = bif_info
        offset = 0
    if not 0 < n <= 1000000 or size not in (12, 5120):
        raise GameDataError('unsupported TIS tile format/count')
    _need(data, offset, n*size, 'TIS tile data')
    pages = {}
    black = 0
    if size == 12:
        for i in range(n):
            page, x, y = struct.unpack_from('<III', data, offset+12*i)
            if page == 0xffffffff:
                black += 1
                continue
            extents = pages.setdefault(page, [0, 0])
            extents[0] = max(extents[0], x+64)
            extents[1] = max(extents[1], y+64)
    return {'tile_count': n, 'tile_size': size,
            'format': 'PVRZ' if size == 12 else 'PALETTE',
            'black_tiles': black, 'pages': [
                {'page': p, 'resref': pvrz_name(ref,p),
                 'required_width': xy[0], 'required_height': xy[1]}
                for p, xy in sorted(pages.items())]}


class Catalog:
    def __init__(self, source):
        self.source = source
        self.resources = _Resources(source)
        self.key = {}
        self.override = {}
        self.sizes = {}
        for typ, ext in EXT.items():
            for r in self.resources.key.of_type(typ):
                k = (typ, r.resref)
                if k in self.key:
                    raise GameDataError(f'duplicate KEY resource: {k}')
                self.key[k] = r
            for filename in source.list_dir('override', '.'+ext):
                k = (typ, filename.rsplit('.',1)[0].upper())
                if k in self.override:
                    raise GameDataError(f'duplicate override resource: {k}')
                self.override[k] = 'override/'+filename

    def origin(self, typ, ref):
        k = (typ, ref)
        return 'OVERRIDE' if k in self.override else 'KEY_BIF' if k in self.key else 'NOT_LISTED'

    def size(self, path):
        if path not in self.sizes:
            self.sizes[path] = self.source.size(path)
        return self.sizes[path]

    def locate(self, typ, ref):
        k = (typ, ref)
        if k in self.override:
            path = self.override[k]
            n = self.size(path)
            return (path, 0, n, None) if n is not None else None
        r = self.key.get(k)
        if r is None or r.bif_index >= len(self.resources.key.bifs):
            return None
        path = self.resources.key.bifs[r.bif_index].path
        total = self.size(path)
        if total is None:
            return None
        if typ == TIS_TYPE:
            ts = self.resources._tileset_table(r.bif_index).get(r.tileset_index)
            if ts is None:
                return None
            off, n, info = ts.offset, ts.tile_count*ts.tile_size, (ts.tile_count, ts.tile_size)
        else:
            f = self.resources._bif_table(r.bif_index).get(r.file_index)
            if f is None or f.type != typ:
                return None
            off, n, info = f.offset, f.size, None
        return (path,off,n,info) if off+n <= total else None

    def read_selected(self, typ, refs):
        out, pending = {}, []
        for ref in sorted(set(refs)):
            rec = {'resref':ref, 'origin':self.origin(typ,ref), 'status':'NOT_LISTED',
                   'sha256':None, 'source_path':None, 'source_offset':None,
                   'source_size':None, 'metadata':None, 'error':None}
            out[ref] = rec
            if rec['origin'] == 'NOT_LISTED':
                continue
            loc = self.locate(typ,ref)
            if loc is None:
                rec.update(status='INVALID_LOCATION',error='cannot locate resource')
                continue
            path, off, n, info = loc
            rec.update(source_path=path,source_offset=off,source_size=n)
            if not 0 < n <= LIMIT:
                rec.update(status='SIZE_UNSUPPORTED',error='read limit')
                continue
            pending.append((rec, (path,off,n), info))

        def consume(batch):
            data = self.source.read_many([r for _,r,_ in batch])
            if len(data) != len(batch):
                raise GameDataError('short batch response')
            for (rec,request,info), blob in zip(batch,data):
                if len(blob) != request[2]:
                    raise GameDataError('short read')
                rec['sha256'] = hashlib.sha256(blob).hexdigest()
                try:
                    rec['metadata'] = (parse_wed_dependencies(blob) if typ == WED else
                                       parse_tis_dependencies(blob,rec['resref'],bif_info=info))
                    rec['status'] = 'SELECTED_FIELDS_PARSED'
                except GameDataError as exc:
                    rec.update(status='READ_UNSUPPORTED_OR_INVALID',error=str(exc))
        batch, size = [], 0
        for item in pending:
            n = item[1][2]
            if batch and (len(batch)>=24 or size+n>8*1024*1024):
                consume(batch)
                batch,size = [],0
            batch.append(item)
            size += n
        if batch:
            consume(batch)
        return out


def _verified(doc, schema, revision):
    if doc.get('schema') != schema or doc.get(revision) != _digest(
            {k:v for k,v in doc.items() if k != revision}):
        raise GameDataError('schema/revision mismatch')


def audit_dependencies(source: ByteSource, audit: dict, registry: dict, *, build_fingerprint: str):
    _verified(audit, ARE_SCHEMA, 'audit_revision')
    _verified(registry, 'infinity-ai.geographic-registry.v2', 'registry_revision')
    if (not re.fullmatch(r'sha256:[a-f0-9]{64}', build_fingerprint)
            or audit['build_fingerprint'] != build_fingerprint
            or registry['build_fingerprint'] != build_fingerprint
            or audit['language'] != registry['language']
            or audit['inventory_digest'] != registry['inputs']['area_inventory_digest']):
        raise GameDataError('input build, language or inventory mismatch')
    areas = {r['resref']:r for r in audit['records']}
    candidates = {r['resref']:r for r in registry['candidates']}
    if len(areas)!=len(audit['records']) or len(candidates)!=len(registry['candidates']) or areas.keys()!=candidates.keys():
        raise GameDataError('area candidate sets differ')
    catalog = Catalog(source)
    wed_refs = {r['metadata']['wed_resref'] for r in areas.values()
                if r['metadata'] and r['metadata']['wed_resref']}
    weds = catalog.read_selected(WED,wed_refs)
    tis_refs = {o['tis_resref'] for w in weds.values() if w['metadata']
                for o in w['metadata']['overlays'] if o['tis_resref']}
    tiles = catalog.read_selected(TIS_TYPE,tis_refs)
    pages = set()
    for t in tiles.values():
        if t['metadata']:
            for p in t['metadata']['pages']:
                p['catalog_origin'] = catalog.origin(PVRZ,p['resref']) if p['resref'] else 'UNKNOWN_NAME'
                if p['resref']:
                    pages.add(p['resref'])
    # A page name alone is not evidence of its compressed bytes or dimensions.
    page_owners = {}
    for t in tiles.values():
        if t['metadata']:
            for p in t['metadata']['pages']:
                if p['resref']:
                    page_owners.setdefault(p['resref'],set()).add(t['resref'])
    area_rows = []
    edges = set()
    entry_counts = {}
    for ref,r in sorted(areas.items()):
        meta = r['metadata']
        row = {'resref':ref,'are_sha256':r['sha256'],'wed_resref':None,
               'visual_chain_status':'UNKNOWN','issues':[],
               'conventional_map_candidates':{},'area_script_catalog_origin':None}
        area_rows.append(row)
        if not meta:
            continue
        wr = meta['wed_resref']
        row['wed_resref'] = wr
        # These are conventional name candidates, not guaranteed dependencies.
        row['conventional_map_candidates'] = {
            suffix:catalog.origin(BMP,wr+suffix) for suffix in ('SR','HT','LM','LN')
            if wr and len(wr+suffix)<=8}
        row['conventional_map_candidates']['MOS'] = catalog.origin(MOS,wr) if wr else 'NOT_LISTED'
        row['conventional_map_candidates']['NIGHT_WED'] = catalog.origin(WED,wr+'N') if wr and len(wr)<8 else 'UNKNOWN_NAME'
        script = meta['area_script_resref']
        row['area_script_catalog_origin'] = catalog.origin(BCS,script) if script else 'NONE_REFERENCED'
        for travel in meta['travel_regions']:
            target = travel['destination_resref']
            st = travel['entrance_status']
            entry_counts[st] = entry_counts.get(st,0)+1
            if target in areas and target != ref:
                edges.add((ref,target))
        issues = row['issues']
        w = weds.get(wr)
        if not w or not w['metadata']:
            issues.append('WED_NOT_PARSED')
        else:
            for o in w['metadata']['overlays']:
                if not o['width_tiles'] or not o['height_tiles']:
                    continue
                t = tiles.get(o['tis_resref'])
                if not t or not t['metadata']:
                    issues.append('TIS_NOT_PARSED')
                    continue
                tm = t['metadata']
                if o['max_primary_tile'] >= tm['tile_count']:
                    issues.append('PRIMARY_TILE_INDEX_OUT_OF_RANGE')
                if o['max_active_secondary_tile'] >= tm['tile_count']:
                    issues.append('ACTIVE_SECONDARY_TILE_INDEX_OUT_OF_RANGE')
                if any(p['catalog_origin'] in ('NOT_LISTED','UNKNOWN_NAME') for p in tm['pages']):
                    issues.append('PVRZ_REFERENCE_UNRESOLVED')
                if any(len(page_owners.get(p['resref'],()))>1 for p in tm['pages']):
                    issues.append('PVRZ_NAME_SHARED')
        row['issues'] = sorted(set(issues))
        row['visual_chain_status'] = 'REVIEW_REQUIRED' if issues else 'REFERENCES_OBSERVED'
    rows = {r['resref']:r for r in area_rows}
    bindings, anchors = [], {}
    for sub in registry['subareas']:
        for candidate in sub['candidate_refs']:
            ref = candidate['resref']
            if candidate['status'] != 'LISTED' or ref not in areas:
                continue
            if ref in anchors:
                raise GameDataError('ambiguous curated candidate')
            anchors[ref] = sub['id']
            a = areas[ref]
            bindings.append({'subarea_id':sub['id'],'resref':ref,
                             'build_fingerprint':build_fingerprint,
                             'are_sha256':a['sha256'],
                             'evidence_status':'CANON_AND_ARE_READ' if a['sha256'] else 'CANON_REFERENCE_ONLY',
                             'visual_chain_status':rows[ref]['visual_chain_status'],
                             'homologated':False,'playable':False})
    # One-hop graph hints only; never infer geographic containment from a transition.
    hints = {}
    for a,b in sorted(edges):
        if a in anchors and b not in anchors:
            hints.setdefault(b,set()).add(a)
        if b in anchors and a not in anchors:
            hints.setdefault(a,set()).add(b)
    graph_hints = [{'resref':r,'anchor_resrefs':sorted(neighbors),
                    'reciprocal_anchor_resrefs':sorted(n for n in neighbors
                                                     if (r,n) in edges and (n,r) in edges),
                    'status':'REVIEW_ONLY'} for r,neighbors in sorted(hints.items())]
    result = {'schema':SCHEMA,'build_fingerprint':build_fingerprint,'language':audit['language'],
              'inputs':{'are_audit_revision':audit['audit_revision'],
                        'registry_revision':registry['registry_revision']},
              'weds':list(weds.values()),'tilesets':list(tiles.values()),'areas':area_rows,
              'candidate_bindings':sorted(bindings,key=lambda b:(b['subarea_id'],b['resref'])),
              'adjacency_hints':graph_hints,
              'summary':{'areas':len(areas),'wed_refs':len(weds),
                         'wed_parsed':sum(w['metadata'] is not None for w in weds.values()),
                         'tis_refs':len(tiles),'tis_parsed':sum(t['metadata'] is not None for t in tiles.values()),
                         'pvrz_named_refs':len(pages),
                         'pvrz_catalog_listed':sum(catalog.origin(PVRZ,p)!='NOT_LISTED' for p in pages),
                         'visual_references_observed':sum(r['visual_chain_status']=='REFERENCES_OBSERVED' for r in area_rows),
                         'static_distinct_directed_pairs':len(edges),'entrance_statuses':entry_counts,
                         'candidate_bindings':len(bindings),'adjacency_hints':len(graph_hints),
                         'homologated':0,
                         'active_secondary_tile_references':sum(o['active_secondary_tile_ref_count'] for w in weds.values() if w['metadata'] for o in w['metadata']['overlays']),
                         'inactive_secondary_tile_references':sum(o['inactive_secondary_tile_ref_count'] for w in weds.values() if w['metadata'] for o in w['metadata']['overlays']),
                         'door_tile_cells':sum(w['metadata']['door_tile_cells_count'] for w in weds.values() if w['metadata'])}}
    result['dependency_revision'] = _digest(result)
    return result


def write_dependencies(report, directory: Path, *, repo_root=REPO_ROOT):
    _verified(report, SCHEMA,'dependency_revision')
    rev=report['dependency_revision']
    if not re.fullmatch(r'sha256:[a-f0-9]{64}',rev):
        raise GameDataError('invalid revision')
    path=(directory/f'area-dependencies.{rev[7:23]}.json').resolve()
    root=Path(repo_root).resolve()
    if path==root or root in path.parents:
        raise GameDataError('refusing output inside repository')
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8'))!=report:
            raise GameDataError('existing report differs')
        return path
    with path.open('x',encoding='utf-8') as out:
        json.dump(report,out,ensure_ascii=False,indent=2)
        out.write('\n')
    return path

# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.1: read the PVRZ pages and auxiliary maps of selected areas (read-only).

The P2.3b report only names the PVRZ pages a tileset needs. Before an area is bound to the atlas
(CR-2026-043), its pages are read and decompressed to check that each one is a PVR texture at
least as large as the tiles need, and its conventional auxiliary maps (search, height, light,
night light and the MOS minimap) are read to record their format and size. Nothing is corrected
or written to the game; the report stays outside the repository.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

from .area_audit import _digest
from .area_dependencies import (BMP, MOS, PVRZ, SCHEMA as DEPENDENCY_SCHEMA, WED, Catalog,
                                _verified)
from .formats import TIS_TYPE
from .inventory import REPO_ROOT
from .source import ByteSource, GameDataError

SCHEMA = 'infinity-ai.area-pages.v1'
READ_LIMIT = 16 * 1024 * 1024
INFLATED_LIMIT = 64 * 1024 * 1024
PVR3_MAGIC = 0x03525650
PVR_HEADER = 52
# Uncompressed PVR pixel formats used by the EE PVRZ pages: DXT1 (BC1) and DXT5 (BC3).
PVR_FORMATS = {7: ('DXT1', 2), 11: ('DXT5', 1)}   # name, pixels per byte
AUX = (('SR', BMP), ('HT', BMP), ('LM', BMP), ('LN', BMP), ('MOS', MOS))
SEARCH_CELL = (16, 12)


def _inflate(data: bytes, what: str) -> bytes:
    if len(data) < 4:
        raise GameDataError(f'{what}: truncated')
    size = struct.unpack_from('<I', data, 0)[0]
    if not 0 < size <= INFLATED_LIMIT:
        raise GameDataError(f'{what}: unsupported inflated size')
    try:
        raw = zlib.decompressobj().decompress(data[4:], size + 1)
    except zlib.error as exc:
        raise GameDataError(f'{what}: zlib error') from exc
    if len(raw) != size:
        raise GameDataError(f'{what}: inflated size mismatch')
    return raw


def parse_pvrz(data: bytes) -> dict:
    """Width, height and pixel format of a PVRZ page (zlib-wrapped PVR v3)."""
    raw = _inflate(data, 'PVRZ')
    if len(raw) < PVR_HEADER:
        raise GameDataError('PVRZ: short PVR header')
    version, _flags, pixel_format = struct.unpack_from('<IIQ', raw, 0)
    height, width, depth, surfaces, faces, mipmaps, meta = struct.unpack_from('<7I', raw, 24)
    if version != PVR3_MAGIC:
        raise GameDataError('PVRZ: not a PVR v3 texture')
    if not (0 < width <= 8192 and 0 < height <= 8192) or depth != 1 or surfaces != 1 or faces != 1:
        raise GameDataError('PVRZ: unsupported texture shape')
    name, per_byte = PVR_FORMATS.get(pixel_format, (None, None))
    payload = len(raw) - PVR_HEADER - meta
    info = {'width': width, 'height': height, 'pixel_format': name or f'RAW_{pixel_format}',
            'mipmaps': mipmaps, 'inflated_size': len(raw)}
    if name is None:
        raise GameDataError(f'PVRZ: unsupported pixel format {pixel_format}')
    # Block formats round up to 4x4 blocks.
    blocks = ((width + 3) // 4) * ((height + 3) // 4)
    needed = blocks * (8 if name == 'DXT1' else 16)
    if payload < needed:
        raise GameDataError('PVRZ: pixel data shorter than the first surface')
    return info


def parse_bmp(data: bytes) -> dict:
    if len(data) < 30 or data[:2] != b'BM':
        raise GameDataError('BMP: bad header')
    width, height = struct.unpack_from('<ii', data, 18)
    bits = struct.unpack_from('<H', data, 28)[0]
    if width <= 0 or height == 0 or bits not in (1, 4, 8, 16, 24, 32):
        raise GameDataError('BMP: unsupported size or depth')
    return {'width': width, 'height': abs(height), 'bits_per_pixel': bits}


def parse_mos(data: bytes) -> dict:
    head = data[:8]
    if head == b'MOSCV1  ':
        if len(data) < 12:
            raise GameDataError('MOS: truncated MOSC')
        size = struct.unpack_from('<I', data, 8)[0]
        if not 0 < size <= INFLATED_LIMIT:
            raise GameDataError('MOS: unsupported MOSC size')
        try:
            data = zlib.decompress(data[12:])
        except zlib.error as exc:
            raise GameDataError('MOS: zlib error') from exc
        if len(data) != size:
            raise GameDataError('MOS: MOSC size mismatch')
        head, compressed = data[:8], True
    else:
        compressed = False
    if head == b'MOS V1  ' and len(data) >= 12:
        width, height = struct.unpack_from('<HH', data, 8)
        return {'version': 'V1', 'compressed': compressed, 'width': width, 'height': height}
    if head == b'MOS V2  ' and len(data) >= 16:
        width, height = struct.unpack_from('<II', data, 8)
        return {'version': 'V2', 'compressed': compressed, 'width': width, 'height': height}
    raise GameDataError('MOS: unsupported version')


def _read(source: ByteSource, catalog: Catalog, typ: int, refs) -> dict:
    """Bytes of each resource by name, with where they came from; nothing is parsed here."""
    out, pending = {}, []
    for ref in sorted(set(refs)):
        rec = {'resref': ref, 'origin': catalog.origin(typ, ref), 'sha256': None,
               'source_path': None, 'source_size': None, 'data': None, 'error': None}
        out[ref] = rec
        if rec['origin'] == 'NOT_LISTED':
            continue
        loc = catalog.locate(typ, ref)
        if loc is None:
            rec['error'] = 'cannot locate resource'
            continue
        path, off, n, _info = loc
        rec.update(source_path=path, source_size=n)
        if not 0 < n <= READ_LIMIT:
            rec['error'] = 'read limit'
            continue
        pending.append((rec, (path, off, n)))
    for start in range(0, len(pending), 24):
        batch = pending[start:start + 24]
        blobs = source.read_many([req for _, req in batch])
        if len(blobs) != len(batch):
            raise GameDataError('short batch response')
        for (rec, req), blob in zip(batch, blobs):
            if len(blob) != req[2]:
                raise GameDataError('short read')
            rec['data'] = blob
            rec['sha256'] = hashlib.sha256(blob).hexdigest()
    return out


def _area_size(wed: dict | None) -> tuple[int, int] | None:
    if not wed or not wed.get('metadata'):
        return None
    base = wed['metadata']['overlays'][0]
    if not base['width_tiles'] or not base['height_tiles']:
        return None
    return base['width_tiles'] * 64, base['height_tiles'] * 64


def validate_area_pages(source: ByteSource, dependencies: dict, resrefs, *,
                        build_fingerprint: str) -> dict:
    _verified(dependencies, DEPENDENCY_SCHEMA, 'dependency_revision')
    if (not re.fullmatch(r'sha256:[a-f0-9]{64}', build_fingerprint)
            or dependencies['build_fingerprint'] != build_fingerprint):
        raise GameDataError('dependency report is from another build')
    wanted = sorted({r.upper() for r in resrefs})
    if not wanted or any(not re.fullmatch(r'[A-Z0-9_#-]{1,8}', r) for r in wanted):
        raise GameDataError('invalid area list')
    areas = {a['resref']: a for a in dependencies['areas']}
    weds = {w['resref']: dict(w) for w in dependencies['weds']}
    tiles = {t['resref']: dict(t) for t in dependencies['tilesets']}
    missing = [r for r in wanted if r not in areas]
    if missing:
        raise GameDataError('areas not in the dependency report: ' + ', '.join(missing))

    catalog = Catalog(source)
    # The P2.3b report read only the WED each ARE names. A day/night area also draws its night
    # WED (<wed>N) and that WED's tilesets; read them here, with the same parsers.
    night = sorted({areas[r]['wed_resref'] + 'N' for r in wanted
                    if areas[r]['wed_resref'] and len(areas[r]['wed_resref']) < 8
                    and areas[r]['conventional_map_candidates'].get('NIGHT_WED')
                    in ('KEY_BIF', 'OVERRIDE')} - set(weds))
    night_weds = catalog.read_selected(WED, night) if night else {}
    weds.update(night_weds)
    night_tis = sorted({o['tis_resref'] for w in night_weds.values() if w['metadata']
                        for o in w['metadata']['overlays']
                        if o['tis_resref'] and o['width_tiles'] and o['height_tiles']} - set(tiles))
    tiles.update(catalog.read_selected(TIS_TYPE, night_tis) if night_tis else {})

    plan = {}
    page_need: dict[str, list[int]] = {}
    aux_refs = {BMP: set(), MOS: set()}
    for ref in wanted:
        row = areas[ref]
        wr = row['wed_resref']
        wed_names = [wr] if wr else []
        if wr and row['conventional_map_candidates'].get('NIGHT_WED') in ('KEY_BIF', 'OVERRIDE'):
            wed_names.append(wr + 'N')
        tis_names = sorted({o['tis_resref'] for w in wed_names
                            if weds.get(w) and weds[w]['metadata']
                            for o in weds[w]['metadata']['overlays']
                            if o['tis_resref'] and o['width_tiles'] and o['height_tiles']})
        pages = []
        for t in tis_names:
            meta = tiles.get(t, {}).get('metadata')
            for p in (meta or {}).get('pages', []):
                if p['resref']:
                    pages.append(p['resref'])
                    need = page_need.setdefault(p['resref'], [0, 0])
                    need[0] = max(need[0], p['required_width'])
                    need[1] = max(need[1], p['required_height'])
        aux = {}
        for suffix, typ in AUX:
            name = wr if suffix == 'MOS' else (wr + suffix if wr and len(wr + suffix) <= 8 else None)
            aux[suffix] = name
            if name:
                aux_refs[typ].add(name)
        unread = [w for w in wed_names if not (weds.get(w) or {}).get('metadata')]
        unread += [t for t in tis_names if not (tiles.get(t) or {}).get('metadata')]
        # Same bounds as P2.3b, now also for the night WEDs: a tile index past the tileset.
        out_of_range = False
        for w in wed_names:
            for o in ((weds.get(w) or {}).get('metadata') or {}).get('overlays', []):
                tm = (tiles.get(o['tis_resref']) or {}).get('metadata') if o['tis_resref'] else None
                if tm and o['width_tiles'] and o['height_tiles'] and max(
                        o['max_primary_tile'], o['max_active_secondary_tile']) >= tm['tile_count']:
                    out_of_range = True
        plan[ref] = {'weds': wed_names, 'tilesets': tis_names, 'pages': sorted(set(pages)),
                     'aux': aux, 'size': _area_size(weds.get(wr)), 'unread': unread,
                     'out_of_range': out_of_range}

    page_bytes = _read(source, catalog, PVRZ, page_need)
    aux_bytes = {BMP: _read(source, catalog, BMP, aux_refs[BMP]),
                 MOS: _read(source, catalog, MOS, aux_refs[MOS])}

    page_rows = {}
    for name, rec in sorted(page_bytes.items()):
        need_w, need_h = page_need[name]
        row = {'resref': name, 'origin': rec['origin'], 'sha256': rec['sha256'],
               'source_path': rec['source_path'], 'required_width': need_w,
               'required_height': need_h, 'texture': None,
               'status': 'PAGE_NOT_LISTED' if rec['origin'] == 'NOT_LISTED' else 'PAGE_NOT_READ',
               'error': rec['error']}
        if rec['data'] is not None:
            try:
                tex = parse_pvrz(rec['data'])
                row['texture'] = tex
                row['status'] = ('PAGE_OK' if tex['width'] >= need_w and tex['height'] >= need_h
                                 else 'PAGE_SMALLER_THAN_TILES')
            except GameDataError as exc:
                row.update(status='PAGE_INVALID', error=str(exc))
        page_rows[name] = row

    def aux_row(suffix, name, size):
        typ = MOS if suffix == 'MOS' else BMP
        rec = aux_bytes[typ].get(name) if name else None
        row = {'kind': suffix, 'resref': name, 'origin': rec['origin'] if rec else 'UNKNOWN_NAME',
               'sha256': rec['sha256'] if rec else None, 'format': None, 'status': 'NOT_LISTED',
               'error': rec['error'] if rec else None}
        if not rec or rec['data'] is None:
            if rec and rec['origin'] != 'NOT_LISTED':
                row['status'] = 'NOT_READ'
            return row
        try:
            fmt = parse_mos(rec['data']) if typ == MOS else parse_bmp(rec['data'])
            row['format'] = fmt
            row['status'] = 'READ'
            if suffix == 'SR' and size:
                expected = (-(-size[0] // SEARCH_CELL[0]), -(-size[1] // SEARCH_CELL[1]))
                row['expected_size'] = list(expected)
                row['status'] = ('SEARCH_MAP_MATCHES_AREA'
                                 if (fmt['width'], fmt['height']) == expected
                                 else 'SEARCH_MAP_SIZE_DIFFERS')
        except GameDataError as exc:
            row.update(status='INVALID', error=str(exc))
        return row

    area_rows = []
    for ref in wanted:
        p = plan[ref]
        pages = [page_rows[n] for n in p['pages']]
        aux = [aux_row(s, p['aux'][s], p['size']) for s, _ in AUX]
        issues = sorted({r['status'] for r in pages if r['status'] != 'PAGE_OK'}
                        | {f"{a['kind']}_{a['status']}" for a in aux
                           if a['status'] in ('NOT_READ', 'INVALID', 'SEARCH_MAP_SIZE_DIFFERS')}
                        | ({'SR_NOT_LISTED'} if aux[0]['status'] == 'NOT_LISTED' else set())
                        | ({'TILE_INDEX_OUT_OF_RANGE'} if p['out_of_range'] else set())
                        | ({'WED_OR_TIS_NOT_PARSED'} if p['unread'] else set()))
        area_rows.append({'resref': ref, 'area_size': list(p['size']) if p['size'] else None,
                          'weds': p['weds'], 'tilesets': p['tilesets'],
                          'pages': p['pages'], 'pages_ok': sum(r['status'] == 'PAGE_OK' for r in pages),
                          'auxiliary_maps': aux, 'issues': issues,
                          'status': 'PAGES_AND_MAPS_READ' if not issues else 'REVIEW_REQUIRED'})

    report = {'schema': SCHEMA, 'build_fingerprint': build_fingerprint,
              'language': dependencies['language'],
              'inputs': {'dependency_revision': dependencies['dependency_revision']},
              'night_resources': [{'type': 'WED' if typ == WED else 'TIS', 'resref': r['resref'],
                                   'origin': r['origin'], 'status': r['status'],
                                   'sha256': r['sha256'], 'error': r['error']}
                                  for typ, group in ((WED, night_weds),
                                                     (TIS_TYPE, {t: tiles[t] for t in night_tis}))
                                  for r in group.values()],
              'pages': list(page_rows.values()), 'areas': area_rows,
              'summary': {'areas': len(area_rows),
                          'areas_read_clean': sum(a['status'] == 'PAGES_AND_MAPS_READ' for a in area_rows),
                          'pages': len(page_rows),
                          'pages_ok': sum(r['status'] == 'PAGE_OK' for r in page_rows.values()),
                          'pages_by_status': _count(r['status'] for r in page_rows.values()),
                          'auxiliary_by_status': _count(a['status'] for r in area_rows
                                                        for a in r['auxiliary_maps']),
                          'homologated': 0}}
    report['pages_revision'] = _digest(report)
    return report


def _count(values) -> dict:
    out: dict[str, int] = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items()))


def write_area_pages(report: dict, directory: Path, *, repo_root=REPO_ROOT) -> Path:
    _verified(report, SCHEMA, 'pages_revision')
    rev = report['pages_revision']
    path = (directory / f'area-pages.{rev[7:23]}.json').resolve()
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

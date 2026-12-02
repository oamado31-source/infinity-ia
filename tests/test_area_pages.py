# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.1: PVRZ pages and auxiliary maps of selected areas, read-only."""
import copy
import struct
import zlib

from test_gamedata import FakeInstall
from test_area_resource_audit import FP
from infinity_ai.areas.wed import build_wed
from infinity_ai.gamedata.area_audit import _digest
from infinity_ai.gamedata.area_pages import (
    parse_bmp, parse_mos, parse_pvrz, validate_area_pages, write_area_pages,
)
from infinity_ai.gamedata.source import GameDataError


def pvrz(width, height, fmt=7, short=False):
    blocks = ((width + 3) // 4) * ((height + 3) // 4)
    payload = b'\0' * (blocks * (8 if fmt == 7 else 16) - (1 if short else 0))
    # PVR v3: version, flags, pixel format (u64), colour space, channel type, height, width,
    # depth, surfaces, faces, mipmaps, metadata size: 52 bytes.
    raw = struct.pack('<IIQII7I', 0x03525650, 0, fmt, 0, 0, height, width, 1, 1, 1, 1, 0) + payload
    return struct.pack('<I', len(raw)) + zlib.compress(raw)


def bmp(width, height, bits):
    return b'BM' + struct.pack('<IHHI', 54, 0, 0, 54) + struct.pack(
        '<IiiHHIIiiII', 40, width, height, 1, bits, 0, 0, 0, 0, 0, 0)


def mos(width, height):
    return b'MOS V1  ' + struct.pack('<HH', width, height) + b'\0' * 12


def dependency_report():
    overlay = {'index': 0, 'width_tiles': 1, 'height_tiles': 1, 'tis_resref': 'AR0300',
               'max_primary_tile': 0, 'max_active_secondary_tile': -1}
    empty = {'index': 1, 'width_tiles': 0, 'height_tiles': 0, 'tis_resref': '',
             'max_primary_tile': -1, 'max_active_secondary_tile': -1}
    doc = {'schema': 'infinity-ai.area-dependencies.v2', 'build_fingerprint': FP,
           'language': 'pt_BR', 'inputs': {},
           'weds': [{'resref': 'AR0300', 'status': 'SELECTED_FIELDS_PARSED',
                     'metadata': {'overlays': [overlay, empty]}}],
           'tilesets': [{'resref': 'AR0300', 'status': 'SELECTED_FIELDS_PARSED',
                         'metadata': {'tile_count': 1, 'pages': [
                             {'page': 0, 'resref': 'A030000', 'required_width': 64,
                              'required_height': 64}]}}],
           'areas': [{'resref': 'AR0300', 'wed_resref': 'AR0300',
                      'conventional_map_candidates': {'NIGHT_WED': 'OVERRIDE'}}]}
    doc['dependency_revision'] = _digest(doc)
    return doc


class AreaPagesTests(FakeInstall):
    def setUp(self):
        super().setUp()
        o = self.root / 'override'
        (o / 'AR0300N.WED').write_bytes(build_wed('AR0300N', 1, 1, []))
        (o / 'AR0300N.TIS').write_bytes(
            b'TIS V1  ' + struct.pack('<4I', 1, 12, 24, 64) + struct.pack('<3I', 0, 0, 0))
        (o / 'A030000.PVRZ').write_bytes(pvrz(64, 64))
        (o / 'A0300N00.PVRZ').write_bytes(pvrz(64, 64, fmt=11))
        (o / 'AR0300SR.BMP').write_bytes(bmp(4, 6, 4))
        for suffix, bits in (('HT', 4), ('LM', 8), ('LN', 8)):
            (o / f'AR0300{suffix}.BMP').write_bytes(bmp(4, 6, bits))
        (o / 'AR0300.MOS').write_bytes(mos(10, 10))

    def run_pages(self, doc=None):
        return validate_area_pages(self.source, doc or dependency_report(), ['ar0300'],
                                   build_fingerprint=FP)

    def test_a_clean_area_and_its_night_version(self):
        report = self.run_pages()
        area = report['areas'][0]
        self.assertEqual(area['status'], 'PAGES_AND_MAPS_READ')
        self.assertEqual(area['weds'], ['AR0300', 'AR0300N'])
        self.assertEqual(area['pages'], ['A030000', 'A0300N00'])
        self.assertEqual(report['summary']['pages_ok'], 2)
        self.assertEqual({r['resref'] for r in report['night_resources']}, {'AR0300N'})
        search = area['auxiliary_maps'][0]
        self.assertEqual((search['kind'], search['status']), ('SR', 'SEARCH_MAP_MATCHES_AREA'))
        self.assertEqual(report['summary']['homologated'], 0)
        self.assertEqual(report, self.run_pages())                  # deterministic
        self.assertEqual(write_area_pages(report, self.root), write_area_pages(report, self.root))

    def test_problems_are_named_not_corrected(self):
        o = self.root / 'override'
        (o / 'A030000.PVRZ').write_bytes(pvrz(32, 32))
        self.assertIn('PAGE_SMALLER_THAN_TILES', self.run_pages()['areas'][0]['issues'])
        (o / 'A030000.PVRZ').write_bytes(pvrz(64, 64, short=True))
        self.assertIn('PAGE_INVALID', self.run_pages()['areas'][0]['issues'])
        (o / 'A030000.PVRZ').write_bytes(pvrz(64, 64))
        (o / 'AR0300SR.BMP').write_bytes(bmp(5, 6, 4))
        self.assertIn('SR_SEARCH_MAP_SIZE_DIFFERS', self.run_pages()['areas'][0]['issues'])
        (o / 'AR0300SR.BMP').unlink()
        area = self.run_pages()['areas'][0]
        self.assertIn('SR_NOT_LISTED', area['issues'])
        self.assertEqual(area['status'], 'REVIEW_REQUIRED')
        (o / 'AR0300SR.BMP').write_bytes(bmp(4, 6, 4))
        (o / 'A0300N00.PVRZ').unlink()
        self.assertIn('PAGE_NOT_LISTED', self.run_pages()['areas'][0]['issues'])

    def test_inputs_are_checked(self):
        with self.assertRaises(GameDataError):
            validate_area_pages(self.source, dependency_report(), ['AR0300'],
                                build_fingerprint='sha256:' + '0' * 64)
        with self.assertRaises(GameDataError):
            validate_area_pages(self.source, dependency_report(), ['AR0400'],
                                build_fingerprint=FP)
        tampered = copy.deepcopy(dependency_report())
        tampered['areas'][0]['wed_resref'] = 'AR0400'
        with self.assertRaises(GameDataError):
            self.run_pages(tampered)
        report = self.run_pages()
        with self.assertRaises(GameDataError):
            write_area_pages(report, self.root, repo_root=self.root)

    def test_formats(self):
        self.assertEqual(parse_pvrz(pvrz(64, 32))['pixel_format'], 'DXT1')
        with self.assertRaises(GameDataError):
            parse_pvrz(pvrz(64, 64, fmt=3))
        with self.assertRaises(GameDataError):
            parse_pvrz(b'\x10\0\0\0not zlib')
        self.assertEqual(parse_bmp(bmp(4, -6, 8))['height'], 6)
        with self.assertRaises(GameDataError):
            parse_bmp(b'XX' + bmp(4, 6, 8)[2:])
        v1 = mos(10, 20)
        self.assertEqual(parse_mos(v1)['height'], 20)
        mosc = b'MOSCV1  ' + struct.pack('<I', len(v1)) + zlib.compress(v1)
        self.assertTrue(parse_mos(mosc)['compressed'])
        self.assertEqual(parse_mos(b'MOS V2  ' + struct.pack('<II', 7, 9))['version'], 'V2')
        with self.assertRaises(GameDataError):
            parse_mos(b'MOS V9  ' + b'\0' * 8)

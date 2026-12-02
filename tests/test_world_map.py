# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2r (ADR-0156): the world map manifest is checked against the canon, and only a
region with a region map and a homologated area is coloured."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.gamedata.area_audit import _digest  # noqa: E402
from infinity_ai.geography.world_map import (  # noqa: E402
    WorldMapError, build_world_view, check_world_map,
)

MANIFEST = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'mapa-mundi.v1.json'
SCHEMA = ROOT / 'src' / 'infinity_ai' / 'geography' / 'schemas' / 'world-map.v1.schema.json'


def state(*localities):
    doc = {'schema': 'infinity-ai.atlas-state.v2', 'localities': [
        {'locality_id': loc, 'region_id': region, 'atlas_status': status}
        for loc, region, status in localities]}
    doc['state_revision'] = _digest(doc)
    return doc


class WorldMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = load_partition(1369)
        cls.doc = json.loads(MANIFEST.read_text(encoding='utf-8'))

    def edited(self, change):
        doc = copy.deepcopy(self.doc)
        change(doc)
        return check_world_map(doc, self.pack)

    def place(self, doc, pid):
        return next(p for p in doc['places'] if p['id'] == pid)

    def test_the_shipped_manifest_is_valid(self):
        self.assertEqual(check_world_map(self.doc, self.pack), [])
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest('jsonschema not installed')
        schema = json.loads(SCHEMA.read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(self.doc)

    def test_the_first_slice_of_d6(self):
        ids = {r['id'] for r in self.doc['regions']}
        self.assertEqual(ids, {'region:amn', 'region:tethyr', 'region:sword-coast',
                               'region:the-north', 'region:cormyr'})
        amn = next(r for r in self.doc['regions'] if r['id'] == 'region:amn')
        self.assertEqual(amn['area_maps'], [{'game': 'BG2EE', 'worldmap': 'WORLDMAP'}])
        # every position is schematic and carries evidence
        for p in self.doc['places']:
            self.assertEqual(p['position']['precision'], 'SCHEMATIC')
            self.assertTrue(p['evidence'])

    def test_grey_until_a_homologated_area_exists(self):
        view = build_world_view(self.doc, self.pack)
        self.assertEqual({r['status'] for r in view['regions']}, {'PLANNED'})
        self.assertFalse(any(p['coloured'] for p in view['places']))
        athkatla = state(('region:athkatla', 'region:amn', 'PARTIAL'))
        view = build_world_view(self.doc, self.pack, athkatla)
        status = {r['id']: r['status'] for r in view['regions']}
        self.assertEqual(status['region:amn'], 'PARTIAL')
        self.assertEqual(status['region:tethyr'], 'PLANNED')      # region map, nothing homologated
        self.assertEqual(status['region:cormyr'], 'PLANNED')      # nothing developed: grey
        self.assertTrue(self.place(view, 'region:crimmor')['coloured'])
        roads = {r['id']: r['coloured'] for r in view['roads']}
        self.assertEqual(roads, {'road:coast-way': False, 'road:gem-road': True})
        full = build_world_view(self.doc, self.pack, state(('region:athkatla', 'region:amn', 'ACTIVE')))
        self.assertEqual(next(r for r in full['regions'] if r['id'] == 'region:amn')['status'], 'ACTIVE')

    def test_a_region_without_a_region_map_stays_grey(self):
        view = build_world_view(self.doc, self.pack,
                                state(('region:suzail', 'region:cormyr', 'ACTIVE')))
        cormyr = next(r for r in view['regions'] if r['id'] == 'region:cormyr')
        self.assertEqual((cormyr['status'], cormyr['coloured']), ('PLANNED', False))

    def test_each_problem_is_named(self):
        cases = {
            'contradicts SOUTH_OF': lambda d: self.place(d, 'region:beregost')['position'].update(y=300),
            'is not a source of': lambda d: self.place(d, 'region:murann')['evidence'][0].update(
                source_id='volos-guide-to-cormyr'),
            'not in the canon pack': lambda d: d['places'].append(dict(
                self.place(d, 'region:murann'), id='place:caverna-inventada')),
            'the canon does not place it': lambda d: self.place(d, 'place:candlekeep').update(
                region_id='region:amn'),
            'position outside the frame': lambda d: self.place(d, 'region:murann')['position'].update(
                x=5000),
            'precision must be SCHEMATIC': lambda d: self.place(d, 'region:murann')['position'].update(
                precision='EXACT'),
            'unknown kind': lambda d: self.place(d, 'region:murann').update(kind='CAVE'),
            'at least two places': lambda d: d['roads'][0].update(through=['region:beregost']),
            'ON_ROAD needs a road': lambda d: self.place(d, 'region:keczulla')['evidence'][1].update(
                target='region:esmeltaran'),
            'needs at least one piece of evidence': lambda d: self.place(
                d, 'region:murann').update(evidence=[]),
            'invalid region map': lambda d: d['regions'][2]['area_maps'].append(
                {'game': 'IWD', 'worldmap': 'X'}),
        }
        for needle, change in cases.items():
            with self.subTest(needle=needle):
                problems = self.edited(change)
                self.assertTrue(any(needle in p for p in problems), problems)

    def test_a_bad_manifest_or_state_never_builds_a_view(self):
        bad = copy.deepcopy(self.doc)
        bad['frame']['projection'] = 'MERCATOR'
        with self.assertRaises(WorldMapError):
            build_world_view(bad, self.pack)
        forged = state(('region:athkatla', 'region:amn', 'PARTIAL'))
        forged['localities'][0]['atlas_status'] = 'ACTIVE'
        with self.assertRaises(WorldMapError):
            build_world_view(self.doc, self.pack, forged)


if __name__ == '__main__':
    unittest.main()

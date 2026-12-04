# SPDX-License-Identifier: Apache-2.0
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.gamedata.inventory import INVENTORY_SCHEMA, WORLD_MAPS_SCHEMA  # noqa: E402
from infinity_ai.geography.registry import (  # noqa: E402
    RegistryError, build_registry, write_registry,
)

PACK = load_partition(1369)
FINGERPRINT = 'sha256:' + 'ab' * 32


def fixtures():
    # All game-like values in this fixture are synthetic, except canonical reference AR0300.
    inv = {'schema': INVENTORY_SCHEMA, 'build_fingerprint': FINGERPRINT,
           'language': 'pt_BR', 'areas': [
               {'resref': 'AR0300', 'on_worldmap': True},
               {'resref': 'ZZTEST01', 'on_worldmap': False},
           ]}
    wmp = {'schema': WORLD_MAPS_SCHEMA, 'build_fingerprint': FINGERPRINT,
           'language': 'pt_BR', 'summary': {
               'resource_count': 1, 'parsed_resource_count': 1, 'map_count': 1,
               'area_count': 1, 'link_count': 0,
           }, 'resources': [{
               'resource_resref': 'ZZMAP', 'status': 'PARSED', 'sha256': '12' * 32,
               'maps': [{'number': 0, 'width': 200, 'height': 100, 'links': [],
                         'areas': [{'resref': 'AR0300', 'x': 17, 'y': 24}]}],
           }]}
    return inv, wmp


class RegistryTests(unittest.TestCase):
    def test_projection_preserves_canon_and_never_promotes_inventory(self):
        inv, wmp = fixtures()
        report = build_registry(PACK, inv, wmp)
        nodes = {n['canonical_id']: n for n in report['nodes']}
        self.assertEqual(nodes['region:faerun']['role'], 'WORLD')
        self.assertEqual(nodes['place:docks']['parent_id'], 'region:athkatla')
        self.assertIsNone(nodes['place:docks']['atlas_position'])
        self.assertFalse(any(n['playable'] for n in nodes.values()))
        self.assertFalse(report['bindings'])
        candidates = {n['resref']: n for n in report['candidates']}
        row = candidates['AR0300']
        self.assertIn('place:docks', row['canon_candidate_ids'])
        self.assertIn('region:amn', row['canon_candidate_ids'])
        self.assertEqual(row['are_presence'], 'UNKNOWN')
        self.assertIsNone(row['subarea_id'])
        self.assertEqual(row['wmp_observations'][0]['coordinate_space'], 'WMP_IMAGE_PIXELS')
        self.assertFalse(candidates['ZZTEST01']['homologated'])
        self.assertEqual(report, build_registry(PACK, inv, wmp))

    def test_mismatched_build_or_language(self):
        inv, wmp = fixtures()
        for key, value in [('build_fingerprint', 'sha256:' + 'cd' * 32),
                           ('language', 'en_US')]:
            altered = dict(wmp, **{key: value})
            with self.assertRaises(RegistryError):
                build_registry(PACK, inv, altered)

    def test_reject_duplicate_or_inconsistent_records(self):
        inv, wmp = fixtures()
        invalid = copy.deepcopy(inv)
        invalid['areas'].append(invalid['areas'][0])
        with self.assertRaises(RegistryError):
            build_registry(PACK, invalid, wmp)
        invalid = copy.deepcopy(wmp)
        invalid['resources'][0]['maps'][0]['areas'][0]['x'] = -1
        with self.assertRaises(RegistryError):
            build_registry(PACK, inv, invalid)
        # P5.1 (EET): past the header's size is a real position on a taller image; a negative one
        # stored unsigned is an area hidden off the map
        taller = copy.deepcopy(wmp)
        taller['resources'][0]['maps'][0]['areas'][0]['x'] = 200
        obs = [o for c in build_registry(PACK, inv, taller)['candidates'] for o in c['wmp_observations']]
        self.assertIn((200, False, False), [(o['x'], o['in_declared_bounds'], o['off_map']) for o in obs])
        hidden = copy.deepcopy(wmp)
        hidden['resources'][0]['maps'][0]['areas'][0]['x'] = 2 ** 32 - 20
        obs = [o for c in build_registry(PACK, inv, hidden)['candidates'] for o in c['wmp_observations']]
        self.assertIn((None, True), [(o['x'], o['off_map']) for o in obs])
        invalid = copy.deepcopy(wmp)
        invalid['summary']['area_count'] = 99
        with self.assertRaises(RegistryError):
            build_registry(PACK, inv, invalid)
        invalid = copy.deepcopy(inv)
        invalid['areas'][0]['on_worldmap'] = False
        with self.assertRaises(RegistryError):
            build_registry(PACK, invalid, wmp)

    def test_private_output_exclusive_and_schema(self):
        from jsonschema import Draft202012Validator
        report = build_registry(PACK, *fixtures())
        schema = json.loads((ROOT / 'src/infinity_ai/geography/schemas/registry.v1.schema.json')
                            .read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(report)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / 'atlas-registry.synthetic.json'
            write_registry(report, out)
            self.assertEqual(json.loads(out.read_text(encoding='utf-8')), report)
            with self.assertRaises(FileExistsError):
                write_registry(report, out)
            with self.assertRaises(RegistryError):
                write_registry(report, ROOT / 'atlas-registry.synthetic.json')


if __name__ == '__main__':
    unittest.main()

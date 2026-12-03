# SPDX-License-Identifier: Apache-2.0
import copy
import json
import unittest
from dataclasses import replace

from test_geographic_registry import ROOT, PACK, fixtures
from infinity_ai.geography.registry import RegistryError, build_registry, _digest
from infinity_ai.geography.hierarchy import apply_hierarchy, merge_curations


PILOT = ROOT / 'knowledge/geography/1369-DR/athkatla-pilot.v1.json'
SCHEMAS = ROOT / 'src/infinity_ai/geography/schemas'


class HierarchyTests(unittest.TestCase):
    def setUp(self):
        self.base = build_registry(PACK, *fixtures())
        self.pilot = json.loads(PILOT.read_text(encoding='utf-8'))

    def build(self, pilot=None):
        return apply_hierarchy(PACK, self.base, self.pilot if pilot is None else pilot)

    def test_pilot_preserves_canon_and_separates_candidates(self):
        before = copy.deepcopy(self.base)
        report = self.build()
        self.assertEqual(self.base, before)
        nodes = {n['canonical_id']: n for n in report['nodes']}
        self.assertEqual(nodes['region:athkatla']['canonical_kind'], 'REGION')
        self.assertEqual(nodes['region:athkatla']['role'], 'LOCALITY')
        copper = nodes['place:copper-coronet']
        self.assertEqual(copper['parent_id'], 'region:athkatla')
        self.assertEqual(copper['geographic_parent_id'], 'place:slums')
        self.assertEqual(report['summary']['curated_nodes'], 11)
        self.assertEqual(report['summary']['declared_subareas'], 9)
        self.assertEqual(report['summary']['listed_subarea_candidates'], 1)
        self.assertEqual(report['summary']['homologated_subareas'], 0)
        self.assertEqual(report['bindings'], [])
        self.assertTrue(all(not n['playable'] for n in report['subareas']))
        self.assertTrue(all(n['subarea_id'] is None for n in report['candidates']))
        self.assertEqual(report, self.build())
        self.assertNotEqual(report['registry_revision'], self.base['registry_revision'])
        self.assertEqual(report['inputs']['base_registry_revision'], self.base['registry_revision'])

    def test_amn_manifest_extends_the_pilot(self):
        # SPEC-015 P4.5: Athkatla's nine plus Trademeet, Arnise Hold, Umar and Windspear Hills
        amn = json.loads((ROOT / 'knowledge/geography/1369-DR/amn.v1.json').read_text(encoding='utf-8'))
        report = self.build(amn)
        self.assertEqual(report['summary']['curated_nodes'], 15)
        self.assertEqual(report['summary']['declared_subareas'], 13)
        pilot_ids = {s['id'] for s in self.pilot['subareas']}
        amn_ids = {s['id'] for s in amn['subareas']}
        self.assertLessEqual(pilot_ids, amn_ids)                 # the pilot is kept as it is
        nodes = {n['canonical_id']: n for n in report['nodes']}
        for cid in ('region:trademeet', 'place:arnise-hold', 'region:umar-hills',
                    'region:windspear-hills'):
            self.assertEqual((nodes[cid]['role'], nodes[cid]['geographic_parent_id']),
                             ('LOCALITY', 'region:amn'))

    def test_amn_and_tethyr_are_read_together(self):
        # SPEC-015 P6.2: one manifest per region, merged for the registry
        geo = ROOT / 'knowledge/geography/1369-DR'
        amn = json.loads((geo / 'amn.v1.json').read_text(encoding='utf-8'))
        tethyr = json.loads((geo / 'tethyr.v1.json').read_text(encoding='utf-8'))
        merged = merge_curations([amn, tethyr])
        self.assertEqual(merged['curation_id'], 'amn-tethyr')
        report = self.build(merged)
        self.assertEqual(report['summary']['declared_subareas'], 14)
        nodes = {n['canonical_id']: n for n in report['nodes']}
        self.assertEqual((nodes['region:marching-mountains']['role'],
                          nodes['region:marching-mountains']['geographic_parent_id']),
                         ('LOCALITY', 'region:tethyr'))
        self.assertIs(merge_curations([amn]), amn)
        clash = copy.deepcopy(tethyr)
        clash['subareas'][0]['candidate_resrefs'] = ['AR2000']   # already Trademeet's
        with self.assertRaises(RegistryError):
            merge_curations([amn, clash])
        other = copy.deepcopy(tethyr)
        other['roles'][0]['geographic_parent_id'] = 'region:amn'
        other['roles'].append(copy.deepcopy(amn['roles'][0]))
        other['roles'][-1]['evidence'] = []
        with self.assertRaises(RegistryError):
            merge_curations([amn, other])

    def test_schemas(self):
        from jsonschema import Draft202012Validator
        for name, document in [('curation.v1.schema.json', self.pilot),
                               ('registry.v2.schema.json', self.build())]:
            schema = json.loads((SCHEMAS / name).read_text(encoding='utf-8'))
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema).validate(document)

    def test_bad_curation_rejected(self):
        for key, value in [('year_dr', 1372), ('schema', 'invalid')]:
            with self.subTest(key=key), self.assertRaises(RegistryError):
                self.build(dict(self.pilot, **{key: value}))
        for field, value in [('id', 'subarea:duplicate'), ('kind', 'UNKNOWN'),
                             ('parent_id', 'region:faerun'),
                             ('candidate_resrefs', ['ZZTEST01'])]:
            bad = copy.deepcopy(self.pilot)
            if field == 'id':
                bad['subareas'][1]['id'] = value
            bad['subareas'][0][field] = value
            with self.subTest(field=field), self.assertRaises(RegistryError):
                self.build(bad)

    def test_wrong_parent_evidence_and_duplicate_resref(self):
        bad = copy.deepcopy(self.pilot)
        copper = next(r for r in bad['roles'] if r['canonical_id'] == 'place:copper-coronet')
        copper['geographic_parent_id'] = 'region:amn'
        with self.assertRaises(RegistryError):
            self.build(bad)
        bad = copy.deepcopy(self.pilot)
        copper = next(r for r in bad['roles'] if r['canonical_id'] == 'place:copper-coronet')
        copper['evidence'] = copper['evidence'][:1]
        with self.assertRaises(RegistryError):
            self.build(bad)
        bad = copy.deepcopy(self.pilot)
        duplicate = copy.deepcopy(bad['subareas'][0])
        duplicate['id'] = 'subarea:athkatla-duplicate'
        bad['subareas'].append(duplicate)
        with self.assertRaises(RegistryError):
            self.build(bad)

    def test_invalid_source_and_base_revision(self):
        bad = copy.deepcopy(self.pilot)
        bad['roles'][0]['evidence'][0]['source_id'] = 'not-a-source'
        with self.assertRaises(RegistryError):
            self.build(bad)
        bad_base = copy.deepcopy(self.base)
        bad_base['summary']['canon_nodes'] += 1
        with self.assertRaises(RegistryError):
            apply_hierarchy(PACK, bad_base, self.pilot)
        with self.assertRaises(RegistryError):
            apply_hierarchy(replace(PACK, revision='sha256:' + 'ab'*32),
                            self.base, self.pilot)


if __name__ == '__main__':
    unittest.main()

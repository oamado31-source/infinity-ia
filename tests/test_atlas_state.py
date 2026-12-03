# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2: the technical atlas state rolls subareas up to localities and regions."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.area_audit import _digest  # noqa: E402
from infinity_ai.gamedata.source import GameDataError  # noqa: E402
from infinity_ai.geography import atlas_state  # noqa: E402
from infinity_ai.geography.atlas_state import derive_state, write_state  # noqa: E402

FP = 'sha256:' + 'b' * 64


def signed(doc, key):
    doc = copy.deepcopy(doc)
    doc.pop(key, None)
    doc[key] = _digest(doc)
    return doc


def build(subareas=('docks', 'slums')):
    registry = signed({
        'schema': 'infinity-ai.geographic-registry.v2', 'build_fingerprint': FP, 'language': 'pt_BR',
        'nodes': [{'canonical_id': 'region:amn', 'role': 'REGION', 'parent_id': 'region:faerun'},
                  {'canonical_id': 'region:athkatla', 'role': 'LOCALITY', 'parent_id': 'region:amn'},
                  {'canonical_id': 'place:docks', 'role': 'DISTRICT', 'parent_id': 'region:athkatla'},
                  {'canonical_id': 'place:slums', 'role': 'DISTRICT', 'parent_id': 'region:athkatla'}],
        'subareas': [{'id': f'subarea:{s}', 'parent_id': f'place:{s}'} for s in subareas]},
        'registry_revision')
    resrefs = {'docks': 'AR0300', 'slums': 'AR0400'}
    bindings = signed({
        'schema': 'infinity-ai.atlas-bindings.v1', 'build_fingerprint': FP,
        'inputs': {'registry_revision': registry['registry_revision']},
        'bindings': [{'subarea_id': f'subarea:{s}', 'resref': resrefs[s], 'binding_status': 'BOUND'}
                     for s in subareas]}, 'bindings_revision')
    return bindings, registry


def homologations(*pairs, fp=FP):
    return {'schema': 'infinity-ai.atlas-homologations.v1', 'homologations': [
        {'subarea_id': s, 'resref': r, 'build_fingerprint': fp, 'evidence': 'S2s'} for s, r in pairs]}


class StateTests(unittest.TestCase):
    def test_locality_rolls_up_from_its_districts_and_names_its_region(self):
        state = derive_state(*build())
        self.assertEqual([(r['locality_id'], r['region_id'], r['atlas_status'])
                          for r in state['localities']],
                         [('region:athkatla', 'region:amn', 'PLANNED')])
        partial = derive_state(*build(), homologations=homologations(('subarea:docks', 'AR0300')))
        self.assertEqual(partial['localities'][0]['atlas_status'], 'PARTIAL')
        full = derive_state(*build(), homologations=homologations(
            ('subarea:docks', 'AR0300'), ('subarea:slums', 'AR0400')))
        self.assertEqual(full['localities'][0]['atlas_status'], 'ACTIVE')
        other_build = derive_state(*build(), homologations=homologations(
            ('subarea:docks', 'AR0300'), fp='sha256:' + 'c' * 64))
        self.assertEqual(other_build['summary']['active_subareas'], 0)

    def test_the_retired_native_map_rule_is_gone(self):
        # ADR-0156: the atlas never touches the game's world map (now the region map)
        for name in ('compose', 'render_game_file', 'mark_name', 'MODE_GREY', 'POLICY_GREY'):
            self.assertFalse(hasattr(atlas_state, name), name)
        self.assertNotIn('map_areas', derive_state(*build()))

    def test_inputs_must_match(self):
        bindings, registry = build()
        other = signed(dict(registry, language='en_US'), 'registry_revision')
        with self.assertRaises(GameDataError):
            derive_state(bindings, other)
        with self.assertRaises(GameDataError):
            derive_state(bindings, signed(dict(registry, build_fingerprint='sha256:' + 'd' * 64),
                                          'registry_revision'))
        with self.assertRaises(GameDataError):
            derive_state(bindings, registry,
                         homologations={'schema': 'infinity-ai.atlas-homologations.v1',
                                        'homologations': [{'subarea_id': 'subarea:docks',
                                                           'resref': 'AR0300',
                                                           'build_fingerprint': FP}]})

    def test_homologation_files_are_read_together(self):
        merged = atlas_state.merge_homologations([homologations(('subarea:docks', 'AR0300')),
                                                  homologations(('subarea:slums', 'AR0400'))])
        self.assertEqual(derive_state(*build(), homologations=merged)['localities'][0]['atlas_status'],
                         'ACTIVE')
        self.assertIsNone(atlas_state.merge_homologations([]))
        with self.assertRaises(GameDataError):
            atlas_state.merge_homologations([homologations(('subarea:docks', 'AR0300')),
                                             homologations(('subarea:docks', 'AR0300'))])
        with self.assertRaises(GameDataError):
            atlas_state.merge_homologations([{'schema': 'other', 'homologations': []}])

    def test_written_outside_the_repository_only(self):
        state = derive_state(*build())
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(write_state(state, Path(tmp)), write_state(state, Path(tmp)))
            with self.assertRaises(GameDataError):
                write_state(state, Path(tmp), repo_root=Path(tmp))


class ShippedHomologationsTests(unittest.TestCase):
    def test_athkatla_homologations_match_the_pilot(self):
        import json
        geo = ROOT / 'knowledge' / 'geography' / '1369-DR'
        doc = json.loads((geo / 'athkatla-homologacoes.v1.json').read_text(encoding='utf-8'))
        pilot = json.loads((geo / 'athkatla-pilot.v1.json').read_text(encoding='utf-8'))
        self.assertEqual(doc['schema'], 'infinity-ai.atlas-homologations.v1')
        expected = {(s['id'], s['candidate_resrefs'][0]) for s in pilot['subareas']}
        found = {(h['subarea_id'], h['resref']) for h in doc['homologations']}
        self.assertEqual(found, expected)                        # the nine of D3, nothing else
        for h in doc['homologations']:
            self.assertRegex(h['build_fingerprint'], r'^sha256:[a-f0-9]{64}$')
            self.assertEqual((h['evidence'], h['by']), ('S2t', 'mantenedor'))
            self.assertTrue(h['checks']['loads'] and h['checks']['transition'])

    def test_amn_homologations_match_the_new_exteriors(self):
        import json
        geo = ROOT / 'knowledge' / 'geography' / '1369-DR'
        doc = json.loads((geo / 'amn-homologacoes.v1.json').read_text(encoding='utf-8'))
        amn = json.loads((geo / 'amn.v1.json').read_text(encoding='utf-8'))
        pilot = json.loads((geo / 'athkatla-pilot.v1.json').read_text(encoding='utf-8'))
        new = {(s['id'], s['candidate_resrefs'][0]) for s in amn['subareas']} - \
            {(s['id'], s['candidate_resrefs'][0]) for s in pilot['subareas']}
        self.assertEqual({(h['subarea_id'], h['resref']) for h in doc['homologations']}, new)
        for h in doc['homologations']:
            self.assertEqual((h['evidence'], h['by']), ('S2u', 'mantenedor'))
            self.assertTrue(h['checks']['loads'] and h['checks']['transition'])
        athkatla = json.loads((geo / 'athkatla-homologacoes.v1.json').read_text(encoding='utf-8'))
        self.assertIsNotNone(atlas_state.merge_homologations([athkatla, doc]))

    def test_tethyr_homologation_is_the_entry_and_kept_the_plot(self):
        import json
        geo = ROOT / 'knowledge' / 'geography' / '1369-DR'
        doc = json.loads((geo / 'tethyr-homologacoes.v1.json').read_text(encoding='utf-8'))
        tethyr = json.loads((geo / 'tethyr.v1.json').read_text(encoding='utf-8'))
        self.assertEqual({(h['subarea_id'], h['resref']) for h in doc['homologations']},
                         {(s['id'], s['candidate_resrefs'][0]) for s in tethyr['subareas']})
        for h in doc['homologations']:
            self.assertEqual((h['evidence'], h['by']), ('S2w', 'mantenedor'))
            self.assertTrue(h['checks']['no_plot_globals_changed'])   # REQ-WORLD-021


if __name__ == '__main__':
    unittest.main()

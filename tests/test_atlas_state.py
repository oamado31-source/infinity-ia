# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2: the atlas greys only what the campaign has not revealed, and undoes only its own."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.area_audit import _digest  # noqa: E402
from infinity_ai.gamedata.source import GameDataError  # noqa: E402
from infinity_ai.geography.atlas_state import (  # noqa: E402
    CAMPAIGN_REVEALED, MODE_GREY, MODE_KEEP, POLICY_CLASSIC, VISIBLE, compose, derive_state,
    mark_name, render_game_file, write_state,
)

FP = 'sha256:' + 'b' * 64


def signed(doc, key):
    doc = copy.deepcopy(doc)
    doc.pop(key, None)
    doc[key] = _digest(doc)
    return doc


def build(subareas=('docks', 'slums')):
    registry = signed({
        'schema': 'infinity-ai.geographic-registry.v2', 'build_fingerprint': FP, 'language': 'pt_BR',
        'nodes': [{'canonical_id': 'region:athkatla', 'role': 'LOCALITY', 'parent_id': 'region:amn'},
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
    worldmaps = {'build_fingerprint': FP, 'resources': [{'resource_resref': 'WORLDMAP', 'maps': [
        {'areas': [{'resref': 'AR0300'}, {'resref': 'AR0400'}, {'resref': 'AR1100'}]}]}]}
    return bindings, registry, worldmaps


def homologations(*pairs, fp=FP):
    return {'schema': 'infinity-ai.atlas-homologations.v1', 'homologations': [
        {'subarea_id': s, 'resref': r, 'build_fingerprint': fp, 'evidence': 'S2s'} for s, r in pairs]}


class ComposeTests(unittest.TestCase):
    def test_the_atlas_never_opens_or_closes_a_route(self):
        for flags in range(16):
            for mode in (MODE_GREY, MODE_KEEP):
                for marked in (False, True):
                    with self.subTest(flags=flags, mode=mode, marked=marked):
                        out = compose(flags, mode, marked)
                        # Reachable and visited are the campaign's; only "visible" may change.
                        self.assertEqual(out.flags & ~VISIBLE, flags & ~VISIBLE)
                        if flags & CAMPAIGN_REVEALED:
                            self.assertEqual(out.flags, flags)      # D1: revealed is untouched
                            self.assertFalse(out.marked)

    def test_grey_policy_greys_what_the_campaign_hides(self):
        self.assertEqual(compose(0, MODE_GREY, False)[:2], (1, True))
        self.assertEqual(compose(2, MODE_GREY, False)[:2], (3, True))
        self.assertEqual(compose(3, MODE_GREY, False)[:2], (3, False))     # the campaign's grey
        self.assertEqual(compose(4, MODE_GREY, False)[:2], (4, False))     # never show a route
        self.assertEqual(compose(1, MODE_GREY, True)[:3], (1, True, False))  # stable on reload

    def test_a_campaign_reveal_takes_the_area_back(self):
        out = compose(5, MODE_GREY, True)
        self.assertEqual((out.flags, out.marked, out.reason), (5, False, 'CAMPAIGN_REVEALED'))

    def test_turning_the_atlas_off_restores_the_campaign_bits(self):
        for flags in (0, 2):
            grey = compose(flags, MODE_GREY, False)
            back = compose(grey.flags, MODE_KEEP, grey.marked)
            self.assertEqual((back.flags, back.marked), (flags, False))
        self.assertEqual(compose(3, MODE_KEEP, False)[:2], (3, False))

    def test_unknown_bits_are_left_alone(self):
        self.assertEqual(compose(0x10, MODE_GREY, False)[:3], (0x10, False, False))
        with self.assertRaises(ValueError):
            compose(0, 'HIDE', False)

    def test_mark_names_fit_a_campaign_variable(self):
        self.assertEqual(mark_name('AR0300'), 'INFAI_ATL_AR0300')
        self.assertLessEqual(len(mark_name('ABCDEFGH')), 32)
        with self.assertRaises(GameDataError):
            mark_name('AR0300"; x')


class StateTests(unittest.TestCase):
    def test_locality_rolls_up_from_its_districts(self):
        state = derive_state(*build())
        self.assertEqual([(r['locality_id'], r['atlas_status']) for r in state['localities']],
                         [('region:athkatla', 'PLANNED')])
        partial = derive_state(*build(), homologations=homologations(('subarea:docks', 'AR0300')))
        self.assertEqual(partial['localities'][0]['atlas_status'], 'PARTIAL')
        full = derive_state(*build(), homologations=homologations(
            ('subarea:docks', 'AR0300'), ('subarea:slums', 'AR0400')))
        self.assertEqual(full['localities'][0]['atlas_status'], 'ACTIVE')
        other_build = derive_state(*build(), homologations=homologations(
            ('subarea:docks', 'AR0300'), fp='sha256:' + 'c' * 64))
        self.assertEqual(other_build['summary']['active_subareas'], 0)

    def test_every_map_area_gets_a_mode_by_policy(self):
        state = derive_state(*build())
        self.assertEqual({a['mode'] for a in state['map_areas']}, {MODE_GREY})
        self.assertEqual(len(state['map_areas']), 3)           # bound or not: D2 is for every area
        classic = derive_state(*build(), policy=POLICY_CLASSIC)
        self.assertEqual({a['mode'] for a in classic['map_areas']}, {MODE_KEEP})

    def test_inputs_must_match(self):
        bindings, registry, worldmaps = build()
        with self.assertRaises(GameDataError):
            derive_state(bindings, registry, dict(worldmaps, build_fingerprint='x'))
        other = signed(dict(registry, language='en_US'), 'registry_revision')
        with self.assertRaises(GameDataError):
            derive_state(bindings, other, worldmaps)
        with self.assertRaises(GameDataError):
            derive_state(bindings, registry, worldmaps, policy='STRICT')
        with self.assertRaises(GameDataError):
            derive_state(bindings, registry, worldmaps,
                         homologations={'schema': 'infinity-ai.atlas-homologations.v1',
                                        'homologations': [{'subarea_id': 'subarea:docks',
                                                           'resref': 'AR0300',
                                                           'build_fingerprint': FP}]})

    def test_the_game_file_is_data_only(self):
        state = derive_state(*build())
        text = render_game_file(state)
        self.assertIn('{ area = "AR0300", mode = "GREY" },', text)
        self.assertNotIn('function', text)
        bad = copy.deepcopy(state)
        bad['map_areas'][0]['resref'] = 'AR"0300'
        with self.assertRaises(GameDataError):
            render_game_file(signed(bad, 'state_revision'))
        try:
            import lupa
        except ImportError:
            self.skipTest('lupa not installed')
        lua = lupa.LuaRuntime()
        lua.execute(text)
        table = lua.globals().INFAI_ATLAS_State
        self.assertEqual(table.policy, 'GREY_UNREVEALED')
        self.assertEqual(table.areas[1].area, 'AR0300')

    def test_written_outside_the_repository_only(self):
        state = derive_state(*build())
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(write_state(state, Path(tmp)), write_state(state, Path(tmp)))
            with self.assertRaises(GameDataError):
                write_state(state, Path(tmp), repo_root=Path(tmp))


if __name__ == '__main__':
    unittest.main()

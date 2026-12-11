# SPDX-License-Identifier: Apache-2.0
"""ADR-0158: the area class proposal, on a synthetic world map (no game data)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.geography.area_classes import (  # noqa: E402
    HIGH, LOCALITY, LOW, MEDIUM, QUEST_PLACE, SEA_CROSSING, classify_areas, forced_encounters,
    merge_curation, render_markdown)


def _link(target, resref, hours=4, encounters=(), probability=0):
    return {'target_area_index': target, 'target_area_resref': resref, 'target_entrance': '',
            'travel_time_div4': hours // 4, 'default_entrance': 0,
            'random_encounter_resrefs': list(encounters) + [''] * (5 - len(encounters)),
            'random_encounter_probability': probability}


def _area(resref, links_from, count, flags=0):
    empty = {'first_index': 0, 'count': 0}
    return {'resref': resref, 'flags': flags, 'x': 0, 'y': 0, 'caption': None, 'long_name': None,
            'link_ranges': {'north': {'first_index': links_from, 'count': count},
                            'west': empty, 'south': empty, 'east': empty}}


def _fixture():
    # TOWN <-> ROAD <-> CAVE, ROAD -> TOWN with a forced encounter; ISLE and LONE have no links.
    areas = [
        _area('TOWN01', 0, 1),
        _area('ROAD01', 1, 3),
        _area('CAVE01', 4, 1),
        _area('ISLE01', 5, 0),
        _area('LONE01', 5, 0),
        _area('CITY02', 5, 0),
        _area('FIELD1', 5, 1),
    ]
    links = [
        _link(1, 'ROAD01'),
        _link(0, 'TOWN01', encounters=('ENC001',), probability=101),
        _link(2, 'CAVE01'),
        _link(6, 'FIELD1'),
        _link(1, 'ROAD01'),
        _link(1, 'ROAD01'),
    ]
    worldmaps = {'build_fingerprint': 'test', 'resources': [
        {'resource_resref': 'WORLDMAP', 'maps': [{'areas': areas, 'links': links}]}]}
    types = {'TOWN01': 0x09, 'ROAD01': 0x01, 'CAVE01': 0x20, 'ISLE01': 0x01, 'LONE01': 0x01,
             'CITY02': 0x09, 'FIELD1': 0x01}
    audit = {'records': [{'resref': r, 'metadata': {'area_type_raw': t}} for r, t in types.items()]}
    names = {'TOWN01': 'Vila', 'ROAD01': 'Estrada', 'CAVE01': 'Gruta', 'ISLE01': 'Ilha Distante',
             'LONE01': 'Planície', 'CITY02': 'Cidade Longe', 'FIELD1': 'Acampamento dos Orcs'}
    areas_doc = {'areas': [{'resref': r, 'display_name': n} for r, n in names.items()]}
    registry = {'subareas': [{'id': 'subarea:vila', 'candidate_refs': [{'resref': 'TOWN01'}]}]}
    return worldmaps, audit, areas_doc, registry


class AreaClassesTest(unittest.TestCase):
    def setUp(self):
        self.report = classify_areas(*_fixture())
        self.by = {a['resref']: a for a in self.report['areas']}

    def test_classes_and_confidence(self):
        expect = {
            'TOWN01': (LOCALITY, HIGH),        # curated
            'ROAD01': (LOCALITY, LOW),         # outdoor, but leaves with a forced encounter
            'CAVE01': (QUEST_PLACE, HIGH),     # dungeon
            'ISLE01': (QUEST_PLACE, LOW),      # isolated wins over the island name
            'LONE01': (QUEST_PLACE, LOW),      # isolated
            'CITY02': (LOCALITY, MEDIUM),      # isolated city, needs a link
            'FIELD1': (QUEST_PLACE, MEDIUM),   # "acampamento"
        }
        for resref, (cls, conf) in expect.items():
            with self.subTest(resref=resref):
                self.assertEqual((self.by[resref]['proposed_class'], self.by[resref]['confidence']),
                                 (cls, conf))

    def test_forced_encounter_is_a_conflict_on_a_locality(self):
        self.assertTrue(self.by['ROAD01']['conflict'])
        self.assertFalse(self.by['TOWN01']['conflict'])
        forced = forced_encounters(self.report_world())
        self.assertEqual([(f['from'], f['to'], f['encounters'], f['probability']) for f in forced],
                         [('ROAD01', 'TOWN01', ['ENC001'], 101)])

    def test_sea_word_on_a_linked_area(self):
        worldmaps, audit, areas_doc, registry = _fixture()
        areas_doc['areas'][1]['display_name'] = 'Ilha da Estrada'
        by = {a['resref']: a for a in classify_areas(worldmaps, audit, areas_doc, registry)['areas']}
        self.assertEqual(by['ROAD01']['proposed_class'], SEA_CROSSING)

    def test_summary_and_revision(self):
        s = self.report['summary']
        self.assertEqual(s['areas'], 7)
        self.assertEqual(s['forced_links'], 1)
        self.assertEqual(s['components'], 4)
        self.assertTrue(self.report['proposal_revision'].startswith('sha256:'))
        self.assertEqual(classify_areas(*_fixture())['proposal_revision'],
                         self.report['proposal_revision'])

    def test_review_page(self):
        page = render_markdown(self.report)
        self.assertIn('## Revisar primeiro', page)
        self.assertIn('| ROAD01 | Estrada | localidade | baixa ⚠ |', page)
        self.assertIn('| ROAD01 | TOWN01 | ENC001 | 101 | 4 |', page)

    def test_merge_curation(self):
        draft = {'blocks': {'1': {'areas': {
            'LONE01': {'class': 'LOCALITY', 'part_of': 'TOWN01'},
            'ISLE01': {'class': 'SEA_CROSSING'}}}}}
        cur = merge_curation(self.report, draft, checked_at='2026-12-07')
        by = {e['resref']: e for e in cur['areas']}
        self.assertEqual(by['LONE01'], {'resref': 'LONE01', 'class': 'LOCALITY', 'decision': 'MAINTAINER',
                                        'rule': 'ISOLATED', 'rule_confidence': LOW, 'part_of': 'TOWN01'})
        self.assertEqual(by['CAVE01']['decision'], 'RULE')
        self.assertEqual(cur['summary'], {'LOCALITY': 4, 'QUEST_PLACE': 2, 'SEA_CROSSING': 1, 'REMOVE': 0})
        self.assertNotIn('name', by['TOWN01'])
        with self.assertRaises(ValueError):
            merge_curation(self.report, {'blocks': {'1': {'areas': {'NOPE01': {'class': 'LOCALITY'}}}}},
                           checked_at='2026-12-07')

    def report_world(self):
        return _fixture()[0]['resources'][0]['maps'][0]


class CuratedClassesFileTest(unittest.TestCase):
    """knowledge/geography/1369-DR/classificacao-areas.v1.json (ADR-0158, curated 2026-12-07)."""

    def setUp(self):
        import json
        path = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'classificacao-areas.v1.json'
        self.doc = json.loads(path.read_text(encoding='utf-8'))

    def test_shape(self):
        areas = self.doc['areas']
        self.assertEqual(self.doc['schema'], 'infinity-ai.area-classes.v1')
        self.assertEqual(len(areas), len({a['resref'] for a in areas}))
        self.assertEqual(len(areas), 298)
        allowed = {'resref', 'class', 'decision', 'rule', 'rule_confidence', 'access_via', 'by_sea',
                   'part_of', 'check_in_game', 'name_to_check', 'fix', 'note', 'reason'}
        for a in areas:
            with self.subTest(resref=a['resref']):
                self.assertLessEqual(set(a), allowed)
                self.assertIn(a['class'], ('LOCALITY', 'QUEST_PLACE', 'SEA_CROSSING', 'REMOVE'))
                self.assertIn(a['decision'], ('MAINTAINER', 'RULE'))
        self.assertEqual(self.doc['curation']['checked_by'], 'mantenedor')

    def test_maintainer_decisions(self):
        by = {a['resref']: a for a in self.doc['areas']}
        # 71 in the curation of 2026-12-07, plus the four Moonshae of the sea slice and the 15
        # places reached only by the story of the one-way review (both 2026-12-08), plus the
        # monastery and the Frozen Plain that only the mod reveals (the right version on the icon,
        # 2026-12-09)
        self.assertEqual(sum(a['decision'] == 'MAINTAINER' for a in self.doc['areas']), 92)
        for r in ('PF0039', 'PF0040', 'PF0041', 'PF4001'):
            self.assertEqual(by[r]['class'], 'SEA_CROSSING')
        self.assertEqual(by['PF0062']['class'], 'REMOVE')
        self.assertEqual(by['AR1600']['class'], 'SEA_CROSSING')
        self.assertEqual(by['AR1500']['access_via'], 'AR1600')
        self.assertEqual(by['ID1000']['class'], 'LOCALITY')
        self.assertEqual(by['AR2500']['class'], 'QUEST_PLACE')
        for r in ('PF0A80', 'PF1319', 'PF8100', 'PF0067', 'BD0010', 'PF0681', 'PF0084'):
            self.assertEqual((by[r]['class'], by[r]['decision']), ('QUEST_PLACE', 'MAINTAINER'))
        self.assertEqual(by['PF0080']['class'], 'LOCALITY')         # the first Silwaned stays


if __name__ == '__main__':
    unittest.main()

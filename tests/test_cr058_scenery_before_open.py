# SPDX-License-Identifier: Apache-2.0
"""CR-2026-058: the scenery of a chained quest (`before_open: true`) is there even while the quest
is closed, so a place has its people before the quest that uses it opens; everyone else of the
quest stays hidden until then."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.quests.authoring import check_quest  # noqa: E402
from infinity_ai.quests.narrative import RESOLVED, QuestState, _record, parse_quest  # noqa: E402
from infinity_ai.quests.presence import decide, wanted  # noqa: E402
from infinity_ai.state.store import ROOT_BRANCH, CampaignStore  # noqa: E402

DOC = json.loads((ROOT / 'knowledge' / 'quests' / 'bernard-brooch.pt_BR.json').read_text())
SCENERY = {'presence_id': 'moradores', 'cre': 'IAMORADO', 'name': 'INFAI_MORADOR',
           'area': 'AR0406', 'from': 'START', 'until': 'NEVER', 'x': 500, 'y': 600,
           'before_open': True}
HIDDEN = {'presence_id': 'guarda', 'cre': 'IAGUARDA', 'name': 'INFAI_GUARDA', 'area': 'AR0406',
          'from': 'START', 'until': 'NEVER', 'x': 700, 'y': 600}


def second(*presence, **change) -> dict:
    """A quest that comes after the brooch one."""
    doc = copy.deepcopy(DOC)
    doc.update({'quest_id': 'bernard-seguinte', 'milestone': 'quest:bernard-seguinte:RESOLVED',
                'requires': ['quest:bernard-brooch:RESOLVED'], 'presence': list(presence)})
    doc.update(change)
    return doc


def codes(doc: dict) -> set[str]:
    return {i.code for i in check_quest(doc).errors}


class FormatTests(unittest.TestCase):
    def test_parsed_and_optional(self):
        quest = parse_quest(second(SCENERY, HIDDEN))
        self.assertTrue(quest.presence[0].before_open)
        self.assertFalse(quest.presence[1].before_open)             # absent: false
        self.assertNotIn('BEFORE_OPEN', codes(second(SCENERY, HIDDEN)))

    def test_only_for_scenery(self):
        for change in ({'from': 'ACCEPTED'}, {'hostile_from': 'ACCEPTED'},   # until: CR-2026-060
                       {'before_open': 'sim'}, {'before_open': 1},
                       {'cast': {'at': 'ACCEPTED', 'spells': [{'spell': 'SPWI112',
                                                               'target': 'SELF'}]}}):
            with self.subTest(change=change):
                bad = dict(SCENERY, **change)
                self.assertIsNone(parse_quest(second(bad)))
                self.assertIn('BEFORE_OPEN', codes(second(bad)))

    def test_never_a_hostage_nor_defeated(self):
        hostage = second(SCENERY)
        hostage['fail'] = dict(hostage.get('fail') or {}, hostages=['moradores'])
        self.assertIn('BEFORE_OPEN', codes(hostage))
        fell = second(SCENERY)
        fell['steps'] = fell['steps'] + [{'step_id': 'caiu', 'defeated': {'presence': 'moradores'},
                                          'journal': 'Caiu.'}]
        self.assertIn('BEFORE_OPEN', codes(fell))

    def test_warns_without_requires(self):
        doc = second(SCENERY)
        del doc['requires']
        self.assertIn('BEFORE_OPEN', {i.code for i in check_quest(doc).warnings})


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        self.first = parse_quest(copy.deepcopy(DOC))
        self.next = parse_quest(second(SCENERY, HIDDEN))

    def test_wanted_while_closed(self):
        scenery, hidden = self.next.presence
        self.assertTrue(wanted(QuestState(), scenery, opened=False))
        self.assertFalse(wanted(QuestState(), hidden, opened=False))
        done = QuestState(True, True, frozenset(), True)
        self.assertTrue(wanted(done, scenery, opened=False))        # until NEVER

    def test_only_the_scenery_comes_before_the_quest_opens(self):
        quests = {'bernard-seguinte': self.next}
        decision, _ = decide(self.store, ROOT_BRANCH, quests, area='AR0406', game_time=5)
        self.assertIsNotNone(decision)
        self.assertEqual(decision.presence.presence_id, 'moradores')
        _record(self.store, ROOT_BRANCH, RESOLVED, self.first, game_time=10, host_epoch=0,
                evidence='LAB_OBSERVED')
        decision, _ = decide(self.store, ROOT_BRANCH, quests, area='AR0406', game_time=20)
        self.assertIsNotNone(decision)
        self.assertIn(decision.presence.presence_id, {'moradores', 'guarda'})


if __name__ == '__main__':
    unittest.main()

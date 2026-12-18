# SPDX-License-Identifier: Apache-2.0
"""CR-2026-057: chained quests (a quest that requires others resolved first, a presence that stays
after the end, and one creature's conversations from several quests in a single DLG)."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.dlg import Reply, State, build_dlg, read_dlg  # noqa: E402
from infinity_ai.quests.authoring import check_chain, check_quest  # noqa: E402
from infinity_ai.quests.dialogue import compile_tree, merge_trees, parse_dialogue, texts  # noqa: E402
from infinity_ai.quests.narrative import (  # noqa: E402
    RESOLVED, QuestState, _record, advance, is_open, open_only, parse_quest,
)
from infinity_ai.quests.presence import decide, wanted  # noqa: E402
from infinity_ai.state.store import ROOT_BRANCH, CampaignStore  # noqa: E402

BERNARD = 'npc:cre-bernard'
DOC = json.loads((ROOT / 'knowledge' / 'quests' / 'bernard-brooch.pt_BR.json').read_text())
STAYS = {'presence_id': 'guarda', 'cre': 'IAGUARDA', 'name': 'INFAI_GUARDA', 'area': 'AR0406',
         'from': 'START', 'until': 'NEVER', 'x': 500, 'y': 600}


def second(**change) -> dict:
    """A quest that comes after the brooch one, offered by the same person."""
    doc = copy.deepcopy(DOC)
    doc.update({'quest_id': 'bernard-seguinte', 'milestone': 'quest:bernard-seguinte:RESOLVED',
                'requires': ['quest:bernard-brooch:RESOLVED']})
    doc.update(change)
    return doc


class FormatTests(unittest.TestCase):
    def test_requires_is_strict(self):
        self.assertEqual(parse_quest(second()).requires, ('bernard-brooch',))
        self.assertEqual(parse_quest(copy.deepcopy(DOC)).requires, ())          # optional
        for bad in (['quest:bernard-seguinte:RESOLVED'],                      # itself
                    ['quest:bernard-brooch:FAILED'], ['bernard-brooch'], [],
                    ['quest:bernard-brooch:RESOLVED'] * 2, 'quest:bernard-brooch:RESOLVED'):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_quest(second(requires=bad)))
                self.assertFalse(check_quest(second(requires=bad)).ok)

    def test_a_presence_may_stay_after_the_end(self):
        quest = parse_quest(second(presence=[STAYS]))
        stays = quest.presence[0]
        self.assertEqual(stays.end, 'NEVER')
        done = QuestState(True, True, frozenset({'ask-unger'}), True)
        self.assertTrue(wanted(done, stays))
        self.assertFalse(wanted(done, stays, opened=False))     # a closed quest wants nobody
        self.assertFalse(wanted(QuestState(), stays, opened=False))
        failed = QuestState(True, True, frozenset(), False, True)
        self.assertFalse(wanted(failed, stays, hostage=True))   # a hostage still goes on failure
        self.assertFalse([i for i in check_quest(second(presence=[STAYS])).errors
                          if i.code == 'WINDOW'])


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        self.first = parse_quest(copy.deepcopy(DOC))
        self.next = parse_quest(second(presence=[STAYS]))
        self.quests = {'bernard-brooch': self.first, 'bernard-seguinte': self.next}

    def resolve_first(self):
        _record(self.store, ROOT_BRANCH, RESOLVED, self.first, game_time=10, host_epoch=0,
                evidence='LAB_OBSERVED')

    def test_closed_until_the_required_quest_is_resolved(self):
        self.assertFalse(is_open(self.store, ROOT_BRANCH, self.next))
        self.assertEqual(set(open_only(self.store, ROOT_BRANCH, self.quests)), {'bernard-brooch'})
        self.resolve_first()
        self.assertTrue(is_open(self.store, ROOT_BRANCH, self.next))
        self.assertEqual(set(open_only(self.store, ROOT_BRANCH, self.quests)),
                         {'bernard-brooch', 'bernard-seguinte'})

    def test_a_closed_quest_says_nothing(self):
        turn = advance(self.store, ROOT_BRANCH, {'bernard-seguinte': self.next}, speaker=BERNARD,
                       text='tem algum trabalho?', area='AR0406', game_time=5)
        self.assertEqual((turn.facts, turn.changes, turn.states), ((), (), ()))
        self.resolve_first()
        turn = advance(self.store, ROOT_BRANCH, {'bernard-seguinte': self.next}, speaker=BERNARD,
                       text='tem algum trabalho?', area='AR0406', game_time=20)
        self.assertEqual(turn.changes, ('bernard-seguinte:NarrativeQuestOffered',))

    def test_no_presence_of_a_closed_quest(self):
        decision, _ = decide(self.store, ROOT_BRANCH, {'bernard-seguinte': self.next},
                             area='AR0406', game_time=5)
        self.assertIsNone(decision)
        self.resolve_first()
        decision, _ = decide(self.store, ROOT_BRANCH, {'bernard-seguinte': self.next},
                             area='AR0406', game_time=20)
        self.assertIsNotNone(decision)
        self.assertEqual(decision.presence.presence_id, 'guarda')


A = {'var': 'POSTO1',
     'npc:infai_garret': [
         {'id': 'oferta', 'when': {'state': 'NEW'}, 'say': 'Preciso de ajuda.',
          'replies': [{'text': 'Aceito.', 'effect': 'accept'}]},
         {'id': 'entrega', 'when': {'state': 'ACCEPTED'}, 'say': 'Feito?',
          'replies': [{'text': 'Sim.', 'effect': 'resolve'}]},
         {'id': 'depois', 'when': {'state': 'RESOLVED'}, 'say': 'Obrigado de novo.',
          'replies': [{'text': 'Até.'}]}]}
B = {'var': 'ERVA2',
     'npc:infai_garret': [
         {'id': 'oferta2', 'when': {'state': 'NEW'}, 'say': 'Há outra coisa.',
          'replies': [{'text': 'Conte.', 'to': 'mais'}]},
         {'id': 'mais', 'say': 'A erva de Corm Orp.',
          'replies': [{'text': 'Aceito.', 'effect': 'accept'}]},
         {'id': 'espera2', 'when': {'state': 'ACCEPTED'}, 'say': 'E então?',
          'replies': [{'text': 'Ainda não.'}]}]}


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = parse_dialogue(A, ['s1']), parse_dialogue(B, ['s2'])
        lines = texts(self.a, {}) + texts(self.b, {})
        self.ref = {t: 100 + i for i, t in enumerate(dict.fromkeys(lines))}
        self.sa = compile_tree(self.a, 'npc:infai_garret', ['s1'], self.ref, {}, (0, 0))
        self.sb = compile_tree(self.b, 'npc:infai_garret', ['s2'], self.ref, {}, (0, 0),
                               requires=('POSTO1',))

    def test_every_root_of_the_later_quest_asks_for_the_earlier_resolved(self):
        roots = [s.trigger for s in self.sb if s.trigger]
        self.assertEqual(len(roots), 2)
        for trigger in roots:
            self.assertIn('Global("INFAI_Q_POSTO1","GLOBAL",2)', trigger)
        self.assertEqual(self.sb[1].trigger, ())                    # an inner node: no trigger

    def test_one_dlg_with_the_later_quest_first_and_no_overlap(self):
        merged = merge_trees([('posto', 'POSTO1', (), self.sa),
                              ('erva', 'ERVA2', ('posto',), self.sb)])
        self.assertEqual(len(merged), len(self.sa) + len(self.sb))
        self.assertEqual(merged[0].text, self.sb[0].text)            # the later quest first
        self.assertEqual(merged[0].replies[0].to, 1)                 # its own inner node
        depois = merged[len(self.sb) + 2]
        self.assertEqual(depois.text, self.ref['Obrigado de novo.'])
        self.assertEqual(depois.trigger, ('Global("INFAI_Q_POSTO1","GLOBAL",2)',
                                          '!Global("INFAI_Q_ERVA2","GLOBAL",0)',
                                          '!Global("INFAI_Q_ERVA2","GLOBAL",1)'))
        self.assertEqual(merged[len(self.sb)].trigger, self.sa[0].trigger)   # others unchanged
        back = read_dlg(build_dlg(merged, 'IAGARRET'))
        self.assertEqual(len(back), len(merged))

    def test_replies_move_with_their_part(self):
        inner = [State(1, (Reply(2, to=1),), ('Global("INFAI_Q_POSTO1","GLOBAL",0)',)),
                 State(3, (Reply(4),))]
        merged = merge_trees([('posto', 'POSTO1', (), inner), ('erva', 'ERVA2', ('posto',), inner)])
        self.assertEqual([s.replies[0].to for s in merged], [1, None, 3, None])


def chain_doc(qid: str, var: str, requires=None, presence=None, speakers=('npc:infai_garret',)):
    doc = {'schema': 'infinity-ai.narrative-quest.v1', 'quest_id': qid,
           'giver': {'npc_id': speakers[0]}, 'steps': [],
           'presence': presence if presence is not None else [],
           'dialogue': {'var': var, **{s: [] for s in speakers}}}
    if requires:
        doc['requires'] = [f'quest:{r}:RESOLVED' for r in requires]
    return doc


GARRET = {'presence_id': 'garret', 'cre': 'IAGARRET', 'name': 'INFAI_GARRET', 'area': 'IA0010',
          'from': 'START'}


class ChainTests(unittest.TestCase):
    def test_a_good_chain(self):
        docs = {'posto': chain_doc('posto', 'POSTO1', presence=[{**GARRET, 'until': 'NEVER'}]),
                'erva': chain_doc('erva', 'ERVA2', ['posto'])}
        self.assertTrue(check_chain(docs).ok, check_chain(docs).errors)

    def test_what_the_chain_refuses(self):
        cases = {
            'falta a quest exigida': {'erva': chain_doc('erva', 'ERVA2', ['posto'])},
            'ciclo': {'posto': chain_doc('posto', 'POSTO1', ['erva'], [{**GARRET, 'until': 'NEVER'}]),
                      'erva': chain_doc('erva', 'ERVA2', ['posto'])},
            'mesma var': {'posto': chain_doc('posto', 'POSTO1', presence=[{**GARRET, 'until': 'NEVER'}]),
                          'erva': chain_doc('erva', 'POSTO1', ['posto'])},
            'garret sai no fim': {'posto': chain_doc('posto', 'POSTO1', presence=[GARRET]),
                                  'erva': chain_doc('erva', 'ERVA2', ['posto'])},
            'ninguém põe o garret': {'posto': chain_doc('posto', 'POSTO1'),
                                     'erva': chain_doc('erva', 'ERVA2', ['posto'])},
        }
        for name, docs in cases.items():
            with self.subTest(name):
                self.assertFalse(check_chain(docs).ok)


if __name__ == '__main__':
    unittest.main()

# SPDX-License-Identifier: Apache-2.0
"""ADR-0153: a quest's conversations compiled into the game's own dialogue (DLG V1.0)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.dlg import (  # noqa: E402
    HAS_ACTION, HAS_JOURNAL, QUEST_DONE, QUEST_OPEN, TERMINATES, DlgError, Reply, State,
    build_dlg, read_dlg,
)
from infinity_ai.state.store import ROOT_BRANCH as ROOT_B  # noqa: E402
from infinity_ai.quests.dialogue import (  # noqa: E402
    DialogueError, compile_tree, parse_dialogue, texts,
)

STEPS = ['tobin', 'noite', 'ilvara']
RAW = {
    'var': 'REFENS',
    'npc:infai_doran': [
        {'id': 'oferta', 'when': {'state': 'NEW'}, 'say': 'Piratas tomaram o navio.',
         'replies': [{'text': 'O que houve?', 'to': 'caso'},
                     {'text': 'Aceito.', 'effect': 'accept'},
                     {'text': 'Agora não.'}]},
        {'id': 'caso', 'say': 'A mensagem ameaça os reféns.',
         'replies': [{'text': 'Aceito.', 'effect': 'accept'}]},
        {'id': 'espera', 'when': {'state': 'ACCEPTED', 'open': ['ilvara']},
         'say': 'Fale com Tobin, no cais.', 'replies': [{'text': 'Até logo.'}]},
        {'id': 'entrega', 'when': {'state': 'ACCEPTED', 'done': ['ilvara']},
         'say': 'Vocês os trouxeram!', 'replies': [{'text': 'Estão salvos.', 'effect': 'resolve'}]},
    ],
}
JOURNALS = {'accept': 'Doran pediu o resgate.', 'resolve': 'Doran pagou. Concluída.'}


class DlgTests(unittest.TestCase):
    def test_written_and_read_back(self):
        states = [State(10, (Reply(11, to=1), Reply(12, action=('SetGlobal("INFAI_Q_X","GLOBAL",1)',))),
                        ('Global("INFAI_Q_X","GLOBAL",0)',)),
                  State(13, (Reply(-1, journal=14, journal_done=True),))]
        back = read_dlg(build_dlg(states, 'IADORAN'))
        self.assertEqual(back[0]['trigger'], 'Global("INFAI_Q_X","GLOBAL",0)')
        self.assertEqual(back[0]['replies'][0]['to'], 1)
        self.assertEqual(back[0]['replies'][1]['action'], 'SetGlobal("INFAI_Q_X","GLOBAL",1)\r\n')
        self.assertTrue(back[0]['replies'][1]['flags'] & TERMINATES)
        self.assertEqual(back[1]['replies'][0]['journal'], 14)
        self.assertTrue(back[1]['replies'][0]['flags'] & QUEST_DONE)

    def test_only_the_closed_set_of_lines(self):
        for line in ('SetGlobal("Chapter","GLOBAL",3)',          # never a variable of the game
                     'Kill(Player1)', 'SetGlobal("INFAI_Q_X","LOCALS",1)',
                     'GiveGoldForce(999999)'):
            with self.subTest(line=line), self.assertRaises(DlgError):
                build_dlg([State(1, (Reply(2, action=(line,)),))], 'IADORAN')


class CompileTests(unittest.TestCase):
    def setUp(self):
        self.d = parse_dialogue(RAW, STEPS)
        lines = texts(self.d, JOURNALS)
        self.strref = {t: 1000 + i for i, t in enumerate(lines)}

    def test_the_tree_compiles_to_the_games_dialogue(self):
        states = compile_tree(self.d, 'npc:infai_doran', STEPS, self.strref, JOURNALS, (2000, 7500))
        back = read_dlg(build_dlg(states, 'IADORAN'))
        self.assertEqual(back[0]['trigger'], 'Global("INFAI_Q_REFENS","GLOBAL",0)')
        accept = back[0]['replies'][1]
        self.assertEqual(accept['action'], 'SetGlobal("INFAI_Q_REFENS","GLOBAL",1)\r\n')
        self.assertTrue(accept['flags'] & HAS_JOURNAL and accept['flags'] & QUEST_OPEN)
        self.assertEqual(back[0]['replies'][0]['to'], 1)                   # "O que houve?"
        self.assertEqual(back[2]['trigger'], 'Global("INFAI_Q_REFENS","GLOBAL",1)\r\n'
                                             'Global("INFAI_S_REFENS_2","GLOBAL",0)')
        pay = back[3]['replies'][0]
        self.assertEqual(pay['action'], 'SetGlobal("INFAI_Q_REFENS","GLOBAL",2)\r\n'
                                        'GiveGoldForce(2000)\r\nAddexperienceParty(7500)\r\n')
        self.assertTrue(pay['flags'] & HAS_ACTION and pay['flags'] & QUEST_DONE)

    def test_the_reply_at_the_speakers_hostile_point_turns_it_at_once(self):  # CR-2026-051
        raw = {**RAW, 'npc:infai_doran': RAW['npc:infai_doran'][:3] + [
            {'id': 'entrega', 'when': {'state': 'ACCEPTED', 'done': ['ilvara']},
             'say': 'Vocês os trouxeram!', 'replies': [{'text': 'Traidor!', 'effect': 'step:noite'}]}]}
        d = parse_dialogue(raw, STEPS)
        strref = {t: 1000 + i for i, t in enumerate(texts(d, JOURNALS))}
        for at, expected in ((None, 'SetGlobal("INFAI_S_REFENS_1","GLOBAL",1)\r\n'),
                             ('ilvara', 'SetGlobal("INFAI_S_REFENS_1","GLOBAL",1)\r\n'),
                             ('noite', 'SetGlobal("INFAI_S_REFENS_1","GLOBAL",1)\r\nEnemy()\r\n')):
            states = compile_tree(d, 'npc:infai_doran', STEPS, strref, JOURNALS, (0, 0),
                                  hostile_at=at)
            back = read_dlg(build_dlg(states, 'IADORAN'))
            self.assertEqual(back[3]['replies'][0]['action'], expected, at)
        with self.assertRaises(DlgError):                         # never on anyone else
            build_dlg([State(1, (Reply(2, action=('Enemy(Player1)',)),))], 'IADORAN')

    def test_roots_that_could_both_start_are_refused(self):
        bad = {**RAW, 'npc:infai_doran': RAW['npc:infai_doran'] + [
            {'id': 'outra', 'when': {'state': 'NEW'}, 'say': 'x', 'replies': [{'text': 'y'}]}]}
        with self.assertRaises(DialogueError):
            parse_dialogue(bad, STEPS)

    def test_the_tree_is_strict(self):
        for change in ({'var': 'refens'},
                       {'npc:infai_doran': [{'id': 'a', 'say': 'x', 'replies': [{'text': 'y'}]}]},
                       {'npc:infai_doran': [{'id': 'a', 'when': {'state': 'NEW'}, 'say': 'x',
                                             'replies': [{'text': 'y', 'to': 'b'}]}]},
                       {'npc:infai_doran': [{'id': 'a', 'when': {'state': 'NEW'}, 'say': 'x',
                                             'replies': [{'text': 'y', 'effect': 'kill'}]}]}):
            with self.subTest(change=change), self.assertRaises(DialogueError):
                parse_dialogue({**RAW, **change}, STEPS)


class SyncTests(unittest.TestCase):
    """ADR-0153: the save's variables and the branch, both ways; the box never moves the quest."""

    def setUp(self):
        import copy
        import json
        import tempfile
        from infinity_ai.quests.narrative import parse_quest
        from infinity_ai.state.store import CampaignStore
        doc = json.loads((ROOT / 'knowledge' / 'quests' / 'bernard-brooch.pt_BR.json').read_text())
        doc = copy.deepcopy(doc)
        doc['steps'].append({'step_id': 'docas', 'arrive': {'area': 'AR0300'},
                             'journal': 'O grupo chegou às Docas.'})
        doc['turn_in']['reward'] = {'gold': 100}
        doc['dialogue'] = {'var': 'BROCHE', 'npc:cre-bernard': [
            {'id': 'oferta', 'when': {'state': 'NEW'}, 'say': 'Roubaram meu broche.',
             'replies': [{'text': 'Aceito.', 'effect': 'accept'}]},
            {'id': 'espera', 'when': {'state': 'ACCEPTED'}, 'say': 'E então?',
             'replies': [{'text': 'Foi um novato.', 'effect': 'resolve'}]}]}
        self.quest = parse_quest(doc)
        self.assertIsNotNone(self.quest)
        self.quests = {self.quest.quest_id: self.quest}
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        self.vars, self.writes, self.t = {}, [], 100
        self.strrefs = {self.quest.steps[1].journal: 900}

    def send(self, req):
        from infinity_ai.actions.gateway import ActionReceipt
        if req.op == 'VARS':
            names = req.text.split(',')
            return ActionReceipt(req.action_id, 'DONE', len(names), None, len(names),
                                 values=tuple(self.vars.get(n, 0) for n in names))
        if req.op == 'WRITE':                       # teste 2026-11-30: the writes at once
            values = []
            for item in req.text.split(','):
                if item.startswith('V:'):
                    name, value = item[2:].split('=')
                    self.vars[name] = int(value)
                    self.writes.append(('SET_VAR', name, int(value), -1))
                    values.append(int(value))
                else:
                    _j, strref, done = item.split(':')
                    self.writes.append(('JOURNAL', 'INFAI_PARTY', int(done), int(strref)))
            self.requests = getattr(self, 'requests', 0) + 1
            return ActionReceipt(req.action_id, 'DONE', len(values), None, len(values),
                                 values=tuple(values))
        self.writes.append((req.op, req.name, req.value, req.strref))
        if req.op == 'SET_VAR':
            self.vars[req.name] = req.value
            return ActionReceipt(req.action_id, 'DONE', req.value, None, req.value)
        return ActionReceipt(req.action_id, 'DONE', 1, None, 1)

    def sync(self):
        from infinity_ai.quests.presence import dispatch_sync
        self.t += 40
        return dispatch_sync(self.store, ROOT_B, self.quest, transport=self, area='AR0406',
                             game_time=self.t, strrefs=self.strrefs)

    def state(self):
        from infinity_ai.quests.narrative import state_of
        return state_of(self.store, ROOT_B, self.quest.quest_id)

    def test_the_games_dialogue_moves_the_branch_and_the_code_writes_the_save(self):
        from infinity_ai.quests.narrative import mark_step, pending_journal
        from infinity_ai.quests.presence import reward_due
        self.assertEqual(self.sync(), 'OK')
        self.vars['INFAI_Q_BROCHE'] = 1                     # "Aceito." in the game's dialogue
        self.assertEqual(self.sync(), 'DO JOGO: aceite')
        self.assertTrue(self.state().accepted)
        self.vars['INFAI_S_BROCHE_0'] = 1                   # Unger, in his dialogue
        self.assertEqual(self.sync(), 'DO JOGO: ask-unger')
        mark_step(self.store, ROOT_B, self.quest, 'docas', game_time=self.t)   # by code
        self.assertEqual(self.sync(), 'NO SAVE: INFAI_S_BROCHE_1=1')
        self.assertIn(('JOURNAL', 'INFAI_PARTY', 0, 900), self.writes)       # the game's journal
        self.assertEqual(self.writes[-2:], [('JOURNAL', 'INFAI_PARTY', 0, 900),
                                            ('SET_VAR', 'INFAI_S_BROCHE_1', 1, -1)])  # line first
        self.assertEqual(self.requests, 1)                                   # in one request
        self.assertEqual(pending_journal(self.store, ROOT_B, self.quests), ())  # not in the box
        self.vars['INFAI_Q_BROCHE'] = 2                     # turned in, paid by the dialogue
        self.assertEqual(self.sync(), 'DO JOGO: entrega')
        self.assertTrue(self.state().resolved)
        self.assertIsNone(reward_due(self.store, ROOT_B, self.quests))        # never paid twice

    def test_a_step_the_code_does_is_written_at_once_even_paused(self):
        # teste 2026-11-30: the journal came a minute late; with the game paused the clock stops
        from infinity_ai.quests.narrative import mark_step
        from infinity_ai.quests.presence import pending_writes, sync_due
        self.vars['INFAI_Q_BROCHE'] = 1
        self.sync()                                          # read: accepted
        self.sync()                                          # read again: nothing new
        self.assertIsNone(sync_due(self.store, ROOT_B, self.quests, game_time=self.t))
        mark_step(self.store, ROOT_B, self.quest, 'docas', game_time=self.t)   # arrival, by code
        self.assertIs(sync_due(self.store, ROOT_B, self.quests, game_time=self.t), self.quest)
        self.assertEqual(pending_writes(self.store, ROOT_B, self.quests), (self.quest,))
        self.t -= 40                                         # paused: the same game time
        self.assertEqual(self.sync(), 'NO SAVE: INFAI_S_BROCHE_1=1')
        self.assertEqual(self.sync(), 'OK')                  # read back
        self.assertIsNone(sync_due(self.store, ROOT_B, self.quests, game_time=self.t))

    def test_the_box_never_moves_a_quest_with_the_games_dialogue(self):
        from infinity_ai.quests.narrative import advance
        turn = advance(self.store, ROOT_B, self.quests, speaker='npc:cre-bernard',
                       text='Você tem algum trabalho para nós? Aceito.', area='AR0406',
                       game_time=10)
        self.assertEqual(turn.changes, ())
        self.assertEqual(turn.facts, (self.quest.offer_fact,))               # it knows, only
        self.assertFalse(self.state().offered)


class QuestTabTests(unittest.TestCase):
    """ADR-0153 (test): our quests in the journal's Quests tab, after the game's own."""

    def test_the_table_takes_strrefs_only(self):
        from infinity_ai.quests.dialogue import journal_table
        self.assertEqual(journal_table([(103700, [103650, 103651])]),
                         'INFAI_JOURNAL_Quests = {{title = 103700, entries = {103650, 103651}}}\n')
        for bad in ([('x', [1])], [(1, ['os().exit()'])], [(1, [-5])], [(True, [1])]):
            with self.subTest(bad=bad), self.assertRaises(DialogueError):
                journal_table(bad)

    def test_the_module_adds_ours_after_the_games_quests(self):
        try:
            import lupa
        except ImportError:
            self.skipTest('lupa not installed')
        from infinity_ai.quests.dialogue import journal_table
        from test_actions import ENGINE, MODULE
        lua = lupa.LuaRuntime()
        lua.execute(ENGINE + """
        quests = {}
        function findQuest(id) for _, q in pairs(quests) do if q.text == id then return q end end end
        function createQuest(id) table.insert(quests, {text = id, objectives = {}}) end
        function createEntry(q, o, e) table.insert(findQuest(q).objectives, {entries = {{id = e}}}) end
        function buildQuestsTable() quests = {}; createQuest(74295); createEntry(74295, -1, 96383) end
        """)
        lua.execute(MODULE.read_text(encoding='utf-8'))
        g = lua.globals()
        g.files['INFAIJRL'] = journal_table([(103700, [103650, 103651])])
        g.buildQuestsTable()
        g.buildQuestsTable()                                # every load: built again, once
        self.assertEqual(len(g.quests), 2)
        self.assertEqual(g.quests[1].text, 74295)          # the game's, untouched
        self.assertEqual(g.quests[2].text, 103700)
        self.assertEqual([g.quests[2].objectives[i].entries[1].id for i in (1, 2)], [103650, 103651])
        g.files['INFAIJRL'] = 'INFAI_JOURNAL_Quests = {{title = "x", entries = {1}}}'
        g.buildQuestsTable()                                # a malformed row is skipped
        self.assertEqual(len(g.quests), 1)


if __name__ == '__main__':
    unittest.main()

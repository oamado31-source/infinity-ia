# SPDX-License-Identifier: Apache-2.0
"""CR-2026-060: the watched faith. The scenery may leave at a step and give way to the people of
after; a root of the scenery talks while the quest is closed; a `warned` root opens right after
the speaker's own script marks a warning; and the vigilant's script (BCS) is written by us, by
name, with the numbers of the build's own IDS."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))

from test_cr058_scenery_before_open import HIDDEN, SCENERY, codes, second  # noqa: E402

from infinity_ai.gamedata import bcs  # noqa: E402
from infinity_ai.gamedata.dlg import build_dlg, read_dlg  # noqa: E402
from infinity_ai.quests.dialogue import (  # noqa: E402
    DialogueError, compile_tree, parse_dialogue, texts,
)
from infinity_ai.quests.narrative import QuestState, parse_quest  # noqa: E402
from infinity_ai.quests.presence import wanted  # noqa: E402

# made-up numbers in the IDS layout: the tests never carry the game's own tables
IDS = {
    'TRIGGER': bcs.parse_ids('IDS\n0x4001 See(O:Object*)\n0x4002 AreaType(I:Number*AREATYPE)\n'
                             '0x0003 AttackedBy(O:Object*,I:Style*AStyles)\n'
                             '0x4004 Allegiance(O:Object*,I:Allegience*EA)\n'
                             '0x0005 SpellCastPriest(O:Object*,I:Spell*Spell)\n'
                             '0x4006 Kit(O:Object*,I:Kit*KIT)\n0x4007 Name(S:Name*,O:Object*)\n'
                             '0x4008 GlobalTimerNotExpired(S:Name*,S:Area*)\n'
                             '0x4009 NumTimesTalkedTo(I:Num*)\n0x4001 See2(O:Object*)\n'),
    'ACTION': bcs.parse_ids('1 SmallWait(I:Time*)\n2 Enemy()\n3 SetGlobalTimer(S:Name*,S:Area*,'
                            'I:Time*GTimes)\n4 SetGlobal(S:Name*,S:Area*,I:Value*)\n'
                            '5 StartDialogueNoSet(O:Object*)\n6 Dialogue(O:Object*)\n'
                            '6 Dialog(O:Object*)\n'),
    'OBJECT': bcs.parse_ids('1 Myself\n' + ''.join(f'{20 + n} Player{n}\n' for n in range(1, 7))),
    'EA': bcs.parse_ids('2 PC\n30 GOODCUTOFF\n128 NEUTRAL\n255 ENEMY\n'),
    'KIT': bcs.parse_ids('0x4014 GODHELM\n0x4030 PL_HELM\n'),
    'AREATYPE': bcs.parse_ids('512 IWDAREA\n'),
    'GTIMES': bcs.parse_ids('300 ONE_HOUR\n'),
}


class ScriptTests(unittest.TestCase):
    def test_ids_by_name_first_wins(self):
        self.assertEqual(IDS['TRIGGER']['SEE'], 0x4001)
        self.assertEqual(IDS['ACTION']['DIALOGUE'], 6)
        self.assertEqual(IDS['KIT']['PL_HELM'], 0x4030)

    def test_the_text_layout_of_a_block(self):
        data = bcs.encode([bcs.Block(
            (bcs.Trigger('See', bcs.Obj(ea='PC')),
             bcs.Trigger('Kit', bcs.Obj(ids=('Player2',)), ('KIT', 'GODHELM'), negate=True)),
            (bcs.Action('SetGlobal', int1=1, s1=bcs.scoped('INFAI_AVISO', 'LOCALS')),))], IDS)
        self.assertEqual(data.decode('ascii'), (
            'SC\nCR\nCO\n'
            'TR\n16385 0 0 0 0 "" "" OB\n2 0 0 0 0 0 0 0 0 0 0 0 ""OB\nTR\n'
            'TR\n16390 16404 1 0 0 "" "" OB\n0 0 0 0 0 0 0 22 0 0 0 0 ""OB\nTR\n'
            'CO\nRS\nRE\n100AC\n4' + 'OB\n0 0 0 0 0 0 0 0 0 0 0 0 ""OB\n' * 3
            + '1 0 0 0 0"LOCALSINFAI_AVISO" "" AC\nRE\nRS\nCR\nSC\n'))

    def test_refuses_what_the_build_lacks_or_bad_strings(self):
        for block in (bcs.Block((bcs.Trigger('Teleport'),), (bcs.Action('Enemy'),)),
                      bcs.Block((bcs.Trigger('See', bcs.Obj(ids=('Player9',))),),
                                (bcs.Action('Enemy'),)),
                      bcs.Block((bcs.Trigger('Name', s1='a"b'),), (bcs.Action('Enemy'),)),
                      bcs.Block((), (bcs.Action('Enemy'),))):
            with self.subTest(block=block), self.assertRaises(bcs.BcsError):
                bcs.encode([block], IDS)
        with self.assertRaises(bcs.BcsError):
            bcs.scoped('infai aviso', 'LOCALS')

    def test_the_vigilant(self):
        blocks = bcs.vigilant_blocks()
        self.assertEqual(len(blocks), 8)                 # hostile, six warnings, the approach
        self.assertEqual(bcs.initdlg_blocks(), [blocks[0], blocks[-1]])
        for n, block in enumerate(blocks[1:7], 1):
            names = [t.name for t in block.triggers]
            self.assertIn('SpellCastPriest', names)
            self.assertEqual({t.obj.ids for t in block.triggers if t.name in ('Kit', 'Name')},
                             {(f'Player{n}',)})
            spared = {t.int1[1] for t in block.triggers if t.name == 'Kit'}
            self.assertEqual(spared, {'GODHELM', 'PL_HELM'})
            self.assertTrue(all(t.negate for t in block.triggers if t.name in ('Kit', 'Name')))
            self.assertEqual([a.name for a in block.actions],
                             ['SetGlobalTimer', 'SetGlobal', 'StartDialogueNoSet'])
        data = bcs.encode(blocks, IDS)
        self.assertEqual(data.count(b'"LOCALSINFAI_AVISO" "" AC'), 6)
        self.assertEqual(data.count(b'"Anomen"'), 6)


GUARD = {
    'var': 'VIGIL',
    'npc:infai_hlvig1': [
        {'id': 'parada', 'when': {'state': 'NEW', 'scenery': True}, 'say': 'Alto! Qual é a sua fé?',
         'replies': [{'text': 'Helm.'}]},
        {'id': 'parada-aceita', 'when': {'state': 'ACCEPTED'}, 'say': 'Alto, patrulheiros.',
         'replies': [{'text': 'Helm.'}]},
        {'id': 'aviso', 'when': {'state': 'NEW', 'scenery': True, 'warned': True},
         'say': 'Aqui só se professa Helm.', 'replies': [{'text': 'Entendido.'}]},
        {'id': 'aviso-aceita', 'when': {'state': 'ACCEPTED', 'warned': True},
         'say': 'Aqui só se professa Helm, patrulheiros.', 'replies': [{'text': 'Entendido.'}]},
    ],
}


class DialogueTests(unittest.TestCase):
    def compiled(self):
        d = parse_dialogue(GUARD, ['fim'])
        strref = {t: 2000 + i for i, t in enumerate(texts(d, {}))}
        states = compile_tree(d, 'npc:infai_hlvig1', ['fim'], strref, {}, (0, 0),
                              requires=('ERVA2',))
        return read_dlg(build_dlg(states, 'IAHLVIG1'))

    def test_the_scenery_talks_while_closed_and_the_rest_waits(self):
        back = self.compiled()
        self.assertEqual(back[0]['trigger'], 'Global("INFAI_Q_VIGIL","GLOBAL",0)\r\n'
                                             'Global("INFAI_AVISO","LOCALS",0)')
        self.assertEqual(back[1]['trigger'], 'Global("INFAI_Q_VIGIL","GLOBAL",1)\r\n'
                                             'Global("INFAI_Q_ERVA2","GLOBAL",2)\r\n'
                                             'Global("INFAI_AVISO","LOCALS",0)')

    def test_the_warning_opens_on_the_mark_and_clears_it(self):
        back = self.compiled()
        self.assertTrue(back[2]['trigger'].endswith('Global("INFAI_AVISO","LOCALS",1)'))
        self.assertEqual(back[2]['replies'][0]['action'], 'SetGlobal("INFAI_AVISO","LOCALS",0)\r\n')
        self.assertTrue(back[3]['trigger'].endswith('Global("INFAI_AVISO","LOCALS",1)'))

    def test_without_a_warning_no_mark(self):
        raw = {'var': 'VIGIL', 'npc:infai_hlvig1': GUARD['npc:infai_hlvig1'][:2]}
        d = parse_dialogue(raw, ['fim'])
        strref = {t: 2000 + i for i, t in enumerate(texts(d, {}))}
        states = compile_tree(d, 'npc:infai_hlvig1', ['fim'], strref, {}, (0, 0))
        self.assertNotIn('INFAI_AVISO', ''.join(''.join(s.trigger) for s in states))

    def test_strict(self):
        for when in ({'state': 'ACCEPTED', 'scenery': True}, {'state': 'NEW', 'scenery': 1},
                     {'state': 'NEW', 'warned': 'sim'}):
            raw = {'var': 'VIGIL', 'npc:infai_hlvig1': [
                {'id': 'a', 'when': when, 'say': 'x', 'replies': [{'text': 'y'}]}]}
            with self.subTest(when=when), self.assertRaises(DialogueError):
                parse_dialogue(raw, ['fim'])
        both = {'var': 'VIGIL', 'npc:infai_hlvig1': [
            {'id': 'a', 'when': {'state': 'NEW'}, 'say': 'x', 'replies': [{'text': 'y'}]},
            {'id': 'b', 'when': {'state': 'NEW', 'scenery': True}, 'say': 'z',
             'replies': [{'text': 'y'}]}]}
        with self.assertRaises(DialogueError):               # both true once the quest opens
            parse_dialogue(both, ['fim'])


class SceneryTests(unittest.TestCase):
    def test_the_scenery_may_leave_at_a_step(self):
        steps = second()['steps']
        step = steps[0]['step_id']
        leaving = dict(SCENERY, until=step)
        quest = parse_quest(second(leaving, HIDDEN))
        self.assertIsNotNone(quest)
        self.assertNotIn('BEFORE_OPEN', codes(second(leaving, HIDDEN)))
        scenery = quest.presence[0]
        self.assertTrue(wanted(QuestState(), scenery, opened=False))
        self.assertFalse(wanted(QuestState(True, False, frozenset({step}), False), scenery))

    def test_only_the_scenery_talks_while_closed(self):
        doc = second(SCENERY, HIDDEN)
        tree = [{'id': 'oi', 'when': {'state': 'NEW', 'scenery': True}, 'say': 'Bom dia.',
                 'replies': [{'text': 'Bom dia.'}]}]
        offer = [{'id': 'oferta', 'when': {'state': 'NEW'}, 'say': 'Ajuda?',
                  'replies': [{'text': 'Sim.', 'effect': 'accept'}]}]
        giver = doc['giver']['npc_id']
        good = copy.deepcopy(doc)
        good['dialogue'] = {'var': 'SEGUINTE', giver: offer, 'npc:infai_morador': tree}
        self.assertNotIn('DIALOGUE', codes(good))
        bad = copy.deepcopy(doc)
        bad['dialogue'] = {'var': 'SEGUINTE', giver: offer, 'npc:infai_guarda': tree}
        self.assertIn('DIALOGUE', codes(bad))


if __name__ == '__main__':
    unittest.main()

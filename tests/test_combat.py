# SPDX-License-Identifier: Apache-2.0
"""ADR-0142: enemies that fight — the game's own scripts and spells, born hostile, and hostile
from a point of the quest (SET_HOSTILE through the gateway)."""
import copy
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))

from infinity_ai.actions.creatures import (  # noqa: E402
    ALLY_EA, ENEMY_EA, NEUTRAL_EA, build_creature, parse_sheet,
)
from infinity_ai.actions.gateway import (  # noqa: E402
    COUNT, SET_HOSTILE, SPAWN, ActionError, ActionReceipt,
)
from dataclasses import replace  # noqa: E402

from infinity_ai.quests.dialogue import parse_dialogue  # noqa: E402
from infinity_ai.quests.narrative import advance, parse_quest  # noqa: E402
from infinity_ai.quests.presence import (  # noqa: E402
    CAST_RULE, COUNT_RULES, DEFEAT_WATCH, ENTER, HOSTILE, VERIFY, WATCH_EVERY, decide, dispatch,
    turned_by_its_dialogue,
)
from infinity_ai.state.store import ROOT_BRANCH, CampaignStore  # noqa: E402
from test_creatures import SHEET, base_cre  # noqa: E402

MAGE = dict(SHEET, **{'class': 'MAGE'}, items=[],
            scripts={'class': 'MAGE5', 'race': 'GPSHOUT', 'default': 'WTASIGHT'},
            spells=[{'resref': 'SPWI112', 'count': 2}, {'resref': 'SPWI205', 'count': 2},
                    {'resref': 'SPWI212', 'count': 1}])
INFO = {'SPWI112': ('WIZARD', 1), 'SPWI205': ('WIZARD', 2), 'SPWI212': ('WIZARD', 2)}


def body_with_spell_levels():
    """A body whose memorization entries are priest 1-7, wizard 1-9 and innate, as in BG2."""
    d = bytearray(base_cre())
    mem_at, mem_n = struct.unpack_from('<II', d, 0x2A8)
    kinds = [(lvl, 0) for lvl in range(7)] + [(lvl, 1) for lvl in range(9)] + [(0, 2)]
    for i, (level, kind) in enumerate(kinds[:mem_n]):
        struct.pack_into('<HHHHII', d, mem_at + 16 * i, level, 0, 0, kind, 0, 0)
    return bytes(d)


def effects_of(d):
    """(opcode, param1, param2) of the creature's embedded effects."""
    at, n = struct.unpack_from('<II', d, 0x2C4)
    return [struct.unpack_from('<III', d, at + 0x108 * i + 0x08)[0:1]
            + struct.unpack_from('<II', d, at + 0x108 * i + 0x14) for i in range(n)]


class BuildTests(unittest.TestCase):
    def test_blind_fighting_is_an_immunity_to_blindness(self):          # ADR-0160, D5
        self.assertEqual(effects_of(self.build()), [])
        d = self.build(dict(MAGE, blind_fighting=True))
        self.assertEqual(effects_of(d), [(101, 0, 74)])
        with self.assertRaises(ActionError):
            parse_sheet(dict(MAGE, blind_fighting='sim'))

    def build(self, sheet=MAGE, **kw):
        return build_creature(body_with_spell_levels(), parse_sheet(sheet),
                              script_name='INFAI_TESTE', name_strref=20381, animation=0x6210,
                              items={}, spell_info=INFO, **kw)

    def test_scripts_spells_and_side(self):
        d = self.build()
        self.assertEqual([d[o:o + 8].rstrip(b'\0').decode() for o in range(0x248, 0x270, 8)],
                         ['', 'MAGE5', 'GPSHOUT', '', 'WTASIGHT'])
        self.assertEqual(d[0x270], NEUTRAL_EA)
        self.assertEqual(self.build(hostile=True)[0x270], ENEMY_EA)
        self.assertEqual(self.build(ally=True)[0x270], ALLY_EA)                 # ADR-0160, D2
        with self.assertRaises(ActionError):
            self.build(hostile=True, ally=True)
        known_at, known_n, mem_at, mem_n, memd_at, memd_n = struct.unpack_from('<IIIIII', d, 0x2A0)
        known = [(d[known_at + 12 * i:known_at + 12 * i + 8].rstrip(b'\0').decode(),
                  *struct.unpack_from('<HH', d, known_at + 12 * i + 8)) for i in range(known_n)]
        self.assertEqual(known, [('SPWI112', 0, 1), ('SPWI205', 1, 1), ('SPWI212', 1, 1)])
        memorized = [d[memd_at + 12 * i:memd_at + 12 * i + 8].rstrip(b'\0').decode()
                     for i in range(memd_n)]
        self.assertEqual(memorized, ['SPWI112', 'SPWI112', 'SPWI205', 'SPWI205', 'SPWI212'])
        entries = [struct.unpack_from('<HHHHII', d, mem_at + 16 * i) for i in range(mem_n)]
        wizard1 = next(e for e in entries if e[3] == 1 and e[0] == 0)
        wizard2 = next(e for e in entries if e[3] == 1 and e[0] == 1)
        self.assertEqual((wizard1[1], wizard1[4], wizard1[5]), (2, 0, 2))   # two at index 0
        self.assertEqual((wizard2[1], wizard2[4], wizard2[5]), (3, 2, 3))   # three from index 2
        for e in entries:
            if e not in (wizard1, wizard2):
                self.assertEqual((e[1], e[5]), (0, 0))
        for flag_at in range(memd_n):
            self.assertEqual(struct.unpack_from('<I', d, memd_at + 12 * flag_at + 8)[0], 1)

    def test_bad_scripts_and_spells(self):
        for change, code in ((lambda s: s.update(scripts={'pocket': 'X'}), 'BAD_SHEET_SCRIPTS'),
                             (lambda s: s.update(scripts={'class': 'MAGE 5'}), 'BAD_SHEET_SCRIPTS'),
                             (lambda s: s.update(spells=[{'resref': 'SPWI112', 'count': 0}]),
                              'BAD_SHEET_SPELLS'),
                             (lambda s: s['spells'].append({'resref': 'SPWI112'}),
                              'BAD_SHEET_SPELLS')):
            doc = copy.deepcopy(MAGE)
            change(doc)
            with self.assertRaises(ActionError) as ctx:
                parse_sheet(doc)
            self.assertEqual(ctx.exception.code, code)
        with self.assertRaises(ActionError) as ctx:                 # unknown to the build
            build_creature(body_with_spell_levels(), parse_sheet(MAGE), script_name='INFAI_T',
                           name_strref=1, animation=0x6210, items={}, spell_info={})
        self.assertEqual(ctx.exception.code, 'UNKNOWN_SPELL')
        with self.assertRaises(ActionError) as ctx:                 # no wizard level 9 slot
            build_creature(base_cre(), parse_sheet(MAGE), script_name='INFAI_T', name_strref=1,
                           animation=0x6210, items={}, spell_info=dict(INFO, SPWI112=('WIZARD', 9)))
        self.assertEqual(ctx.exception.code, 'NO_SPELL_SLOT')


class SoundsTests(unittest.TestCase):
    def test_a_silent_sheet_has_no_lines_of_the_body(self):
        body = bytearray(body_with_spell_levels())
        struct.pack_into('<i', body, 0xA4 + 4 * 26, 61799)              # "Oh... e aí?"
        loud = build_creature(bytes(body), parse_sheet(MAGE), script_name='INFAI_T',
                              name_strref=1, animation=0x6210, items={}, spell_info=INFO)
        self.assertEqual(struct.unpack_from('<i', loud, 0xA4 + 4 * 26)[0], 61799)
        quiet = build_creature(bytes(body), parse_sheet(dict(MAGE, sounds='silent')),
                               script_name='INFAI_T', name_strref=1, animation=0x6210, items={},
                               spell_info=INFO)
        self.assertEqual({struct.unpack_from('<i', quiet, 0xA4 + 4 * k)[0] for k in range(100)},
                         {-1})
        with self.assertRaises(ActionError) as ctx:
            parse_sheet(dict(MAGE, sounds='loud'))
        self.assertEqual(ctx.exception.code, 'BAD_SHEET_SOUNDS')

DOC = json.loads((ROOT / 'knowledge' / 'quests' / 'bernard-brooch.pt_BR.json').read_text())
CELL = {'presence_id': 'celula', 'cre': 'IATESTE', 'name': 'INFAI_TESTE', 'area': 'AR0406',
        'copies': 2, 'hostile_from': 'ask-unger'}


class Game:
    def __init__(self):
        self.here, self.hostile, self.writes = 0, 0, []

    def send(self, req):
        if req.op == COUNT:
            return ActionReceipt(req.action_id, 'DONE', self.here, None, self.here)
        self.writes.append(req.op)
        if req.op == 'CAST':                     # ADR-0160: how many got the order
            self.casts = getattr(self, 'casts', []) + [req.text]
            return ActionReceipt(req.action_id, 'DONE', self.here, None, self.here)
        if req.op == SET_HOSTILE:
            self.hostile = self.here
            return ActionReceipt(req.action_id, 'DONE', self.hostile, None, self.here)
        before = self.here
        if req.op == SPAWN:                      # CR-2026-051: hostile and spells with it
            self.spawns = getattr(self, 'spawns', []) + [(req.value, req.text)]
        self.here = before + req.count if req.op == SPAWN else 0
        return ActionReceipt(req.action_id, 'DONE', self.here, None, before,
                             40 + self.here, 40 + before)


class HostileFromTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        doc = copy.deepcopy(DOC)
        doc['presence'] = [CELL]
        self.quest = parse_quest(doc)
        self.quests = {self.quest.quest_id: self.quest}
        self.game, self.t = Game(), 100

    def say(self, who, text):
        self.t += 10
        advance(self.store, ROOT_BRANCH, getattr(self, 'plain', self.quests), speaker=who,
                text=text, area='AR0406', game_time=self.t)

    def rules(self):
        out = []
        for _ in range(8):
            self.t += 1
            decision, _ = decide(self.store, ROOT_BRANCH, self.quests, area='AR0406',
                                 game_time=self.t)
            if decision is None:
                break
            dispatch(self.store, ROOT_BRANCH, decision, transport=self.game,
                     templates={'IATESTE': 'INFAI_TESTE'}, game_time=self.t)
            out.append(decision.rule)
        return out

    def test_the_cell_turns_hostile_at_its_step_once(self):
        self.assertIsNone(parse_quest(dict(copy.deepcopy(DOC), presence=[
            dict(CELL, hostile_from='passo-inventado')])))
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(), [VERIFY, ENTER])                 # both, neutral for now
        self.assertEqual(self.game.hostile, 0)
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')        # the step is done
        self.assertEqual(self.rules(), [HOSTILE])
        self.assertEqual(self.game.hostile, 2)
        self.assertEqual(self.rules(), [])                              # never twice
        self.assertNotIn(HOSTILE, COUNT_RULES)
        self.assertEqual(self.game.writes, [SPAWN, SET_HOSTILE])

    def test_the_cell_casts_once_its_step_is_done_and_it_is_hostile(self):     # ADR-0160
        cast = {'at': 'ask-unger', 'spells': [{'spell': 'sppr305', 'target': 'SELF'},
                                              {'spell': 'SPPR208', 'target': 'NEAREST_ENEMY'}]}
        doc = copy.deepcopy(DOC)
        doc['presence'] = [dict(CELL, cast=cast)]
        self.quest = parse_quest(doc)
        self.quests = {self.quest.quest_id: self.quest}
        p = self.quest.presence[0]
        self.assertEqual((p.cast_at, p.casts),
                         ('ask-unger', (('SPPR305', 'SELF'), ('SPPR208', 'NEAREST_ENEMY'))))
        for bad in (dict(cast, at='START'), dict(cast, at='passo-inventado'), dict(cast, spells=[]),
                    dict(cast, spells=[{'spell': 'X', 'target': 'LEADER'}]),
                    dict(cast, spells=[{'spell': 'X', 'target': 'SELF'}] * 4), {'spells': []}):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_quest(dict(copy.deepcopy(DOC),
                                                   presence=[dict(CELL, cast=bad)])))
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(), [VERIFY, ENTER])                 # no spell before its point
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')
        self.assertEqual(self.rules(), [HOSTILE, CAST_RULE])            # hostile first, then cast
        self.assertEqual(self.rules(), [])                              # once per creation
        self.assertEqual(self.game.casts, ['SPPR305:S,SPPR208:E'])
        self.assertNotIn(CAST_RULE, COUNT_RULES)

    def test_entering_at_its_point_it_is_made_hostile_and_casts_in_the_same_request(self):
        # CR-2026-051 (lab 2026-12-14): the assassins came 30 s after the betrayal, three
        # requests after their creation; now one request makes them, turns them and casts
        doc = copy.deepcopy(DOC)
        doc['presence'] = [dict(CELL, **{'from': 'ask-unger'},
                                cast={'at': 'ask-unger',
                                      'spells': [{'spell': 'BSDARK01',
                                                  'target': 'NEAREST_ENEMY'}]})]
        self.quest = parse_quest(doc)
        self.quests = {self.quest.quest_id: self.quest}
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(), [])                              # not before its point
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')
        self.assertEqual(self.rules(), [VERIFY, ENTER])                 # no HOSTILE, no CAST
        self.assertEqual(self.game.spawns, [(1, 'BSDARK01:E')])
        self.assertEqual(self.game.writes, [SPAWN])
        self.assertEqual(self.rules(), [])                              # once per creation

    def test_entering_before_its_point_it_waits_neutral_as_before(self):  # CR-2026-051
        doc = copy.deepcopy(DOC)
        doc['presence'] = [dict(CELL, cast={'at': 'ask-unger', 'spells': [
            {'spell': 'SPPR208', 'target': 'NEAREST_ENEMY'}]})]
        self.quest = parse_quest(doc)
        self.quests = {self.quest.quest_id: self.quest}
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(), [VERIFY, ENTER])
        self.assertEqual(self.game.spawns, [(0, '')])
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')
        self.assertEqual(self.rules(), [HOSTILE, CAST_RULE])

    def with_dialogue(self, presence, *trees):
        """CR-2026-053: the quest with a dialogue whose trees (npc ids) do the step ask-unger."""
        doc = copy.deepcopy(DOC)
        doc['presence'] = presence
        q = parse_quest(doc)
        d = parse_dialogue({'var': 'TESTE', **{npc: [{'id': 'a', 'when': {'state': 'ACCEPTED'}, 'say': 'Às armas?', 'replies': [
            {'text': 'Às armas!', 'effect': 'step:ask-unger'}]}] for npc in trees}},
            [st.step_id for st in q.steps])
        self.quest = replace(q, dialogue=d)
        self.quests = {self.quest.quest_id: self.quest}
        self.plain = {q.quest_id: q}             # the box moves the plain one; same quest id

    def test_turned_by_its_own_dialogue_it_is_never_asked_hostile_again(self):
        # CR-2026-053 (lab 2026-12-14): Helmuth's own reply ran Enemy(); the SET_HOSTILE that
        # followed was a wasted trip that held the assassins back
        one = dict(CELL, copies=1, cast={'at': 'ask-unger', 'spells': [
            {'spell': 'SPPR208', 'target': 'NEAREST_ENEMY'}]})
        self.with_dialogue([one], 'npc:infai_teste')
        self.assertTrue(turned_by_its_dialogue(self.quest, self.quest.presence[0]))
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(), [VERIFY, ENTER])
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')
        self.assertEqual(self.rules(), [CAST_RULE])                     # no HOSTILE before it
        self.assertEqual(self.game.writes, [SPAWN, 'CAST'])

    def test_a_step_another_tree_also_does_still_asks_hostile(self):     # CR-2026-053
        one = dict(CELL, copies=1)
        self.with_dialogue([one], 'npc:infai_teste', 'npc:infai_outro')
        self.assertFalse(turned_by_its_dialogue(self.quest, self.quest.presence[0]))
        self.with_dialogue([dict(CELL)], 'npc:infai_teste')                 # two copies: not it
        self.assertFalse(turned_by_its_dialogue(self.quest, self.quest.presence[0]))
        self.with_dialogue([one], 'npc:infai_teste')
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.rules()
        self.with_dialogue([one], 'npc:infai_teste', 'npc:infai_outro')
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')
        self.assertEqual(self.rules(), [HOSTILE])

    def test_one_coming_in_fighting_goes_before_the_spells_of_one_there(self):  # CR-2026-053
        there = dict(CELL, copies=1, cast={'at': 'ask-unger', 'spells': [
            {'spell': 'SPPR203', 'target': 'SELF'}]})
        coming = {'presence_id': 'assassinos', 'cre': 'IAASSAS', 'name': 'INFAI_ASSAS',
                  'area': 'AR0406', 'copies': 2, 'from': 'ask-unger', 'hostile_from': 'ask-unger'}
        self.with_dialogue([there, coming], 'npc:infai_teste')
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(), [VERIFY, ENTER])                 # the one there, neutral
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')
        self.t += 1
        decision, _ = decide(self.store, ROOT_BRANCH, self.quests, area='AR0406',
                             game_time=self.t)
        self.assertEqual((decision.presence.presence_id, decision.rule), ('assassinos', VERIFY))

    def test_one_that_does_not_fight_casts_from_its_point_without_turning(self):
        doc = copy.deepcopy(DOC)
        doc['presence'] = [{k: v for k, v in CELL.items() if k != 'hostile_from'}
                           | {'cast': {'at': 'ACCEPTED',
                                       'spells': [{'spell': 'SPPR101', 'target': 'SELF'}]}}]
        self.quest = parse_quest(doc)
        self.quests = {self.quest.quest_id: self.quest}
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(), [VERIFY, ENTER])     # Garret: an ally's spell, cast as
        self.assertEqual(self.game.writes, [SPAWN])         # he is made (CR-2026-051), not turned
        self.assertEqual(self.game.spawns, [(0, 'SPPR101:S')])
        self.assertEqual(self.rules(), [])



class Many:
    """Several of our names at once, with the area's total (ADR-0143)."""

    def __init__(self):
        self.here, self.hostile, self.writes, self.other = {}, {}, [], 40

    def send(self, req):
        n = self.here.get(req.name, 0)
        total = self.other + sum(self.here.values())
        if req.op == COUNT:
            return ActionReceipt(req.action_id, 'DONE', n, None, n, total)
        self.writes.append((req.op, req.name, req.count))
        if req.op == SET_HOSTILE:
            self.hostile[req.name] = n
            return ActionReceipt(req.action_id, 'DONE', n, None, n, total)
        self.here[req.name] = n + req.count if req.op == SPAWN else 0
        return ActionReceipt(req.action_id, 'DONE', self.here[req.name], None, n,
                             self.other + sum(self.here.values()), total)


LEADER = {'presence_id': 'lider', 'cre': 'IALIDER', 'name': 'INFAI_LIDER', 'area': 'AR0406',
          'hostile_from': 'ask-unger'}
GUARDS = {'presence_id': 'guardas', 'cre': 'IAGUARDA', 'name': 'INFAI_GUARDA', 'area': 'AR0406',
          'copies': 3, 'hostile_from': 'ask-unger'}
FALLS = [{'step_id': 'lider-caiu', 'defeated': {'presence': 'lider'}, 'journal': 'O líder caiu.'},
         {'step_id': 'guardas-cairam', 'defeated': {'presence': 'guardas'},
          'journal': 'Os guardas caíram.'}]


class TogetherTests(unittest.TestCase):
    """ADR-0143: the copies come in one request, and every presence a step turns goes hostile
    before anyone's defeat is watched (lab S2d: the agents turned 25 s after Kalessia)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        doc = copy.deepcopy(DOC)
        doc['presence'] = [LEADER, GUARDS]
        doc['steps'] = doc['steps'] + FALLS
        quest = parse_quest(doc)
        self.quests = {quest.quest_id: quest}
        self.game, self.t = Many(), 100

    def say(self, who, text):
        self.t += 10
        advance(self.store, ROOT_BRANCH, self.quests, speaker=who, text=text, area='AR0406',
                game_time=self.t)

    def rules(self, limit=3):
        out = []
        for _ in range(limit):
            self.t += 1
            decision, _ = decide(self.store, ROOT_BRANCH, self.quests, area='AR0406',
                                 game_time=self.t)
            if decision is None:
                break
            dispatch(self.store, ROOT_BRANCH, decision, transport=self.game,
                     templates={'IALIDER': 'INFAI_LIDER', 'IAGUARDA': 'INFAI_GUARDA'},
                     game_time=self.t)
            out.append((decision.rule, decision.presence.presence_id))
        return out

    def test_copies_together_and_hostile_before_any_watch(self):
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.rules(limit=8)
        self.assertIn((SPAWN, 'INFAI_GUARDA', 3), self.game.writes)    # all three at once
        self.assertEqual(self.game.here, {'INFAI_LIDER': 1, 'INFAI_GUARDA': 3})
        self.say('npc:scdur', 'Quem furtou o broche de Bernard?')
        self.t += WATCH_EVERY                                          # both watches are due
        self.assertEqual(self.rules(), [(HOSTILE, 'lider'), (HOSTILE, 'guardas'),
                                        (DEFEAT_WATCH, 'lider')])
        self.assertEqual(self.game.hostile, {'INFAI_LIDER': 1, 'INFAI_GUARDA': 3})
        self.assertEqual([w for w in self.game.writes if w[0] == SPAWN],
                         [(SPAWN, 'INFAI_LIDER', 1), (SPAWN, 'INFAI_GUARDA', 3)])

    def test_a_creation_the_area_does_not_show_is_not_believed(self):
        """Lab S2d: ours seemed to rise, the area's total did not; the presence is held."""
        game = self.game
        real = game.send

        def lying(req):
            receipt = real(req)
            if req.op == SPAWN:
                return ActionReceipt(receipt.action_id, 'DONE', receipt.observed, None,
                                     receipt.before, receipt.seen_before, receipt.seen_before)
            return receipt
        game.send = lying
        self.say('npc:cre-bernard', 'Tem trabalho?')
        self.say('npc:cre-bernard', 'Aceito.')
        self.assertEqual(self.rules(limit=8), [(VERIFY, 'lider'), (ENTER, 'lider'),
                                               (VERIFY, 'guardas'), (ENTER, 'guardas')])
        decision, held = decide(self.store, ROOT_BRANCH, self.quests, area='AR0406',
                                game_time=self.t)
        self.assertIsNone(decision)                                     # never asked twice
        self.assertEqual(sorted(h.split('/')[1] for h in held),
                         ['guardas=SUSPENDED', 'lider=SUSPENDED'])

if __name__ == '__main__':
    unittest.main()

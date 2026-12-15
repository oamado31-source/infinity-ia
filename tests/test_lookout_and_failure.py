# SPDX-License-Identifier: Apache-2.0
"""ADR-0152: the lookout who runs, the quest that fails, and the step done at a point."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.actions.gateway import (  # noqa: E402
    ATTACK, COUNT, RUN, SET_HOSTILE, SPAWN, WHERE, ActionReceipt,
)
from infinity_ai.quests.narrative import (  # noqa: E402
    FAILED, REACH, advance, mark_step, parse_quest, pending_journal, state_of,
)
from infinity_ai.quests.presence import (  # noqa: E402
    ALARM, ASSAULT, HOSTAGE_LOST, LOOK, RUN_RULE, URGENT_RULES, decide, dispatch, dispatch_reach,
    fighting_presences, reach_due,
)
from infinity_ai.state.store import ROOT_BRANCH, CampaignStore  # noqa: E402

BERNARD = 'npc:cre-bernard'
DOC = json.loads((ROOT / 'knowledge' / 'quests' / 'bernard-brooch.pt_BR.json').read_text())
TEMPLATES = {'IAPIRATA': 'INFAI_PIRATA', 'IAVIGIA': 'INFAI_VIGIA', 'IAREFEM': 'INFAI_REFEM'}
PIRATES = {'presence_id': 'piratas', 'cre': 'IAPIRATA', 'name': 'INFAI_PIRATA', 'area': 'AR0406',
           'copies': 2, 'x': 500, 'y': 500}
LOOKOUT = {'presence_id': 'vigia', 'cre': 'IAVIGIA', 'name': 'INFAI_VIGIA', 'area': 'AR0406',
           'x': 300, 'y': 300, 'lookout': {'watch': 'piratas', 'to': {'x': 800, 'y': 300},
                                           'radius': 60}}
HOSTAGES = {'presence_id': 'refens', 'cre': 'IAREFEM', 'name': 'INFAI_REFEM', 'area': 'AR0406',
            'copies': 2, 'x': 100, 'y': 100}
FELL = {'step_id': 'piratas-cairam', 'defeated': {'presence': 'piratas'},
        'journal': 'Os piratas caíram.'}
FAIL = {'fact': 'O grupo foi visto e os reféns morreram. Lamente, amargo.',
        'journal': 'O vigia deu o alarme: os reféns morreram. Missão fracassada.',
        'hostages': ['refens']}


def quest(presence, steps=(), fail=FAIL):
    doc = copy.deepcopy(DOC)
    doc['presence'] = presence
    doc['steps'] = doc['steps'] + list(steps)
    if fail is not None:
        doc['fail'] = fail
    return parse_quest(doc)


class Game:
    """Our creatures by name, their points and the leader's; RUN moves nothing by itself."""

    def __init__(self):
        self.here, self.pos, self.leader, self.writes = {}, {}, (0, 0), []
        self.party = None             # the visible member's point the game gives (None: nobody)
        self.hostile = {}             # how many of a name the game turned hostile (attacked)

    def send(self, req):
        n = self.here.get(req.name, 0)
        if req.op == COUNT:
            return ActionReceipt(req.action_id, 'DONE', n, None, n,
                                 hostile=self.hostile.get(req.name, 0))
        if req.op == WHERE:
            if req.name == 'INFAI_LEADER':
                return ActionReceipt(req.action_id, 'DONE', 1, None, 1, None, None, *self.leader)
            if req.name in ('INFAI_PARTY_NEAR', 'INFAI_PARTY_FAR'):
                if self.party is None:
                    return ActionReceipt(req.action_id, 'DONE', 0, None, 0)
                return ActionReceipt(req.action_id, 'DONE', 1, None, 1, None, None, *self.party)
            x, y = self.pos.get(req.name, (300, 300))
            return ActionReceipt(req.action_id, 'DONE', n, None, n, None, None,
                                 x if n else None, y if n else None)
        self.writes.append((req.op, req.name))
        if req.op == SPAWN and req.value:               # CR-2026-051: made hostile as made
            self.hostile_at_birth = getattr(self, 'hostile_at_birth', set()) | {req.name}
        if req.op in (RUN, SET_HOSTILE, ATTACK) and n == 0:        # the module: none alive
            return ActionReceipt(req.action_id, 'REFUSED', 0, 'NOT_FOUND')
        if req.op in (RUN, SET_HOSTILE, ATTACK):
            return ActionReceipt(req.action_id, 'DONE', n, None, n)
        if req.op in ('CALL', 'NOTICE'):                 # shown: the shout, the failure line
            return ActionReceipt(req.action_id, 'DONE', 1, None, 1)
        self.here[req.name] = n + req.count if req.op == SPAWN else 0
        return ActionReceipt(req.action_id, 'DONE', self.here[req.name], None, n,
                             40 + self.here[req.name], 40 + n)


class FormatTests(unittest.TestCase):
    def test_lookout_and_fail_are_strict(self):
        q = quest([PIRATES, LOOKOUT, HOSTAGES], [FELL])
        look = q.presence[1]
        self.assertEqual((look.lookout_watch, look.lookout_x, look.lookout_y, look.lookout_radius),
                         ('piratas', 800, 300, 60))
        self.assertEqual(q.fail_hostages, ('refens',))
        bad_lookouts = ({'watch': 'ninguem', 'to': {'x': 1, 'y': 1}},
                        {'watch': 'vigia', 'to': {'x': 1, 'y': 1}},          # itself
                        {'watch': 'piratas', 'to': {'x': 1, 'y': 1}, 'radius': 10},
                        {'watch': 'piratas'})
        for bad in bad_lookouts:
            with self.subTest(lookout=bad):
                self.assertIsNone(quest([PIRATES, {**LOOKOUT, 'lookout': bad}, HOSTAGES]))
        self.assertIsNone(quest([PIRATES, {**LOOKOUT, 'hostile_from': 'ACCEPTED'}, HOSTAGES]))
        spread = quest([{**PIRATES, 'spots': [{'x': 1, 'y': 2}, {'x': 3, 'y': 4}]}, HOSTAGES])
        self.assertEqual(spread.presence[0].spots, ((1, 2), (3, 4)))
        self.assertIsNone(quest([{**PIRATES, 'spots': [{'x': 1, 'y': 2}]}, HOSTAGES]))  # 1 of 2
        self.assertIsNone(quest([PIRATES, {**LOOKOUT, 'area': 'AR0300'}, HOSTAGES]))
        self.assertIsNone(quest([PIRATES, LOOKOUT, HOSTAGES], fail=None))   # a lookout needs fail
        self.assertIsNone(quest([PIRATES, HOSTAGES], fail={**FAIL, 'hostages': ['ninguem']}))
        reach = {'step_id': 'no-conves', 'reach': {'area': 'AR0406', 'x': 10, 'y': 10,
                                                   'radius': 90}, 'journal': 'No convés.'}
        step = quest([PIRATES, HOSTAGES], [reach]).steps[-1]
        self.assertEqual((step.kind, step.area, step.x, step.y, step.radius),
                         (REACH, 'AR0406', 10, 10, 90))
        self.assertIsNone(quest([PIRATES, HOSTAGES], [{**reach, 'reach': {
            'area': 'AR0406', 'x': 10, 'y': 10, 'radius': 500}}]))


class LookoutTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        self.t = 100
        self.game = Game()

    def use(self, *presence, steps=(FELL,)):
        q = quest(list(presence), steps)
        self.quests = {q.quest_id: q}
        self.qid = q.quest_id

    def accept(self):
        for text in ('Você tem algum trabalho para nós?', 'Aceito.'):
            self.t += 10
            advance(self.store, ROOT_BRANCH, self.quests, speaker=BERNARD, text=text,
                    area='AR0406', game_time=self.t)

    def step(self, dt=31):
        self.t += dt
        decision, _ = decide(self.store, ROOT_BRANCH, self.quests, area='AR0406',
                             game_time=self.t)
        if decision is None:
            return None
        dispatch(self.store, ROOT_BRANCH, decision, transport=self.game, templates=TEMPLATES,
                 game_time=self.t)
        return decision.rule

    def settle(self, limit=12):
        out = []
        for _ in range(limit):
            rule = self.step()
            if rule is None:
                break
            out.append(rule)
        return out

    def state(self):
        return state_of(self.store, ROOT_BRANCH, self.qid)

    def test_the_lookout_runs_at_the_first_casualty_and_the_alarm_fails_the_quest(self):
        self.use(PIRATES, LOOKOUT, HOSTAGES)
        self.accept()
        self.settle()
        self.assertEqual(self.game.here, {'INFAI_PIRATA': 2, 'INFAI_VIGIA': 1, 'INFAI_REFEM': 2})
        self.assertNotIn((RUN, 'INFAI_VIGIA'), self.game.writes)      # nobody fell yet
        self.game.here['INFAI_PIRATA'] = 1                             # the first casualty
        rules = [self.step(91) for _ in range(3)]
        self.assertIn(RUN_RULE, rules)
        self.assertIn((RUN, 'INFAI_VIGIA'), self.game.writes)
        self.game.pos['INFAI_VIGIA'] = (500, 300)                      # on the way
        self.assertEqual(self.step(), LOOK)
        self.assertFalse(self.state().failed)
        self.game.pos['INFAI_VIGIA'] = (790, 310)                      # at the hatch
        self.assertEqual(self.step(), LOOK)
        self.assertEqual(self.step(), ALARM)
        self.assertTrue(self.state().failed)
        self.assertEqual(self.state().label(), 'FALHOU')
        self.assertEqual(self.game.writes[-1], ('DESPAWN', 'INFAI_VIGIA'))  # down the hatch, at once
        self.assertNotIn('INFAI_VIGIA', {k for k, v in self.game.here.items() if v})
        rest = self.settle()                                           # the lookout and the
        self.assertIn(('DESPAWN', 'INFAI_VIGIA'), self.game.writes)    # hostages go; the
        self.assertIn(('DESPAWN', 'INFAI_REFEM'), self.game.writes)    # pirates stay (D3)
        self.assertNotIn(('DESPAWN', 'INFAI_PIRATA'), self.game.writes)
        self.assertNotIn(ALARM, rest)
        failed = [e for e in self.store.visible_events(ROOT_BRANCH, FAILED)]
        self.assertEqual(failed[0].payload['reason'], 'ALARM:vigia')

    def test_the_lookout_runs_first_when_its_deck_turns(self):
        """Test 2026-11-30: the lookout stood still 22 s while the deck fought; it runs at the
        moment the watched presence's point turns it, before the HOSTILE of that presence."""
        deck = {'step_id': 'no-conves', 'reach': {'area': 'AR0406', 'x': 10, 'y': 10,
                                                  'radius': 90}, 'journal': 'No convés.'}
        self.use({**PIRATES, 'hostile_from': 'no-conves'}, LOOKOUT, HOSTAGES, steps=(FELL, deck))
        self.accept()
        self.settle()                                                  # all made, all calm
        self.assertNotIn((RUN, 'INFAI_VIGIA'), self.game.writes)
        mark_step(self.store, ROOT_BRANCH, self.quests[self.qid], 'no-conves', game_time=self.t)
        rules = self.settle()
        self.assertEqual(rules[:2], [RUN_RULE, 'HOSTILE'])

    def test_killed_before_their_point_they_fall_and_never_come_back(self):
        """Test 2026-11-30: the party killed the deck and the lookout before the deck turned:
        turning nobody is no hold on the presence, the fall is seen, and nobody is made again."""
        deck = {'step_id': 'no-conves', 'reach': {'area': 'AR0406', 'x': 10, 'y': 10,
                                                  'radius': 90}, 'journal': 'No convés.'}
        self.use({**PIRATES, 'hostile_from': 'no-conves'}, LOOKOUT, HOSTAGES, steps=(FELL, deck))
        self.accept()
        self.settle()
        spawned = sum(1 for w in self.game.writes if w[0] == 'SPAWN_CREATURE')
        self.game.here['INFAI_PIRATA'] = self.game.here['INFAI_VIGIA'] = 0     # all killed
        mark_step(self.store, ROOT_BRANCH, self.quests[self.qid], 'no-conves', game_time=self.t)
        self.settle()
        self.assertIn('piratas-cairam', self.state().steps_done)
        self.assertEqual(sum(1 for w in self.game.writes if w[0] == 'SPAWN_CREATURE'), spawned)
        self.assertEqual(list(self.store.visible_events(ROOT_BRANCH, 'QuestPresenceSuspended')), [])
        self.assertFalse(self.state().failed)

    def test_attacked_from_the_boat_the_pirates_fight_and_the_lookout_runs_and_shouts(self):
        """ADR-0152 (lab): a spell or an arrow from the boat, before anyone boards."""
        fight = {**PIRATES, 'hostile_from': 'piratas-cairam'}        # a point never reached here
        shouting = {**LOOKOUT, 'lookout': {**LOOKOUT['lookout'], 'shout': 67322}}
        self.use(fight, shouting, HOSTAGES)
        self.accept()
        self.settle()
        self.assertNotIn((SET_HOSTILE, 'INFAI_PIRATA'), self.game.writes)
        self.game.hostile['INFAI_PIRATA'] = 1                         # hurt, the game turned it
        rules = [self.step(91) for _ in range(4)]
        self.assertIn('HOSTILE', rules)
        self.assertIn(RUN_RULE, rules)
        self.assertIn(('CALL', 'INFAI_VIGIA'), self.game.writes)      # "Intrusos! Às armas!"

    def test_the_failure_is_shown_at_once(self):
        self.use(PIRATES, LOOKOUT, HOSTAGES)
        self.accept()
        self.settle()
        self.game.here['INFAI_REFEM'] = 1
        for _ in range(4):
            self.step(91)
        self.assertIn(('NOTICE', 'INFAI_PARTY'), self.game.writes)
        self.assertTrue(self.state().failed)

    def test_a_lookout_turned_on_by_its_pirates_turning_hostile(self):
        self.use({**PIRATES, 'hostile_from': 'ACCEPTED'}, LOOKOUT, HOSTAGES)
        self.accept()
        rules = self.settle()
        # CR-2026-051: entering after their point, they are made hostile in the same request
        self.assertIn('INFAI_PIRATA', self.game.hostile_at_birth)
        self.assertNotIn((SET_HOSTILE, 'INFAI_PIRATA'), self.game.writes)
        self.assertIn(RUN_RULE, rules)                                 # no casualty needed

    def test_the_pirates_of_the_hold_attack_the_hostages_once(self):
        """ADR-0152 (the maintainer's adjustment): seen, they run to the hostages."""
        hold = {**PIRATES, 'hostile_from': 'ACCEPTED', 'assault': {'targets': ['refens']}}
        self.use(hold, HOSTAGES)
        self.accept()
        rules = self.settle()
        self.assertIn('INFAI_PIRATA', self.game.hostile_at_birth)       # CR-2026-051
        self.assertLess(rules.index('ENTER'), rules.index(ASSAULT))
        self.assertEqual(self.game.writes.count((ATTACK, 'INFAI_PIRATA')), 1)
        self.settle()
        self.assertEqual(self.game.writes.count((ATTACK, 'INFAI_PIRATA')), 1)   # never twice

    def test_assault_is_strict(self):
        self.assertIsNone(quest([{**PIRATES, 'assault': {'targets': ['refens']}}, HOSTAGES]))
        bad = ({'targets': []}, {'targets': ['ninguem']}, {'targets': ['piratas']},
               {'alvos': ['refens']})
        for raw in bad:
            with self.subTest(assault=raw):
                self.assertIsNone(quest([{**PIRATES, 'hostile_from': 'ACCEPTED', 'assault': raw},
                                         HOSTAGES]))
        self.assertIsNone(quest([{**PIRATES, 'hostile_from': 'ACCEPTED',
                                  'assault': {'targets': ['refens']}},
                                 {**HOSTAGES, 'area': 'AR0300'}]))           # another area

    def test_a_lookout_cut_down_on_the_way_fails_nothing(self):
        self.use(PIRATES, LOOKOUT, HOSTAGES)
        self.accept()
        self.settle()
        self.game.here['INFAI_PIRATA'] = 1
        for _ in range(3):
            self.step(91)
        self.game.here['INFAI_VIGIA'] = 0                              # the group got him
        self.settle()
        self.assertFalse(self.state().failed)

    def test_a_dead_hostage_fails_the_quest(self):
        self.use(PIRATES, LOOKOUT, HOSTAGES)
        self.accept()
        self.settle()
        self.game.here['INFAI_REFEM'] = 1
        rules = [self.step(91) for _ in range(4)]
        self.assertIn(HOSTAGE_LOST, rules)
        self.assertTrue(self.state().failed)

    def test_after_failing_the_giver_tells_the_news_and_nothing_moves(self):
        self.use(PIRATES, LOOKOUT, HOSTAGES)
        self.accept()
        self.settle()
        self.game.here['INFAI_REFEM'] = 1
        for _ in range(4):
            self.step(91)
        turn = advance(self.store, ROOT_BRANCH, self.quests, speaker=BERNARD,
                       text='Unger viu um batedor novato nas Docas.', area='AR0406',
                       game_time=self.t)
        self.assertEqual((turn.facts, turn.fresh), ((FAIL['fact'],), (FAIL['fact'],)))
        self.assertFalse(self.state().resolved)
        lines = [line for _, _, line in pending_journal(self.store, ROOT_BRANCH, self.quests)]
        self.assertIn(FAIL['journal'], lines)


class JournalTests(unittest.TestCase):
    def test_no_line_of_a_quest_not_taken_on_this_branch(self):
        """(lab) lines of steps done in another play showed up in a save where the quest was new."""
        with tempfile.TemporaryDirectory() as tmp:
            store = CampaignStore.open(Path(tmp) / 'c.sqlite3', 'lab')
            try:
                q = quest([PIRATES, HOSTAGES], [FELL])
                quests = {q.quest_id: q}
                mark_step(store, ROOT_BRANCH, q, 'piratas-cairam', game_time=5)
                self.assertEqual(pending_journal(store, ROOT_BRANCH, quests), ())
                for i, text in enumerate(('Você tem algum trabalho para nós?', 'Aceito.')):
                    advance(store, ROOT_BRANCH, quests, speaker=BERNARD, text=text,
                            area='AR0406', game_time=10 + i)
                self.assertEqual([s for _, s, _ in pending_journal(store, ROOT_BRANCH, quests)],
                                 ['piratas-cairam'])
            finally:
                store.close()

    def test_the_curated_name_goes_to_the_box(self):
        from infinity_ai.bridge.talk import render_reply
        from infinity_ai.canon.pack import load_partition
        from infinity_ai.personality.identity import load_curations
        self.assertIn('name = "Tobin"', render_reply('0-1-1', 'Só de noite.', 'Tobin'))
        self.assertNotIn('name =', render_reply('0-1-1', 'Só de noite.'))
        cur = load_curations(load_partition(1369))
        self.assertEqual(cur['npc:infai_tobin'].display_name, 'Tobin')
        self.assertEqual(cur['npc:infai_saelra'].display_name, 'Saelra Maré-Rubra')


class ReachTests(unittest.TestCase):
    """ADR-0152 (lab): Imoen boarded hidden and showed up on the deck while the leader was still in
    the boat; any VISIBLE member off the boat counts (the module leaves out the hidden ones)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        reach = {'step_id': 'no-conves', 'reach': {'area': 'IA0002', 'x': 1463, 'y': 1142,
                                                   'radius': 120, 'away': True},
                 'journal': 'No convés.'}
        q = quest([PIRATES, HOSTAGES], [reach])
        self.quests = {q.quest_id: q}
        self.qid = q.quest_id
        for i, text in enumerate(('Você tem algum trabalho para nós?', 'Aceito.')):
            advance(self.store, ROOT_BRANCH, self.quests, speaker=BERNARD, text=text,
                    area='AR0406', game_time=10 + i)
        self.game = Game()

    def reach(self, t):
        due = reach_due(self.store, ROOT_BRANCH, self.quests, area='IA0002')
        return dispatch_reach(self.store, ROOT_BRANCH, *due, transport=self.game, game_time=t)

    def test_a_visible_member_off_the_boat_is_seen(self):
        self.game.party = (1480, 1150)                 # everyone in the boat
        self.assertEqual(self.reach(100), 'HOST_CONFIRMED')
        self.assertEqual(self.reach(110), 'WAIT')      # asked a moment ago
        self.game.party = None                         # one climbs hidden: nobody seen off it
        self.assertEqual(self.reach(140), 'HOST_CONFIRMED')
        self.assertNotIn('no-conves', state_of(self.store, ROOT_BRANCH, self.qid).steps_done)
        self.game.party = (1200, 980)                  # she shows up on the deck
        self.assertEqual(self.reach(180), 'REACHED')
        self.assertIn('no-conves', state_of(self.store, ROOT_BRANCH, self.qid).steps_done)
        self.assertIsNone(reach_due(self.store, ROOT_BRANCH, self.quests, area='IA0002'))

    def test_seen_on_arrival_unless_hidden(self):
        # teste 2026-11-30 (mantenedor): no meio e no porao o grupo e visto ao chegar, salvo quem
        # desce escondido ou invisivel
        q = quest([PIRATES, HOSTAGES], [{'step_id': 'no-meio', 'journal': 'x', 'reach': {
            'area': 'IA0002', 'seen': True}}])
        self.quests, self.qid = {q.quest_id: q}, q.quest_id
        step = q.steps[-1]
        self.assertTrue(step.away)
        self.assertEqual((step.x, step.y), (0, 0))
        self.game.party = None                         # everyone came down hidden
        self.assertEqual(self.reach(100), 'HOST_CONFIRMED')
        self.assertNotIn('no-meio', state_of(self.store, ROOT_BRANCH, self.qid).steps_done)
        self.game.party = (573, 265)                   # one shows up, right at the ladder
        self.assertEqual(self.reach(140), 'REACHED')
        for bad in ({'area': 'IA0002', 'seen': False},
                    {'area': 'IA0002', 'seen': True, 'x': 1}):
            self.assertIsNone(quest([PIRATES, HOSTAGES], [{'step_id': 'no-meio', 'journal': 'x',
                                                          'reach': bad}]))

    def test_what_the_party_sees_is_urgent(self):
        # teste 2026-11-30: Entangle provoked the deck and the pirates turned two minutes later,
        # behind the lookout's run, the party's point and the save sync
        self.assertEqual(set(URGENT_RULES), {ALARM, HOSTAGE_LOST, RUN_RULE, 'HOSTILE', ASSAULT})

    def test_who_fights_goes_to_the_module(self):
        # teste 2026-11-30: the presences that fight, for the module to turn a provoked group
        fighters = {**PIRATES, 'hostile_from': 'no-conves'}
        q = quest([fighters, HOSTAGES], [{'step_id': 'no-conves', 'journal': 'x', 'reach': {
            'area': 'AR0406', 'seen': True}}])
        self.assertIsNotNone(q)
        self.assertEqual(fighting_presences(self.store, ROOT_BRANCH, {q.quest_id: q}),
                         (('AR0406', 'INFAI_PIRATA', None, -1, -1, True, -1, -1, 0, False, -1, ''),))
        # the deck: seen off the boat (the step's point, `away`), with its lookout
        watched = quest([fighters, LOOKOUT, HOSTAGES], [{'step_id': 'no-conves', 'journal': 'x',
                                                         'reach': {'area': 'AR0406', 'x': 1463,
                                                                   'y': 1142, 'radius': 120,
                                                                   'away': True}}])
        self.assertEqual(fighting_presences(self.store, ROOT_BRANCH, {watched.quest_id: watched}),
                         (('AR0406', 'INFAI_PIRATA', 'INFAI_VIGIA', 800, 300, True,
                           1463, 1142, 120, True, -1, ''),))
        # the hold: who attacks the hostages goes to the module too, and a fighter appearing after
        # its point is urgent (the efreeti came after the whole fight)
        attackers = {**fighters, 'assault': {'targets': ['refens']}}
        hold = quest([attackers, HOSTAGES], [{'step_id': 'no-conves', 'journal': 'x', 'reach': {
            'area': 'AR0406', 'seen': True}}])
        self.assertEqual(fighting_presences(self.store, ROOT_BRANCH, {hold.quest_id: hold})[0][11],
                         'INFAI_REFEM')
        from infinity_ai.quests.presence import ENTER, Decision, is_urgent
        self.assertTrue(is_urgent(Decision(hold.quest_id, hold.presence[0], ENTER)))
        self.assertFalse(is_urgent(Decision(hold.quest_id, hold.presence[1], ENTER)))
        self.assertTrue(is_urgent(Decision(hold.quest_id, hold.presence[1], ALARM)))
        self.assertFalse(is_urgent(None))
        from infinity_ai.quests.presence import VERIFY
        late = quest([{**attackers, 'from': 'no-conves'}, HOSTAGES], [{'step_id': 'no-conves',
                     'journal': 'x', 'reach': {'area': 'AR0406', 'seen': True}}])
        self.assertTrue(is_urgent(Decision(late.quest_id, late.presence[0], VERIFY)))  # the efreeti
        self.assertFalse(is_urgent(Decision(hold.quest_id, hold.presence[0], VERIFY)))  # at accept
        # a step in another area does not make it see
        far = quest([fighters, HOSTAGES], [{'step_id': 'no-conves', 'journal': 'x', 'reach': {
            'area': 'IA0002', 'seen': True}}])
        self.assertFalse(fighting_presences(self.store, ROOT_BRANCH, {far.quest_id: far})[0][5])
        # once its point is done, whoever appears comes in fighting: it sees anywhere (the efreeti)
        from infinity_ai.quests.narrative import mark_step
        mark_step(self.store, ROOT_BRANCH, watched, 'no-conves', game_time=50)
        self.assertEqual(fighting_presences(self.store, ROOT_BRANCH,
                                            {watched.quest_id: watched})[0][5:10],
                         (True, -1, -1, 0, False))
        with tempfile.TemporaryDirectory() as tmp:                  # a branch where it is not accepted
            fresh = CampaignStore.open(Path(tmp) / 'c.sqlite3', 'lab')
            try:
                self.assertEqual(fighting_presences(fresh, ROOT_BRANCH, {q.quest_id: q}), ())
            finally:
                fresh.close()

    def test_near_mode_still_works(self):
        q = quest([PIRATES, HOSTAGES], [{'step_id': 'ponte', 'journal': 'x', 'reach': {
            'area': 'IA0002', 'x': 100, 'y': 100, 'radius': 60}}])
        self.assertFalse(q.steps[-1].away)


if __name__ == '__main__':
    unittest.main()

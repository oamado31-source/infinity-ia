# SPDX-License-Identifier: Apache-2.0
"""CR-2026-055: the step done some rounds later, the drawn targets and the ally that attacks."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))

from infinity_ai.actions.gateway import ATTACK  # noqa: E402
from infinity_ai.quests.narrative import (  # noqa: E402
    ROUND_TICKS, WAIT, fail_quest, mark_step, pending_journal, state_of, waited,
)
from infinity_ai.quests.presence import ASSAULT, assault_order, decide, dispatch  # noqa: E402
from infinity_ai.state.store import ROOT_BRANCH, CampaignStore  # noqa: E402
from test_lookout_and_failure import (  # noqa: E402
    BERNARD, FELL, HOSTAGES, PIRATES, TEMPLATES, Game, quest as _quest,
)
from infinity_ai.quests.narrative import advance  # noqa: E402


def quest(presence, steps=()):
    five = any(p.get('presence_id') == 'refem0' for p in presence)
    return _quest(presence, steps, fail=FAIL5 if five else None)

FIVE = [{'presence_id': f'refem{i}', 'cre': f'IAREF{i}', 'name': f'INFAI_REFEM{i}', 'area': 'AR0406',
         'x': 100 + 10 * i, 'y': 100} for i in range(5)]
FAIL5 = {'fact': 'Um refugiado morreu. Lamente.', 'journal': 'Um refugiado morreu.',
         'hostages': [f'refem{i}' for i in range(5)]}
OGRES = {**PIRATES, 'hostile_from': 'ACCEPTED',
         'assault': {'targets': [f'refem{i}' for i in range(5)], 'pick': 'RANDOM'}}
HELP = {'step_id': 'ajuda', 'wait': {'rounds': 5}, 'after': ['ataque'],
        'journal': 'A patrulha chegou.'}
START = {'step_id': 'ataque', 'arrive': {'area': 'AR0406'}, 'journal': 'O ataque começou.'}
PATROL = {'presence_id': 'patrulha', 'cre': 'IAPATRUL', 'name': 'INFAI_PATRULHA',
          'area': 'AR0406', 'from': 'ajuda', 'copies': 2, 'x': 900, 'y': 900,
          'assault': {'targets': ['piratas'], 'pick': 'RANDOM'}}


class FormatTests(unittest.TestCase):
    def test_a_wait_step_is_strict(self):
        q = quest([PIRATES, HOSTAGES], [START, HELP])
        self.assertEqual((q.steps[-1].kind, q.steps[-1].rounds), (WAIT, 5))
        bad = ({**HELP, 'after': []}, {**HELP, 'wait': {'rounds': 0}},
               {**HELP, 'wait': {'rounds': 21}}, {**HELP, 'wait': {'rounds': True}},
               {**HELP, 'wait': {'rounds': 5, 'x': 1}}, {**HELP, 'defeated': {'presence': 'x'}},
               {**HELP, 'npc_id': BERNARD})
        for raw in bad:
            with self.subTest(step=raw):
                self.assertIsNone(quest([PIRATES, HOSTAGES], [START, raw]))

    def test_a_drawn_assault_takes_up_to_eight_and_an_ordered_one_four(self):
        q = quest([OGRES] + FIVE)
        self.assertTrue(q.presence[0].assault_random)
        self.assertEqual(len(q.presence[0].assault), 5)
        ordered = {**OGRES, 'assault': {'targets': [f'refem{i}' for i in range(5)]}}
        self.assertIsNone(quest([ordered] + FIVE))
        self.assertIsNone(quest([{**OGRES, 'assault': {**OGRES['assault'], 'pick': 'ANY'}}]
                                + FIVE))

    def test_an_ally_attacks_only_those_that_fight(self):
        q = quest([{**PIRATES, 'hostile_from': 'ACCEPTED'}, HOSTAGES, START, HELP][:2]
                  + [PATROL], [START, HELP])
        self.assertIsNotNone(q)
        self.assertIsNone(quest([PIRATES, HOSTAGES, PATROL], [START, HELP]))     # not fighters
        self.assertIsNone(quest([{**PIRATES, 'hostile_from': 'ACCEPTED'}, HOSTAGES,
                                 {**PATROL, 'assault': {'targets': ['refens']}}], [START, HELP]))


class RoundsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = CampaignStore.open(Path(tmp.name) / 'c.sqlite3', 'lab')
        self.addCleanup(self.store.close)
        self.game = Game()
        self.t = 100

    def use(self, presence, steps):
        q = quest(presence, steps)
        self.quests, self.q = {q.quest_id: q}, q

    def accept(self):
        for text in ('Você tem algum trabalho para nós?', 'Aceito.'):
            self.t += 10
            advance(self.store, ROOT_BRANCH, self.quests, speaker=BERNARD, text=text,
                    area='AR0406', game_time=self.t)

    def test_the_help_comes_some_rounds_after_the_attack_began(self):
        self.use([PIRATES, HOSTAGES], [START, HELP])
        self.accept()
        mark_step(self.store, ROOT_BRANCH, self.q, 'ataque', game_time=1000)
        self.assertEqual(waited(self.store, ROOT_BRANCH, self.quests,
                                game_time=1000 + 5 * ROUND_TICKS - 1), ())
        self.assertEqual(waited(self.store, ROOT_BRANCH, self.quests,
                                game_time=1000 + 5 * ROUND_TICKS),
                         (f'{self.q.quest_id}:ajuda',))
        self.assertIn('ajuda', state_of(self.store, ROOT_BRANCH, self.q.quest_id).steps_done)
        self.assertEqual(waited(self.store, ROOT_BRANCH, self.quests, game_time=9999), ())  # once
        self.assertIn((self.q.quest_id, 'ajuda', 'A patrulha chegou.'),
                      pending_journal(self.store, ROOT_BRANCH, self.quests))

    def test_no_help_before_the_attack_nor_after_a_failure(self):
        self.use([PIRATES, HOSTAGES], [START, HELP])
        self.accept()
        self.assertEqual(waited(self.store, ROOT_BRANCH, self.quests, game_time=99999), ())
        mark_step(self.store, ROOT_BRANCH, self.q, 'ataque', game_time=1000)
        fail_quest(self.store, ROOT_BRANCH, self.q, reason='HOSTAGE_LOST', game_time=1100)
        self.assertEqual(waited(self.store, ROOT_BRANCH, self.quests, game_time=99999), ())
        self.assertEqual(waited(self.store, ROOT_BRANCH, self.quests, game_time=None), ())

    def test_the_draw_is_the_same_on_a_branch_and_sends_at_most_four(self):
        # as in the outpost: the refugees are there first, the ogres come later
        self.use([{**OGRES, 'from': 'ataque', 'hostile_from': 'ataque'}] + FIVE, [START])
        ogres = self.q.presence[0]
        first = assault_order(ROOT_BRANCH, self.q, ogres)
        self.assertEqual(sorted(first), sorted(ogres.assault))
        self.assertEqual(assault_order(ROOT_BRANCH, self.q, ogres), first)
        draws = {assault_order(f'br-{i}', self.q, ogres) for i in range(20)}
        self.assertGreater(len(draws), 1)                       # another branch draws again
        sent = []
        real = self.game.send

        def send(req):
            if req.op == ATTACK:
                sent.append(req.target.split(','))
            return real(req)
        self.game.send = send
        self.accept()
        for round_ in range(40):
            if round_ == 15:
                mark_step(self.store, ROOT_BRANCH, self.q, 'ataque', game_time=self.t)
            self.t += 31
            decision, _ = decide(self.store, ROOT_BRANCH, self.quests, area='AR0406',
                                 game_time=self.t)
            if decision is None:
                continue
            dispatch(self.store, ROOT_BRANCH, decision, transport=self.game,
                     templates={**TEMPLATES, **{f'IAREF{i}': f'INFAI_REFEM{i}'
                                                for i in range(5)}}, game_time=self.t)
        self.assertEqual(len(sent), 1)
        by_id = {p.presence_id: p.name for p in self.q.presence}
        self.assertEqual(sent[0], [by_id[t] for t in first][:4])

    def test_the_patrol_attacks_the_ones_alive_once_in_place(self):
        fighters = {**PIRATES, 'hostile_from': 'ACCEPTED'}
        self.use([fighters, HOSTAGES, PATROL], [START, HELP])
        self.accept()
        mark_step(self.store, ROOT_BRANCH, self.q, 'ataque', game_time=self.t)
        rules = []
        for _ in range(30):
            self.t += 31
            waited(self.store, ROOT_BRANCH, self.quests, game_time=self.t)
            decision, _ = decide(self.store, ROOT_BRANCH, self.quests, area='AR0406',
                                 game_time=self.t)
            if decision is None:
                continue
            dispatch(self.store, ROOT_BRANCH, decision, transport=self.game,
                     templates={**TEMPLATES, 'IAPATRUL': 'INFAI_PATRULHA'}, game_time=self.t)
            rules.append((decision.rule, decision.presence.presence_id))
        self.assertIn((ASSAULT, 'patrulha'), rules)
        self.assertEqual(self.game.writes.count((ATTACK, 'INFAI_PATRULHA')), 1)
        self.assertEqual(self.game.here.get('INFAI_PATRULHA'), 2)


if __name__ == '__main__':
    unittest.main()


class CheckerAndCampaignTests(unittest.TestCase):
    """The authoring checker agrees with the loader, and the lab reads the campaigns' people."""

    def doc(self, presence, steps):
        import copy
        from test_lookout_and_failure import DOC
        d = copy.deepcopy(DOC)
        d['presence'], d['steps'] = presence, d['steps'] + list(steps)
        five = any(p.get('presence_id') == 'refem0' for p in presence)
        if five:
            d['fail'] = FAIL5
        return d

    def test_the_checker_agrees_with_the_loader(self):
        from infinity_ai.quests.authoring import check_quest
        from infinity_ai.quests.narrative import parse_quest
        fighters = {**PIRATES, 'hostile_from': 'ACCEPTED'}
        good = (self.doc([fighters, HOSTAGES, PATROL], [START, HELP]),
                self.doc([OGRES] + FIVE, []))
        bad = (self.doc([PIRATES, HOSTAGES], [START, {**HELP, 'after': []}]),
               self.doc([PIRATES, HOSTAGES], [START, {**HELP, 'wait': {'rounds': 30}}]),
               self.doc([PIRATES, HOSTAGES, PATROL], [START, HELP]),
               self.doc([{**OGRES, 'assault': {'targets': [f'refem{i}' for i in range(5)]}}]
                        + FIVE, []))
        for d in good:
            self.assertTrue(check_quest(d).ok, [str(e) for e in check_quest(d).errors])
            self.assertIsNotNone(parse_quest(d))
        for d in bad:
            self.assertFalse(check_quest(d).ok)
            self.assertIsNone(parse_quest(d))

    def test_the_lab_reads_the_campaign_people_and_the_repo_wins(self):
        import json as _json
        from infinity_ai.canon.pack import load_partition
        from infinity_ai.personality.identity import (
            DEFAULT_CURATION_DIR, load_curations, load_with_campaigns,
        )
        pack = load_partition(1369)
        some = sorted(Path(DEFAULT_CURATION_DIR).glob('*.json'))[0]
        repo_doc = _json.loads(some.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'vale' / 'npcs'
            folder.mkdir(parents=True)
            mine = {**repo_doc, 'npc_id': 'npc:infai_teste_vale', 'display_name': 'Teste'}
            (folder / 'a.json').write_text(_json.dumps(mine), encoding='utf-8')
            clash = {**repo_doc, 'display_name': 'Outro'}
            (folder / 'b.json').write_text(_json.dumps(clash), encoding='utf-8')
            got = load_with_campaigns(pack, campaigns=Path(tmp))
            self.assertIn('npc:infai_teste_vale', got)
            self.assertEqual(got[repo_doc['npc_id']], load_curations(pack)[repo_doc['npc_id']])
            self.assertNotIn('npc:infai_teste_vale', load_curations(pack))      # repo only
            self.assertEqual(load_with_campaigns(pack, campaigns=Path(tmp) / 'nada'),
                             load_curations(pack))


class UrgencyTests(unittest.TestCase):
    def test_the_patrol_that_comes_to_a_fight_is_urgent_and_a_hostage_is_not(self):
        from infinity_ai.quests.presence import ENTER, VERIFY, Decision, is_urgent
        q = quest([{**PIRATES, 'hostile_from': 'ACCEPTED'}, HOSTAGES, PATROL], [START, HELP])
        patrol, hostages = q.presence[2], q.presence[1]
        self.assertTrue(is_urgent(Decision(q.quest_id, patrol, ENTER)))
        self.assertTrue(is_urgent(Decision(q.quest_id, patrol, VERIFY)))
        self.assertFalse(is_urgent(Decision(q.quest_id, hostages, ENTER)))
        self.assertFalse(is_urgent(Decision(q.quest_id, hostages, VERIFY)))


class NightUntilAcceptedTests(unittest.TestCase):
    """CR-2026-055 (laboratorio 2026-12-15): the commander is out on patrol by day until the quest
    is accepted; once accepted he stays, day or night."""

    def test_only_at_night_before_the_acceptance_and_always_after(self):
        from infinity_ai.quests.clock import NIGHT_FROM
        from infinity_ai.quests.narrative import QuestState
        from infinity_ai.quests.presence import wanted
        q = quest([{**HOSTAGES, 'when': 'NIGHT_UNTIL_ACCEPTED', 'from': 'START'}, PIRATES])
        garret = q.presence[0]
        hour = 4500
        day, night = 12 * hour, NIGHT_FROM * hour
        new = QuestState()
        accepted = QuestState(offered=True, accepted=True)
        self.assertFalse(wanted(new, garret, day))
        self.assertTrue(wanted(new, garret, night))
        self.assertTrue(wanted(accepted, garret, day))
        self.assertTrue(wanted(accepted, garret, night))
        self.assertIsNone(quest([{**HOSTAGES, 'when': 'DAWN'}, PIRATES]))


class CountOrderTests(unittest.TestCase):
    def test_the_fall_of_a_fighter_goes_before_hostages_never_counted(self):
        """Lab 2026-12-15: six hostages were all counted before the assassins' fall."""
        from infinity_ai.quests.presence import (
            DEFEAT_WATCH, HOSTAGE_WATCH, WATCH_EVERY, Decision, _count_order,
        )
        q = quest([{**PIRATES, 'hostile_from': 'ACCEPTED'}, HOSTAGES])
        fall = Decision(q.quest_id, q.presence[0], DEFEAT_WATCH, last_count_at=5000)
        fresh = Decision(q.quest_id, q.presence[1], HOSTAGE_WATCH, last_count_at=None)
        old = Decision(q.quest_id, q.presence[1], HOSTAGE_WATCH, last_count_at=5000 - 3 * WATCH_EVERY)
        now = 5000 + WATCH_EVERY
        self.assertLess(_count_order(fall, now), _count_order(fresh, now))
        self.assertLess(_count_order(old, now), _count_order(fall, now))     # still its turn


class HereAndAwayTests(unittest.TestCase):
    """Lab 2026-12-15: the sentinel said the captain was out on patrol while he stood there."""

    def test_here_and_away_are_exclusive_and_become_exists(self):
        from infinity_ai.quests.dialogue import DialogueError, compile_tree, parse_dialogue
        raw = {'var': 'POSTO1', 'npc:infai_sentinela': [
            {'id': 'fora', 'when': {'state': 'NEW', 'away': ['INFAI_GARRET']}, 'say': 'Ele saiu.',
             'replies': [{'text': 'Certo.'}]},
            {'id': 'aqui', 'when': {'state': 'NEW', 'here': ['INFAI_GARRET']}, 'say': 'Ele voltou.',
             'replies': [{'text': 'Certo.'}]}]}
        d = parse_dialogue(raw, ['a'], {'INFAI_GARRET'})
        lines = ['Ele saiu.', 'Ele voltou.', 'Certo.']
        states = compile_tree(d, 'npc:infai_sentinela', ['a'], {t: i for i, t in enumerate(lines)},
                              {}, (0, 0))
        self.assertIn('!Exists("INFAI_GARRET")', states[0].trigger)
        self.assertIn('Exists("INFAI_GARRET")', states[1].trigger)
        self.assertNotIn('!Exists("INFAI_GARRET")', states[1].trigger)
        both = {**raw, 'npc:infai_sentinela': [dict(n, when={'state': 'NEW'})
                                                if n['id'] == 'aqui' else n
                                                for n in raw['npc:infai_sentinela']]}
        with self.assertRaises(DialogueError):                 # not exclusive any more
            parse_dialogue(both, ['a'], {'INFAI_GARRET'})
        with self.assertRaises(DialogueError):                 # not a presence of the quest
            parse_dialogue(raw, ['a'], {'INFAI_OUTRO'})


class ExistsInTheClosedSetTests(unittest.TestCase):
    def test_only_exists_of_ours_joins_the_closed_set(self):
        from infinity_ai.gamedata.dlg import DlgError, Reply, State, build_dlg
        ok = State(0, (Reply(1, -1, True, (), (), None),), ('!Exists("INFAI_GARRET")',))
        self.assertTrue(build_dlg([ok], 'IASENTIN').startswith(b'DLG V1.0'))
        for bad in ('Exists("GARRET")', 'Exists(Player1)', 'Exists("INFAI_X") OR(2)'):
            with self.subTest(line=bad), self.assertRaises(DlgError):
                build_dlg([State(0, (Reply(1, -1, True, (), (), None),), (bad,))], 'IASENTIN')

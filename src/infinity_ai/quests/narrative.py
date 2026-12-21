# SPDX-License-Identifier: Apache-2.0
"""SPEC-011 / ADR-0135: narrative quests, curated by the project, carried by the dialogue box.

A narrative quest happens only in conversations: nothing is written to the game.

- The code decides everything: that the giver offers (the player asks for work or help), that the
  player accepted, that a step was done (the player asked the step's person about its subject),
  that the quest is resolved (the player came back to the giver with every step done). The model
  only voices the curated fact each person receives for that turn.
- Every change is one event per branch, idempotent, without the player's text (ADR-0107): an older
  save reloaded opens another branch and the quest is where it was at that point.
- Resolution records the quest's milestone (`QuestMilestoneObserved`, source OVERLAY, ADR-0134);
  curations say what it does to trust (rule MILESTONE).
- A step's fact never reaches a prompt before the quest is accepted (REQ-QUEST-006).
- ADR-0138: a quest may declare who must be on the map while it runs (`presence`); the presence
  director (`quests/presence.py`) asks the action gateway for it. The quest file only declares.
- ADR-0142: a presence may turn hostile from a point of the quest (`hostile_from`).
- ADR-0160: a presence may cast spells of its sheet at a point of the quest (`cast`).
- ADR-0140: a step may be done when a presence of the quest falls (`defeated`: its count in the game
  drops to zero without the quest removing it), and a presence may have several copies.
- ADR-0139: a step may be done by arriving somewhere (`arrive`, optionally only at night), steps may
  require others first (`after`), and a talk step may name its own area. Arrival steps are recorded
  by the service's observer, with their journal line on the box's next reply.
- ADR-0148: a presence may be there from the start (`from: START`, before the offer: a giver who is
  a person of ours), may walk to a point once created (`walk_to`), the giver's call may come from
  that presence, and the turn-in may pay (`turn_in.reward`: gold and experience, once).
- CR-2026-057: a quest may require others resolved first (`requires`: their milestones); until then
  it is closed on the branch (no offer, no fact, no presence, no step). A presence may stay after
  the quest ends (`until: NEVER`).
- CR-2026-058: a presence of the scenery (`before_open: true`: from START, until NEVER, never
  fighting) is there even while the quest is closed, so the place has its people before the
  quest opens.
- CR-2026-060: the scenery may also leave at a step of the quest (or when it is resolved) and
  give way to the people of after, who are ordinary presences from that step.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from ..state.store import CampaignStore
from .dialogue import Dialogue, DialogueError, parse_dialogue
from .milestones import record_overlay_milestone

QUEST_SCHEMA = 'infinity-ai.narrative-quest.v1'
POLICY = 'spec-011-narrative-quest-v1'
OFFERED, ACCEPTED = 'NarrativeQuestOffered', 'NarrativeQuestAccepted'
STEP_DONE, RESOLVED = 'NarrativeQuestStepDone', 'NarrativeQuestResolved'
FAILED = 'NarrativeQuestFailed'                       # ADR-0152: the quest failed on this branch
QUEST_EVENTS = (OFFERED, ACCEPTED, STEP_DONE, RESOLVED, FAILED)
DEFAULT_QUEST_DIR = Path(__file__).resolve().parents[3] / 'knowledge' / 'quests'
MAX_FACT, MAX_JOURNAL = 400, 200

_ID = re.compile(r'[a-z0-9][a-z0-9-]{0,47}')
_NPC = re.compile(r'npc:[a-z0-9_#*-]{1,40}')
_AREA = re.compile(r'[A-Z0-9]{1,8}')
_CRE = re.compile(r'IA[A-Z0-9]{1,6}')
_OWN_NAME = re.compile(r'INFAI_[A-Z0-9_]{1,26}')
_GAME_NAME = re.compile(r'[A-Z0-9_]{1,32}')
_OUR_AREA = re.compile(r'IA\d{4}')                   # ADR-0146: an area of ours
START_ACCEPTED, END_RESOLVED = 'ACCEPTED', 'RESOLVED'
END_NEVER = 'NEVER'                   # CR-2026-057: it stays after the quest ends
_REQUIRES = re.compile(r'quest:([a-z0-9][a-z0-9-]{0,47}):RESOLVED')
START_BEGIN = 'START'                 # ADR-0148: from the campaign's start
MAX_GOLD, MAX_XP = 10000, 50000       # ADR-0148: the turn-in's reward, at most
TALK, ARRIVE, DEFEATED = 'TALK', 'ARRIVE', 'DEFEATED'
REACH = 'REACH'                       # ADR-0152: a visible party member near (or away from) a point
WAIT = 'WAIT'                         # CR-2026-055: some rounds after its `after` steps, not failed
MAX_ROUNDS, ROUND_TICKS = 20, 90      # CR-2026-055: a round of the game is 6 s, 90 ticks
MAX_ASSAULT, MAX_ASSAULT_RANDOM = 4, 8   # ADR-0152; CR-2026-055: the draw sends at most 4
MAX_REACH = 200                       # how near the point counts, at most (px)
WHEN_ANY, WHEN_NIGHT = 'ANY', 'NIGHT'
# CR-2026-055 (laboratorio 2026-12-15): only at night until the quest is accepted; then it stays
# (the commander who is out on patrol by day, and must not leave at dawn in the middle of a fight)
WHEN_NIGHT_UNTIL_ACCEPTED = 'NIGHT_UNTIL_ACCEPTED'
WHENS = (WHEN_ANY, WHEN_NIGHT, WHEN_NIGHT_UNTIL_ACCEPTED)
LEAVE_DESPAWN, LEAVE_ESCAPE = 'DESPAWN', 'ESCAPE'     # ADR-0144: how a presence goes
LEAVE_DOOR = 'DOOR'                   # teste 2026-12-01: back to where it appeared, then gone
MIN_RADIUS, MAX_RADIUS = 30, 120                      # ADR-0152: how near the lookout's point counts
JOURNAL_SHOWN = 'NarrativeQuestJournalShown'


@dataclass(frozen=True)
class Step:
    step_id: str
    npc_id: str | None                 # TALK: the person to ask; ARRIVE: None
    cues: tuple[str, ...]
    fact: str | None                   # TALK: what that person may tell; ARRIVE: None
    journal: str
    kind: str = TALK
    area: str | None = None            # ARRIVE: where; TALK: optional, where the person is
    night: bool = False                # ARRIVE: only at night (ADR-0139 D1)
    after: tuple[str, ...] = ()        # steps that must be done first
    presence_id: str | None = None     # DEFEATED (ADR-0140): the presence whose count falls to 0
    x: int = -1                        # REACH (ADR-0152): the point the leader reaches
    y: int = -1
    radius: int = 0
    away: bool = False                 # REACH: done when one is farther than `radius` (off the boat)
    seen: bool = False                 # REACH `seen`: a visible member anywhere in the area
    rounds: int = 0                    # WAIT (CR-2026-055): rounds of game time after `after`


@dataclass(frozen=True)
class Presence:
    """ADR-0138: one of our creatures that must be in an area while the quest is between two
    points: from `start` (ACCEPTED or a step id done) until `end` (RESOLVED or a step id done)."""
    presence_id: str
    cre: str                  # our creature file (IA*)
    name: str                 # the script name inside it (INFAI_*)
    area: str
    start: str
    end: str
    x: int = -1               # -1: near the party leader (D2)
    y: int = -1
    facing: int = 0
    when: str = WHEN_ANY      # ADR-0139: ANY, or NIGHT (only at night; gone at dawn, D2)
    copies: int = 1           # ADR-0140: how many; ADR-0143: the missing ones created together
    hostile_from: str | None = None   # ADR-0142: from this point (ACCEPTED or a step) they fight
    leave: str = LEAVE_DESPAWN        # ADR-0144: how it goes when its window closes (or ESCAPE)
    walk_x: int = -1                  # ADR-0148: once created at (x, y), it walks here and stays
    walk_y: int = -1
    lookout_watch: str | None = None  # ADR-0152: the presence whose first casualty makes it run
    lookout_x: int = -1               # where it runs (the hatch, the cell)
    lookout_y: int = -1
    lookout_radius: int = 60          # how near that point counts as there
    assault: tuple[str, ...] = ()     # ADR-0152: once hostile, they attack these presences
    spots: tuple[tuple[int, int], ...] = ()   # ADR-0152 (lab): a point per copy, spread out
    lookout_shout: int = -1           # ADR-0152 (lab): a dialog.tlk line it shouts as it runs
    cast_at: str | None = None        # ADR-0160: from this point (ACCEPTED or a step), once
    casts: tuple[tuple[str, str], ...] = ()   # ADR-0160: (SPL resref, NEAREST_ENEMY|SELF)
    assault_random: bool = False      # CR-2026-055: the targets drawn per branch, up to 4 sent
    before_open: bool = False         # CR-2026-058: scenery, there while the quest is closed


@dataclass(frozen=True)
class Passage:
    """ADR-0146: a way into or out of an area of ours, open once its steps are done: the party
    leader standing still at (x, y) of `area` takes the party to (to_x, to_y) of `to`."""
    passage_id: str
    area: str
    x: int
    y: int
    to: str
    to_x: int
    to_y: int
    facing: int = 0
    after: tuple[str, ...] = ()


@dataclass(frozen=True)
class Call:
    """ADR-0144: the giver calls for help over its head, with a line of the game's dialog.tlk,
    in its area, on entering and every `every` ticks, until the quest is accepted."""
    script_name: str          # the giver's script name in the game
    area: str                 # where the giver stands
    strref: int
    every: int


@dataclass(frozen=True)
class NarrativeQuest:
    quest_id: str
    title: str
    area: str | None
    giver: str
    offer_cues: tuple[str, ...]
    offer_fact: str
    accept_cues: tuple[str, ...]
    waiting_fact: str
    accept_journal: str
    steps: tuple[Step, ...]
    turn_in_cues: tuple[str, ...]
    turn_in_fact: str
    turn_in_journal: str
    milestone: str
    presence: tuple[Presence, ...] = ()
    call: Call | None = None
    passages: tuple[Passage, ...] = ()
    reward_gold: int = 0               # ADR-0148: paid once, on resolution
    reward_xp: int = 0
    fail_fact: str | None = None       # ADR-0152: what the giver says once the quest failed
    fail_journal: str | None = None
    fail_hostages: tuple[str, ...] = ()   # presences whose death before the end fails the quest
    dialogue: Dialogue | None = None   # ADR-0153: its conversations in the game's own dialogue
    requires: tuple[str, ...] = ()     # CR-2026-057: quest ids that must be resolved first


def _norm(text: str) -> str:
    return unicodedata.normalize('NFC', (text or '').lower())


def says(text: str, cues: tuple[str, ...]) -> bool:
    """A cue is a whole word or phrase; ending in `*` it is the start of a word ("furt*")."""
    low = _norm(text)
    for cue in cues:
        stem = cue[:-1] if cue.endswith('*') else cue
        tail = '' if cue.endswith('*') else r'\b'
        if re.search(r'\b' + re.escape(_norm(stem)) + tail, low):
            return True
    return False


def _cues(raw: object) -> tuple[str, ...] | None:
    if not isinstance(raw, list) or not raw or not all(
            isinstance(c, str) and c.strip() and len(c) <= 40 for c in raw):
        return None
    return tuple(c.strip() for c in raw)


def _text(raw: object, limit: int) -> str | None:
    return raw.strip() if isinstance(raw, str) and 0 < len(raw.strip()) <= limit else None


def _presence(raw: object, step_ids: set[str]) -> tuple[Presence, ...] | None:
    """The quest's presence list (ADR-0138), strictly; None drops the whole quest."""
    if raw is None:
        return ()
    if not isinstance(raw, list):
        return None
    points = {START_ACCEPTED, START_BEGIN} | step_ids, {END_RESOLVED, END_NEVER} | step_ids
    out: list[Presence] = []
    for item in raw:
        if not isinstance(item, dict):
            return None
        pid, cre, name, area = (item.get('presence_id'), item.get('cre'), item.get('name'),
                                item.get('area'))
        start, end = item.get('from', START_ACCEPTED), item.get('until', END_RESOLVED)
        x, y, facing = item.get('x', -1), item.get('y', -1), item.get('facing', 0)
        when = item.get('when', WHEN_ANY)
        copies = item.get('copies', 1)
        hostile_from = item.get('hostile_from')
        leave = item.get('leave', LEAVE_DESPAWN)
        walk = _walk(item.get('walk_to'))
        look = _lookout(item.get('lookout'))
        raw_look = item.get('lookout')
        shout = raw_look.get('shout', -1) if isinstance(raw_look, dict) else -1
        assault = _assault(item.get('assault'))
        cast = _cast(item.get('cast'), points[0])
        spots = _spots(item.get('spots'), copies)
        before_open = item.get('before_open', False)
        if spots and x < 0:                   # the first spot is the presence's point
            x, y = spots[0]
        numbers = (x, y, facing, copies)
        if not (isinstance(pid, str) and _ID.fullmatch(pid) and isinstance(cre, str)
                and _CRE.fullmatch(cre) and isinstance(name, str) and _OWN_NAME.fullmatch(name)
                and isinstance(area, str) and _AREA.fullmatch(area)
                and start in points[0] and end in points[1] and start != end
                and all(isinstance(n, int) and not isinstance(n, bool) for n in numbers)
                and -1 <= x <= 32767 and -1 <= y <= 32767 and (x < 0) == (y < 0)
                and 0 <= facing <= 15 and when in WHENS and 1 <= copies <= 8
                and (hostile_from is None or (hostile_from in points[0]
                                              and hostile_from != START_BEGIN))
                and leave in (LEAVE_DESPAWN, LEAVE_ESCAPE, LEAVE_DOOR)
                and walk is not None and (walk == (-1, -1) or x >= 0)
                and look is not None and (look[0] is None or hostile_from is None)
                and assault is not None
                and spots is not None and cast is not None
                and isinstance(before_open, bool)
                and (not before_open or (start == START_BEGIN
                                         and hostile_from is None and look[0] is None
                                         and not assault[0] and cast[0] is None))):
            return None
        if pid in {o.presence_id for o in out} or name in {o.name for o in out}:
            return None
        out.append(Presence(pid, cre, name, area, start, end, x, y, facing, when, copies,
                            hostile_from, leave, walk[0], walk[1], *look, assault[0], spots,
                            shout if isinstance(shout, int) and not isinstance(shout, bool) else -1,
                            cast[0], cast[1], assault[1], before_open))
    by_id = {o.presence_id: o for o in out}
    for o in out:                          # ADR-0152: it watches another presence of its area
        if o.lookout_watch is not None and (
                o.lookout_watch == o.presence_id or o.lookout_watch not in by_id
                or by_id[o.lookout_watch].area != o.area
                or by_id[o.lookout_watch].lookout_watch is not None):
            return None
        if any(t == o.presence_id or t not in by_id or by_id[t].area != o.area
               for t in o.assault):
            return None
        if o.hostile_from is None and any(by_id[t].hostile_from is None for t in o.assault):
            return None                    # CR-2026-055: an ally goes only at those that fight
    return tuple(out)


def _spots(raw: object, copies: object) -> tuple[tuple[int, int], ...] | None:
    """ADR-0152 (lab): `spots` [{x, y}], one per copy; () when absent, None when invalid."""
    if raw is None:
        return ()
    if not isinstance(raw, list) or not isinstance(copies, int) or len(raw) != copies:
        return None
    out = [_walk(p) for p in raw]
    if any(p is None or p == (-1, -1) for p in out):
        return None
    return tuple(out)


CAST_TARGETS = ('NEAREST_ENEMY', 'SELF')
MAX_CASTS = 3
_SPELL = re.compile(r'[A-Z0-9_#]{1,8}')


def _cast(raw: object, points: set[str]) -> tuple[str | None, tuple[tuple[str, str], ...]] | None:
    """ADR-0160: `cast` {at: ACCEPTED or a step, spells: [{spell, target}]}, 1 to 3, cast once
    in that order by every copy alive, at the nearest enemy or at itself."""
    if raw is None:
        return None, ()
    if not isinstance(raw, dict) or set(raw) != {'at', 'spells'} \
            or raw['at'] not in points or raw['at'] == START_BEGIN \
            or not isinstance(raw['spells'], list) or not 1 <= len(raw['spells']) <= MAX_CASTS:
        return None
    casts = []
    for s in raw['spells']:
        if not isinstance(s, dict) or set(s) != {'spell', 'target'} \
                or not isinstance(s['spell'], str) or not _SPELL.fullmatch(s['spell'].upper()) \
                or s['target'] not in CAST_TARGETS:
            return None
        casts.append((s['spell'].upper(), s['target']))
    return raw['at'], tuple(casts)


def _assault(raw: object) -> tuple[tuple[str, ...], bool] | None:
    """ADR-0152 (the maintainer's adjustment): `assault` {targets: [presence ids]}, 1 to 4.
    CR-2026-055: with `pick: RANDOM`, 1 to 8 targets, drawn per branch (the service sends the
    game at most 4 of them, alive). ((targets), random), or None when invalid."""
    if raw is None:
        return (), False
    if not isinstance(raw, dict) or not {'targets'} <= set(raw) <= {'targets', 'pick'} \
            or not isinstance(raw['targets'], list) or raw.get('pick', 'ORDER') not in (
                'ORDER', 'RANDOM'):
        return None
    targets, drawn = raw['targets'], raw.get('pick') == 'RANDOM'
    if not 1 <= len(targets) <= (MAX_ASSAULT_RANDOM if drawn else MAX_ASSAULT) \
            or len(set(targets)) != len(targets) \
            or not all(isinstance(t, str) and _ID.fullmatch(t) for t in targets):
        return None
    return tuple(targets), drawn


def _lookout(raw: object) -> tuple[str | None, int, int, int] | None:
    """ADR-0152: `lookout` {watch, to: {x, y}, radius, shout}, strictly; (None, -1, -1, 60) when
    absent, None when invalid. `shout`: a line of the game's dialog.tlk, shown over its head."""
    if raw is None:
        return (None, -1, -1, 60)
    if not isinstance(raw, dict) or not set(raw) <= {'watch', 'to', 'radius', 'shout'} \
            or not {'watch', 'to'} <= set(raw):
        return None
    watch, to, radius = raw['watch'], _walk(raw['to']), raw.get('radius', 60)
    shout = raw.get('shout', -1)
    if not isinstance(watch, str) or not _ID.fullmatch(watch) or to is None or to == (-1, -1) \
            or isinstance(radius, bool) or not isinstance(radius, int) \
            or not MIN_RADIUS <= radius <= MAX_RADIUS \
            or isinstance(shout, bool) or not isinstance(shout, int) or not -1 <= shout <= 999999:
        return None
    return (watch, to[0], to[1], radius)


def _fail(raw: object, presence_ids: set[str]) -> tuple[str | None, str | None, tuple[str, ...]] | None:
    """ADR-0152: `fail` {fact, journal, hostages}, strictly; (None, None, ()) when absent."""
    if raw is None:
        return (None, None, ())
    if not isinstance(raw, dict) or not set(raw) <= {'fact', 'journal', 'hostages'}:
        return None
    fact, journal = _text(raw.get('fact'), MAX_FACT), _text(raw.get('journal'), MAX_JOURNAL)
    hostages = raw.get('hostages', [])
    if fact is None or journal is None or not isinstance(hostages, list) \
            or not all(isinstance(h, str) and h in presence_ids for h in hostages) \
            or len(hostages) != len(set(hostages)):
        return None
    return (fact, journal, tuple(hostages))


def _walk(raw: object) -> tuple[int, int] | None:
    """ADR-0148: `walk_to` {x, y}, strictly; (-1, -1) when absent, None when invalid."""
    if raw is None:
        return (-1, -1)
    if not isinstance(raw, dict) or set(raw) != {'x', 'y'}:
        return None
    x, y = raw['x'], raw['y']
    if not all(isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= 32767
               for n in (x, y)):
        return None
    return (x, y)


def _reward(raw: object) -> tuple[int, int] | None:
    """ADR-0148: `turn_in.reward` {gold, xp}, strictly; (0, 0) when absent, None when invalid."""
    if raw is None:
        return (0, 0)
    if not isinstance(raw, dict) or not raw or not set(raw) <= {'gold', 'xp'}:
        return None
    gold, xp = raw.get('gold', 0), raw.get('xp', 0)
    if not all(isinstance(n, int) and not isinstance(n, bool) for n in (gold, xp)) \
            or not 0 <= gold <= MAX_GOLD or not 0 <= xp <= MAX_XP or gold + xp == 0:
        return None
    return (gold, xp)


def _chained(steps: list[Step]) -> bool:
    """ADR-0144: one person may have several conversation steps when each later one comes after
    the earlier (through `after`, directly or not), so only one of theirs is ever open."""
    before: dict[str, set[str]] = {}
    for s in steps:
        before[s.step_id] = set(s.after).union(*(before[a] for a in s.after))
    seen: dict[str, list[str]] = {}
    for s in steps:
        if s.kind != TALK:
            continue
        if any(prev not in before[s.step_id] for prev in seen.get(s.npc_id, [])):
            return False
        seen.setdefault(s.npc_id, []).append(s.step_id)
    return True


def _passages(raw: object, step_ids: set[str]) -> tuple[Passage, ...] | None:
    """ADR-0146: the quest's passages, strictly; only into or out of an area of ours."""
    if raw is None:
        return ()
    if not isinstance(raw, list):
        return None
    out: list[Passage] = []
    keys = {'passage_id', 'area', 'x', 'y', 'to', 'to_x', 'to_y', 'facing', 'after'}
    for item in raw:
        if not isinstance(item, dict) or not set(item) <= keys:
            return None
        pid, area, to = item.get('passage_id'), item.get('area'), item.get('to')
        numbers = [item.get(k) for k in ('x', 'y', 'to_x', 'to_y')] + [item.get('facing', 0)]
        after = item.get('after', [])
        if not (isinstance(pid, str) and _ID.fullmatch(pid) and isinstance(area, str)
                and _AREA.fullmatch(area) and isinstance(to, str) and _AREA.fullmatch(to)
                and area != to and (_OUR_AREA.fullmatch(area) or _OUR_AREA.fullmatch(to))
                and all(isinstance(n, int) and not isinstance(n, bool) for n in numbers)
                and all(0 <= n <= 32767 for n in numbers[:4]) and 0 <= numbers[4] <= 15
                and isinstance(after, list) and all(a in step_ids for a in after)
                and pid not in {p.passage_id for p in out}):
            return None
        out.append(Passage(pid, area, numbers[0], numbers[1], to, numbers[2], numbers[3],
                           numbers[4], tuple(after)))
    return tuple(out)


def _call(raw: object, own: set[str] = frozenset()) -> Call | None | bool:
    """ADR-0144: the giver's call, strictly; None when absent, False when invalid. ADR-0148: from
    one of ours only when it is a presence of the same quest (`own`)."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or set(raw) != {'script_name', 'area', 'strref', 'every'}:
        return False
    name, area, strref, every = raw['script_name'], raw['area'], raw['strref'], raw['every']
    if not isinstance(area, str) or not _AREA.fullmatch(area) \
            or not isinstance(name, str) or not _GAME_NAME.fullmatch(name.upper()) \
            or (name.upper().startswith('INFAI_') and name.upper() not in own) \
            or isinstance(strref, bool) or not isinstance(strref, int) or not 0 <= strref <= 999999 \
            or isinstance(every, bool) or not isinstance(every, int) or not 300 <= every <= 108000:
        return False
    return Call(name.upper(), area, strref, every)


def _step(s: object, earlier: set[str]) -> Step | None:
    """One step, strictly: TALK (a person, cues, a fact) or ARRIVE (an area, maybe at night).
    `after` may only name earlier steps, so the order can never loop."""
    if not isinstance(s, dict):
        return None
    sid, journal, after = s.get('step_id'), _text(s.get('journal'), MAX_JOURNAL), s.get('after', [])
    if not isinstance(sid, str) or not _ID.fullmatch(sid) or sid in earlier or journal is None \
            or not isinstance(after, list) or not all(isinstance(a, str) and a in earlier
                                                      for a in after):
        return None
    after = tuple(dict.fromkeys(after))
    if 'defeated' in s:                        # ADR-0140: checked against the presences later
        fell = s['defeated']
        if not isinstance(fell, dict) or set(fell) != {'presence'} \
                or not isinstance(fell['presence'], str) or not _ID.fullmatch(fell['presence']) \
                or any(k in s for k in ('npc_id', 'cues', 'fact', 'arrive', 'wait')):
            return None
        return Step(sid, None, (), None, journal, DEFEATED, None, False, after, fell['presence'])
    if 'reach' in s:                           # ADR-0152: the leader at a point (on the deck)
        where = s['reach']
        seen = isinstance(where, dict) and set(where) == {'area', 'seen'} and where['seen'] is True
        if seen:
            # a visible member anywhere in the area (the farthest from the map's corner, which
            # nobody stands on); hidden or invisible, nobody is seen (teste 2026-11-30)
            where = {'area': where['area'], 'x': 0, 'y': 0, 'radius': MIN_RADIUS, 'away': True}
        if not isinstance(where, dict) or not {'area', 'x', 'y', 'radius'} <= set(where) \
                or not set(where) <= {'area', 'x', 'y', 'radius', 'away'} \
                or not isinstance(where.get('away', False), bool) \
                or not isinstance(where['area'], str) or not _AREA.fullmatch(where['area']) \
                or not all(isinstance(where[k], int) and not isinstance(where[k], bool)
                           for k in ('x', 'y', 'radius')) \
                or not (0 <= where['x'] <= 32767 and 0 <= where['y'] <= 32767) \
                or not MIN_RADIUS <= where['radius'] <= MAX_REACH \
                or any(k in s for k in ('npc_id', 'cues', 'fact', 'arrive', 'defeated', 'wait')):
            return None
        return Step(sid, None, (), None, journal, REACH, where['area'], False, after, None,
                    where['x'], where['y'], where['radius'], where.get('away', False), seen)
    if 'wait' in s:                            # CR-2026-055: rounds after the earlier steps
        wait = s['wait']
        if not isinstance(wait, dict) or set(wait) != {'rounds'} or not after \
                or not isinstance(wait['rounds'], int) or isinstance(wait['rounds'], bool) \
                or not 1 <= wait['rounds'] <= MAX_ROUNDS \
                or any(k in s for k in ('npc_id', 'cues', 'fact', 'arrive', 'defeated', 'reach')):
            return None
        return Step(sid, None, (), None, journal, WAIT, None, False, after, rounds=wait['rounds'])
    if 'arrive' in s:
        where = s['arrive']
        if not isinstance(where, dict) or set(where) - {'area', 'night'} \
                or not isinstance(where.get('area'), str) or not _AREA.fullmatch(where['area']) \
                or not isinstance(where.get('night', False), bool) \
                or any(k in s for k in ('npc_id', 'cues', 'fact')):
            return None
        return Step(sid, None, (), None, journal, ARRIVE, where['area'],
                    where.get('night', False), after)
    npc, cues, fact, area = s.get('npc_id'), _cues(s.get('cues')), \
        _text(s.get('fact'), MAX_FACT), s.get('area')
    if not isinstance(npc, str) or not _NPC.fullmatch(npc) or None in (cues, fact) \
            or (area is not None and (not isinstance(area, str) or not _AREA.fullmatch(area))):
        return None
    return Step(sid, npc, cues, fact, journal, TALK, area, False, after)


def _requires(raw: object, qid: str) -> tuple[str, ...] | None:
    """CR-2026-057: the milestones of the quests this one comes after, as their quest ids."""
    if raw is None:
        return ()
    if not isinstance(raw, list) or not raw or len(raw) > 8:
        return None
    out: list[str] = []
    for item in raw:
        m = _REQUIRES.fullmatch(item) if isinstance(item, str) else None
        if m is None or m.group(1) == qid or m.group(1) in out:
            return None
        out.append(m.group(1))
    return tuple(out)


def parse_quest(doc: object) -> NarrativeQuest | None:
    """A checked, strictly valid quest, or None."""
    if not isinstance(doc, dict) or doc.get('schema') != QUEST_SCHEMA:
        return None
    check = doc.get('curation') or {}
    if check.get('status') != 'CHECKED' or not check.get('checked_by') or not check.get('checked_at'):
        return None
    qid, area = doc.get('quest_id'), doc.get('area')
    giver, turn_in = doc.get('giver'), doc.get('turn_in')
    if not isinstance(qid, str) or not _ID.fullmatch(qid) or not isinstance(giver, dict) \
            or not isinstance(turn_in, dict) or (area is not None and (
                not isinstance(area, str) or not _AREA.fullmatch(area))):
        return None
    if doc.get('milestone') != f'quest:{qid}:RESOLVED':
        return None
    requires = _requires(doc.get('requires'), qid)
    if requires is None:
        return None
    raw_steps = doc.get('steps')
    if not isinstance(raw_steps, list) or not raw_steps:
        return None
    steps: list[Step] = []
    for s in raw_steps:
        step = _step(s, {x.step_id for x in steps})
        if step is None:
            return None
        steps.append(step)
    fields = (_text(doc.get('title'), 80), giver.get('npc_id'), _cues(giver.get('offer_cues')),
              _text(giver.get('offer_fact'), MAX_FACT), _cues(giver.get('accept_cues')),
              _text(giver.get('waiting_fact'), MAX_FACT),
              _text(giver.get('accept_journal'), MAX_JOURNAL), _cues(turn_in.get('cues')),
              _text(turn_in.get('fact'), MAX_FACT), _text(turn_in.get('journal'), MAX_JOURNAL))
    talkers = [s.npc_id for s in steps if s.kind == TALK]
    if None in fields or not isinstance(fields[1], str) or not _NPC.fullmatch(fields[1]) \
            or fields[1] in talkers or not _chained(steps):
        return None
    title, giver_id, offer_cues, offer_fact, accept_cues, waiting, accept_journal, \
        turn_cues, turn_fact, turn_journal = fields
    presence = _presence(doc.get('presence'), {s.step_id for s in steps})
    call = _call(doc.get('call'), {p.name for p in presence or ()})
    passages = _passages(doc.get('passages'), {s.step_id for s in steps})
    reward = _reward(turn_in.get('reward'))
    if presence is None or call is False or passages is None or reward is None:
        return None
    fail = _fail(doc.get('fail'), {p.presence_id for p in presence})
    if fail is None or (fail[0] is None and any(p.lookout_watch for p in presence)):
        return None
    try:
        dialogue = parse_dialogue(doc.get('dialogue'), [s.step_id for s in steps],
                                  {p.name for p in presence})
    except DialogueError:
        return None
    if dialogue is not None and giver_id not in dialogue.trees:
        return None                            # the giver offers in the game's own dialogue
    fallen = [s.presence_id for s in steps if s.kind == DEFEATED]
    if any(f not in {p.presence_id for p in presence} for f in fallen) \
            or len(fallen) != len(set(fallen)):
        return None
    return NarrativeQuest(qid, title, area, giver_id, offer_cues, offer_fact, accept_cues,
                          waiting, accept_journal, tuple(steps), turn_cues, turn_fact,
                          turn_journal, doc['milestone'], presence, call or None, passages,
                          reward[0], reward[1], fail[0], fail[1], fail[2], dialogue, requires)


def load_quests(base: Path = DEFAULT_QUEST_DIR) -> dict[str, NarrativeQuest]:
    out: dict[str, NarrativeQuest] = {}
    for path in sorted(Path(base).glob('*.json')):
        try:
            quest = parse_quest(json.loads(path.read_text(encoding='utf-8')))
        except (OSError, ValueError):
            continue
        if quest is not None and quest.quest_id not in out:
            out[quest.quest_id] = quest
    return out


@dataclass(frozen=True)
class QuestState:
    offered: bool = False
    accepted: bool = False
    steps_done: frozenset[str] = frozenset()
    resolved: bool = False
    failed: bool = False              # ADR-0152

    def label(self) -> str:
        if self.failed:
            return 'FALHOU'
        if self.resolved:
            return 'RESOLVIDA'
        if self.accepted:
            return f'ACEITA({len(self.steps_done)})'
        return 'OFERECIDA' if self.offered else 'NOVA'


def state_of(store: CampaignStore, branch_id: str, quest_id: str) -> QuestState:
    seen = {t: [] for t in QUEST_EVENTS}
    for event_type in QUEST_EVENTS:
        seen[event_type] = [e for e in store.visible_events(branch_id, event_type)
                            if e.payload.get('quest_id') == quest_id]
    return QuestState(bool(seen[OFFERED]), bool(seen[ACCEPTED]),
                      frozenset(e.payload.get('step_id') for e in seen[STEP_DONE]),
                      bool(seen[RESOLVED]), bool(seen[FAILED]))


def is_open(store: CampaignStore, branch_id: str, quest: NarrativeQuest) -> bool:
    """CR-2026-057: every quest it requires is resolved on this branch (a quest not loaded never
    is, so the quest stays closed)."""
    return all(state_of(store, branch_id, r).resolved for r in quest.requires)


def open_only(store: CampaignStore, branch_id: str,
              quests: dict[str, NarrativeQuest]) -> dict[str, NarrativeQuest]:
    """CR-2026-057: the quests that are open on this branch."""
    return {q: v for q, v in quests.items() if is_open(store, branch_id, v)}


@dataclass(frozen=True)
class QuestTurn:
    facts: tuple[str, ...] = ()        # what this person may tell this turn (SOBRE VOCÊ)
    journal: tuple[str, ...] = ()      # lines for the box: "(Diário: ...)"
    changes: tuple[str, ...] = ()      # "quest_id:EVENT" recorded now, for the log
    milestones: tuple[str, ...] = ()   # milestones recorded now
    states: tuple[str, ...] = ()       # "quest_id=LABEL" of the quests this person is part of
    fresh: tuple[str, ...] = ()        # CR-2026-033: the facts a change made this turn (agora)


def _record(store, branch_id, event_type, quest, *, game_time, host_epoch, evidence,
            step_id: str | None = None) -> None:
    payload = {'quest_id': quest.quest_id, 'policy': POLICY}
    key = f'nquest|{branch_id}|{quest.quest_id}|{event_type}'
    if step_id is not None:
        payload['step_id'] = step_id
        key += f'|{step_id}'
    with store.transaction():
        store.append_event(branch_id=branch_id, host_epoch=host_epoch, event_type=event_type,
                           category='CAMPAIGN_OBSERVATION', game_time=game_time, payload=payload,
                           evidence=evidence, idempotency_key=key)


def offer_in_focus(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
                   speaker: str, text: str, area: str | None) -> str | None:
    """CR-2026-036: of the quests this person offered and nobody accepted yet, the one in
    focus: the one the player names now (its offer words), else the last one offered. None
    when there is no such offer, or when the player is asking for a new one right now (that
    new offer takes the turn). Only the quest in focus can be accepted, and only its offer is
    told: a plain "yes" no longer accepts an old offer too (lab, 2026-11-27)."""
    quests = open_only(store, branch_id, quests)          # CR-2026-057
    pending: list[tuple[int, NarrativeQuest]] = []
    for quest in quests.values():
        if quest.giver != speaker or (quest.area is not None and area != quest.area):
            continue
        st = state_of(store, branch_id, quest.quest_id)
        if not st.offered:
            if says(text, quest.offer_cues):
                return None
            continue
        if st.accepted or st.resolved:
            continue
        offered = [e.seq for e in store.visible_events(branch_id, OFFERED)
                   if e.payload.get('quest_id') == quest.quest_id]
        pending.append((max(offered, default=0), quest))
    if not pending:
        return None
    named = [(seq, q) for seq, q in pending if says(text, q.offer_cues)]
    return max(named or pending, key=lambda t: t[0])[1].quest_id


def advance(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
            speaker: str, text: str, area: str | None, game_time: int | None,
            host_epoch: int = 0, evidence: str = 'LAB_OBSERVED',
            closed: bool = False) -> QuestTurn:
    """Move every quest this person is part of by what the player said; return its facts.
    `closed`: the person's encounter disposition tells nothing (threatening, hostile, fleeing,
    ADR-0125). Then no quest moves and no fact is given: an offer recorded but never said would
    leave the quest ahead of the conversation (lab, 2026-11-18)."""
    facts: list[str] = []
    fresh: list[str] = []
    journal: list[str] = []
    changes: list[str] = []
    milestones: list[str] = []
    states: list[str] = []
    quests = open_only(store, branch_id, quests)          # CR-2026-057: a closed quest is silent
    focus = None if closed else offer_in_focus(store, branch_id, quests, speaker=speaker,
                                                text=text, area=area)
    for quest in quests.values():
        mine = [s for s in quest.steps if s.kind == TALK and s.npc_id == speaker]
        if speaker != quest.giver and not mine:
            continue
        if quest.area is not None and area != quest.area:
            continue
        st = state_of(store, branch_id, quest.quest_id)
        if closed:
            states.append(f'{quest.quest_id}={st.label()}')
            continue
        if quest.dialogue is not None:    # ADR-0153: the game's own dialogue moves the quest;
            # in the box the person only knows where it stands (never a word that moves it)
            if speaker == quest.giver:
                fact = quest.fail_fact if st.failed else quest.turn_in_fact if st.resolved \
                    else quest.waiting_fact if st.accepted else quest.offer_fact
                if fact:
                    facts.append(fact)
            else:
                told = [s for s in mine if s.step_id in st.steps_done]
                if told:
                    facts.append(told[-1].fact)
            states.append(f'{quest.quest_id}={st.label()}')
            continue
        if st.failed:                     # ADR-0152: nothing moves; the giver tells the news,
            if speaker == quest.giver and quest.fail_fact:      # marked (agora) so it is said
                facts.append(quest.fail_fact)
                fresh.append(quest.fail_fact)
            states.append(f'{quest.quest_id}={st.label()}')
            continue

        def mark(event_type: str, step_id: str | None = None) -> None:
            _record(store, branch_id, event_type, quest, game_time=game_time,
                    host_epoch=host_epoch, evidence=evidence, step_id=step_id)
            changes.append(f'{quest.quest_id}:{event_type}')

        if speaker == quest.giver:
            if st.resolved:
                facts.append(quest.turn_in_fact)
            elif not st.offered:
                if says(text, quest.offer_cues):
                    mark(OFFERED)
                    facts.append(quest.offer_fact)
                    fresh.append(quest.offer_fact)
            elif not st.accepted:
                if quest.quest_id != focus:       # CR-2026-036: another offer has the turn
                    states.append(f'{quest.quest_id}={st.label()}')
                    continue
                facts.append(quest.offer_fact)
                if says(text, quest.accept_cues):
                    mark(ACCEPTED)
                    facts.append(quest.waiting_fact)
                    fresh.append(quest.waiting_fact)
                    journal.append(quest.accept_journal)
            elif st.steps_done >= {s.step_id for s in quest.steps} \
                    and says(text, quest.turn_in_cues):
                mark(RESOLVED)
                record_overlay_milestone(store, branch_id, quest.milestone,
                                         quest_id=quest.quest_id, game_time=game_time,
                                         host_epoch=host_epoch, evidence=evidence)
                milestones.append(quest.milestone)
                facts.append(quest.turn_in_fact)
                fresh.append(quest.turn_in_fact)
                journal.append(quest.turn_in_journal)
            else:
                facts.append(quest.waiting_fact)
        else:
            # ADR-0144: the person's open step, if the player says it; else what they last told
            step = next((s for s in mine if s.step_id not in st.steps_done and st.accepted
                         and not st.resolved and set(s.after) <= st.steps_done
                         and (s.area is None or area == s.area)), None)
            told = [s for s in mine if s.step_id in st.steps_done]
            if step is not None and says(text, step.cues):
                mark(STEP_DONE, step.step_id)
                facts.append(step.fact)
                fresh.append(step.fact)
                journal.append(step.journal)
            elif told:
                facts.append(told[-1].fact)
        states.append(f'{quest.quest_id}={state_of(store, branch_id, quest.quest_id).label()}')
    return QuestTurn(tuple(facts), tuple(journal), tuple(changes), tuple(milestones),
                     tuple(states), tuple(fresh))


def arrive(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
           area: str | None, game_time: int | None, night: bool, host_epoch: int = 0,
           evidence: str = 'LAB_OBSERVED') -> tuple[str, ...]:
    """ADR-0139: arrival steps done now that the party is in `area` ("quest_id:step_id").
    Only for an accepted, unresolved quest, with the steps of `after` done, and at night when
    the step asks for it. Recorded once per branch, like any step; no game write."""
    done: list[str] = []
    if not area:
        return ()
    for quest in open_only(store, branch_id, quests).values():
        if quest.area is not None and area != quest.area:
            continue
        for step in quest.steps:
            st = state_of(store, branch_id, quest.quest_id)
            if not st.accepted or st.resolved:
                break
            if step.kind != ARRIVE or step.step_id in st.steps_done or step.area != area \
                    or (step.night and not night) or not set(step.after) <= st.steps_done:
                continue
            _record(store, branch_id, STEP_DONE, quest, game_time=game_time,
                    host_epoch=host_epoch, evidence=evidence, step_id=step.step_id)
            done.append(f'{quest.quest_id}:{step.step_id}')
    return tuple(done)


def waited(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
           game_time: int | None, host_epoch: int = 0,
           evidence: str = 'LAB_OBSERVED') -> tuple[str, ...]:
    """CR-2026-055: `wait` steps done now: the quest accepted, not resolved and not failed, and
    `rounds` rounds of game time gone since the last of its `after` steps was done (a hostage
    death fails the quest first, so the help only comes while they live). No game write."""
    if game_time is None:
        return ()
    done: list[str] = []
    for quest in open_only(store, branch_id, quests).values():
        waits = [s for s in quest.steps if s.kind == WAIT]
        if not waits:
            continue
        st = state_of(store, branch_id, quest.quest_id)
        if not st.accepted or st.resolved or st.failed:
            continue
        when: dict[str, int] = {}
        for e in store.visible_events(branch_id, STEP_DONE):
            if e.payload.get('quest_id') == quest.quest_id and e.game_time is not None:
                when.setdefault(e.payload.get('step_id'), e.game_time)
        for step in waits:
            if step.step_id in st.steps_done or not set(step.after) <= st.steps_done \
                    or not all(a in when for a in step.after):
                continue
            if game_time - max(when[a] for a in step.after) >= step.rounds * ROUND_TICKS:
                _record(store, branch_id, STEP_DONE, quest, game_time=game_time,
                        host_epoch=host_epoch, evidence=evidence, step_id=step.step_id)
                done.append(f'{quest.quest_id}:{step.step_id}')
    return tuple(done)


def fail_quest(store: CampaignStore, branch_id: str, quest: NarrativeQuest, *, reason: str,
               game_time: int | None, host_epoch: int = 0, evidence: str = 'LAB_OBSERVED') -> bool:
    """ADR-0152: the quest fails on this branch, by code (the lookout reached its point, or a
    hostage died). Records the failure and the milestone `quest:<id>:FAILED` once; False when it
    had already failed or ended."""
    st = state_of(store, branch_id, quest.quest_id)
    if st.failed or st.resolved or not st.accepted:
        return False
    with store.transaction():
        store.append_event(branch_id=branch_id, host_epoch=host_epoch, event_type=FAILED,
                           category='CAMPAIGN_OBSERVATION', game_time=game_time,
                           payload={'quest_id': quest.quest_id, 'reason': reason, 'policy': POLICY},
                           evidence=evidence,
                           idempotency_key=f'nquest|{branch_id}|{quest.quest_id}|{FAILED}')
    record_overlay_milestone(store, branch_id, f'quest:{quest.quest_id}:FAILED',
                             quest_id=quest.quest_id, game_time=game_time, host_epoch=host_epoch,
                             evidence=evidence)
    return True


def mark_step(store: CampaignStore, branch_id: str, quest: NarrativeQuest, step_id: str, *,
              game_time: int | None, host_epoch: int = 0, evidence: str = 'LAB_OBSERVED') -> None:
    """A step done by code without a conversation (ADR-0140: the defeat seen by the count)."""
    _record(store, branch_id, STEP_DONE, quest, game_time=game_time, host_epoch=host_epoch,
            evidence=evidence, step_id=step_id)


def pending_journal(store: CampaignStore, branch_id: str,
                    quests: dict[str, NarrativeQuest]) -> tuple[tuple[str, str, str], ...]:
    """Steps done without a conversation (arrival, ADR-0139; defeat, ADR-0140) whose journal line
    the box has not shown yet: (quest_id, step_id, line)."""
    shown = {(e.payload.get('quest_id'), e.payload.get('step_id'))
             for e in store.visible_events(branch_id, JOURNAL_SHOWN)}
    out: list[tuple[str, str, str]] = []
    states: dict[str, QuestState] = {}

    def accepted(quest_id: str) -> bool:      # (lab) never a line of a quest not taken here
        if quest_id not in states:
            states[quest_id] = state_of(store, branch_id, quest_id)
        return states[quest_id].accepted
    for e in store.visible_events(branch_id, STEP_DONE):
        if not accepted(e.payload.get('quest_id')):
            continue
        quest = quests.get(e.payload.get('quest_id'))
        if quest is not None and quest.dialogue is not None:
            continue                          # ADR-0153: the game's own journal has it
        step = next((s for s in quest.steps if s.step_id == e.payload.get('step_id')), None) \
            if quest else None
        if step is not None and step.kind in (ARRIVE, DEFEATED, REACH, WAIT) \
                and (quest.quest_id, step.step_id) not in shown:
            out.append((quest.quest_id, step.step_id, step.journal))
    for e in store.visible_events(branch_id, FAILED):        # ADR-0152: the failure's line
        quest = quests.get(e.payload.get('quest_id'))
        if quest is not None and quest.fail_journal and quest.dialogue is None \
                and (quest.quest_id, FAILED) not in shown:
            out.append((quest.quest_id, FAILED, quest.fail_journal))
    return tuple(out)


def mark_journal_shown(store: CampaignStore, branch_id: str,
                       items: tuple[tuple[str, str, str], ...], *, game_time: int | None,
                       host_epoch: int = 0, evidence: str = 'LAB_OBSERVED') -> None:
    for quest_id, step_id, _ in items:
        with store.transaction():
            store.append_event(branch_id=branch_id, host_epoch=host_epoch,
                               event_type=JOURNAL_SHOWN, category='CAMPAIGN_OBSERVATION',
                               game_time=game_time, evidence=evidence,
                               payload={'quest_id': quest_id, 'step_id': step_id,
                                        'policy': POLICY},
                               idempotency_key=f'nquest|{branch_id}|{quest_id}|journal|{step_id}')


def with_journal(speech: str, journal: tuple[str, ...]) -> str:
    """The reply with the box's journal lines (REQ-QUEST-009); nothing goes to the game journal."""
    lines = ' '.join(f'(Diário: {line})' for line in journal)
    return f'{speech} {lines}' if lines else speech

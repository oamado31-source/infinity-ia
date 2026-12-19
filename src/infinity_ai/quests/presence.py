# SPDX-License-Identifier: Apache-2.0
"""ADR-0138: who must be on the map is decided by the quest, through the action gateway.

A curated quest declares its presences (`presence` in the quest file): one of our creatures, an
area, and the two points of the quest between which it must be there. At each reading of the game
the director compares what the quest wants with what the branch holds:
- it must be there and is not, and the party is in that area: SPAWN (ENTER);
- it must no longer be there, the quest put it there, and the party is in that area: DESPAWN
  (LEAVE; the engine only removes in the loaded area);
- the party elsewhere: nothing (the creature stays in the save like any other).
ADR-0142: a presence with `hostile_from` is made hostile (SET_HOSTILE) once that point of the quest is
reached and all its copies are there; never twice after the same creation.
ADR-0160: a presence with `cast` casts its spells (CAST) once its point is reached, all its copies
are there and, if it fights, once it is hostile; once per creation.
ADR-0140: the director asks the game to count (read only) before trusting the branch, keeps
several copies, and sees a presence's defeat when its count falls to zero.
ADR-0144: a presence with `leave: ESCAPE` walks to the nearest exit and vanishes there (the game's
EscapeArea()) instead of vanishing on the spot; a quest's giver may call for help over its head
(CALL, display only) in its area, on entering and every few minutes, until the quest is accepted.
ADR-0139: a NIGHT presence is wanted only at night; at dawn it is no longer wanted, and the quest
removes what it placed when the party is in the area (D2).
ADR-0148: a presence `from: START` is wanted before the offer (a giver who is a person of ours); a
presence with `walk_to` walks there once created; a resolved quest with a reward pays it once
(REWARD), and an unconfirmed payment is held, never sent again.
ADR-0152: a lookout (`lookout`) runs to its point (RUN) once the presence it watches turns hostile
or loses one of its own; while it runs the director asks where it is (WHERE), and when it gets
there the quest fails. A hostage (`fail.hostages`) is counted while the quest is open, and one
fewer fails the quest too. A failed quest no longer wants its lookouts nor its hostages, so the
usual removal takes them out. A step `reach` is done when the leader stands near its point.

Never twice blindly (doc. 26): one action at a time; a request the game did not confirm (DENIED or
UNCERTAIN) suspends that presence on the branch until the maintainer resumes it, after looking at
the game; a request recorded without a result (the service stopped while waiting) blocks it too.
A refusal for the wrong area does not suspend: the module did nothing, the party had just left.
Only the quest's code and the maintainer dispatch; never the language model or the player's text,
which only move the quest by its existing rules (D1). Events carry the cause, never player text.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, replace
from typing import Protocol

from ..actions.gateway import (
    ATTACK, CALL, CAST, CONFIRMED, COUNT, DONE, FAILED, REMOVALS, REQUESTED, REWARD, RUN, SET_HOSTILE,
    SPAWN, WHERE, ActionError, attack_request, cast_request, ActionReceipt, ActionRequest, call_request, count_request,
    creature_counts, despawn_request, PassageEntry, check_passage, escape_request,
    hostile_request, notice_request, owned_creatures, party_where_request,
    record_requested, record_result, vars_request, VARS, write_request,
    reward_request, run_request, spawn_request, where_request,
)
from ..state.store import CampaignStore
from .clock import is_night
from .narrative import (
    ARRIVE, DEFEATED, END_NEVER, END_RESOLVED, MAX_ASSAULT, LEAVE_DOOR, LEAVE_ESCAPE, REACH, START_ACCEPTED, START_BEGIN, WHEN_NIGHT, WHEN_NIGHT_UNTIL_ACCEPTED,
    NarrativeQuest, Presence, QuestState, fail_quest, is_open, mark_step, open_only, state_of,
    ACCEPTED as Q_ACCEPTED, OFFERED as Q_OFFERED,
    RESOLVED as Q_RESOLVED, TALK as TALK_KIND, JOURNAL_SHOWN, _record,
    STEP_DONE as Q_STEP_DONE, FAILED as Q_FAILED,
)
from .dialogue import quest_var, step_var
from .milestones import record_overlay_milestone

POLICY = 'adr-0138-quest-presence-v1'
SUSPENDED, RESUMED = 'QuestPresenceSuspended', 'QuestPresenceResumed'
ENTER, LEAVE = 'ENTER', 'LEAVE'
VERIFY, DEFEAT_WATCH, DEFEAT = 'VERIFY', 'DEFEAT_WATCH', 'DEFEAT'   # ADR-0140
HOSTILE = 'HOSTILE'                                                   # ADR-0142
RUN_RULE, LOOK, ALARM = 'RUN', 'LOOK', 'ALARM'                        # ADR-0152: the lookout
ASSAULT = 'ASSAULT'                                                   # ADR-0152: on the hostages
CAST_RULE = 'CAST'                                                    # ADR-0160: its spells, once
HOSTAGE_WATCH, HOSTAGE_LOST = 'HOSTAGE_WATCH', 'HOSTAGE_LOST'         # ADR-0152: the hostages
COUNT_RULES = (VERIFY, DEFEAT_WATCH, HOSTAGE_WATCH)
FAIL_RULES = (ALARM, HOSTAGE_LOST)
# teste 2026-11-30: what the party sees at once (a failure, the lookout's run, a presence turning
# hostile, the assault) goes before the save sync and the party's point, in the same cycle
URGENT_RULES = FAIL_RULES + (RUN_RULE, HOSTILE, ASSAULT)


def is_urgent(decision) -> bool:
    """What the party sees at once: URGENT_RULES, and (teste 2026-11-30) a fighter appearing after
    its point (the efreeti, when the hold sees the party: it came after the whole fight), with the
    count before it (VERIFY, which as a count went last and held the efreeti back two minutes)."""
    p = decision.presence if decision is not None else None
    # CR-2026-055 (laboratorio 2026-12-15): an ally of ours that comes to a fight (`assault`, after
    # a point: the patrol) too; it waited 70 s behind the counts of the hostages
    fights = p is not None and (p.hostile_from is not None or (
        p.assault and p.start not in (START_ACCEPTED, START_BEGIN)))
    return decision is not None and (decision.rule in URGENT_RULES or (
        fights and (decision.rule == ENTER or (
            decision.rule == VERIFY and p.start not in (START_ACCEPTED, START_BEGIN)))))
ENTRY_EVENTS = ('AreaEntered', 'SessionStarted', 'BranchForked')
WATCH_EVERY = 90          # game-time ticks between counts while a defeat is awaited (~6 s)
LOOK_EVERY = 30           # ADR-0152: ticks between asking where a running lookout (or the leader) is
SYNC_EVERY = 90           # ADR-0153: ticks between reading a quest's variables in the save (~6 s)


def wanted(state: QuestState, presence: Presence, game_time: int | None = None, *,
           hostage: bool = False, opened: bool = True) -> bool:
    """Between its two points of the quest; a NIGHT presence only at night (ADR-0139). ADR-0152:
    a failed quest wants neither its lookouts nor its hostages any more. CR-2026-057: nothing of
    a closed quest (one it requires is not resolved), and `until: NEVER` stays after the end.
    CR-2026-058: the scenery (`before_open`) is there even while the quest is closed."""
    if not opened and not presence.before_open:
        return False
    if presence.when == WHEN_NIGHT and not is_night(game_time):
        return False
    if presence.when == WHEN_NIGHT_UNTIL_ACCEPTED and not state.accepted \
            and not is_night(game_time):              # CR-2026-055
        return False
    if state.failed and (hostage or presence.lookout_watch is not None):
        return False
    started = True if presence.start == START_BEGIN \
        else state.accepted if presence.start == START_ACCEPTED \
        else presence.start in state.steps_done
    ended = False if presence.end == END_NEVER \
        else state.resolved if presence.end == END_RESOLVED else presence.end in state.steps_done
    return started and not ended


def _cause_of(payload: dict) -> tuple[str, str] | None:
    cause = payload.get('cause')
    if isinstance(cause, dict) and cause.get('policy') == POLICY:
        return cause.get('quest_id'), cause.get('presence_id')
    return None


@dataclass(frozen=True)
class PresenceStatus:
    blocked: str | None = None     # why nothing may be asked now: SUSPENDED or PENDING
    placed_by_quest: bool = False  # what is there now was created by this presence
    fresh: bool = False            # the game told the count after the last entry or load
    count: int = 0                 # how many the game last said are in the presence's area
    filled: bool = False           # the count reached `copies` after the quest created them
    last_count_at: int | None = None   # game time of the last COUNT of this name
    made_hostile: bool = False     # ADR-0142: a SET_HOSTILE confirmed after the last creation
    provoked: bool = False         # ADR-0152 (lab): one turned hostile by the game, or fell


def status_of(store: CampaignStore, branch_id: str, quest_id: str,
              presence: Presence) -> PresenceStatus:
    key = (quest_id, presence.presence_id)
    events = sorted((e for t in (REQUESTED, CONFIRMED, FAILED, SUSPENDED, RESUMED)
                     for e in store.visible_events(branch_id, t)), key=lambda e: e.seq)
    last_resume = max((e.seq for e in events if e.event_type == RESUMED
                       and (e.payload.get('quest_id'), e.payload.get('presence_id')) == key),
                      default=-1)
    suspended = any(e.event_type == SUSPENDED and e.seq > last_resume
                    and (e.payload.get('quest_id'), e.payload.get('presence_id')) == key
                    for e in events)
    answered = {e.payload.get('action_id') for e in events if e.event_type in (CONFIRMED, FAILED)}
    pending = any(e.event_type == REQUESTED and e.seq > last_resume
                  and _cause_of(e.payload) == key and e.payload.get('action_id') not in answered
                  for e in events)
    told = [e for e in events if e.event_type == CONFIRMED and e.game_time is not None
            and e.payload.get('name') == presence.name]
    last_out = max((e.seq for e in told if e.payload.get('op') in REMOVALS), default=-1)
    placed = any(e.payload.get('op') == SPAWN and _cause_of(e.payload) == key
                 and e.seq > last_out for e in told)
    first_spawn = min((e.seq for e in told if e.payload.get('op') == SPAWN
                       and _cause_of(e.payload) == key), default=None)
    filled = first_spawn is not None and any(
        e.seq >= first_spawn and e.payload.get('op') in (SPAWN, COUNT)
        and isinstance(e.payload.get('observed'), int)
        and e.payload['observed'] >= presence.copies for e in told)
    entries = [e.seq for t in ENTRY_EVENTS for e in store.visible_events(branch_id, t)]
    fresh = bool(told) and told[-1].seq > max(entries, default=-1)
    area, count = creature_counts(store, branch_id).get(presence.name, (presence.area, 0))
    counts = [e.game_time for e in told if e.payload.get('op') == COUNT]
    last_spawn = max((e.seq for e in told if e.payload.get('op') == SPAWN), default=-1)
    hostile = any(e.payload.get('op') == SET_HOSTILE and e.seq > last_spawn for e in told) \
        or any(e.seq == last_spawn and e.payload.get('made_hostile') is True for e in told)
    here = count if area == presence.area else 0
    # ADR-0152 (lab): attacked from the boat, the game turns one hostile (the count says so), or
    # one falls: the presence was provoked before its point of the quest
    provoked = any(e.payload.get('op') == COUNT and e.seq > last_spawn
                   and isinstance(e.payload.get('hostile'), int) and e.payload['hostile'] >= 1
                   for e in told) or (filled and fresh and here < presence.copies)
    return PresenceStatus('SUSPENDED' if suspended else 'PENDING' if pending else None, placed,
                          fresh, here, filled, counts[-1] if counts else None, hostile, provoked)


def _told(store: CampaignStore, branch_id: str, name: str, op: str) -> list:
    return [e for e in store.visible_events(branch_id, CONFIRMED)
            if e.game_time is not None and e.payload.get('name') == name
            and e.payload.get('op') == op]


def lookout_state(store: CampaignStore, branch_id: str, presence: Presence
                  ) -> tuple[bool, tuple[int, int, int] | None]:
    """ADR-0152: whether the lookout was sent running (a RUN some of ours received, after its
    last creation) and the last point the game gave for it since (x, y, game time), if any."""
    spawns = [e.seq for e in _told(store, branch_id, presence.name, SPAWN)]
    last_spawn = max(spawns, default=-1)
    runs = [e for e in _told(store, branch_id, presence.name, RUN)
            if e.seq > last_spawn and isinstance(e.payload.get('observed'), int)
            and e.payload['observed'] >= 1]
    if not runs:
        return False, None
    seen = [e for e in _told(store, branch_id, presence.name, WHERE) if e.seq > runs[-1].seq
            and isinstance(e.payload.get('x'), int) and isinstance(e.payload.get('y'), int)]
    last = seen[-1] if seen else None
    return True, (last.payload['x'], last.payload['y'], last.game_time) if last else None


def _assaulted(store: CampaignStore, branch_id: str, presence: Presence) -> bool:
    """ADR-0152: an ATTACK of this name confirmed after its last creation."""
    last_spawn = max((e.seq for e in _told(store, branch_id, presence.name, SPAWN)), default=-1)
    return any(e.seq > last_spawn for e in _told(store, branch_id, presence.name, ATTACK))


def _cast_done(store: CampaignStore, branch_id: str, presence: Presence) -> bool:
    """ADR-0160: a CAST of this name confirmed after its last creation, or (CR-2026-051) that
    creation itself carried the spells."""
    spawns = _told(store, branch_id, presence.name, SPAWN)
    last_spawn = max((e.seq for e in spawns), default=-1)
    return any(e.seq > last_spawn for e in _told(store, branch_id, presence.name, CAST)) \
        or any(e.seq == last_spawn and e.payload.get('cast') for e in spawns)


def turned_by_its_dialogue(quest: NarrativeQuest, presence: Presence) -> bool:
    """CR-2026-053: the game's own dialogue already turned it (CR-2026-051 compiles Enemy() into
    its reply): one copy, a hostile point that is a step, and every reply doing that step is in
    its own tree. Then no SET_HOSTILE is asked for it; anyone else doing the step still is."""
    d, step = quest.dialogue, presence.hostile_from
    if d is None or presence.copies != 1 or step is None or step == START_ACCEPTED:
        return False
    own = elsewhere = False
    for npc, nodes in d.trees.items():
        if any(a.effect == f'step:{step}' for n in nodes for a in n.replies):
            if 'INFAI_' + npc.split('infai_', 1)[-1].upper() == presence.name.upper():
                own = True
            else:
                elsewhere = True
    return own and not elsewhere


def _near(x: int, y: int, to_x: int, to_y: int, radius: int) -> bool:
    return (x - to_x) ** 2 + (y - to_y) ** 2 <= radius ** 2


@dataclass(frozen=True)
class Decision:
    quest_id: str
    presence: Presence
    rule: str                      # ENTER, LEAVE, VERIFY, DEFEAT_WATCH, DEFEAT, HOSTILE, RUN, LOOK,
                                   # ALARM, HOSTAGE_WATCH or HOSTAGE_LOST
    step_id: str | None = None     # DEFEAT: the step it does
    count: int = 1                 # ENTER (ADR-0143): the missing copies, created together
    last_count_at: int | None = None   # ADR-0152: counts take turns, the oldest first
    targets: tuple[str, ...] = ()      # ADR-0152, ASSAULT: the script names to attack
    notice: str = ''                   # ADR-0152 (lab), a failure: the line shown in the game
    hostile: bool = False              # CR-2026-051, ENTER: made hostile in the same request
    cast: bool = False                 # CR-2026-051, ENTER: and told to cast its spells

    def cause(self) -> dict:
        return {'policy': POLICY, 'quest_id': self.quest_id,
                'presence_id': self.presence.presence_id, 'rule': self.rule}


def decide(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
           area: str | None, game_time: int | None = None
           ) -> tuple[Decision | None, tuple[str, ...]]:
    """The one thing the quests want now in the party's area, and the presences held back
    ("quest/presence=SUSPENDED|PENDING") for the log. ADR-0140 (D1): before acting on what the
    branch believes, the game is asked to count, once after each entry or load and whenever the
    branch's word is older than that; a presence awaiting its defeat is counted every few seconds,
    and its fall to zero is the defeat (never recreated once its copies were all there).
    ADR-0143: the missing copies are asked in one request; HOSTILE comes before the others."""
    if not area:
        return None, ()
    held: list[str] = []
    found: list[Decision] = []
    for quest in quests.values():
        for presence in quest.presence:
            if presence.area != area:
                continue
            state = state_of(store, branch_id, quest.quest_id)
            fall = next((s for s in quest.steps if s.kind == DEFEATED
                         and s.presence_id == presence.presence_id), None)
            fallen = fall is not None and fall.step_id in state.steps_done
            hostage = presence.presence_id in quest.fail_hostages
            window = wanted(state, presence, game_time, hostage=hostage,
                            opened=is_open(store, branch_id, quest))
            want = window and not fallen
            status = status_of(store, branch_id, quest.quest_id, presence)
            if not status.made_hostile and status.placed_by_quest \
                    and presence.hostile_from in state.steps_done \
                    and turned_by_its_dialogue(quest, presence):      # CR-2026-053
                status = replace(status, made_hostile=True)
            # the quest closing the presence's window is a removal (LEAVE), never a defeat
            awaiting = window and fall is not None and not fallen and state.accepted \
                and not state.resolved and not state.failed \
                and set(fall.after) <= state.steps_done \
                and status.placed_by_quest and status.filled
            if not want and not awaiting and not (status.placed_by_quest and status.count > 0):
                continue
            if status.blocked:
                held.append(f'{quest.quest_id}/{presence.presence_id}={status.blocked}')
                continue
            turn = presence.hostile_from is not None and window and status.count > 0 \
                and status.fresh and not status.made_hostile and (
                    status.provoked                    # ADR-0152 (lab): attacked before its point
                    or (state.accepted if presence.hostile_from == START_ACCEPTED
                        else presence.hostile_from in state.steps_done))
            if turn and status.filled:                  # ADR-0142: they fight from now on
                found.append(Decision(quest.quest_id, presence, HOSTILE))
                continue
            open_ = window and state.accepted and not state.resolved and not state.failed \
                and status.placed_by_quest and status.filled
            # CR-2026-055: an ally of ours (no `hostile_from`) goes at them once it is in place
            if open_ and presence.assault and status.count > 0 \
                    and (presence.hostile_from is None or status.made_hostile) \
                    and not _assaulted(store, branch_id, presence):     # ADR-0152, once
                by_id = {q.presence_id: q for q in quest.presence}
                alive = tuple(by_id[t].name for t in assault_order(branch_id, quest, presence)
                              if status_of(store, branch_id, quest.quest_id, by_id[t]).count > 0
                              )[:MAX_ASSAULT]
                if alive:                     # only targets already made and alive
                    found.append(Decision(quest.quest_id, presence, ASSAULT, targets=alive))
                    continue
            if open_ and presence.casts and status.count > 0 \
                    and (presence.hostile_from is None or status.made_hostile) \
                    and (state.accepted if presence.cast_at == START_ACCEPTED
                         else presence.cast_at in state.steps_done) \
                    and not _cast_done(store, branch_id, presence):     # ADR-0160, once
                found.append(Decision(quest.quest_id, presence, CAST_RULE))
                continue
            if open_ and presence.lookout_watch is not None:      # ADR-0152: the lookout
                rule = _lookout_rule(store, branch_id, quest, presence, status, game_time)
                if rule is not None:
                    found.append(Decision(quest.quest_id, presence, rule,
                                          notice=_notice(quest) if rule == ALARM else ''))
                    continue
            if open_ and hostage and status.fresh:              # ADR-0152: a hostage
                if status.count < presence.copies:
                    found.append(Decision(quest.quest_id, presence, HOSTAGE_LOST,
                                          notice=_notice(quest)))
                    continue
                if status.last_count_at is None or (
                        game_time is not None
                        and game_time - status.last_count_at >= WATCH_EVERY):
                    found.append(Decision(quest.quest_id, presence, HOSTAGE_WATCH,
                                          last_count_at=status.last_count_at))
                    continue
            if awaiting:
                if status.fresh and status.count == 0:
                    found.append(Decision(quest.quest_id, presence, DEFEAT, fall.step_id))
                    continue
                due = not status.fresh or status.last_count_at is None or (
                    game_time is not None and game_time - status.last_count_at >= WATCH_EVERY)
                if due:
                    found.append(Decision(quest.quest_id, presence, DEFEAT_WATCH,
                                          last_count_at=status.last_count_at))
                continue
            if want:
                if not status.fresh:
                    found.append(Decision(quest.quest_id, presence, VERIFY))
                    continue
                # test 2026-11-30: one that fights or flees (a fall, a lookout, a hostile point) is
                # never made again once all its copies were there (a killed lookout came back)
                fights = fall is not None or presence.lookout_watch is not None \
                    or presence.hostile_from is not None
                if status.count < presence.copies and not (fights and status.filled):
                    # CR-2026-051: entering at (or after) its hostile point, it is made hostile
                    # and casts in the same request, never three requests later
                    turn_now = presence.hostile_from is not None and (
                        state.accepted if presence.hostile_from == START_ACCEPTED
                        else presence.hostile_from in state.steps_done)
                    cast_now = bool(presence.casts) and state.accepted and not state.resolved \
                        and not state.failed and (presence.hostile_from is None or turn_now) \
                        and (state.accepted if presence.cast_at == START_ACCEPTED
                             else presence.cast_at in state.steps_done)
                    found.append(Decision(quest.quest_id, presence, ENTER,
                                          count=presence.copies - status.count,
                                          hostile=turn_now, cast=cast_now))
                continue
            if status.placed_by_quest and status.count > 0:   # never what the maintainer placed
                found.append(Decision(quest.quest_id, presence, LEAVE))
    # ADR-0152: a failure goes first; then (ADR-0143, D3) a presence turning hostile goes before
    # any other's count, so every presence a step turns fights from the cycles right after it;
    # then a lookout's run, before its watched presence is counted again; CR-2026-053: one that
    # comes in fighting (its count, then its entry) before the spells and watches of those there
    first = next((d for d in found if d.rule in FAIL_RULES), None) \
        or next((d for d in found if d.rule == RUN_RULE), None) \
        or next((d for d in found if d.rule == HOSTILE), None) \
        or next((d for d in found if d.rule in (VERIFY, ENTER) and is_urgent(d)), None) \
        or next((d for d in found if d.rule in (LOOK, ASSAULT, CAST_RULE)), None) \
        or next((d for d in found if d.rule not in COUNT_RULES), None) \
        or min(found, key=lambda d: _count_order(d, game_time), default=None)
    return first, tuple(held)


def _count_order(decision, game_time: int | None) -> int:
    """The oldest count first; CR-2026-055 (laboratorio 2026-12-15): the fall of a presence that
    fights counts as two rounds older than it is, and a hostage never counted yet as just due, so
    six hostages are no longer all counted before the fall of the assassins (the ogres came two
    minutes late), and still get their turns while a fight goes on."""
    last = decision.last_count_at
    if decision.rule == DEFEAT_WATCH:
        return (-1 if last is None else last) - 2 * WATCH_EVERY
    if last is None:
        return game_time - WATCH_EVERY if decision.rule == HOSTAGE_WATCH \
            and game_time is not None else -1
    return last


def _notice(quest: NarrativeQuest) -> str:
    """ADR-0152 (lab): the failure as the game's message log shows it."""
    return f'{quest.title}: {quest.fail_journal}' if quest.fail_journal else ''


def _lookout_rule(store: CampaignStore, branch_id: str, quest: NarrativeQuest, p: Presence,
                  status: PresenceStatus, game_time: int | None) -> str | None:
    """ADR-0152: RUN once its watched presence turned hostile or lost one; then LOOK every few
    seconds while it lives; ALARM when the last point the game gave is near its own point."""
    if status.count <= 0:                                  # it fell (or never was): nothing
        return None
    ran, last = lookout_state(store, branch_id, p)
    if not ran:
        watched = next(w for w in quest.presence if w.presence_id == p.lookout_watch)
        w = status_of(store, branch_id, quest.quest_id, watched)
        st = state_of(store, branch_id, quest.quest_id)
        turns = watched.hostile_from is not None and (
            st.accepted if watched.hostile_from == START_ACCEPTED
            else watched.hostile_from in st.steps_done)
        if w.made_hostile or w.provoked or turns:  # test 2026-11-30: the moment its point turns
            return RUN_RULE
        return None
    if last is not None and _near(last[0], last[1], p.lookout_x, p.lookout_y, p.lookout_radius):
        return ALARM
    if last is None or game_time is None or last[2] is None or game_time - last[2] >= LOOK_EVERY:
        return LOOK
    return None


def record_suspended(store: CampaignStore, branch_id: str, decision: Decision, reason: str, *,
                     game_time: int | None, key: str, host_epoch: int = 0,
                     evidence: str = 'LAB_OBSERVED') -> None:
    payload = {'quest_id': decision.quest_id, 'presence_id': decision.presence.presence_id,
               'rule': decision.rule, 'reason': reason, 'policy': POLICY}
    with store.transaction():
        store.append_event(branch_id=branch_id, host_epoch=host_epoch, event_type=SUSPENDED,
                           category='CAMPAIGN_OBSERVATION', game_time=game_time, payload=payload,
                           evidence=evidence,
                           idempotency_key=f'presence|{branch_id}|{decision.quest_id}|'
                                           f'{decision.presence.presence_id}|suspended|{key}')


def record_resumed(store: CampaignStore, branch_id: str, quest_id: str, presence_id: str, *,
                   game_time: int | None, key: str, host_epoch: int = 0,
                   evidence: str = 'LAB_OBSERVED') -> None:
    """The maintainer looked at the game and lets the presence act again (D3)."""
    payload = {'quest_id': quest_id, 'presence_id': presence_id, 'policy': POLICY}
    with store.transaction():
        store.append_event(branch_id=branch_id, host_epoch=host_epoch, event_type=RESUMED,
                           category='CAMPAIGN_OBSERVATION', game_time=game_time, payload=payload,
                           evidence=evidence,
                           idempotency_key=f'presence|{branch_id}|{quest_id}|{presence_id}|'
                                           f'resumed|{key}')


@dataclass(frozen=True)
class _QuestRef:
    """What recording a step needs of a quest: its id."""
    quest_id: str


class Transport(Protocol):
    """Takes one request to the game and brings back the module's last answer (or None)."""

    def send(self, req: ActionRequest) -> ActionReceipt | None: ...


def request_for(decision: Decision, store: CampaignStore, branch_id: str, *,
                templates: dict[str, str]) -> ActionRequest:
    p = decision.presence
    if decision.rule in COUNT_RULES:
        return count_request(p.name, p.area)
    if decision.rule == RUN_RULE:                  # ADR-0152
        return run_request(p.name, p.area, to_x=p.lookout_x, to_y=p.lookout_y,
                           owned=set(owned_creatures(store, branch_id)))
    if decision.rule == LOOK:
        return where_request(p.area, name=p.name, owned=set(owned_creatures(store, branch_id)))
    if decision.rule == ASSAULT:
        return attack_request(p.name, p.area, targets=list(decision.targets),
                              owned=set(owned_creatures(store, branch_id)))
    if decision.rule == CAST_RULE:                 # ADR-0160
        return cast_request(p.name, p.area, casts=p.casts,
                            owned=set(owned_creatures(store, branch_id)))
    if decision.rule == HOSTILE:
        return hostile_request(p.name, p.area, owned=set(owned_creatures(store, branch_id)))
    if decision.rule == ENTER:
        req = spawn_request(p.cre, p.area, x=p.x, y=p.y, facing=p.facing, templates=templates,
                            count=decision.count, to_x=p.walk_x, to_y=p.walk_y, spots=p.spots,
                            hostile=decision.hostile,
                            casts=p.casts if decision.cast else ())
        if req.name != p.name:                     # the file holds another name of ours
            raise ActionError('TEMPLATE_NAME_MISMATCH')
        return req
    owned = set(owned_creatures(store, branch_id))
    if p.leave == LEAVE_ESCAPE:                    # ADR-0144: out by the nearest exit
        return escape_request(p.name, p.area, owned=owned)
    if p.leave == LEAVE_DOOR:                      # teste 2026-12-01: back where it appeared
        return escape_request(p.name, p.area, owned=owned, to_x=p.x, to_y=p.y)
    return despawn_request(p.name, p.area, owned=owned)



def arrival_plan(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
                 area: str | None, game_time: int | None, templates: dict[str, str]
                 ) -> tuple[tuple[Decision, ActionRequest], ...]:
    """ADR-0145: the creations the quests need in areas the party is not in now, for the module
    to make the moment one of them loads. Each request's `count` is how many must be there; a
    presence already filled, held, awaiting its defeat or meant for another time is left out."""
    out: list[tuple[Decision, ActionRequest]] = []
    for quest in quests.values():
        for p in quest.presence:
            if p.area == area:
                continue
            state = state_of(store, branch_id, quest.quest_id)
            # entering p.area will do that area's arrival steps (ADR-0139): count them as done,
            # so a presence that starts on arriving is planned before the party walks in
            arriving = {s.step_id for s in quest.steps if s.kind == ARRIVE and s.area == p.area
                        and set(s.after) <= state.steps_done
                        and (not s.night or is_night(game_time))}
            if state.accepted and not state.resolved:
                state = replace(state, steps_done=state.steps_done | arriving)
            fall = next((s for s in quest.steps if s.kind == DEFEATED
                         and s.presence_id == p.presence_id), None)
            hostage = p.presence_id in quest.fail_hostages
            if not wanted(state, p, game_time, hostage=hostage,
                          opened=is_open(store, branch_id, quest)) \
                    or (fall is not None and fall.step_id in state.steps_done):
                continue
            status = status_of(store, branch_id, quest.quest_id, p)
            if status.blocked or status.filled or status.count >= p.copies:
                continue
            try:
                req = spawn_request(p.cre, p.area, x=p.x, y=p.y, facing=p.facing,
                                    templates=templates, count=p.copies, to_x=p.walk_x,
                                    to_y=p.walk_y, spots=p.spots)
            except ActionError:
                continue
            if req.name == p.name:
                out.append((Decision(quest.quest_id, p, ENTER, count=p.copies), req))
    return tuple(out)


def record_arrival(store: CampaignStore, branch_id: str, decision: Decision, req: ActionRequest,
                   receipt: ActionReceipt | None, *, game_time: int, host_epoch: int = 0,
                   arrival_made: int | None = None) -> str:
    """ADR-0145: what the module did on entering, recorded as the director would have: a SPAWN of
    the copies it created, or a COUNT when the save already held them all. Anything else (no
    answer, a refusal, a count that does not add up) holds the presence, as any ENTER would."""
    cause = decision.cause()
    if receipt is not None and receipt.status == DONE and receipt.before is not None \
            and receipt.observed is not None:
        made = receipt.observed - receipt.before
        # every presence of one arrival is made in the same instant, so the area's total rises by
        # all of them together (lab, 2026-11-24: Gregor +1 and the jailers +2, the area +3); the
        # total holds when it rose by exactly what the whole arrival made
        if arrival_made is not None and receipt.seen is not None \
                and receipt.seen_before is not None \
                and receipt.seen - receipt.seen_before == arrival_made and made >= 0:
            cause = dict(cause, arrival_made=str(arrival_made))
            receipt = ActionReceipt(receipt.action_id, receipt.status, receipt.observed,
                                    receipt.reason, receipt.before, receipt.seen,
                                    receipt.seen - made)
        if made == 0 and receipt.observed >= decision.presence.copies:
            done = count_request(req.name, req.area, action_id=req.action_id)
        elif made >= 1:
            done = replace(req, count=made)
        else:
            done = req
    else:
        done = req
    record_requested(store, branch_id, done, game_time=game_time, host_epoch=host_epoch,
                     cause=cause)
    state = record_result(store, branch_id, done, receipt, game_time=game_time,
                          host_epoch=host_epoch, cause=cause)
    if state != 'HOST_CONFIRMED':
        record_suspended(store, branch_id, decision, state, game_time=game_time,
                         key=req.action_id, host_epoch=host_epoch)
    return state


def open_passages(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest]
                  ) -> tuple[PassageEntry, ...]:
    """ADR-0146: the passages the quests have opened on this branch (accepted, not resolved, and
    their steps done), each with a stable id for the module's answers."""
    out: list[PassageEntry] = []
    for quest in open_only(store, branch_id, quests).values():   # CR-2026-057
        if not quest.passages:
            continue
        state = state_of(store, branch_id, quest.quest_id)
        if not state.accepted or state.resolved:
            continue
        for p in quest.passages:
            if set(p.after) <= state.steps_done:
                pid = hashlib.sha1(f'{quest.quest_id}|{p.passage_id}'.encode()).hexdigest()[:10]
                out.append(check_passage(PassageEntry(pid, p.area, p.x, p.y, p.to, p.to_x,
                                                      p.to_y, p.facing)))
    return tuple(out)

def assault_order(branch_id: str, quest: NarrativeQuest, presence: Presence) -> tuple[str, ...]:
    """ADR-0152: the targets in the quest's order. CR-2026-055 (`pick: RANDOM`): drawn once per
    branch, the same draw every cycle (a load that forks draws again); the game deals the first
    4 alive among the copies, one each in turn."""
    order = list(presence.assault)
    if presence.assault_random:
        random.Random(f'{branch_id}|{quest.quest_id}|{presence.presence_id}').shuffle(order)
    return tuple(order)


def fighting_presences(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest]
                       ) -> tuple[tuple, ...]:
    """Teste 2026-11-30: (area, name, lookout, to_x, to_y, seen, x, y, radius, away, shout, assault) of the presences that fight
    (`hostile_from`) in the quests open on this branch, with the lookout that watches each (or
    None, -1, -1), for the module to turn a provoked group and send its lookout at once; `seen`
    when the group turns on seeing a visible member in its area (its `reach` step, not yet done:
    anywhere with `seen`, else by the step's point: the deck, off the boat): the module sees every area with someone of the party, the service only the shown one
    (Imoen went down alone, came out of the shadows, and nobody reacted)."""
    out: list[tuple] = []
    for quest in open_only(store, branch_id, quests).values():   # CR-2026-057
        state = state_of(store, branch_id, quest.quest_id)
        if not state.accepted or state.resolved or state.failed:
            continue
        for p in quest.presence:
            if p.hostile_from is None:
                continue
            w = next((q for q in quest.presence if q.lookout_watch == p.presence_id), None)
            turn = next((s for s in quest.steps if s.step_id == p.hostile_from), None)
            turned = p.hostile_from == START_ACCEPTED or (
                turn is not None and turn.step_id in state.steps_done)
            seen = turned or (turn is not None and turn.kind == REACH and turn.area == p.area)
            # where it sees: anywhere (`seen`, or once its point is done: who appears then, the
            # efreeti, comes in fighting, teste 2026-12-01), or a visible member farther from
            # (`away`) or near a point before it: the deck, off the boat
            where = (-1, -1, 0, False) if not seen or turned or turn.seen \
                else (turn.x, turn.y, turn.radius, turn.away)
            by_id = {q.presence_id: q for q in quest.presence}
            assault = ','.join([by_id[a].name for a in assault_order(branch_id, quest, p)
                                if a in by_id][:MAX_ASSAULT])
            out.append((p.area, p.name) + ((w.name, w.lookout_x, w.lookout_y) if w is not None
                                            else (None, -1, -1)) + (seen,) + where
                       + (w.lookout_shout if w is not None else -1, assault))
    return tuple(sorted(set(out), key=lambda e: (e[0], e[1])))


def call_due(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
             area: str | None, game_time: int | None) -> NarrativeQuest | None:
    """ADR-0144: a quest whose giver should call for help now: not yet accepted, the party in
    the giver's area, and no call since the last entry or load or for `every` ticks."""
    if not area or game_time is None:
        return None
    entries = [e.seq for t in ENTRY_EVENTS for e in store.visible_events(branch_id, t)]
    last_entry = max(entries, default=-1)
    for quest in open_only(store, branch_id, quests).values():   # CR-2026-057
        call = quest.call
        if call is None or call.area != area:
            continue
        st = state_of(store, branch_id, quest.quest_id)
        if st.accepted or st.resolved:
            continue
        calls = [e for e in store.visible_events(branch_id, REQUESTED)
                 if e.payload.get('op') == CALL and isinstance(e.payload.get('cause'), dict)
                 and e.payload['cause'].get('quest_id') == quest.quest_id]
        last = calls[-1] if calls else None
        if last is None or last.seq < last_entry or last.game_time is None \
                or game_time - last.game_time >= call.every:
            return quest
    return None


def dispatch_call(store: CampaignStore, branch_id: str, quest: NarrativeQuest, *,
                  transport: Transport, game_time: int, host_epoch: int = 0) -> str:
    """Ask the game for the giver's call once. Nothing is held whatever the answer: the call
    only tries again at its next turn (display only, ADR-0144)."""
    call = quest.call
    req = call_request(call.script_name, call.area, call.strref,
                       declared={(call.script_name, call.strref)})
    cause = {'policy': POLICY, 'quest_id': quest.quest_id, 'rule': CALL}
    record_requested(store, branch_id, req, game_time=game_time, host_epoch=host_epoch,
                     cause=cause)
    receipt = transport.send(req)
    return record_result(store, branch_id, req, receipt, game_time=game_time,
                         host_epoch=host_epoch, cause=cause)


def dispatch(store: CampaignStore, branch_id: str, decision: Decision, *, transport: Transport,
             templates: dict[str, str], game_time: int | None, host_epoch: int = 0) -> str:
    """Ask the game for the decision once. Returns HOST_CONFIRMED, DENIED, UNCERTAIN or
    REFUSED:<code> (the gateway refused before the game); anything but HOST_CONFIRMED suspends.
    DEFEAT asks nothing: the count already said zero, and the step is recorded (ADR-0140)."""
    if decision.rule == DEFEAT:
        quest_state = state_of(store, branch_id, decision.quest_id)
        if decision.step_id not in quest_state.steps_done:
            mark_step(store, branch_id, _QuestRef(decision.quest_id), decision.step_id,
                      game_time=game_time, host_epoch=host_epoch)
        return 'DEFEATED'
    if decision.rule in FAIL_RULES:               # ADR-0152: decided by code, nothing asked
        reason = f'{decision.rule}:{decision.presence.presence_id}'
        new = fail_quest(store, branch_id, _QuestRef(decision.quest_id), reason=reason,
                         game_time=game_time, host_epoch=host_epoch)
        if new and decision.notice:               # (lab) shown at once in the message log
            req = notice_request(decision.presence.area, decision.notice)
            # never the presence's key: an unconfirmed line must not hold the presence
            cause = {'policy': POLICY, 'quest_id': decision.quest_id, 'rule': 'NOTICE'}
            record_requested(store, branch_id, req, game_time=game_time, host_epoch=host_epoch,
                             cause=cause)
            record_result(store, branch_id, req, transport.send(req), game_time=game_time,
                          host_epoch=host_epoch, cause=cause)
        lookout = decision.presence
        if new and decision.rule == ALARM:        # test 2026-11-30: it went down the hatch
            try:
                gone = despawn_request(lookout.name, lookout.area, owned={lookout.name})
            except ActionError:
                gone = None
            if gone is not None:
                cause = replace(decision, rule=LEAVE).cause()
                record_requested(store, branch_id, gone, game_time=game_time,
                                 host_epoch=host_epoch, cause=cause)
                record_result(store, branch_id, gone, transport.send(gone), game_time=game_time,
                              host_epoch=host_epoch, cause=cause)
        return f'QUEST_FAILED:{reason}'
    try:
        req = request_for(decision, store, branch_id, templates=templates)
        record_requested(store, branch_id, req, game_time=game_time, host_epoch=host_epoch,
                         cause=decision.cause())
    except ActionError as exc:
        record_suspended(store, branch_id, decision, exc.code, game_time=game_time,
                         key=f'refused-{exc.code}-{game_time}', host_epoch=host_epoch)
        return f'REFUSED:{exc.code}'
    receipt = transport.send(req)
    state = record_result(store, branch_id, req, receipt, game_time=game_time,
                          host_epoch=host_epoch, cause=decision.cause())
    p = decision.presence
    if state == 'HOST_CONFIRMED' and decision.rule == RUN_RULE and p.lookout_shout >= 0 \
            and receipt is not None and receipt.observed:      # (lab) it shouts as it runs
        try:
            shout = call_request(p.name, p.area, p.lookout_shout,
                                 declared={(p.name, p.lookout_shout)})
        except ActionError:
            shout = None
        if shout is not None:
            cause = {'policy': POLICY, 'quest_id': decision.quest_id, 'rule': 'SHOUT'}
            record_requested(store, branch_id, shout, game_time=game_time,
                             host_epoch=host_epoch, cause=cause)
            record_result(store, branch_id, shout, transport.send(shout), game_time=game_time,
                          host_epoch=host_epoch, cause=cause)
    if state != 'HOST_CONFIRMED':
        reason = (receipt.reason if receipt is not None and receipt.reason else state)
        if state == 'DENIED' and reason == 'WRONG_AREA':
            return state      # the module did nothing: the party left before the request arrived
        if decision.rule in (HOSTILE, ASSAULT, RUN_RULE) and reason == 'NOT_FOUND':
            # test 2026-11-30: the party killed them first; nothing to turn, count them (0) so
            # their defeat is seen, never a hold on the presence
            seen = count_request(p.name, p.area)
            record_requested(store, branch_id, seen, game_time=game_time, host_epoch=host_epoch,
                             cause=replace(decision, rule=DEFEAT_WATCH).cause())
            record_result(store, branch_id, seen, transport.send(seen), game_time=game_time,
                          host_epoch=host_epoch, cause=replace(decision, rule=DEFEAT_WATCH).cause())
            return 'GONE'
        record_suspended(store, branch_id, decision, reason, game_time=game_time,
                         key=req.action_id, host_epoch=host_epoch)
    return state


def reach_due(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
              area: str | None):
    """ADR-0152: the first open `reach` step in the party's area (quest, step), or None."""
    if not area:
        return None
    for quest in open_only(store, branch_id, quests).values():   # CR-2026-057
        st = state_of(store, branch_id, quest.quest_id)
        if not st.accepted or st.resolved or st.failed:
            continue
        for step in quest.steps:
            if step.kind == REACH and step.area == area and step.step_id not in st.steps_done \
                    and set(step.after) <= st.steps_done:
                return quest, step
    return None


def _party_points(store: CampaignStore, branch_id: str, name: str) -> list:
    """ADR-0152: the party's points the game gave since the last entry (WHERE of the party)."""
    entries = [e.seq for t in ENTRY_EVENTS for e in store.visible_events(branch_id, t)]
    last_entry = max(entries, default=-1)
    return [e for e in _told(store, branch_id, name, WHERE) if e.seq > last_entry]


def dispatch_reach(store: CampaignStore, branch_id: str, quest: NarrativeQuest, step, *,
                   transport: Transport, game_time: int, host_epoch: int = 0) -> str:
    """ADR-0152: ask where the party's visible members stand (read only, every few seconds) and do
    the step when one is near the point (or, `away`, farther than the radius: off the boat). A
    member hidden in shadows or invisible is not seen (lab: Imoen boarded hidden, then showed up
    on the deck while the leader was still in the boat). REACHED, WAIT or the gateway state."""
    name = 'INFAI_PARTY_FAR' if step.away else 'INFAI_PARTY_NEAR'

    def done(points) -> bool:
        last = points[-1] if points else None
        if last is None or not isinstance(last.payload.get('x'), int) \
                or not isinstance(last.payload.get('y'), int):
            return False
        near = _near(last.payload['x'], last.payload['y'], step.x, step.y, step.radius)
        return not near if step.away else near
    points = _party_points(store, branch_id, name)
    if done(points):
        mark_step(store, branch_id, _QuestRef(quest.quest_id), step.step_id,
                  game_time=game_time, host_epoch=host_epoch)
        return 'REACHED'
    if points and points[-1].game_time is not None \
            and game_time - points[-1].game_time < LOOK_EVERY:
        return 'WAIT'
    req = party_where_request(step.area, to_x=step.x, to_y=step.y, far=step.away)
    cause = {'policy': POLICY, 'quest_id': quest.quest_id, 'rule': 'REACH'}
    record_requested(store, branch_id, req, game_time=game_time, host_epoch=host_epoch,
                     cause=cause)
    state = record_result(store, branch_id, req, transport.send(req), game_time=game_time,
                          host_epoch=host_epoch, cause=cause)
    if state == 'HOST_CONFIRMED' and done(_party_points(store, branch_id, name)):
        mark_step(store, branch_id, _QuestRef(quest.quest_id), step.step_id,
                  game_time=game_time, host_epoch=host_epoch)
        return 'REACHED'
    return state


# ---- ADR-0153: the quest's state in the save ------------------------------------------------

def dialogue_vars(quest: NarrativeQuest) -> list[str]:
    """The quest's variables in the save: its state, then one per step (in order)."""
    code = quest.dialogue.var
    return [quest_var(code)] + [step_var(code, i) for i in range(len(quest.steps))]


def _last_vars(store: CampaignStore, branch_id: str, quest_id: str):
    reads = [e for e in store.visible_events(branch_id, CONFIRMED)
             if e.payload.get('op') == VARS and isinstance(e.payload.get('cause'), dict)
             and e.payload['cause'].get('quest_id') == quest_id]
    return reads[-1] if reads else None


def sync_due(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest], *,
             game_time: int | None) -> NarrativeQuest | None:
    """A quest with the game's own dialogue whose variables were not read a moment ago, or
    (teste 2026-11-30: the journal came a minute late, the game paused) one whose code did
    something since the last read (a step, the failure), to write to the save and the journal now."""
    for quest in quests.values():
        if quest.dialogue is None:
            continue
        last = _last_vars(store, branch_id, quest.quest_id)
        if last is None or last.game_time is None or game_time is None \
                or game_time - last.game_time >= SYNC_EVERY \
                or _done_since(store, branch_id, quest.quest_id, last.seq):
            return quest
    return None


def pending_writes(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest]
                   ) -> tuple[NarrativeQuest, ...]:
    """The quests whose code did something since the last read of the save (to write now)."""
    out = []
    for quest in quests.values():
        if quest.dialogue is None:
            continue
        last = _last_vars(store, branch_id, quest.quest_id)
        if last is not None and _done_since(store, branch_id, quest.quest_id, last.seq):
            out.append(quest)
    return tuple(out)


def _done_since(store: CampaignStore, branch_id: str, quest_id: str, seq: int) -> bool:
    """A step done, or the failure, recorded after this event (the last read of the save)."""
    return any(e.seq > seq and e.payload.get('quest_id') == quest_id
               for t in (Q_STEP_DONE, Q_FAILED) for e in store.visible_events(branch_id, t))


def _mark_shown(store: CampaignStore, branch_id: str, quest_id: str, key: str,
                game_time: int | None, host_epoch: int) -> None:
    """The game's own journal has the line: the box never adds it."""
    with store.transaction():
        store.append_event(branch_id=branch_id, host_epoch=host_epoch, event_type=JOURNAL_SHOWN,
                           category='CAMPAIGN_OBSERVATION', game_time=game_time,
                           evidence='LAB_OBSERVED',
                           payload={'quest_id': quest_id, 'step_id': key, 'policy': POLICY},
                           idempotency_key=f'nquest|{branch_id}|{quest_id}|journal|{key}')


def dispatch_sync(store: CampaignStore, branch_id: str, quest: NarrativeQuest, *,
                  transport: Transport, area: str, game_time: int, strrefs: dict[str, int],
                  host_epoch: int = 0) -> str:
    """ADR-0153: read the quest's variables in the save; what the game's dialogue did (accept, a
    talk step, the turn-in) is recorded on the branch; what the code did (arrival, the deck, a
    defeat, the failure) is written to the save with the game's journal line, one write a time.
    Returns what happened, for the log."""
    names = dialogue_vars(quest)
    cause = {'policy': POLICY, 'quest_id': quest.quest_id, 'rule': 'SYNC'}
    req = vars_request(area, names)
    record_requested(store, branch_id, req, game_time=game_time, host_epoch=host_epoch,
                     cause=cause)
    receipt = transport.send(req)
    if record_result(store, branch_id, req, receipt, game_time=game_time, host_epoch=host_epoch,
                     cause=cause) != 'HOST_CONFIRMED':
        return 'UNCERTAIN'
    values = dict(zip(names, receipt.values))
    q, steps = values[names[0]], [values[n] for n in names[1:]]
    st = state_of(store, branch_id, quest.quest_id)
    done: list[str] = []
    ref = _QuestRef(quest.quest_id)
    if q >= 1 and not st.accepted:            # accepted in the game's own dialogue
        for event_type in (Q_OFFERED, Q_ACCEPTED):
            _record(store, branch_id, event_type, ref, game_time=game_time,
                    host_epoch=host_epoch, evidence='LAB_OBSERVED')
        _mark_shown(store, branch_id, quest.quest_id, 'ACCEPT', game_time, host_epoch)
        done.append('aceite')
    for step, value in zip(quest.steps, steps):
        if value >= 1 and step.step_id not in st.steps_done:
            mark_step(store, branch_id, ref, step.step_id, game_time=game_time,
                      host_epoch=host_epoch)
            _mark_shown(store, branch_id, quest.quest_id, step.step_id, game_time, host_epoch)
            done.append(step.step_id)
    if q == 2 and not st.resolved:            # turned in, and paid, by the dialogue
        _record(store, branch_id, Q_RESOLVED, ref, game_time=game_time, host_epoch=host_epoch,
                evidence='LAB_OBSERVED')
        record_overlay_milestone(store, branch_id, quest.milestone, quest_id=quest.quest_id,
                                 game_time=game_time, host_epoch=host_epoch)
        done.append('entrega')
    if done:
        return 'DO JOGO: ' + ', '.join(done)
    st = state_of(store, branch_id, quest.quest_id)
    writes = []                               # what the code did, not yet in the save: all at once
    for i, step in enumerate(quest.steps):
        if step.kind != TALK_KIND and step.step_id in st.steps_done and steps[i] == 0:
            writes.append((names[i + 1], 1, step.journal, False))
    if st.failed and q != 3:
        writes.append((names[0], 3, quest.fail_journal, True))
    if not writes:
        return 'OK'
    items: list[tuple] = []                   # teste 2026-11-30: the journal line first (what the
    for name, value, line, finished in writes:     # player sees), then the variable; one request
        if line in strrefs:
            items.append(('journal', strrefs[line], finished))
        items.append(('var', name, value))
    wreq = write_request(area, items)
    record_requested(store, branch_id, wreq, game_time=game_time, host_epoch=host_epoch,
                     cause=cause)
    record_result(store, branch_id, wreq, transport.send(wreq), game_time=game_time,
                  host_epoch=host_epoch, cause=cause)
    return 'NO SAVE: ' + ', '.join(f'{n}={v}' for n, v, _l, _f in writes)


def _reward_events(store: CampaignStore, branch_id: str, quest_id: str, event_type: str) -> list:
    return [e for e in store.visible_events(branch_id, event_type)
            if e.payload.get('op') == REWARD and isinstance(e.payload.get('cause'), dict)
            and e.payload['cause'].get('quest_id') == quest_id]


def reward_status(store: CampaignStore, branch_id: str, quest_id: str) -> str | None:
    """ADR-0148: PAID (the game confirmed), HELD (asked, not confirmed: the maintainer looks at
    the game) or None (never asked on this branch)."""
    if _reward_events(store, branch_id, quest_id, CONFIRMED):
        return 'PAID'
    return 'HELD' if _reward_events(store, branch_id, quest_id, REQUESTED) else None


def reward_due(store: CampaignStore, branch_id: str, quests: dict[str, NarrativeQuest]
               ) -> NarrativeQuest | None:
    """ADR-0148: a resolved quest with a reward never asked on this branch (never twice: an
    unconfirmed payment stays held)."""
    for quest in open_only(store, branch_id, quests).values():   # CR-2026-057
        if quest.dialogue is not None:            # ADR-0153: the dialogue itself pays
            continue
        if (quest.reward_gold or quest.reward_xp) \
                and state_of(store, branch_id, quest.quest_id).resolved \
                and reward_status(store, branch_id, quest.quest_id) is None:
            return quest
    return None


def dispatch_reward(store: CampaignStore, branch_id: str, quest: NarrativeQuest, *,
                    transport: Transport, area: str, game_time: int, host_epoch: int = 0) -> str:
    """Ask the game to pay once, recording the request first; returns the gateway state."""
    req = reward_request(area, gold=quest.reward_gold, xp=quest.reward_xp)
    cause = {'policy': POLICY, 'quest_id': quest.quest_id, 'rule': REWARD}
    record_requested(store, branch_id, req, game_time=game_time, host_epoch=host_epoch,
                     cause=cause)
    receipt = transport.send(req)
    return record_result(store, branch_id, req, receipt, game_time=game_time,
                         host_epoch=host_epoch, cause=cause)


__all__ = ['CAST_RULE', 'turned_by_its_dialogue', 'URGENT_RULES', 'is_urgent', 'fighting_presences', 'pending_writes', 'ENTER', 'LEAVE', 'VERIFY', 'DEFEAT_WATCH', 'DEFEAT', 'HOSTILE', 'RUN_RULE', 'LOOK', 'ALARM',
           'HOSTAGE_WATCH', 'HOSTAGE_LOST', 'SUSPENDED', 'RESUMED', 'Decision', 'PresenceStatus', 'Transport',
           'reach_due', 'dispatch_reach', 'lookout_state', 'ASSAULT', 'sync_due', 'dispatch_sync',
           'dialogue_vars',
           'arrival_plan', 'call_due', 'open_passages', 'decide', 'record_arrival', 'dispatch', 'dispatch_call', 'record_resumed', 'record_suspended', 'request_for', 'status_of',
           'wanted', 'reward_due', 'reward_status', 'dispatch_reward']

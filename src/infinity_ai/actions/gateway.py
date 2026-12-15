# SPDX-License-Identifier: Apache-2.0
"""ADR-0136 (gate P3): the first write to the game, through a minimal gateway (DEC-012, ADR-0022).

Two operations only, both validated by code and confirmed by the host:
- SPAWN_CREATURE: one of OUR creature files (`IA*.CRE`, deployed to override with the game closed,
  whose script-name field holds a name of ours, `INFAI_*`), in the area the party is in, at a point
  or near the party leader. BG2:EE's CreateCreature takes no script name (ACTION.IDS: resref, point,
  facing): ownership lives in the file (lab, 2026-11-18);
- DESPAWN: only creatures with one of our script names (ADR-0094, ADR-0068).

The request goes to the game as `override/INFAIACT.lua`: one table of validated literals, never
text to execute. The EEex module (`tools/eeex-probe/M_INFAIA.lua`) builds the engine action from a
fixed template and answers in the log (`INFAI-ACT {json}`), counting our creatures with that name in
the area before and after. The copies asked (SPAWN) or none left (DESPAWN) is the host's
confirmation; without it nothing counts as done, and nothing is resent blindly. In this gate only the maintainer dispatches, by a lab command (D2). ADR-0138: the code of a
curated quest may dispatch too (the presence director), and the request then carries its cause.
ADR-0142: SET_HOSTILE runs the game's own Enemy() on our creatures with a name; the module counts
how many living ones there are (before) and how many are hostile after (observed).
ADR-0143: a SPAWN creates `count` copies at the same instant (lab: copies asked one per cycle were
lost once the first, born hostile, started a fight), and it holds only when both counts rise by
exactly that number: ours with the name, and every creature of the area (`seen_before` -> `seen`).
Our count alone once confirmed a creation that never happened (evidence S2d).
ADR-0144: CALL shows, over the head of a creature of the game, a line the game's `dialog.tlk`
already has (only the pair a curated quest declares for its giver; display only, nothing in the
game or the save changes). ESCAPE queues the game's own EscapeArea() on our creatures: they walk to
the nearest exit and vanish there; it holds when none is left (the module waits up to 30 s).
ADR-0145: the arrival plan (`INFAIARR.lua`) lists the creations a quest needs in an area the party
is not in yet; the module makes the missing ones the moment that area loads and answers each one
like a SPAWN, so who the quest puts somewhere is already there when the party walks in.
ADR-0146: the passage plan (`INFAIDOR.lua`) holds the ways into and out of areas of ours that the
quests have opened; the module takes the party through when its leader stands at the point.
ADR-0148: a SPAWN may carry a point to walk to (`to_x`, `to_y`): the module queues the game's own
MoveToPoint() on the creatures just made. CALL may show over one of ours when the quest declares it.
REWARD pays a resolved quest once: the leader runs the game's own GiveGoldForce() and
AddexperienceParty(); it holds when the module reads the party's gold rise by exactly that much.
"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from ..bridge.talk import lua_string
from ..state.store import CampaignStore

ACT_RESREF = 'INFAIACT'
ACT_PREFIX = 'INFAI-ACT '
ACT_SCHEMA = 'infinity-ai.act.v1'
SPAWN, DESPAWN, COUNT, SET_HOSTILE = 'SPAWN_CREATURE', 'DESPAWN', 'COUNT', 'SET_HOSTILE'
CALL, ESCAPE = 'CALL', 'ESCAPE'                     # ADR-0144
WHERE = 'WHERE'                                     # ADR-0146: where the party leader stands
REWARD = 'REWARD'                                   # ADR-0148: a resolved quest pays, once
RUN = 'RUN'                                         # ADR-0152: ours with the name run to a point
ATTACK = 'ATTACK'                                   # ADR-0152: ours with the name attack ours
NOTICE = 'NOTICE'                                   # ADR-0152 (lab): a quest line in the message log
CAST = 'CAST'                                       # ADR-0160: ours with the name cast their spells
MAX_CASTS = 3
CAST_TARGETS = {'NEAREST_ENEMY': 'E', 'SELF': 'S'}   # ADR-0160: the only two targets
_CAST_ITEM = re.compile(r'[A-Z0-9_#]{1,8}:[ES]')
MAX_NOTICE = 400
SET_VAR, VARS, JOURNAL = 'SET_VAR', 'VARS', 'JOURNAL'   # ADR-0153: the quest's state in the save
WRITE = 'WRITE'                                     # teste 2026-11-30: SET_VAR and JOURNAL at once
MAX_WRITES = 16
_WRITE_ITEM = re.compile(r'V:INFAI_[A-Z0-9_]{1,26}=\d|J:\d{1,6}:[01]')
VARS_NAME = 'INFAI_VARS'                            # VARS names no creature: the list is in `text`
MAX_VARS, MAX_VALUE = 32, 9
MAX_TARGETS = 4
PARTY_NAME = 'INFAI_PARTY'                          # REWARD: no creature of ours is named
PARTY_NEAR, PARTY_FAR = 'INFAI_PARTY_NEAR', 'INFAI_PARTY_FAR'   # ADR-0152: WHERE of the party
READ_NAMES = frozenset({'INFAI_LEADER', PARTY_NEAR, PARTY_FAR})   # read only, nobody of ours
MAX_GOLD, MAX_XP = 10000, 50000
OPERATIONS = (SPAWN, DESPAWN, COUNT, SET_HOSTILE, CALL, ESCAPE, WHERE, REWARD, RUN, ATTACK, NOTICE,
              SET_VAR, VARS, JOURNAL, WRITE, CAST)   # COUNT (ADR-0140): read only;
#   SET_HOSTILE (ADR-0142): Enemy() on ours; CALL (ADR-0144): a line over a giver's head, display
#   only; ESCAPE (ADR-0144): EscapeArea() on ours
REMOVALS = (DESPAWN, ESCAPE)                        # none of ours left after them
ARR_RESREF = 'INFAIARR'                             # ADR-0145: the arrival plan
PLACEHOLDER_ARR = 'INFAI_ARR_Plan = {}\n'
DOOR_RESREF = 'INFAIDOR'                            # ADR-0146: the passages a quest has opened
PLACEHOLDER_DOOR = 'INFAI_DOOR_Plan = {}\n'
FIGHT_RESREF = 'INFAIFGT'                           # teste 2026-11-30: who fights, by name
PLACEHOLDER_FIGHT = 'INFAI_FIGHT_Plan = {}\n'
_OUR_AREA = re.compile(r'IA\d{4}')
PASSAGE_RADIUS = 60                                 # px around the point where the leader stands
"""Kept in override/ at all times (present at launch); an empty plan creates nothing."""
OWN_PREFIX = 'INFAI_'
POLICY = 'adr-0136-gate-p3-v1'
REQUESTED, CONFIRMED, FAILED = 'GameActionRequested', 'GameActionConfirmed', 'GameActionFailed'
ACCEPTED, DONE, REFUSED = 'ACCEPTED', 'DONE', 'REFUSED'
STATUSES = (ACCEPTED, DONE, REFUSED)
PLACEHOLDER_ACT = 'INFAI_ACT_Request = {action_id = ""}\n'
"""Kept in override/ at all times (present at launch); an empty id means nothing to do."""

_ID = re.compile(r'[a-z0-9]{10}')
_CRE = re.compile(r'[A-Z0-9_#-]{1,8}')
_AREA = re.compile(r'[A-Z0-9]{1,8}')
_NAME = re.compile(r'INFAI_[A-Z0-9_]{1,26}')
_SPOTS = re.compile(r'\d{1,5}\.\d{1,5}(?:,\d{1,5}\.\d{1,5}){0,7}')      # ADR-0152 (lab)
_GAME_NAME = re.compile(r'[A-Z0-9_]{1,32}')         # ADR-0144: a script name of the game
MAX_STRREF = 999999
_TEMPLATE = re.compile(r'IA[A-Z0-9]{1,6}')
TEMPLATES_SCHEMA = 'infinity-ai.creature-templates.v1'
DEFAULT_TEMPLATE_DIR = Path.home() / '.infinity-ai' / 'templates'
CRE_SCRIPT_NAME = (0x280, 32)       # CRE V1.0: the script name (death variable) field
CRE_STATUS = 0x20                   # CRE V1.0: STATE.IDS flags
DEATH_STATES = 0x00000FC0           # dead, stone, frozen, exploding... (lab: DPMALE is a corpse)
_REASON = re.compile(r'[A-Z_]{1,32}')
MAX_COORD = 32767
MAX_COUNT = 8                       # ADR-0143: as many as a presence's copies


class ActionError(ValueError):
    """A request the gateway refuses before it reaches the game (the code says why)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class ActionRequest:
    action_id: str
    op: str
    area: str
    name: str                 # our script name: of the creature to create, or to remove
    cre: str = ''             # SPAWN only: one of our creature files (IA*)
    x: int = -1               # -1: near the party leader
    y: int = -1
    facing: int = 0
    count: int = 1            # ADR-0143, SPAWN only: copies created at the same instant
    strref: int = -1          # ADR-0144, CALL only: the line of dialog.tlk shown over the head
    to_x: int = -1            # ADR-0148, SPAWN only: where the creatures walk once made
    to_y: int = -1
    gold: int = 0             # ADR-0148, REWARD only
    xp: int = 0
    target: str = ''          # ADR-0152, ATTACK only: our names to attack, comma-separated
    spots: str = ''           # ADR-0152 (lab), SPAWN only: a point per copy, "x.y,x.y"
    text: str = ''            # ADR-0152 (lab), NOTICE only: the quest's own line; VARS: the names
    value: int = 0            # ADR-0153: SET_VAR's value; JOURNAL: 0 open quest, 1 finished


def new_action_id() -> str:
    return uuid.uuid4().hex[:10]


def make_template(source: bytes, script_name: str) -> bytes:
    """One of our creature files: a CRE of the build with a script name of ours. Local only: the
    bytes are game data (CR-2026-030) and go to the VM's override, never to the repository."""
    if not _NAME.fullmatch(script_name or ''):
        raise ActionError('NOT_OURS')
    offset, size = CRE_SCRIPT_NAME
    if source[:8] != b'CRE V1.0' or len(source) < offset + size:
        raise ActionError('BAD_SOURCE_CRE')
    if int.from_bytes(source[CRE_STATUS:CRE_STATUS + 4], 'little') & DEATH_STATES:
        raise ActionError('DEAD_SOURCE_CRE')   # it would be created as a corpse, never counted
    data = bytearray(source)
    data[offset:offset + size] = script_name.encode('ascii').ljust(size, b'\0')
    return bytes(data)


def spawn_request(cre: str, area: str, *, x: int = -1, y: int = -1, facing: int = 0,
                  templates: dict[str, str], action_id: str | None = None,
                  count: int = 1, to_x: int = -1, to_y: int = -1,
                  spots: tuple[tuple[int, int], ...] = (), hostile: bool = False,
                  casts: list[tuple[str, str]] | tuple[tuple[str, str], ...] = ()
                  ) -> ActionRequest:
    """A valid SPAWN_CREATURE, or ActionError. `templates`: our creature files deployed in this
    build (resref -> the script name inside the file). ADR-0152 (lab): `spots`, a point per copy
    of the presence (the missing copies are made at the last ones), instead of side by side.
    CR-2026-051: in the same request, `hostile` (Enemy() on them once made, `value` 1) and
    `casts` (queued once made, after Enemy(); in `text` as for CAST), so a presence entering at
    its hostile point fights from the first instant instead of three requests later."""
    cre, area = (cre or '').upper(), (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    if not _CRE.fullmatch(cre):
        raise ActionError('BAD_CRE')
    if not _TEMPLATE.fullmatch(cre):
        raise ActionError('NOT_OUR_TEMPLATE')
    if cre not in templates or not _NAME.fullmatch(templates[cre]):
        raise ActionError('UNKNOWN_TEMPLATE')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    for value in (x, y):
        if isinstance(value, bool) or not isinstance(value, int) or not -1 <= value <= MAX_COORD:
            raise ActionError('BAD_POINT')
    if (x < 0) != (y < 0):
        raise ActionError('BAD_POINT')
    if isinstance(facing, bool) or not isinstance(facing, int) or not 0 <= facing <= 15:
        raise ActionError('BAD_FACING')
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= MAX_COUNT:
        raise ActionError('BAD_COUNT')
    _check_walk(x, to_x, to_y)
    if spots and (not count <= len(spots) <= MAX_COUNT or not all(
            isinstance(p, tuple) and len(p) == 2 and all(
                isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= MAX_COORD for n in p)
            for p in spots)):
        raise ActionError('BAD_POINT')
    if not isinstance(hostile, bool):
        raise ActionError('BAD_REQUEST')
    return ActionRequest(action_id, SPAWN, area, templates[cre], cre, x, y, facing, count,
                         to_x=to_x, to_y=to_y, spots=','.join(f'{a}.{b}' for a, b in spots),
                         text=_cast_text(casts) if casts else '', value=int(hostile))


def _check_walk(x: int, to_x: int, to_y: int) -> None:
    """ADR-0148: a point to walk to, both or none, only from a point of birth (never 'near the
    leader', where the walk would start anywhere)."""
    for value in (to_x, to_y):
        if isinstance(value, bool) or not isinstance(value, int) or not -1 <= value <= MAX_COORD:
            raise ActionError('BAD_POINT')
    if (to_x < 0) != (to_y < 0) or (to_x >= 0 and x < 0):
        raise ActionError('BAD_POINT')


def reward_request(area: str, *, gold: int, xp: int,
                   action_id: str | None = None) -> ActionRequest:
    """ADR-0148: the reward of a resolved quest, with the values the curated quest declares."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    if not all(isinstance(n, int) and not isinstance(n, bool) for n in (gold, xp)) \
            or not 0 <= gold <= MAX_GOLD or not 0 <= xp <= MAX_XP or gold + xp == 0:
        raise ActionError('BAD_REWARD')
    return ActionRequest(action_id, REWARD, area, PARTY_NAME, gold=gold, xp=xp)


def despawn_request(name: str, area: str, *, owned: set[str] | frozenset[str],
                    action_id: str | None = None) -> ActionRequest:
    """A valid DESPAWN of one of our creatures, or ActionError."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    name = (name or '').upper() if isinstance(name, str) else ''
    if not _NAME.fullmatch(name):
        raise ActionError('NOT_OURS')
    if name not in {n.upper() for n in owned}:
        raise ActionError('NOT_OWNED')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    return ActionRequest(action_id, DESPAWN, area, name)


def count_request(name: str, area: str, *, action_id: str | None = None) -> ActionRequest:
    """ADR-0140: how many of our creatures with this name the loaded area holds (read only)."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    name = (name or '').upper() if isinstance(name, str) else ''
    if not _NAME.fullmatch(name):
        raise ActionError('NOT_OURS')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    return ActionRequest(action_id, COUNT, area, name)


def hostile_request(name: str, area: str, *, owned: set[str] | frozenset[str],
                    action_id: str | None = None) -> ActionRequest:
    """ADR-0142: make our creatures with this name hostile (the game's own Enemy()); only ours,
    only those this branch knows; never anyone of the game."""
    req = despawn_request(name, area, owned=owned, action_id=action_id)
    return ActionRequest(req.action_id, SET_HOSTILE, req.area, req.name)


def call_request(script_name: str, area: str, strref: int, *,
                 declared: set[tuple[str, int]] | frozenset[tuple[str, int]],
                 action_id: str | None = None) -> ActionRequest:
    """ADR-0144: a CALL over the head of a giver of a curated quest, with the line that quest
    declares; never a pair the quests do not declare. ADR-0148: one of ours only when declared."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    name = (script_name or '').upper() if isinstance(script_name, str) else ''
    if not _GAME_NAME.fullmatch(name):
        raise ActionError('BAD_NAME')
    if isinstance(strref, bool) or not isinstance(strref, int) or not 0 <= strref <= MAX_STRREF:
        raise ActionError('BAD_STRREF')
    if (name, strref) not in {(n.upper(), r) for n, r in declared}:
        raise ActionError('CALL_NOT_DECLARED')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    return ActionRequest(action_id, CALL, area, name, strref=strref)


def escape_request(name: str, area: str, *, owned: set[str] | frozenset[str],
                   action_id: str | None = None, to_x: int = -1, to_y: int = -1) -> ActionRequest:
    """ADR-0144: our creatures with this name walk to the nearest exit and vanish there; teste
    2026-12-01: with a point, they walk back to it (the door they came in by) and vanish there."""
    req = despawn_request(name, area, owned=owned, action_id=action_id)
    if (to_x, to_y) != (-1, -1) and not all(
            isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= MAX_COORD
            for n in (to_x, to_y)):
        raise ActionError('BAD_POINT')
    return ActionRequest(req.action_id, ESCAPE, req.area, req.name, to_x=to_x, to_y=to_y)


@dataclass(frozen=True)
class PassageEntry:
    """ADR-0146: a way into or out of an area of ours: the party leader standing still at
    (x, y) of `area` takes the party to (to_x, to_y) of `to`, facing `facing`."""
    passage_id: str           # 10 [a-z0-9]: answers in the log like an action
    area: str
    x: int
    y: int
    to: str
    to_x: int
    to_y: int
    facing: int = 0


def check_passage(e: PassageEntry) -> PassageEntry:
    """Only into or out of an area of ours (`IA` and four digits), never between two areas of
    the game; points inside the map, a facing of the engine."""
    areas_ok = _AREA.fullmatch(e.area or '') and _AREA.fullmatch(e.to or '') and e.area != e.to \
        and (_OUR_AREA.fullmatch(e.area) or _OUR_AREA.fullmatch(e.to))
    numbers = (e.x, e.y, e.to_x, e.to_y, e.facing)
    if not _ID.fullmatch(e.passage_id or '') or not areas_ok or not all(
            isinstance(n, int) and not isinstance(n, bool) for n in numbers) \
            or not all(0 <= n <= MAX_COORD for n in numbers[:4]) or not 0 <= e.facing <= 15:
        raise ActionError('BAD_PASSAGE')
    return e


def render_passage_plan(entries: list[PassageEntry] | tuple[PassageEntry, ...]) -> str:
    """`override/INFAIDOR.lua`: the passages the quests have opened, literals only."""
    rows = []
    for e in map(check_passage, entries):
        rows.append('{' f'id = {lua_string(e.passage_id)}, area = {lua_string(e.area)}, '
                    f'x = {e.x}, y = {e.y}, to = {lua_string(e.to)}, to_x = {e.to_x}, '
                    f'to_y = {e.to_y}, facing = {e.facing}' '}')
    return 'INFAI_DOOR_Plan = {' + ', '.join(rows) + '}\n'


def render_fight_plan(entries) -> str:
    """`override/INFAIFGT.lua` (teste 2026-11-30, maintainer): the presences of ours that fight,
    (area, script name, lookout or None, lookout's point), names of ours only. When one of them
    (or its lookout) is provoked (a spell aimed at it, held, hurt or enchanted), the module turns
    that whole group hostile at once, as the game turns a group that is attacked, and its lookout
    turns hostile, shouts its line standing and runs to its point 3 s later (maintainer: a window
    for the party); the service confirms at the next count."""
    rows = []
    for entry in entries:
        area, name, lookout, to_x, to_y = entry[:5]
        seen = len(entry) > 5 and entry[5] is True
        sx, sy, sr, away = entry[6:10] if len(entry) >= 10 else (-1, -1, 0, False)
        shout = entry[10] if len(entry) > 10 else -1
        assault = entry[11] if len(entry) > 11 else ''
        area = (area or '').upper()
        if not _AREA.fullmatch(area) or not isinstance(name, str) or not _NAME.fullmatch(name):
            raise ActionError('BAD_FIGHT')
        row = f'area = {lua_string(area)}, name = {lua_string(name)}'
        if lookout is not None:
            if not isinstance(lookout, str) or not _NAME.fullmatch(lookout) or lookout == name \
                    or not all(isinstance(n, int) and not isinstance(n, bool)
                               and 0 <= n <= MAX_COORD for n in (to_x, to_y)):
                raise ActionError('BAD_FIGHT')
            row += f', lookout = {lua_string(lookout)}, to_x = {to_x}, to_y = {to_y}'
            if shout != -1:                   # the line it shouts, standing, before it runs
                if not isinstance(shout, int) or isinstance(shout, bool) or not 0 <= shout <= 999999:
                    raise ActionError('BAD_FIGHT')
                row += f', shout = {shout}'
        if assault:                           # teste 2026-11-30: on turning, it attacks these
            targets = assault.split(',') if isinstance(assault, str) else []
            if not 1 <= len(targets) <= MAX_TARGETS or len(set(targets)) != len(targets) \
                    or any(not _NAME.fullmatch(n) or n == name for n in targets):
                raise ActionError('BAD_FIGHT')
            row += f', assault = {lua_string(assault)}'
        if seen:                              # turns on seeing a visible member in its area
            row += ', seen = true'
            if sx != -1:                      # ... near a point, or farther than it (`away`)
                if not all(isinstance(n, int) and not isinstance(n, bool) for n in (sx, sy, sr)) \
                        or not (0 <= sx <= MAX_COORD and 0 <= sy <= MAX_COORD and 1 <= sr <= 1000) \
                        or not isinstance(away, bool):
                    raise ActionError('BAD_FIGHT')
                row += f', sx = {sx}, sy = {sy}, sr = {sr}, away = {"true" if away else "false"}'
        rows.append('{' + row + '}')
    return 'INFAI_FIGHT_Plan = {' + ', '.join(sorted(set(rows))) + '}\n'


def party_where_request(area: str, *, to_x: int, to_y: int, far: bool = False,
                        action_id: str | None = None) -> ActionRequest:
    """ADR-0152 (lab): of the party's living, VISIBLE members in the area, the point of the one
    nearest to (or farthest from) a point; read only. Hidden in shadows or invisible: not seen."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    if not all(isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= MAX_COORD
               for n in (to_x, to_y)):
        raise ActionError('BAD_POINT')
    return ActionRequest(action_id, WHERE, area, PARTY_FAR if far else PARTY_NEAR,
                         to_x=to_x, to_y=to_y)


def where_request(area: str, *, name: str | None = None, owned: set[str] | frozenset[str] = (),
                  action_id: str | None = None) -> ActionRequest:
    """ADR-0146 (lab): where the party leader stands, read only; for writing a passage's point.
    ADR-0152: with `name`, where our living creature with that name stands (only ours, only those
    this branch knows); the module answers how many it found and the first one's point."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    if name is None:
        return ActionRequest(action_id, WHERE, area, 'INFAI_LEADER')
    req = despawn_request(name, area, owned=owned, action_id=action_id)
    return ActionRequest(req.action_id, WHERE, req.area, req.name)


def set_var_request(area: str, name: str, value: int, *,
                    action_id: str | None = None) -> ActionRequest:
    """ADR-0153: one of OUR quest variables (`INFAI_*`, GLOBAL) set in the save, from the fixed
    template SetGlobal(); never a variable of the game."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id) or not _AREA.fullmatch(area):
        raise ActionError('BAD_REQUEST')
    if not isinstance(name, str) or not _NAME.fullmatch(name) or name in (PARTY_NAME, VARS_NAME):
        raise ActionError('NOT_OURS')
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_VALUE:
        raise ActionError('BAD_VALUE')
    return ActionRequest(action_id, SET_VAR, area, name, value=value)


def vars_request(area: str, names: list[str] | tuple[str, ...], *,
                 action_id: str | None = None) -> ActionRequest:
    """ADR-0153: read our quest variables from the save (read only); the receipt's `values` come
    in the same order (0 when the save never set one)."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id) or not _AREA.fullmatch(area):
        raise ActionError('BAD_REQUEST')
    names = list(dict.fromkeys(names))
    if not 1 <= len(names) <= MAX_VARS or any(
            not isinstance(n, str) or not _NAME.fullmatch(n) for n in names):
        raise ActionError('NOT_OURS')
    return ActionRequest(action_id, VARS, area, VARS_NAME, text=','.join(names))


def journal_request(area: str, strref: int, *, done: bool = False,
                    action_id: str | None = None) -> ActionRequest:
    """ADR-0153: a line of ours (in dialog.tlk) added to the game's own journal, from the fixed
    template AddJournalEntry(); `done` files it under the finished quests."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id) or not _AREA.fullmatch(area):
        raise ActionError('BAD_REQUEST')
    if isinstance(strref, bool) or not isinstance(strref, int) or not 0 <= strref <= MAX_STRREF:
        raise ActionError('BAD_STRREF')
    return ActionRequest(action_id, JOURNAL, area, PARTY_NAME, strref=strref, value=int(done))


def write_request(area: str, items, *, action_id: str | None = None) -> ActionRequest:
    """Teste 2026-11-30 (the journal a minute late): several of the save's writes in one request,
    in order: ('var', name, value) as SET_VAR and ('journal', strref, done) as JOURNAL, the same
    fixed templates and the same checks; one round trip instead of two per step."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id) or not _AREA.fullmatch(area):
        raise ActionError('BAD_REQUEST')
    out = []
    for item in items:
        if item[0] == 'var':
            _, name, value = item
            if not isinstance(name, str) or not _NAME.fullmatch(name) \
                    or name in (PARTY_NAME, VARS_NAME):
                raise ActionError('NOT_OURS')
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_VALUE:
                raise ActionError('BAD_VALUE')
            out.append(f'V:{name}={value}')
        elif item[0] == 'journal':
            _, strref, done = item
            if isinstance(strref, bool) or not isinstance(strref, int) \
                    or not 0 <= strref <= MAX_STRREF:
                raise ActionError('BAD_STRREF')
            out.append(f'J:{strref}:{int(bool(done))}')
        else:
            raise ActionError('BAD_REQUEST')
    if not 1 <= len(out) <= MAX_WRITES:
        raise ActionError('BAD_REQUEST')
    return ActionRequest(action_id, WRITE, area, PARTY_NAME, text=','.join(out))


def write_vars(req: ActionRequest) -> list[tuple[str, int]]:
    """The variables a WRITE sets, in order (what its receipt reads back)."""
    return [(i[2:].split('=')[0], int(i.split('=')[1])) for i in req.text.split(',')
            if i.startswith('V:')]


def notice_request(area: str, text: str, *, action_id: str | None = None) -> ActionRequest:
    """ADR-0152 (lab): a line of a curated quest (its failure) shown in the game's message log;
    display only, from the quest file, never player text."""
    area = (area or '').upper()
    action_id = action_id or new_action_id()
    if not _ID.fullmatch(action_id):
        raise ActionError('BAD_ACTION_ID')
    if not _AREA.fullmatch(area):
        raise ActionError('BAD_AREA')
    text = ' '.join(str(text or '').split())
    if not 1 <= len(text) <= MAX_NOTICE:
        raise ActionError('BAD_TEXT')
    return ActionRequest(action_id, NOTICE, area, PARTY_NAME, text=text)


def attack_request(name: str, area: str, *, targets: list[str] | tuple[str, ...],
                   owned: set[str] | frozenset[str], action_id: str | None = None) -> ActionRequest:
    """ADR-0152 (the maintainer's adjustment): our creatures with this name attack ours with the
    target names (the game's own Attack()); the module shares the attackers among the targets
    still alive. Only ours on both sides, only those this branch knows."""
    req = despawn_request(name, area, owned=owned, action_id=action_id)
    names = list(dict.fromkeys(targets))
    if not 1 <= len(names) <= MAX_TARGETS or any(
            not isinstance(t, str) or not _NAME.fullmatch(t) or t not in owned or t == req.name
            for t in names):
        raise ActionError('BAD_TARGET')
    return ActionRequest(req.action_id, ATTACK, req.area, req.name, target=','.join(names))


def cast_request(name: str, area: str, *, casts: list[tuple[str, str]] | tuple[tuple[str, str], ...],
                 owned: set[str] | frozenset[str], action_id: str | None = None) -> ActionRequest:
    """ADR-0160: our creatures with this name cast, in order, spells at the nearest enemy or at
    themselves (the game's own SpellRES(), which casts only what the creature has memorized);
    only ours, only those this branch knows. In `text`: "SPELL:E,SPELL:S"."""
    req = despawn_request(name, area, owned=owned, action_id=action_id)
    return ActionRequest(req.action_id, CAST, req.area, req.name, text=_cast_text(casts))


def _cast_text(casts) -> str:
    """ADR-0160: "SPELL:E,SPELL:S" from (resref, NEAREST_ENEMY|SELF) pairs, or ActionError."""
    items = []
    for cast in casts:
        if not isinstance(cast, (tuple, list)) or len(cast) != 2 \
                or cast[1] not in CAST_TARGETS or not isinstance(cast[0], str):
            raise ActionError('BAD_TARGET')
        item = f'{cast[0].upper()}:{CAST_TARGETS[cast[1]]}'
        if not _CAST_ITEM.fullmatch(item):
            raise ActionError('BAD_SPELL')
        items.append(item)
    if not 1 <= len(items) <= MAX_CASTS:
        raise ActionError('BAD_SPELL')
    return ','.join(items)


def run_request(name: str, area: str, *, to_x: int, to_y: int, owned: set[str] | frozenset[str],
                action_id: str | None = None) -> ActionRequest:
    """ADR-0152: our creatures with this name run to a point (the game's own MoveToPoint()); only
    ours, only those this branch knows, never anyone of the game."""
    req = despawn_request(name, area, owned=owned, action_id=action_id)
    if not all(isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= MAX_COORD
               for n in (to_x, to_y)):
        raise ActionError('BAD_POINT')
    return ActionRequest(req.action_id, RUN, req.area, req.name, to_x=to_x, to_y=to_y)


def render_arrival_plan(entries: list[ActionRequest] | tuple[ActionRequest, ...]) -> str:
    """ADR-0145: `override/INFAIARR.lua`, the creations the module makes itself the moment the
    party enters an area. Each entry is a SPAWN the gateway already validated; its `count` is how
    many of that name must be there (the module creates only what is missing)."""
    rows = []
    for req in entries:
        render_request(req)                       # the same checks as any request
        if req.op != SPAWN:
            raise ActionError('BAD_REQUEST')
        rows.append('{' f'action_id = {lua_string(req.action_id)}, '
                    f'area = {lua_string(req.area)}, name = {lua_string(req.name)}, '
                    f'cre = {lua_string(req.cre)}, x = {int(req.x)}, y = {int(req.y)}, '
                    f'facing = {int(req.facing)}, count = {int(req.count)}, '
                    f'to_x = {int(req.to_x)}, to_y = {int(req.to_y)}'
                    + (f', spots = {lua_string(req.spots)}' if req.spots else '') + '}')
    return 'INFAI_ARR_Plan = {' + ', '.join(rows) + '}\n'


def render_request(req: ActionRequest) -> str:
    """Contents of `override/INFAIACT.lua`: escaped literals only (like INFAIRSP.lua)."""
    name_ok = (_GAME_NAME.fullmatch(req.name)
               and isinstance(req.strref, int) and not isinstance(req.strref, bool)
               and 0 <= req.strref <= MAX_STRREF) if req.op == CALL \
        else (req.name == PARTY_NAME and isinstance(req.strref, int)
              and not isinstance(req.strref, bool) and 0 <= req.strref <= MAX_STRREF) \
        if req.op == JOURNAL else (_NAME.fullmatch(req.name) and req.strref == -1)
    numbers = (req.to_x, req.to_y, req.gold, req.xp)
    if not all(isinstance(n, int) and not isinstance(n, bool) for n in numbers):
        raise ActionError('BAD_REQUEST')
    if req.op == SPAWN:
        _check_walk(req.x, req.to_x, req.to_y)
    elif req.op == RUN or (req.op == WHERE and req.name in (PARTY_NEAR, PARTY_FAR)):
        if not (0 <= req.to_x <= MAX_COORD and 0 <= req.to_y <= MAX_COORD):   # ADR-0152: a point
            raise ActionError('BAD_REQUEST')
    elif req.op == ESCAPE and (req.to_x, req.to_y) != (-1, -1):   # back to a point
        if not (0 <= req.to_x <= MAX_COORD and 0 <= req.to_y <= MAX_COORD):
            raise ActionError('BAD_REQUEST')
    elif (req.to_x, req.to_y) != (-1, -1):
        raise ActionError('BAD_REQUEST')
    if req.op == ATTACK:                      # ADR-0152: our names only, never the attacker
        targets = req.target.split(',') if isinstance(req.target, str) else []
        if not 1 <= len(targets) <= MAX_TARGETS or len(set(targets)) != len(targets) or any(
                not _NAME.fullmatch(t) or t == req.name for t in targets):
            raise ActionError('BAD_REQUEST')
    elif req.target != '':
        raise ActionError('BAD_REQUEST')
    if req.spots and (req.op != SPAWN or not _SPOTS.fullmatch(req.spots)):    # ADR-0152 (lab)
        raise ActionError('BAD_REQUEST')
    if req.op == NOTICE:                      # ADR-0152 (lab): text only, no control characters
        if req.name != PARTY_NAME or not 1 <= len(req.text) <= MAX_NOTICE \
                or any(ord(c) < 32 for c in req.text):
            raise ActionError('BAD_REQUEST')
    elif req.op == VARS:                      # ADR-0153: our names only
        names = req.text.split(',')
        if req.name != VARS_NAME or not 1 <= len(names) <= MAX_VARS \
                or any(not _NAME.fullmatch(n) for n in names):
            raise ActionError('BAD_REQUEST')
    elif req.op == CAST or (req.op == SPAWN and req.text):   # ADR-0160; CR-2026-051 (SPAWN)
        items = req.text.split(',')
        if not 1 <= len(items) <= MAX_CASTS or any(not _CAST_ITEM.fullmatch(i) for i in items):
            raise ActionError('BAD_REQUEST')
    elif req.op == WRITE:                     # teste 2026-11-30: our variables and lines only
        items = req.text.split(',')
        if req.name != PARTY_NAME or not 1 <= len(items) <= MAX_WRITES \
                or any(not _WRITE_ITEM.fullmatch(i) for i in items) \
                or any(i[2:].split('=')[0] in (PARTY_NAME, VARS_NAME) for i in items
                       if i.startswith('V:')):
            raise ActionError('BAD_REQUEST')
    elif req.text != '':
        raise ActionError('BAD_REQUEST')
    if req.op == SET_VAR:
        if req.name in (PARTY_NAME, VARS_NAME) or not 0 <= req.value <= MAX_VALUE:
            raise ActionError('BAD_REQUEST')
    elif req.op in (JOURNAL, SPAWN):          # SPAWN (CR-2026-051): 1 made hostile at once
        if req.value not in (0, 1):
            raise ActionError('BAD_REQUEST')
    elif req.value != 0:
        raise ActionError('BAD_REQUEST')
    if req.op == REWARD:
        if req.name != PARTY_NAME or not 0 <= req.gold <= MAX_GOLD or not 0 <= req.xp <= MAX_XP \
                or req.gold + req.xp == 0:
            raise ActionError('BAD_REQUEST')
    elif (req.gold, req.xp) != (0, 0):
        raise ActionError('BAD_REQUEST')
    if req.op not in OPERATIONS or not _ID.fullmatch(req.action_id) \
            or not name_ok or not _AREA.fullmatch(req.area) \
            or (req.op == SPAWN and not _TEMPLATE.fullmatch(req.cre)) \
            or isinstance(req.count, bool) or not isinstance(req.count, int) \
            or not 1 <= req.count <= MAX_COUNT or (req.op != SPAWN and req.count != 1):
        raise ActionError('BAD_REQUEST')
    return ('INFAI_ACT_Request = {'
            f'action_id = {lua_string(req.action_id)}, op = {lua_string(req.op)}, '
            f'area = {lua_string(req.area)}, name = {lua_string(req.name)}, '
            f'cre = {lua_string(req.cre)}, x = {int(req.x)}, y = {int(req.y)}, '
            f'facing = {int(req.facing)}, count = {int(req.count)}, '
            f'strref = {int(req.strref)}, to_x = {int(req.to_x)}, to_y = {int(req.to_y)}, '
            f'gold = {int(req.gold)}, xp = {int(req.xp)}, target = {lua_string(req.target)}'
            + (f', spots = {lua_string(req.spots)}' if req.spots else '')
            + (f', text = {lua_string(req.text)}' if req.text else '')
            + (f', value = {int(req.value)}' if req.op in (SET_VAR, JOURNAL)
               or (req.op == SPAWN and req.value) else '') + '}\n')


@dataclass(frozen=True)
class ActionReceipt:
    action_id: str
    status: str               # ACCEPTED (queued), DONE (checked), REFUSED
    observed: int | None      # how many creatures with our name the area holds after the action
    reason: str | None = None
    before: int | None = None  # how many it held before (DONE)
    seen: int | None = None   # ADR-0143: every creature of the area after (DONE)
    seen_before: int | None = None   # and before the action
    x: int | None = None      # ADR-0146 (WHERE): the party leader's point
    y: int | None = None
    hostile: int | None = None   # ADR-0152 (COUNT): how many of them are hostile
    values: tuple[int, ...] | None = None   # ADR-0153 (VARS): the variables, in order


def parse_receipt(line: str) -> ActionReceipt | None:
    """One `INFAI-ACT {json}` log line, strictly; anything else is None (logs are untrusted)."""
    index = line.find(ACT_PREFIX)
    if index < 0:
        return None
    try:
        doc = json.loads(line[index + len(ACT_PREFIX):].strip())
    except ValueError:
        return None
    if not isinstance(doc, dict) or doc.get('schema') != ACT_SCHEMA:
        return None
    action_id, status = doc.get('action_id'), doc.get('status')
    observed, reason, before = doc.get('observed'), doc.get('reason'), doc.get('before')
    seen, seen_before = doc.get('seen'), doc.get('seen_before')
    px, py = doc.get('x'), doc.get('y')
    hostile = doc.get('hostile')
    if hostile is not None and (isinstance(hostile, bool) or not isinstance(hostile, int)
                                or not 0 <= hostile <= 99):
        return None
    values = doc.get('values')
    if values is not None:
        if not isinstance(values, list) or len(values) > MAX_VARS or any(
                isinstance(v, bool) or not isinstance(v, int) or not -2**31 <= v < 2**31
                for v in values):
            return None
        values = tuple(values)
    if not isinstance(action_id, str) or not _ID.fullmatch(action_id) or status not in STATUSES:
        return None
    for count in (observed, before):
        if count is not None and (isinstance(count, bool) or not isinstance(count, int)
                                  or not 0 <= count <= 99):
            return None
    for coord in (px, py):
        if coord is not None and (isinstance(coord, bool) or not isinstance(coord, int)
                                  or not 0 <= coord <= MAX_COORD):
            return None
    for total in (seen, seen_before):
        if total is not None and (isinstance(total, bool) or not isinstance(total, int)
                                  or not 0 <= total <= 9999):
            return None
    if reason is not None and (not isinstance(reason, str) or not _REASON.fullmatch(reason)):
        return None
    return ActionReceipt(action_id, status, observed, reason, before, seen, seen_before, px, py,
                         hostile, values)


def parse_receipts(text: str) -> list[ActionReceipt]:
    return [r for r in map(parse_receipt, text.splitlines()) if r is not None]


def confirmed(req: ActionRequest, receipt: ActionReceipt) -> bool:
    """The host's word that the action happened: `count` more of ours (SPAWN), or none left.
    ADR-0143: a SPAWN holds only if the whole area also grew by exactly `count`.
    ADR-0138: for DESPAWN, the module's NOT_FOUND (in the right area, it counted none) is also the
    host's word that none is left: the branch believed one present that the loaded save does not
    hold (a save of another timeline, with a later game time, inherits the record; lab 2026-11-22)."""
    if receipt.action_id != req.action_id or receipt.observed is None:
        return False
    if req.op == SPAWN:
        return receipt.status == DONE and receipt.before is not None \
            and receipt.observed == receipt.before + req.count \
            and receipt.seen is not None and receipt.seen_before is not None \
            and receipt.seen == receipt.seen_before + req.count
    if req.op in (COUNT, WHERE):              # the count (or the point) is the host's word
        return receipt.status == DONE
    if req.op in (RUN, ATTACK, CAST):         # ADR-0152, ADR-0160: how many got the order
        return receipt.status == DONE
    if req.op == NOTICE:                      # ADR-0152 (lab): the line was shown
        return receipt.status == DONE and receipt.observed == 1
    if req.op == SET_VAR:                     # ADR-0153: the value read back is the one asked
        return receipt.status == DONE and receipt.observed == req.value
    if req.op == VARS:                        # ADR-0153: one value per name asked
        return receipt.status == DONE and receipt.values is not None \
            and len(receipt.values) == len(req.text.split(','))
    if req.op == WRITE:                       # every variable read back is the one asked
        wanted = [v for _n, v in write_vars(req)]
        return receipt.status == DONE and receipt.values is not None \
            and list(receipt.values) == wanted
    if req.op == JOURNAL:                     # ADR-0153: the entry was added
        return receipt.status == DONE and receipt.observed == 1
    if req.op == REWARD:                      # ADR-0148: the gold rose by exactly that (observed 1)
        return receipt.status == DONE and receipt.observed == 1
    if req.op == CALL:                        # ADR-0144: the giver was there and saw the line
        return receipt.status == DONE and receipt.observed >= 1
    if req.op == ESCAPE:                      # ADR-0144: they walked out; none of ours is left
        return receipt.status == DONE and receipt.observed == 0 \
            and receipt.before is not None and receipt.before >= 1
    if req.op == SET_HOSTILE:                 # ours with the name are hostile (teste 2026-11-30:
        # 4 of 5 turned after Entangle, the module repeating the order; the group fights, and the
        # one left is turned by the game when attacked: at least one, never none)
        return receipt.status == DONE and receipt.before is not None and receipt.before >= 1 \
            and 1 <= receipt.observed <= receipt.before
    return receipt.observed == 0 and (receipt.status == DONE or (
        receipt.status == REFUSED and receipt.reason == 'NOT_FOUND'))


def _with_cause(payload: dict, cause: dict | None) -> dict:
    """ADR-0138: who asked (a quest's presence and the rule), never any player text."""
    if cause is not None:
        if not isinstance(cause, dict) or not all(
                isinstance(k, str) and isinstance(v, str) and len(v) <= 64
                for k, v in cause.items()):
            raise ActionError('BAD_CAUSE')
        payload['cause'] = dict(cause)
    return payload


def record_requested(store: CampaignStore, branch_id: str, req: ActionRequest, *,
                     game_time: int | None, host_epoch: int = 0,
                     evidence: str = 'LAB_OBSERVED', cause: dict | None = None) -> None:
    """Every action is placed on the game's timeline: without the game time an older save would
    inherit it (a branch admits earlier events that carry no time; lab, S1x)."""
    if isinstance(game_time, bool) or not isinstance(game_time, int) or game_time < 0:
        raise ActionError('NO_GAME_TIME')
    payload = _with_cause({'action_id': req.action_id, 'op': req.op, 'area': req.area,
                           'name': req.name, 'cre': req.cre, 'policy': POLICY}, cause)
    if req.count != 1:
        payload['count'] = req.count
    if req.op == REWARD:
        payload['gold'], payload['xp'] = req.gold, req.xp
    with store.transaction():
        store.append_event(branch_id=branch_id, host_epoch=host_epoch, event_type=REQUESTED,
                           category='CAMPAIGN_OBSERVATION', game_time=game_time, payload=payload,
                           evidence=evidence, idempotency_key=f'act|{req.action_id}|requested')


def record_result(store: CampaignStore, branch_id: str, req: ActionRequest,
                  receipt: ActionReceipt | None, *, game_time: int | None, host_epoch: int = 0,
                  evidence: str = 'LAB_OBSERVED', cause: dict | None = None) -> str:
    """CONFIRMED with the host's word; FAILED with a refusal; nothing recorded while uncertain.
    Returns the gateway state: HOST_CONFIRMED, DENIED or UNCERTAIN."""
    if receipt is not None and confirmed(req, receipt):
        event_type, state = CONFIRMED, 'HOST_CONFIRMED'
    elif receipt is not None and receipt.status == REFUSED:
        event_type, state = FAILED, 'DENIED'
    else:
        return 'UNCERTAIN'
    payload = {'action_id': req.action_id, 'op': req.op, 'area': req.area, 'name': req.name,
               'cre': req.cre, 'observed': receipt.observed, 'before': receipt.before,
               'reason': receipt.reason,
               'policy': POLICY}
    if req.count != 1:
        payload['count'] = req.count
    if receipt.seen is not None:                 # ADR-0143: the area's total, for the record
        payload['seen'], payload['seen_before'] = receipt.seen, receipt.seen_before
    if req.op == WHERE and receipt.x is not None and receipt.y is not None:
        payload['x'], payload['y'] = receipt.x, receipt.y        # ADR-0152: where it stood
    if req.op == RUN:
        payload['to_x'], payload['to_y'] = req.to_x, req.to_y
    if req.op == ATTACK:
        payload['target'] = req.target
    if req.op == CAST:                        # ADR-0160: what they were told to cast
        payload['text'] = req.text
    if req.op == SPAWN and req.value:         # CR-2026-051: made hostile as they were made
        payload['made_hostile'] = True
    if req.op == SPAWN and req.text:          # and told to cast, after Enemy()
        payload['cast'] = req.text
    if receipt.hostile is not None:
        payload['hostile'] = receipt.hostile      # ADR-0152 (lab): provoked from the boat
    if req.op == VARS and receipt.values is not None:   # ADR-0153: the save's quest variables
        payload['vars'] = dict(zip(req.text.split(','), receipt.values))
    if req.op == WRITE:                       # what it wrote, our names and lines only
        payload['text'] = req.text
    if req.op in (SET_VAR, JOURNAL):
        payload['value'] = req.value
        if req.op == JOURNAL:
            payload['strref'] = req.strref
    _with_cause(payload, cause)
    with store.transaction():
        store.append_event(branch_id=branch_id, host_epoch=host_epoch, event_type=event_type,
                           category='CAMPAIGN_OBSERVATION', game_time=game_time, payload=payload,
                           evidence=evidence, idempotency_key=f'act|{req.action_id}|result')
    return state


def creature_counts(store: CampaignStore, branch_id: str) -> dict[str, tuple[str, int]]:
    """ADR-0140: per name of ours, the area and how many the game last said are there (after a
    SPAWN, a DESPAWN or ESCAPE, or a COUNT). An action without the game time cannot be placed on the
    timeline, so it does not count (lab, S1x)."""
    out: dict[str, tuple[str, int]] = {}
    for event in store.visible_events(branch_id, CONFIRMED):
        if event.game_time is None:
            continue
        p = event.payload
        if p.get('op') in REMOVALS:
            out[p['name']] = (p['area'], 0)
        elif p.get('op') in (SPAWN, COUNT, RUN, WHERE) and isinstance(p.get('observed'), int) \
                and p.get('name') not in READ_NAMES:      # ADR-0152: RUN and WHERE also count
            out[p['name']] = (p['area'], p['observed'])
    return out


def owned_creatures(store: CampaignStore, branch_id: str) -> dict[str, str]:
    """Our creatures this branch confirms as present: script name -> area."""
    return {name: area for name, (area, count) in creature_counts(store, branch_id).items()
            if count > 0}


def templates_path(build_fingerprint: str, base: Path = DEFAULT_TEMPLATE_DIR) -> Path:
    digest = build_fingerprint.split(':', 1)[-1][:16].lower()
    return Path(base) / f'install-{digest}' / 'templates.json'


def load_templates(build_fingerprint: str, base: Path = DEFAULT_TEMPLATE_DIR) -> dict[str, str]:
    """Our creature files deployed for this build: resref -> script name inside the file."""
    path = templates_path(build_fingerprint, base)
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    if doc.get('schema') != TEMPLATES_SCHEMA or doc.get('build_fingerprint') != build_fingerprint:
        return {}
    return {t['resref']: t['script_name'] for t in doc.get('templates', [])
            if _TEMPLATE.fullmatch(t.get('resref', '')) and _NAME.fullmatch(t.get('script_name', ''))}

# SPDX-License-Identifier: Apache-2.0
"""CR-2026-060: a creature script of ours (BCS), written by us, numbers from the build's own IDS.

The engine reads a compiled script (BCS) as plain text in blocks:

    SC  CR  CO <triggers> CO  RS RE<weight> <actions> RE RS  CR ...  SC

Each trigger is `TR\\n<id> <int1> <flags> <int2> <int3> "<s1>" "<s2>" <object>TR\\n` (flags 1 =
negated), each action `AC\\n<id><object><object><object><int1> <x> <y> <int2> <int3>"<s1>" "<s2>" AC\\n`
and each object `OB\\n<ea> <general> <race> <class> <specific> <gender> <alignment> <id1> .. <id5>
"<name>"OB\\n`. A variable's scope goes in front of its name in the string (`"LOCALSINFAI_AVISO"`).

Nothing of the game is kept here: the script is described by name (`See`, `[PC]`, `Player1`,
`GODHELM`) and every number is read from the build's IDS when the script is written, so the same
description fits any build that has those names. We never run WeiDU on the game for this (it
rewrites the game's dialogf.tlk on start, CR-2026-060, laboratório 2026-12-20).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

SIGNATURE = 'SC\n'
_LINE = re.compile(r'^\s*(0x[0-9A-Fa-f]+|-?\d+)\s+([A-Za-z_][A-Za-z0-9_#!-]*)')
_STRING = re.compile(r'[A-Za-z0-9_ #!.-]{0,32}')
MAX_OBJECT_IDS = 5


class BcsError(ValueError):
    pass


def parse_ids(text: str) -> dict[str, int]:
    """An IDS file: name -> number. For TRIGGER/ACTION the name is the function's, before `(`.
    The first line of a name wins (the game's own aliases come later)."""
    out: dict[str, int] = {}
    for line in text.splitlines():
        m = _LINE.match(line)
        if m:
            out.setdefault(m.group(2).upper(), int(m.group(1), 0))
    return out


@dataclass(frozen=True)
class Obj:
    """An object: `ea` (EA.IDS: PC, GOODCUTOFF...) or `ids` (OBJECT.IDS: Myself, Player1...)."""
    ea: str | None = None
    ids: tuple[str, ...] = ()
    name: str = ''


@dataclass(frozen=True)
class Trigger:
    name: str                                  # TRIGGER.IDS
    obj: Obj = field(default_factory=Obj)
    int1: int | tuple[str, str] = 0            # a number, or (IDS file, name): ('KIT', 'GODHELM')
    negate: bool = False
    s1: str = ''


@dataclass(frozen=True)
class Action:
    name: str                                  # ACTION.IDS
    obj: Obj = field(default_factory=Obj)      # the action's first object
    int1: int | tuple[str, str] = 0
    s1: str = ''


@dataclass(frozen=True)
class Block:
    triggers: tuple[Trigger, ...]
    actions: tuple[Action, ...]
    weight: int = 100


def scoped(name: str, scope: str) -> str:
    """A variable's string in the script: the scope first (`LOCALS`, `GLOBAL`), then the name."""
    if scope not in ('LOCALS', 'GLOBAL') or not re.fullmatch(r'[A-Z0-9_]{1,26}', name):
        raise BcsError(f'bad variable {name!r} in {scope!r}')
    return scope + name


class _Tables:
    def __init__(self, ids: dict[str, dict[str, int]]) -> None:
        self.ids = {k.upper(): v for k, v in ids.items()}

    def number(self, table: str, name: str) -> int:
        try:
            return self.ids[table][name.upper()]
        except KeyError:
            raise BcsError(f'{name!r} is not in {table}.IDS of this build') from None

    def value(self, raw: int | tuple[str, str]) -> int:
        if isinstance(raw, tuple):
            return self.number(raw[0], raw[1])
        if isinstance(raw, bool) or not isinstance(raw, int):
            raise BcsError(f'bad number {raw!r}')
        return raw


def _string(s: str) -> str:
    if not _STRING.fullmatch(s):
        raise BcsError(f'bad string {s!r}')
    return s


def _object(t: _Tables, o: Obj) -> str:
    if len(o.ids) > MAX_OBJECT_IDS:
        raise BcsError('an object has at most five identifiers')
    fields = [t.number('EA', o.ea) if o.ea else 0] + [0] * 6 \
        + [t.number('OBJECT', i) for i in o.ids] + [0] * (MAX_OBJECT_IDS - len(o.ids))
    return 'OB\n' + ' '.join(map(str, fields)) + f' "{_string(o.name)}"OB\n'


def encode(blocks: list[Block] | tuple[Block, ...], ids: dict[str, dict[str, int]]) -> bytes:
    """The BCS of `blocks`, numbers from `ids` (table name -> parse_ids of that IDS)."""
    t = _Tables(ids)
    if not blocks:
        raise BcsError('a script needs a block')
    out = [SIGNATURE]
    blank = _object(t, Obj())
    for b in blocks:
        if not b.triggers or not b.actions or not 1 <= b.weight <= 100:
            raise BcsError('a block needs triggers, actions and a weight of 1 to 100')
        out.append('CR\nCO\n')
        for tr in b.triggers:
            out.append(f'TR\n{t.number("TRIGGER", tr.name)} {t.value(tr.int1)} {int(tr.negate)} 0 0 '
                       f'"{_string(tr.s1)}" "" ' + _object(t, tr.obj) + 'TR\n')
        out.append(f'CO\nRS\nRE\n{b.weight}')
        for ac in b.actions:
            out.append(f'AC\n{t.number("ACTION", ac.name)}' + blank + _object(t, ac.obj) + blank
                       + f'{t.value(ac.int1)} 0 0 0 0"{_string(ac.s1)}" "" AC\n')
        out.append('RE\nRS\nCR\n')
    out.append(SIGNATURE)
    return ''.join(out).encode('ascii')


# --- CR-2026-060: the vigilant militia of Hluthvar (quest 3 of the maintainer's campaign) -------

WARN_MARK, WARN_TIMER = 'INFAI_AVISO', 'INFAI_AVISO_T'
PARTY = tuple(f'Player{n}' for n in range(1, 7))
SPARED_KITS = ('GODHELM', 'PL_HELM')           # Sacerdote de Helm, Paladino de Helm (C2)
SPARED_NAMES = ('Anomen',)                     # C2: the game's own Helmite without a kit
PC = Obj(ea='PC')
ME = Obj(ids=('Myself',))
NOT_IWD = Trigger('AreaType', int1=('AREATYPE', 'IWDAREA'), negate=True)   # as the game's INITDLG


def vigilant_blocks() -> list[Block]:
    """The vigilant's script (CR-2026-060 §1): hostile if attacked, as the game's INITDLG; then,
    for each member of the party, the warning when one who is not of Helm casts a priest spell in
    the guard's sight (an hour of the game between two warnings of the same guard); then the one
    approach (NumTimesTalkedTo 0), as INITDLG."""
    hostile = Block((NOT_IWD, Trigger('See', PC),
                     Trigger('AttackedBy', Obj(ea='GOODCUTOFF'), 0),
                     Trigger('Allegiance', ME, ('EA', 'NEUTRAL'))),
                    (Action('SmallWait', int1=5), Action('Enemy')))
    warnings = []
    for who in PARTY:
        p = Obj(ids=(who,))
        warnings.append(Block(
            (NOT_IWD, Trigger('SpellCastPriest', p, 0), Trigger('See', p))
            + tuple(Trigger('Kit', p, ('KIT', k), negate=True) for k in SPARED_KITS)
            + tuple(Trigger('Name', p, negate=True, s1=n) for n in SPARED_NAMES)
            + (Trigger('Allegiance', ME, ('EA', 'ENEMY'), negate=True),
               Trigger('GlobalTimerNotExpired', negate=True, s1=scoped(WARN_TIMER, 'LOCALS'))),
            (Action('SetGlobalTimer', int1=('GTIMES', 'ONE_HOUR'), s1=scoped(WARN_TIMER, 'LOCALS')),
             Action('SetGlobal', int1=1, s1=scoped(WARN_MARK, 'LOCALS')),
             Action('StartDialogueNoSet', p))))
    approach = Block((NOT_IWD, Trigger('See', PC),
                      Trigger('Allegiance', ME, ('EA', 'ENEMY'), negate=True),
                      Trigger('NumTimesTalkedTo', int1=0)),
                     (Action('Dialogue', PC),))
    return [hostile, *warnings, approach]


def initdlg_blocks() -> list[Block]:
    """The game's own INITDLG as we read it in the lab (2026-12-20): the first and the last block
    of the vigilant's script. Kept to prove the encoder against the game's file, byte for byte."""
    blocks = vigilant_blocks()
    return [blocks[0], blocks[-1]]

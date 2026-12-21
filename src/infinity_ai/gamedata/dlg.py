# SPDX-License-Identifier: Apache-2.0
"""ADR-0153: write (and read back) a DLG V1.0, the game's own dialogue, for our quests.

Layout (checked against the game's own BERNARD.DLG): a 0x34-byte header (signature, then the
count and offset of states, transitions, state triggers, transition triggers and actions, then
flags); 16-byte states (actor text strref, first transition, transition count, state trigger index
or -1); 32-byte transitions (flags, player text strref, journal strref, trigger index, action
index, next dialogue resref, next state); then 8-byte (offset, length) entries pointing at the
script texts, which the engine parses itself ("Global(...)" lines separated by CRLF).

Nothing free becomes script: the quest compiler only ever passes lines built from a closed set of
templates (`quests/dialogue.py`), and `build_dlg` refuses any line outside that set.
"""
from __future__ import annotations

import re
import struct
from dataclasses import dataclass

SIGNATURE = b'DLG V1.0'
HEADER_SIZE, STATE_SIZE, TRANS_SIZE = 0x34, 16, 32
HAS_TEXT, HAS_TRIGGER, HAS_ACTION, TERMINATES, HAS_JOURNAL = 0x1, 0x2, 0x4, 0x8, 0x10
QUEST_OPEN, QUEST_DONE = 0x40, 0x100            # the journal entry's section

# the only script lines a dialogue of ours may carry (ADR-0153: a closed set, like the gateway)
_VAR = r'"INFAI_[A-Z0-9_]{1,26}"'
_ALLOWED = (
    re.compile(rf'Global\({_VAR},"GLOBAL",\d\)'),
    re.compile(rf'!Global\({_VAR},"GLOBAL",\d\)'),
    re.compile(rf'SetGlobal\({_VAR},"GLOBAL",\d\)'),
    re.compile(r'GiveGoldForce\(\d{1,5}\)'),
    re.compile(r'AddexperienceParty\(\d{1,5}\)'),
    # CR-2026-051: the speaker turns hostile on the reply that reaches its quest's hostile point.
    # Our DLG files belong only to our creatures (IA*), so Enemy() acts on one of ours, never on
    # anyone the game placed; the service's SET_HOSTILE still follows and confirms it.
    re.compile(r'Enemy\(\)'),
    # CR-2026-055: a root node may ask whether one of ours is in the area (a trigger, read only)
    re.compile(rf'!?Exists\({_VAR}\)'),
    # CR-2026-060: the speaker's own warning mark, set by its script (ours); a root reads it and
    # the warning's replies clear it. Only this one name and only in the speaker's LOCALS.
    re.compile(r'Global\("INFAI_AVISO","LOCALS",[01]\)'),
    re.compile(r'SetGlobal\("INFAI_AVISO","LOCALS",0\)'),
)


class DlgError(ValueError):
    pass


@dataclass(frozen=True)
class Reply:
    text: int = -1                 # player's line (strref), -1 for a silent continue
    journal: int = -1              # a journal entry (strref)
    journal_done: bool = False     # in the finished quests
    trigger: tuple[str, ...] = ()
    action: tuple[str, ...] = ()
    to: int | None = None          # next state; None ends the dialogue


@dataclass(frozen=True)
class State:
    text: int                      # the NPC's line (strref)
    replies: tuple[Reply, ...]
    trigger: tuple[str, ...] = ()  # only root states (where a conversation may start)


def _check(lines: tuple[str, ...]) -> None:
    for line in lines:
        if not any(p.fullmatch(line) for p in _ALLOWED):
            raise DlgError(f'script line outside the closed set: {line!r}')


def build_dlg(states: list[State], resref: str) -> bytes:
    """The DLG bytes. `resref`: the file's own name (a reply that goes on names it)."""
    if not re.fullmatch(r'[A-Z0-9_]{1,8}', resref):
        raise DlgError('bad resref')
    st_trig, tr_trig, actions, trans = [], [], [], []
    state_rows = []
    for s in states:
        _check(s.trigger)
        first = len(trans)
        trig = -1
        if s.trigger:
            trig = len(st_trig)
            st_trig.append('\r\n'.join(s.trigger))
        for r in s.replies:
            _check(r.trigger)
            _check(r.action)
            flags, ti, ai = 0, 0, 0
            if r.text >= 0:
                flags |= HAS_TEXT
            if r.trigger:
                flags |= HAS_TRIGGER
                ti = len(tr_trig)
                tr_trig.append('\r\n'.join(r.trigger))
            if r.action:
                flags |= HAS_ACTION
                ai = len(actions)
                actions.append('\r\n'.join(r.action) + '\r\n')
            if r.journal >= 0:
                flags |= HAS_JOURNAL | (QUEST_DONE if r.journal_done else QUEST_OPEN)
            if r.to is None:
                flags |= TERMINATES
            elif not 0 <= r.to < len(states):
                raise DlgError(f'reply goes to a state that does not exist: {r.to}')
            trans.append((flags, max(r.text, 0) if r.text >= 0 else 0xFFFFFFFF,
                          r.journal if r.journal >= 0 else 0xFFFFFFFF, ti, ai,
                          b'' if r.to is None else resref.encode('ascii'),
                          0 if r.to is None else r.to))
        if not s.replies:
            raise DlgError('a state without replies would never end')
        state_rows.append((s.text, first, len(s.replies), trig))
    off_states = HEADER_SIZE
    off_trans = off_states + STATE_SIZE * len(state_rows)
    off_st = off_trans + TRANS_SIZE * len(trans)
    off_tt = off_st + 8 * len(st_trig)
    off_act = off_tt + 8 * len(tr_trig)
    text_at = off_act + 8 * len(actions)
    blob = bytearray()
    tables = bytearray()
    for group in (st_trig, tr_trig, actions):
        for t in group:
            raw = t.encode('ascii')
            tables += struct.pack('<II', text_at + len(blob), len(raw))
            blob += raw
    head = SIGNATURE + struct.pack('<IIIIIIIIIII', len(state_rows), off_states, len(trans),
                                   off_trans, off_st, len(st_trig), off_tt, len(tr_trig),
                                   off_act, len(actions), 0)
    body = b''.join(struct.pack('<IIIi', *row) for row in state_rows)
    body += b''.join(struct.pack('<IIIii8sI', f, t, j, ti, ai, ref.ljust(8, b'\0'), to)
                     for f, t, j, ti, ai, ref, to in trans)
    return head + body + bytes(tables) + bytes(blob)


def read_dlg(data: bytes) -> list[dict]:
    """The states back, for tests and checks: text, trigger and replies (decoded)."""
    if data[:8] != SIGNATURE:
        raise DlgError('not a DLG V1.0')
    ns, os_, nt, ot, ost, nst, ott, ntt, oa, na = struct.unpack_from('<IIIIIIIIII', data, 8)

    def texts(off: int, n: int) -> list[str]:
        out = []
        for i in range(n):
            start, length = struct.unpack_from('<II', data, off + 8 * i)
            out.append(data[start:start + length].decode('ascii'))
        return out
    st_t, tr_t, act = texts(ost, nst), texts(ott, ntt), texts(oa, na)
    out = []
    for i in range(ns):
        text, first, n, trig = struct.unpack_from('<IIIi', data, os_ + STATE_SIZE * i)
        replies = []
        for k in range(first, first + n):
            f, t, j, ti, ai, ref, to = struct.unpack_from('<IIIii8sI', data, ot + TRANS_SIZE * k)
            replies.append({'flags': f, 'text': t if f & HAS_TEXT else None,
                            'journal': j if f & HAS_JOURNAL else None,
                            'trigger': tr_t[ti] if f & HAS_TRIGGER else None,
                            'action': act[ai] if f & HAS_ACTION else None,
                            'to': None if f & TERMINATES else to})
        out.append({'text': text, 'trigger': st_t[trig] if trig >= 0 else None,
                    'replies': replies})
    return out

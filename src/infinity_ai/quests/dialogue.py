# SPDX-License-Identifier: Apache-2.0
"""ADR-0153: a quest's conversations as the game's own dialogue (left click), from the quest file.

The quest file (`narrative-quest.v1` with a `dialogue` block) gives, per person, a small tree:

    "dialogue": {"var": "REFENS",
                 "npc:infai_doran": [
                    {"id": "oferta", "when": {"state": "NEW"}, "say": "...",
                     "replies": [{"text": "Aceito.", "effect": "accept"}, {"text": "...", "to": "x"}]},
                    {"id": "x", "say": "...", "replies": [{"text": "...", "effect": "accept"}]}]}

Root nodes (with `when`) are where a conversation may start; inner nodes are reached by `to`. The
quest's state lives in the save, in variables of ours only: `INFAI_Q_<var>` (0 new, 1 accepted,
2 resolved, 3 failed) and `INFAI_S_<var>_<n>` (step n done). A reply's `effect` is one of
`accept`, `step:<step_id>` or `resolve`; it sets the variables, adds the journal entry (accept,
the step's, the turn-in's) and, on resolve, pays the reward, all from fixed templates.

CR-2026-060: a root of the scenery (`"scenery": true`, state NEW) talks while the quest is still
closed (it does not ask for the quests it requires); a root with `"warned": true` opens only when
the speaker's own script has just marked a warning (`INFAI_AVISO` of the speaker, LOCALS), and
its replies clear the mark. In a tree with such a root, every other root asks the mark is clear.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..gamedata.dlg import Reply, State

NEW, ACCEPTED, RESOLVED, FAILED = 'NEW', 'ACCEPTED', 'RESOLVED', 'FAILED'
STATE_VALUE = {NEW: 0, ACCEPTED: 1, RESOLVED: 2, FAILED: 3}
MAX_LINE = 400
_VAR = re.compile(r'[A-Z0-9]{1,12}')
_ID = re.compile(r'[a-z0-9][a-z0-9-]{0,31}')
_NPC = re.compile(r'npc:[a-z0-9_#*-]{1,40}')
_NAME = re.compile(r'INFAI_[A-Z0-9_]{1,26}')
WARNED_VAR = 'INFAI_AVISO'             # CR-2026-060: the speaker's own mark (LOCALS)


class DialogueError(ValueError):
    pass


@dataclass(frozen=True)
class When:
    state: str
    done: tuple[str, ...] = ()
    open: tuple[str, ...] = ()
    # CR-2026-055 (laboratorio 2026-12-15): one of the quest's presences in the area or not, by
    # its script name (the game's own Exists()): the sentinel says the captain is out only when he is
    here: tuple[str, ...] = ()
    away: tuple[str, ...] = ()
    scenery: bool = False                    # CR-2026-060: talks while the quest is closed
    warned: bool = False                     # CR-2026-060: only right after the speaker's warning


@dataclass(frozen=True)
class Answer:
    text: str | None
    to: str | None
    effect: str | None


@dataclass(frozen=True)
class Node:
    node_id: str
    say: str
    replies: tuple[Answer, ...]
    when: When | None = None


@dataclass(frozen=True)
class Dialogue:
    var: str
    trees: dict[str, tuple[Node, ...]]       # npc_id -> nodes (roots first, in the file's order)


def quest_var(code: str) -> str:
    return f'INFAI_Q_{code}'


def step_var(code: str, index: int) -> str:
    return f'INFAI_S_{code}_{index}'


def _text(raw: object) -> str:
    if not isinstance(raw, str) or not 0 < len(raw.strip()) <= MAX_LINE:
        raise DialogueError(f'text missing or longer than {MAX_LINE}: {raw!r}')
    return raw.strip()


def parse_dialogue(raw: object, step_ids: list[str],
                   names: frozenset[str] | set[str] | None = None) -> Dialogue | None:
    """The quest's `dialogue` block, strictly; None when absent. DialogueError names the problem.
    `names`: the script names of the quest's presences, the only ones `here`/`away` may name."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or not isinstance(raw.get('var'), str) \
            or not _VAR.fullmatch(raw['var']):
        raise DialogueError('`dialogue.var` is A-Z/0-9, up to 12')
    trees: dict[str, tuple[Node, ...]] = {}
    for npc, nodes in raw.items():
        if npc == 'var':
            continue
        if not _NPC.fullmatch(npc) or not isinstance(nodes, list) or not nodes:
            raise DialogueError(f'bad person or tree: {npc!r}')
        parsed: list[Node] = []
        for n in nodes:
            if not isinstance(n, dict) or not isinstance(n.get('id'), str) \
                    or not _ID.fullmatch(n['id']) or not set(n) <= {'id', 'when', 'say', 'replies'}:
                raise DialogueError(f'{npc}: bad node {n!r}')
            when = None
            if 'when' in n:
                w = n['when']
                if not isinstance(w, dict) or w.get('state') not in STATE_VALUE \
                        or not set(w) <= {'state', 'done', 'open', 'here', 'away', 'scenery',
                                          'warned'}:
                    raise DialogueError(f'{npc}/{n["id"]}: `when` needs a state')
                scenery, warned = w.get('scenery', False), w.get('warned', False)
                if not isinstance(scenery, bool) or not isinstance(warned, bool) \
                        or (scenery and w['state'] != NEW):
                    raise DialogueError(f'{npc}/{n["id"]}: `scenery` and `warned` are true or '
                                        'false, and the scenery talks only while the quest is NEW')
                done, opened = tuple(w.get('done', ())), tuple(w.get('open', ()))
                if any(s not in step_ids for s in done + opened):
                    raise DialogueError(f'{npc}/{n["id"]}: `when` names a step that does not exist')
                here, away = w.get('here', []), w.get('away', [])
                if not isinstance(here, list) or not isinstance(away, list) or any(
                        not isinstance(x, str) or not _NAME.fullmatch(x)
                        or (names is not None and x not in names) for x in here + away) \
                        or set(here) & set(away):
                    raise DialogueError(f'{npc}/{n["id"]}: `here`/`away` name presences of the '
                                        'quest (INFAI_...), never the same in both')
                when = When(w['state'], done, opened, tuple(here), tuple(away), scenery, warned)
            replies = n.get('replies')
            if not isinstance(replies, list) or not replies:
                raise DialogueError(f'{npc}/{n["id"]}: a node needs replies')
            answers = []
            for r in replies:
                if not isinstance(r, dict) or not set(r) <= {'text', 'to', 'effect'}:
                    raise DialogueError(f'{npc}/{n["id"]}: bad reply {r!r}')
                effect = r.get('effect')
                if effect is not None and effect not in ('accept', 'resolve') and not (
                        isinstance(effect, str) and effect.startswith('step:')
                        and effect[5:] in step_ids):
                    raise DialogueError(f'{npc}/{n["id"]}: unknown effect {effect!r}')
                answers.append(Answer(_text(r['text']) if 'text' in r else None,
                                      r.get('to'), effect))
            parsed.append(Node(n['id'], _text(n.get('say')), tuple(answers), when))
        ids = [n.node_id for n in parsed]
        if len(set(ids)) != len(ids):
            raise DialogueError(f'{npc}: repeated node id')
        for n in parsed:
            for a in n.replies:
                if a.to is not None and a.to not in ids:
                    raise DialogueError(f'{npc}/{n.node_id}: reply goes to {a.to!r}, not a node')
        roots = [n for n in parsed if n.when is not None]
        if not roots:
            raise DialogueError(f'{npc}: no node where a conversation starts (`when`)')
        for i, a in enumerate(roots):          # the engine's order of checking is not ours to
            for b in roots[i + 1:]:            # rely on: two roots can never both be true
                if not _exclusive(a.when, b.when):
                    raise DialogueError(f'{npc}: {a.node_id} and {b.node_id} can both start '
                                        'the conversation; make their `when` exclusive')
        trees[npc] = tuple(parsed)
    if not trees:
        raise DialogueError('the dialogue has no person')
    return Dialogue(raw['var'], trees)


def _exclusive(a: When, b: When) -> bool:
    return a.state != b.state or a.warned != b.warned or bool(set(a.done) & set(b.open)) \
        or bool(set(a.open) & set(b.done)) or bool(set(a.here) & set(b.away)) \
        or bool(set(a.away) & set(b.here))


def texts(d: Dialogue, journals: dict[str, str]) -> list[str]:
    """Every line the dialogue needs in dialog.tlk (the NPC's, the player's, the journal's)."""
    out: list[str] = []
    for nodes in d.trees.values():
        for n in nodes:
            out.append(n.say)
            out += [a.text for a in n.replies if a.text]
            out += [journals[a.effect] for a in n.replies if a.effect in journals]
    return list(dict.fromkeys(out))


JOURNAL_RESREF = 'INFAIJRL'


def journal_table(quests: list[tuple[int, list[int]]]) -> str:
    """`override/INFAIJRL.lua`: our quests for the journal's Quests tab, numbers only (the title's
    strref and the strrefs of its journal lines, all ours, in dialog.tlk). The module adds them
    after the game's own when the game builds that tab's table."""
    rows = []
    for title, entries in quests:
        if not all(isinstance(n, int) and not isinstance(n, bool) and n >= 0
                   for n in (title, *entries)):
            raise DialogueError('the quest table takes strrefs only')
        rows.append(f'{{title = {title}, entries = {{{", ".join(map(str, entries))}}}}}')
    return 'INFAI_JOURNAL_Quests = {' + ', '.join(rows) + '}\n'


def compile_tree(d: Dialogue, npc_id: str, steps: list[str], strref: dict[str, int],
                 journals: dict[str, str], reward: tuple[int, int], *,
                 hostile_at: str | None = None, requires: tuple[str, ...] = ()) -> list[State]:
    """The person's states for build_dlg. `steps`: the quest's step ids in order (their index
    names the variable); `journals`: effect -> journal line; `reward`: (gold, xp) on resolve.
    CR-2026-051: `hostile_at`, the step from which the speaker's own presence fights
    (`hostile_from`): the reply reaching it also turns the speaker hostile (Enemy()) at once,
    instead of waiting for the service's next cycle.
    CR-2026-057: `requires`, the dialogue variables of the quests this one comes after: every
    root also asks that each of them is resolved (`Global("INFAI_Q_<var>","GLOBAL",2)`).
    CR-2026-060: a root of the scenery does not ask for them; a `warned` root asks for the
    speaker's mark and its replies clear it, and the tree's other roots ask the mark is clear."""
    nodes = d.trees[npc_id]
    index = {n.node_id: i for i, n in enumerate(nodes)}
    q = quest_var(d.var)
    marks = any(n.when is not None and n.when.warned for n in nodes)

    def var_of(step_id: str) -> str:
        return step_var(d.var, steps.index(step_id))

    states = []
    for n in nodes:
        trigger: tuple[str, ...] = ()
        if n.when is not None:
            trigger = (f'Global("{q}","GLOBAL",{STATE_VALUE[n.when.state]})',) \
                + tuple(f'Global("{var_of(s)}","GLOBAL",1)' for s in n.when.done) \
                + tuple(f'Global("{var_of(s)}","GLOBAL",0)' for s in n.when.open) \
                + tuple(f'Exists("{x}")' for x in n.when.here) \
                + tuple(f'!Exists("{x}")' for x in n.when.away) \
                + tuple(f'Global("{quest_var(v)}","GLOBAL",{STATE_VALUE[RESOLVED]})'
                        for v in (() if n.when.scenery else requires)) \
                + ((f'Global("{WARNED_VAR}","LOCALS",{int(n.when.warned)})',) if marks else ())
        clear = (f'SetGlobal("{WARNED_VAR}","LOCALS",0)',) \
            if n.when is not None and n.when.warned else ()
        replies = []
        for a in n.replies:
            action: tuple[str, ...] = ()
            journal, done = -1, False
            if a.effect == 'accept':
                action = (f'SetGlobal("{q}","GLOBAL",1)',)
            elif a.effect == 'resolve':
                action = (f'SetGlobal("{q}","GLOBAL",2)',)
                if reward[0]:
                    action += (f'GiveGoldForce({reward[0]})',)
                if reward[1]:
                    action += (f'AddexperienceParty({reward[1]})',)
                done = True
            elif a.effect and a.effect.startswith('step:'):
                action = (f'SetGlobal("{var_of(a.effect[5:])}","GLOBAL",1)',)
                if hostile_at is not None and a.effect[5:] == hostile_at:
                    action += ('Enemy()',)
            action = clear + action
            if a.effect in journals:
                journal = strref[journals[a.effect]]
            replies.append(Reply(strref[a.text] if a.text else -1, journal, done, (), action,
                                 index[a.to] if a.to else None))
        states.append(State(strref[n.say], tuple(replies), trigger))
    return states


def merge_trees(parts: list[tuple[str, str, tuple[str, ...], list[State]]]) -> list[State]:
    """CR-2026-057: one creature's states from several quests, in one DLG. `parts`: (quest_id, the
    quest's dialogue var, the quest ids it requires, its states). The quests that come later in
    the chain go first, and a root of an earlier quest that only waits for its own end (state
    RESOLVED) is closed while a later quest of the same creature has a root for its current state:
    the roots never overlap, whatever order the engine reads them in. Each part keeps its own
    variables; the `to` of every reply moves with its part."""
    ids = {qid for qid, *_ in parts}
    req = {qid: set(r) & ids for qid, _, r, _ in parts}

    def depth(qid: str, seen: frozenset = frozenset()) -> int:
        return 0 if qid in seen else max((1 + depth(r, seen | {qid}) for r in req[qid]), default=0)
    ordered = sorted(parts, key=lambda t: (-depth(t[0]), t[0]))
    resolved_root = f',"GLOBAL",{STATE_VALUE[RESOLVED]})'
    out: list[State] = []
    for qid, var, _, states in ordered:
        later = [(v, st) for q, v, r, st in ordered if qid in set(r)]
        guards: list[str] = []
        for v, st in later:                  # the later quest's states that have a root here
            values = sorted({int(t[0].rsplit(',', 1)[1].rstrip(')')) for t in
                             (x.trigger for x in st) if t and t[0].startswith(f'Global("{quest_var(v)}"')})
            guards += [f'!Global("{quest_var(v)}","GLOBAL",{n})' for n in values]
        base = len(out)
        for state in states:
            trigger = state.trigger
            if guards and trigger and trigger[0] == f'Global("{quest_var(var)}"{resolved_root}':
                trigger = trigger + tuple(guards)
            replies = tuple(Reply(a.text, a.journal, a.journal_done, a.trigger, a.action,
                                  None if a.to is None else a.to + base) for a in state.replies)
            out.append(State(state.text, replies, trigger))
    return out

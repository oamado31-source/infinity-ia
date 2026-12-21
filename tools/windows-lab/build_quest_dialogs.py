# SPDX-License-Identifier: Apache-2.0
"""ADR-0153 lab tool: a quest's conversations as the game's own dialogue (game closed).

From the quest file's `dialogue` block: the lines go to the lab's dialog.tlk (as CR-2026-039,
original copied once, checked byte for byte), one DLG per person goes to the override (named as
the person's creature file of ours, `IA*`), and that creature's dialogue field points at it. The
strrefs go to a local registry (~/.infinity-ai/quests/dialogs/<quest_id>.json) that the dialogue
service reads to write the game's journal for the steps the code does. The quest's title and journal
lines also go to override/INFAIJRL.lua (every quest in the registry), from which our module puts
them in the journal's Quests tab. Without --apply it only
compiles and checks. Run it again after build_templates.py (which clears the dialogue field), and
pin a new manifest after it.

  python tools/windows-lab/build_quest_dialogs.py --quest ~/.infinity-ai/quests/local/x.pt_BR.json
  python tools/windows-lab/build_quest_dialogs.py --quest ... --apply
  # CR-2026-057: the quests of one chain together; a creature's conversations become one DLG
  python tools/windows-lab/build_quest_dialogs.py --quest q1.json --quest q2.json --apply
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.gamedata.dlg import build_dlg  # noqa: E402
from infinity_ai.gamedata.formats import CRE_DIALOG_OFFSET  # noqa: E402
from infinity_ai.quests.dialogue import (  # noqa: E402
    JOURNAL_RESREF, compile_tree, journal_table, merge_trees, texts)
from infinity_ai.quests.narrative import TALK, parse_quest  # noqa: E402
from infinity_ai.bridge.manifest import build_fingerprint  # noqa: E402
from lab_ssh import SshByteSource, live_manifest, put_override_file, ssh_from_env  # noqa: E402
from rebind_caches import rebind  # noqa: E402
from tlk_names import REGISTRY, append_texts  # noqa: E402

OUT = Path.home() / '.infinity-ai' / 'quests' / 'dialogs'


def journals_of(quest) -> dict[str, str]:
    """effect -> the journal line it adds (accept, a talk step, the turn-in)."""
    out = {'accept': quest.accept_journal, 'resolve': quest.turn_in_journal}
    out.update({f'step:{s.step_id}': s.journal for s in quest.steps if s.kind == TALK})
    return out


def journal_lines(quest) -> list[str]:
    """Every journal line of the quest (accept, steps, failure, turn-in), for the Quests tab."""
    out = [quest.accept_journal] + [s.journal for s in quest.steps]
    out += [quest.fail_journal] if quest.fail_journal else []
    return list(dict.fromkeys(t for t in out + [quest.turn_in_journal] if t))


def lines_of(quest) -> list[str]:
    """Every line the quest needs in dialog.tlk: the dialogues', the journal lines the code
    writes (arrivals, the deck, defeats, the failure) and the quest's title (the Quests tab)."""
    out = texts(quest.dialogue, journals_of(quest)) + journal_lines(quest) + [quest.title]
    return list(dict.fromkeys(out))


def quest_tab(folder: Path) -> str:
    """INFAIJRL.lua from every quest in the registry folder."""
    rows = []
    for f in sorted(folder.glob('*.json')):
        reg = json.loads(f.read_text(encoding='utf-8'))
        if 'title' in reg and 'journal' in reg:
            rows.append((reg['title'], reg['journal']))
    return journal_table(rows)


def creature_of(quest, npc_id: str, others: dict | None = None) -> str:
    """The person's creature file of ours: the presence named after it, in the quest or, CR-2026-057,
    in a quest it requires (the same person, who stayed)."""
    want = 'INFAI_' + npc_id.split('infai_', 1)[-1].upper()
    for q in [quest] + [(others or {}).get(r) for r in quest.requires]:
        for p in (q.presence if q is not None else ()):
            if p.name == want:
                return p.cre
    raise SystemExit(f'recusado: {npc_id} nao e presenca da quest (nenhuma criatura {want})')


def compiled(quests: list, refs: dict[str, int]) -> dict[str, list]:
    """CR-2026-057: creature -> its states from every quest given, merged into one DLG."""
    by_id = {q.quest_id: q for q in quests}
    parts: dict[str, list] = {}
    for quest in quests:
        steps = [s.step_id for s in quest.steps]
        reqs = tuple(by_id[r].dialogue.var for r in quest.requires
                     if r in by_id and by_id[r].dialogue is not None)
        for npc in quest.dialogue.trees:
            cre = creature_of(quest, npc, by_id)
            # CR-2026-051: a speaker whose own presence (one copy, the same file) turns hostile
            hostile = next((p.hostile_from for p in quest.presence
                            if p.cre.upper() == cre.upper() and p.copies == 1), None)
            states = compile_tree(quest.dialogue, npc, steps, refs, journals_of(quest),
                                  (quest.reward_gold, quest.reward_xp), hostile_at=hostile,
                                  requires=reqs)
            parts.setdefault(cre, []).append(
                (quest.quest_id, quest.dialogue.var, quest.requires, states))
    return {cre: merge_trees(p) for cre, p in parts.items()}


def others_on(creatures: set[str], given: set[str]) -> dict[str, str]:
    """Creatures of these quests whose DLG another installed quest (in the registry, not given now)
    also writes: installing without it would wipe that quest's conversations (CR-2026-057)."""
    out: dict[str, str] = {}
    for f in sorted(OUT.glob('*.json')) if OUT.exists() else ():
        reg = json.loads(f.read_text(encoding='utf-8'))
        if reg.get('quest_id') in given:
            continue
        for cre in (reg.get('dialogues') or {}).values():
            if cre in creatures:
                out[cre] = reg.get('quest_id')
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--quest', required=True, type=Path, action='append',
                    help='a quest file; repeat it for the quests of one chain (CR-2026-057)')
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--apply', action='store_true', help='install in the lab (game closed)')
    args = ap.parse_args()
    quests = []
    for path in args.quest:
        quest = parse_quest(json.loads(path.read_text(encoding='utf-8')))
        if quest is None or quest.dialogue is None:
            print(f'recusado: {path} nao carrega ou nao tem `dialogue` (rode check_quest.py)')
            return 2
        quests.append(quest)
    given = {q.quest_id for q in quests}
    if len(given) != len(quests) or len({q.dialogue.var for q in quests}) != len(quests):
        print('recusado: a mesma quest, ou a mesma `var` de dialogo, aparece duas vezes')
        return 2
    lines = list(dict.fromkeys(t for q in quests for t in lines_of(q)))
    trees = {q.quest_id: {npc: creature_of(q, npc, {x.quest_id: x for x in quests})
                          for npc in q.dialogue.trees} for q in quests}
    clash = others_on({c for t in trees.values() for c in t.values()}, given)
    if clash:
        print('recusado: ' + '; '.join(f'{c}.DLG tambem e da quest {q}' for c, q in clash.items())
              + ': passe as quests da mesma cadeia juntas (--quest repetido)')
        return 2
    if not args.apply:                        # compile with stand-in numbers: the shape is checked
        fake = {t: i for i, t in enumerate(lines)}
        for cre, states in compiled(quests, fake).items():
            build_dlg(states, cre)
            print(f'{cre}.DLG, {len(states)} estados')
        print(f'{len(lines)} frases para o dialog.tlk; use --apply com o jogo fechado')
        return 0
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    before = build_fingerprint(live_manifest(ssh, args.game_root))
    reg = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
    new, refs = append_texts(ssh, args.game_root, 'pt_BR', lines, reg)
    if new is None:
        print('ATENCAO: o dialog.tlk ou o dialogf.tlk gravado nao confere; rode tlk_names.py --revert')
        return 1
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + '\n')
    source = SshByteSource(ssh, args.game_root)
    for cre, states in compiled(quests, refs).items():
        put_override_file(ssh, args.game_root, f'{cre}.DLG', build_dlg(states, cre))
        path = f'override/{cre}.CRE'
        data = bytearray(source.read(path, 0, source.size(path)))
        data[CRE_DIALOG_OFFSET:CRE_DIALOG_OFFSET + 8] = cre.encode('ascii').ljust(8, b'\0')
        put_override_file(ssh, args.game_root, f'{cre}.CRE', bytes(data))
        back = source.read(path, CRE_DIALOG_OFFSET, 8)
        if back.rstrip(b'\0').decode('ascii') != cre:
            print(f'ATENCAO: {cre}.CRE nao aponta para o dialogo')
            return 1
        print(f'instalado: {cre}.DLG ({len(states)} estados) e {cre}.CRE aponta para ele')
    OUT.mkdir(parents=True, exist_ok=True)
    for quest in quests:
        mine = lines_of(quest)
        (OUT / f'{quest.quest_id}.json').write_text(json.dumps(
            {'quest_id': quest.quest_id, 'strrefs': {t: refs[t] for t in mine},
             'title': refs[quest.title], 'journal': [refs[t] for t in journal_lines(quest)],
             'dialogues': trees[quest.quest_id], 'policy': 'adr-0153'},
            ensure_ascii=False, indent=2) + '\n')
    put_override_file(ssh, args.game_root, f'{JOURNAL_RESREF}.lua', quest_tab(OUT).encode('ascii'))
    print(f'aba Missoes: {JOURNAL_RESREF}.lua')
    after = build_fingerprint(live_manifest(ssh, args.game_root))
    if after != before:                       # the tlk is a game file: carry the local caches
        print(f'impressao da instalacao: {before[:19]}... -> {after[:19]}...; caches: '
              f'{rebind(before, after) or "nada"}')
    print(f'{len(lines)} frases no dialog.tlk; registro: {OUT}')
    print('fixe um manifesto novo antes de reabrir o jogo')
    return 0


if __name__ == '__main__':
    sys.exit(main())

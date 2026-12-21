# SPDX-License-Identifier: Apache-2.0
"""ADR-0160 lab tool: a quest's items of ours (a letter, a holy symbol) in the lab (game closed).

From the quest file's `items` block: each item's texts go to the lab's dialog.tlk (as the quest's
lines, ADR-0153), and our ITM, copied from the mould of the game named in `like` (its icons and
its type, with our texts and nothing that acts), goes to the override. The bytes come from a game
file: they go only to the VM and to a local registry (~/.infinity-ai/quests/items/<quest_id>.json),
never to the repository (CR-2026-030). Then a creature carries it: build_templates.py --carry.
Without --apply it only builds and checks.

  python tools/windows-lab/build_quest_items.py --quest ~/.infinity-ai/quests/local/x.pt_BR.json
  python tools/windows-lab/build_quest_items.py --quest ... --apply
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.actions.gateway import ActionError  # noqa: E402
from infinity_ai.actions.items import build_item, item_texts, parse_items  # noqa: E402
from infinity_ai.bridge.manifest import build_fingerprint  # noqa: E402
from infinity_ai.gamedata.formats import ITM_TYPE  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources  # noqa: E402
from lab_ssh import SshByteSource, live_manifest, put_override_file, ssh_from_env  # noqa: E402
from migrate_save_worldmap import game_running  # noqa: E402
from rebind_caches import rebind  # noqa: E402
from tlk_names import REGISTRY, append_texts  # noqa: E402

OUT = Path.home() / '.infinity-ai' / 'quests' / 'items'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--quest', required=True, type=Path)
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--apply', action='store_true', help='install in the lab (game closed)')
    args = ap.parse_args()
    doc = json.loads(args.quest.read_text(encoding='utf-8'))
    quest_id = doc.get('quest_id') if isinstance(doc, dict) else None
    try:
        items = parse_items(doc.get('items') if isinstance(doc, dict) else None)
    except ActionError as exc:
        print(f'recusado: {exc.code}')
        return 2
    if not items or not isinstance(quest_id, str):
        print('recusado: a quest nao tem `quest_id` ou `items`')
        return 2
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    source = SshByteSource(ssh, args.game_root)
    res = _Resources(source)
    moulds = {}
    for item in items:
        mould = res.get(item.like, ITM_TYPE, 'itm')
        if mould is None:
            print(f'recusado: o molde {item.like!r} de {item.resref} nao existe nesta build')
            return 2
        if res.key.find(item.resref, ITM_TYPE) is not None:
            print(f'recusado: {item.resref} ja e um item do jogo')
            return 2
        moulds[item.resref] = mould
    texts = item_texts(items)
    if not args.apply:                        # build with stand-in numbers: the shape is checked
        fake = {t: i for i, t in enumerate(texts)}
        try:
            for item in items:
                build_item(moulds[item.resref], item, fake)
                print(f'{item.resref}: {item.name!r}, molde {item.like}')
        except ActionError as exc:
            print(f'recusado: {exc.code}')
            return 2
        print(f'{len(texts)} frases para o dialog.tlk; use --apply com o jogo fechado')
        return 0
    if game_running(ssh):
        print('feche o jogo antes: o motor so acha arquivos do override presentes na abertura')
        return 2
    before = build_fingerprint(live_manifest(ssh, args.game_root))
    reg = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
    new, refs = append_texts(ssh, args.game_root, 'pt_BR', texts, reg)
    if new is None:
        print('ATENCAO: o dialog.tlk ou o dialogf.tlk gravado nao confere; rode tlk_names.py --revert')
        return 1
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + '\n')
    for item in items:
        data = build_item(moulds[item.resref], item, refs)
        put_override_file(ssh, args.game_root, f'{item.resref}.ITM', data)
        path = f'override/{item.resref}.ITM'
        if source.read(path, 0, source.size(path)) != data:
            print(f'ATENCAO: {item.resref}.ITM gravado nao confere')
            return 1
        print(f'instalado: {item.resref}.ITM ({item.name!r}, molde {item.like})')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{quest_id}.json').write_text(json.dumps(
        {'quest_id': quest_id, 'policy': 'adr-0160',
         'items': {i.resref: {'like': i.like, 'name': refs[i.name]} for i in items}},
        ensure_ascii=False, indent=2) + '\n')
    after = build_fingerprint(live_manifest(ssh, args.game_root))
    if after != before:                       # the tlk is a game file: carry the local caches
        print(f'impressao da instalacao: {before[:19]}... -> {after[:19]}...; caches: '
              f'{rebind(before, after) or "nada"}')
    print('agora a criatura que carrega: build_templates.py ... --carry <IA...>; '
          'fixe um manifesto novo antes de reabrir o jogo')
    return 0


if __name__ == '__main__':
    sys.exit(main())

# SPDX-License-Identifier: Apache-2.0
"""CR-2026-060 lab tool: a creature script of ours (BCS) in the lab's override (game closed).

The script is described in src/infinity_ai/gamedata/bcs.py by name only; its numbers are read from
this build's own IDS (TRIGGER, ACTION, OBJECT, EA, KIT, AREATYPE, GTIMES) when it is written, so
nothing of the game goes into the repository (CR-2026-030). The encoder is first proved against
the game's own INITDLG.BCS, byte for byte: a build that writes it differently refuses. Then a
creature uses it: the sheet's `scripts.override` names it (build_templates.py checks it exists).
Without --apply it only builds and checks. No WeiDU: it rewrites the game's dialogf.tlk on start.

  python tools/windows-lab/build_quest_script.py --script vigilante --as IAHLVIGI
  python tools/windows-lab/build_quest_script.py --script vigilante --as IAHLVIGI --apply
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.gamedata import bcs  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources  # noqa: E402
from lab_ssh import SshByteSource, put_override_file, ssh_from_env  # noqa: E402
from migrate_save_worldmap import game_running  # noqa: E402

BCS_TYPE, IDS_TYPE = 0x3EF, 0x3F0
TABLES = ('TRIGGER', 'ACTION', 'OBJECT', 'EA', 'KIT', 'AREATYPE', 'GTIMES')
SCRIPTS = {'vigilante': bcs.vigilant_blocks}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--script', required=True, choices=sorted(SCRIPTS))
    ap.add_argument('--as', dest='target', required=True, help='our BCS name (IA..., up to 8)')
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--apply', action='store_true', help='install in the lab (game closed)')
    args = ap.parse_args()
    target = args.target.upper()
    if not re.fullmatch(r'IA[A-Z0-9_]{1,6}', target):
        print('recusado: o nome do script e nosso: IA e ate 8 letras')
        return 2
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    source = SshByteSource(ssh, args.game_root)
    res = _Resources(source)
    if res.key.find(target, BCS_TYPE) is not None:
        print(f'recusado: {target} ja e um script do jogo')
        return 2
    ids = {}
    for table in TABLES:
        raw = res.get(table, IDS_TYPE, 'ids')
        if raw is None:
            print(f'recusado: {table}.IDS nao existe nesta build')
            return 2
        ids[table] = bcs.parse_ids(raw.decode('latin1'))
    try:
        proof = bcs.encode(bcs.initdlg_blocks(), ids)
        data = bcs.encode(SCRIPTS[args.script](), ids)
    except bcs.BcsError as exc:
        print(f'recusado: {exc}')
        return 2
    if res.get('INITDLG', BCS_TYPE, 'bcs') != proof:
        print('recusado: o INITDLG desta build nao sai igual pelo nosso escritor; nada gravado')
        return 2
    print(f'{target}.BCS: {len(data)} bytes, {data.count(b"CR") // 2} blocos; '
          'o escritor confere com o INITDLG do jogo')
    if not args.apply:
        print('use --apply com o jogo fechado')
        return 0
    if game_running(ssh):
        print('feche o jogo antes: o motor so acha arquivos do override presentes na abertura')
        return 2
    put_override_file(ssh, args.game_root, f'{target}.BCS', data)
    path = f'override/{target}.BCS'
    if source.read(path, 0, source.size(path)) != data:
        print(f'ATENCAO: {target}.BCS gravado nao confere')
        return 1
    print(f'instalado: {target}.BCS; agora a ficha usa scripts.override = {target!r}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

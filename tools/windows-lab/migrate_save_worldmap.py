# SPDX-License-Identifier: Apache-2.0
"""ADR-0159 lab tool: a copy of a saved game with the build's world map (game closed).

A save keeps its own WORLDMAP.wmp inside BALDUR.SAV; one written before the map changed draws the
old coordinates over the new picture (S3c: cities in the sea). This tool reads the save and the
build's WORLDMAP.wmp in the VM, keeps each area's state bits (visible, visible from a linked area,
reachable, visited) on the build's map, and writes the result into a NEW save folder
`<folder>-MAPA<rev>`. The original save is never touched; a save that already has the build's map
is refused. Without --apply it only shows the plan. Nothing from the game or the save is written
on this machine except a local report of resrefs and counts.

  python tools/windows-lab/migrate_save_worldmap.py --save 000000000-P51-BEREGOST
  python tools/windows-lab/migrate_save_worldmap.py --save 000000000-P51-BEREGOST --apply
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.gamedata.formats import WMP_TYPE  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources  # noqa: E402
from infinity_ai.geography.save_migration import (  # noqa: E402
    MigrationError, links_fingerprint, map_fingerprint, migrate_sav,
)
from lab_ssh import SshByteSource, now_iso, run_ps, ssh_from_env, write_file_chunked  # noqa: E402

REPORTS = Path.home() / '.infinity-ai' / 'save-migrations'
SAVES = ("$saves = Join-Path ([Environment]::GetFolderPath('MyDocuments')) "
         "\"Baldur's Gate - Enhanced Edition Trilogy\\save\"\n")
SAFE_FOLDER = re.compile(r'^[A-Za-z0-9][A-Za-z0-9 _-]{0,60}$')


def read_save(ssh: list[str], folder: str) -> bytes:
    out = run_ps(ssh, SAVES + f"""
$f = Join-Path (Join-Path $saves '{folder}') 'BALDUR.SAV'
if (-not (Test-Path -LiteralPath $f -PathType Leaf)) {{ throw 'no BALDUR.SAV in that save' }}
[Convert]::ToBase64String([IO.File]::ReadAllBytes($f))
""", timeout=300)
    return base64.b64decode(out.strip())


def game_running(ssh: list[str]) -> bool:
    out = run_ps(ssh, "@(Get-Process -Name 'Baldur*','InfinityLoader*' -ErrorAction "
                      "SilentlyContinue).Count", timeout=60)
    return int(out.strip() or 0) > 0


def write_copy(ssh: list[str], folder: str, copy: str, data: bytes) -> None:
    """Copy the save folder to `copy`, then put the new BALDUR.SAV in it, checked by its hash."""
    run_ps(ssh, SAVES + f"""
$src = Join-Path $saves '{folder}'; $dst = Join-Path $saves '{copy}'
if (Test-Path -LiteralPath $dst) {{ throw 'the copy already exists' }}
Copy-Item -LiteralPath $src -Destination $dst -Recurse
""", timeout=300)
    write_file_chunked(ssh, f"Join-Path (Join-Path $saves '{copy}') 'BALDUR.SAV'", data,
                       prelude=SAVES)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--save', required=True, help='the save folder name, e.g. 000000000-P51-BEREGOST')
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--apply', action='store_true', help='write the migrated copy (game closed)')
    args = ap.parse_args()
    if not SAFE_FOLDER.match(args.save):
        ap.error('unsafe save folder name')
    ssh = ssh_from_env('INFINITY_LAB_SSH')

    build = _Resources(SshByteSource(ssh, args.game_root)).get('WORLDMAP', WMP_TYPE, 'wmp')
    if build is None:
        sys.exit('the build has no WORLDMAP.wmp')
    # the areas and, since slice 3b, the links: a map with new roads gets a new copy
    rev = hashlib.sha256((map_fingerprint(build) + links_fingerprint(build)).encode()).hexdigest()[:6].upper()
    copy = f'{args.save}-MAPA{rev}'
    from build_world_map import hidden, read_original    # the generated map's base (slice 3a)
    base = read_original(ssh)
    try:
        out, plan = migrate_sav(read_save(ssh, args.save), build, base_wmp=base, reset=hidden())
    except MigrationError as exc:
        sys.exit(f'recusado: {exc}')
    print(f"mapa do save: {plan['old_areas']} áreas; mapa da build: {plan['new_areas']} áreas")
    print(f"áreas nos dois: {plan['matched']}; com bits mudados: {len(plan['changed'])}")
    print(f"só no mapa antigo (ficam de fora): {', '.join(plan['only_old']) or 'nenhuma'}")
    print(f"só no mapa da build (bits da build): {len(plan['only_new'])}")
    if plan['delta_from_base']:
        print('o save está no mapa original da build: passam só os bits que a campanha mudou')
    report = {'schema': 'infinity-ai.save-migration.v1', 'save': args.save, 'copy': copy,
              'build_map': map_fingerprint(build), 'build_links': links_fingerprint(build),
              'at': now_iso(),
              **{k: plan[k] for k in ('old_areas', 'new_areas', 'matched', 'changed', 'only_old',
                                      'only_new', 'delta_from_base')}}
    if not args.apply:
        print(f'cópia a gravar: {copy}; use --apply com o jogo fechado')
        return 0
    if game_running(ssh):
        sys.exit('o jogo está aberto: feche-o antes de gravar a cópia')
    write_copy(ssh, args.save, copy, out)
    if read_save(ssh, copy) != out:
        sys.exit('ATENÇÃO: a cópia gravada não confere')
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / f'{copy}.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n',
                                         encoding='utf-8')
    print(f'cópia gravada e conferida: {copy}; relatório: {REPORTS / (copy + ".json")}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

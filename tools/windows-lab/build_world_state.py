# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 2 lab tool: the module's world map state file, INFAIWMS.lua (data only).

Reads the build's WORLDMAP.wmp in the VM (for the map's fingerprint), the curated area classes
(slice 1) and the label strrefs written by tlk_world_labels.py, and writes INFAIWMS.lua next to the
build's reports, outside the repository. With --install (game closed) it also goes to the game's
override, where the module reads it.

  python tools/windows-lab/build_world_state.py
  python tools/windows-lab/build_world_state.py --install
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.gamedata.formats import WMP_TYPE, parse_wmp  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources  # noqa: E402
from infinity_ai.geography.world_map_build import with_added  # noqa: E402
from infinity_ai.geography.world_state import (  # noqa: E402
    RESREF, map_captions, render_state, state_areas,
)
from lab_ssh import SshByteSource, put_override_file, ssh_from_env  # noqa: E402
from migrate_save_worldmap import game_running  # noqa: E402
from tlk_world_labels import CLASSES, install_dir  # noqa: E402
from build_world_map import CORRECTIONS, hidden  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--classes', type=Path, default=CLASSES)
    ap.add_argument('--known', type=Path, help='local JSON list of resrefs the party knows')
    ap.add_argument('--install', action='store_true', help='copy to the override (game closed)')
    args = ap.parse_args()
    classes = with_added(json.loads(args.classes.read_text(encoding='utf-8')),
                         json.loads(CORRECTIONS.read_text(encoding='utf-8')))
    out_dir = install_dir(classes)
    labels_file = out_dir / 'world-labels.json'
    labels = (json.loads(labels_file.read_text(encoding='utf-8'))['labels']
              if labels_file.exists() else {})
    known = json.loads(args.known.read_text(encoding='utf-8')) if args.known else []
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    source = SshByteSource(ssh, args.game_root)
    world = parse_wmp(_Resources(source).get('WORLDMAP', WMP_TYPE, 'wmp'))[0]
    hide = hidden()
    versions = json.loads(CORRECTIONS.read_text(encoding='utf-8')).get('versions', {})
    text = render_state(classes, world, labels, known, hidden=hide,
                        versions={k: v['later'] for k, v in versions.items()})
    areas = {k: v for k, v in state_areas(classes, labels, map_captions(world)).items()
             if k not in hide}
    out = out_dir / f'{RESREF}.lua'
    out_dir.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding='utf-8')
    localities = sum(1 for a in areas.values() if 'known' in a)
    others = sum(1 for a in areas.values() if 'label' in a)
    with_bits = sum(1 for a in areas.values() if 'add' in a)
    print(f'{len(world.areas)} áreas no mapa; {with_bits} com bits; legenda com o cursor: '
          f'{localities} localidades e {others} outras áreas; {len(known)} conhecidas')
    print(f'arquivo: {out}')
    if args.install:
        if game_running(ssh):
            sys.exit('o jogo está aberto: feche-o antes de instalar')
        put_override_file(ssh, args.game_root, f'{RESREF}.lua', text.encode('utf-8'))
        print(f'instalado no override: {RESREF}.lua')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

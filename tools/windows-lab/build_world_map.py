# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 3a/3b lab tool: the generated worldmap.wmp in the lab's override (game closed).

The build's own `override\\worldmap.wmp` (the BP-BGT map) is copied once, checked by its hash, to
`C:\\InfinityLab\\staging\\worldmap-original\\worldmap.wmp`; every generation starts from that copy.
The corrections (`knowledge/geography/1369-DR/correcoes-mapa.v1.json`), the curated classes and
the pt-BR label strrefs of the lab's dialog.tlk (`world-labels.json`, from tlk_world_labels.py)
make the new map, written next to the build's reports. `--install` puts it in the override,
checked by its hash; `--revert` puts the original back. Without them it only shows the summary.
For the new roads (slice 3b), the entrance names of the areas at both ends are read from the
lab's ARE files, for an area no link reaches yet.
The game's files never come to this machine to stay, and none enters the repository.

  python tools/windows-lab/build_world_map.py
  python tools/windows-lab/build_world_map.py --install
  python tools/windows-lab/build_world_map.py --revert
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.gamedata.formats import AREA_TYPE, parse_are_entrances  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources  # noqa: E402
from infinity_ai.geography.world_map_build import (  # noqa: E402
    MapBuildError, added_places, build_world_map, hidden_areas, sha256,
)
from lab_ssh import SshByteSource, now_iso, run_ps, ssh_from_env, write_file_chunked  # noqa: E402
from migrate_save_worldmap import game_running  # noqa: E402
from tlk_world_labels import CLASSES, install_dir  # noqa: E402

CORRECTIONS = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'correcoes-mapa.v1.json'
ORIGINAL_DIR = r'C:\InfinityLab\staging\worldmap-original'
WMP_NAME = 'worldmap.wmp'


def road_entrances(ssh: list[str], game_root: str, corrections: dict) -> dict[str, list[str]]:
    """resref -> entrance names of the ARE of every area at the end of a new road."""
    resources = _Resources(SshByteSource(ssh, game_root))
    out = {}
    ends = [(item['from'], item['to']) for item in corrections.get('links', [])]
    ends += [(p['resref'], link['to']) for p in added_places(corrections) for link in p.get('links', [])]
    for pair in ends:
        for r in (str(pair[0]).upper(), str(pair[1]).upper()):
            if r not in out:
                data = resources.get(r, AREA_TYPE, 'are')
                out[r] = list(parse_are_entrances(data)) if data else []
    return out


def hidden() -> set[str]:
    """The areas the corrections keep under the icon of the place they share."""
    return hidden_areas(json.loads(CORRECTIONS.read_text(encoding='utf-8')))


def _read_vm_file(ssh: list[str], path_ps: str) -> bytes | None:
    out = run_ps(ssh, f"""
$p = {path_ps}
if (Test-Path -LiteralPath $p) {{ [Convert]::ToBase64String([IO.File]::ReadAllBytes($p)) }} else {{ 'MISSING' }}
""", timeout=300).strip()
    return None if out == 'MISSING' else base64.b64decode(out)


def _override(game_root: str) -> str:
    return f"(Join-Path '{game_root}' 'override\\{WMP_NAME}')"


def read_original(ssh: list[str]) -> bytes | None:
    """The build's own world map, as kept in staging (None before the first run)."""
    return _read_vm_file(ssh, f"(Join-Path '{ORIGINAL_DIR}' '{WMP_NAME}')")


def keep_original(ssh: list[str], game_root: str, want: str) -> bytes:
    """Copy the override's world map to staging once, if it is the build's own (by hash)."""
    kept = read_original(ssh)
    if kept is not None:
        if sha256(kept) != want:
            sys.exit(f'a cópia guardada em {ORIGINAL_DIR} não é o mapa da build')
        return kept
    current = _read_vm_file(ssh, _override(game_root))
    if current is None or sha256(current) != want:
        sys.exit('o worldmap.wmp do override não é o mapa da build: nada guardado')
    run_ps(ssh, f"New-Item -ItemType Directory -Force -Path '{ORIGINAL_DIR}' | Out-Null", timeout=60)
    write_file_chunked(ssh, f"(Join-Path '{ORIGINAL_DIR}' '{WMP_NAME}')", current)
    print(f'mapa original guardado em {ORIGINAL_DIR}')
    return current


def captions_from(labels_file: Path, names_file: Path, added: set[str] = frozenset()) -> dict[str, int]:
    """resref -> the known-label strref of every locality the maintainer named, and of every new
    place of ours (CR-2026-050), named in the corrections."""
    if not labels_file.exists():
        return {}
    labels = json.loads(labels_file.read_text(encoding='utf-8'))['labels']
    names = json.loads(names_file.read_text(encoding='utf-8')) if names_file.exists() else {}
    return {r.upper(): v['known'] for r, v in labels.items()
            if 'known' in v and ((names.get(r) or names.get(r.upper()) or '').strip()
                                 or r.upper() in added)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    group = ap.add_mutually_exclusive_group()
    group.add_argument('--install', action='store_true', help='write the override (game closed)')
    group.add_argument('--revert', action='store_true', help='put the original back (game closed)')
    args = ap.parse_args()
    classes = json.loads(CLASSES.read_text(encoding='utf-8'))
    corrections = json.loads(CORRECTIONS.read_text(encoding='utf-8'))
    out_dir = install_dir(classes)
    ssh = ssh_from_env('INFINITY_LAB_SSH')

    if args.revert:
        if game_running(ssh):
            sys.exit('o jogo está aberto: feche-o antes de voltar o mapa')
        original = read_original(ssh)
        if original is None or sha256(original) != corrections['base_wmp_sha256']:
            sys.exit('não há cópia do mapa original para voltar')
        write_file_chunked(ssh, _override(args.game_root), original)
        print('mapa original de volta no override')
        return 0

    base = keep_original(ssh, args.game_root, corrections['base_wmp_sha256'])
    try:
        added = {p['resref'] for p in added_places(corrections)}
    except MapBuildError as exc:
        sys.exit(f'recusado: {exc}')
    captions = captions_from(out_dir / 'world-labels.json', out_dir / 'world-label-names.json', added)
    missing = sorted(added - set(captions))
    if missing:
        sys.exit(f'lugares novos sem legenda no dialog.tlk: {missing}; rode antes tlk_world_labels.py --apply')
    try:
        data, summary = build_world_map(base, classes, corrections, captions,
                                        road_entrances(ssh, args.game_root, corrections))
    except MapBuildError as exc:
        sys.exit(f'recusado: {exc}')
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'worldmap.generated.wmp').write_bytes(data)
    print(f"áreas: {summary['areas']}; ligações: {summary['links']}; ordem: {summary['order']}")
    print(f"retiradas: {', '.join(summary['removed']) or 'nenhuma'}; "
          f"movidas: {', '.join(summary['moved']) or 'nenhuma'}; "
          f"escondidas sob outro ícone: {', '.join(summary['hidden']) or 'nenhuma'}")
    print(f"lugares de quest fechados (sem o bit 4): {len(summary['closed'])}; "
          f"localidades com legenda de base: {summary['labelled']}")
    print(f"estradas novas: {len(summary['added'])}; voltas de estradas do jogo: "
          f"{len(summary['reversed'])}; horas revistas: {len(summary['retimed'])}; "
          f"ligações passadas das escondidas: {len(summary['transferred'])}")
    print(f"lugares novos: {', '.join(f'{r} ({a})' for r, a in summary['new_places']) or 'nenhum'}")
    print(f"travessias por mar fechadas (sem o bit 4): {', '.join(summary['closed_sea']) or 'nenhuma'}")
    print(f"grupos de localidades: {len(summary['components'])} {summary['components']}; "
          f"só por terra: {len(summary['land_components'])} {summary['land_components']}")
    print(f"arquivo: {out_dir / 'worldmap.generated.wmp'} ({summary['generated_sha256'][7:19]})")
    registry = {'schema': 'infinity-ai.world-map.v1', 'at': now_iso(),
                'corrections_sha256': sha256(CORRECTIONS.read_bytes()), **summary}
    if not args.install:
        print('use --install com o jogo fechado')
        return 0
    if game_running(ssh):
        sys.exit('o jogo está aberto: feche-o antes de instalar')
    write_file_chunked(ssh, _override(args.game_root), data)
    registry['installed'] = True
    (out_dir / 'world-map.json').write_text(json.dumps(registry, indent=2, ensure_ascii=False) + '\n',
                                            encoding='utf-8')
    # The override is not part of the build fingerprint (exe, chitin.key, DLLs, dialog*.tlk):
    # installing the map moves only the modpack hash, and no cache has to follow it (S3m).
    print(f'instalado no override: {WMP_NAME}; registro: {out_dir / "world-map.json"}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

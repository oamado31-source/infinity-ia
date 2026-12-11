# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 4 (D3) lab tool: the world map's background without the painted name bands.

The bands to take off and the patch that fills each one are curated in
`knowledge/geography/1369-DR/retoque-mapa.v1.json` (coordinates and decisions only). The game's
`WORLDMAP.MOS` is read in the VM and kept once, as the build's own, in
`C:\\InfinityLab\\staging\\worldmap-original`; the retouched image is made from that copy, in memory.
Review images go to `~/.infinity-ai/lab-evidence/spec015-retoque/`, never to the repository.

  python tools/windows-lab/retouch_world_map.py                     # the bands near localities, and a review sheet
  python tools/windows-lab/retouch_world_map.py --candidates NAME   # five donor patches for one band of the file
  python tools/windows-lab/retouch_world_map.py --install           # game closed
  python tools/windows-lab/retouch_world_map.py --revert            # game closed
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.areas.png import write_png  # noqa: E402
from infinity_ai.geography.map_retouch import (  # noqa: E402
    RetouchError, apply_retouch, best_donors, crop_rgb, fill, find_scrolls, forbidden_zone,
    mask_of, read_mos, sha256,
)
from infinity_ai.geography.map_lettering import apply_kingdoms  # noqa: E402
from lab_ssh import SshByteSource, run_ps, ssh_from_env, write_file_chunked  # noqa: E402
from migrate_save_worldmap import game_running  # noqa: E402
from tlk_world_labels import CLASSES, install_dir  # noqa: E402

RETOUCH = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'retoque-mapa.v1.json'
KINGDOMS = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'reinos-mapa.v1.json'
FONTS = Path.home() / '.infinity-ai' / 'fonts'
CORRECTIONS = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'correcoes-mapa.v1.json'
ORIGINAL_DIR = r'C:\InfinityLab\staging\worldmap-original'
MOS_NAME = 'worldmap.mos'
EVIDENCE = Path.home() / '.infinity-ai' / 'lab-evidence' / 'spec015-retoque'
NEAR = 200                       # a band this close to a locality's icon is listed for curation
SCAN = (0, 0, 3700, 6200)        # where the map's icons are


def _read(ssh: list[str], root: str, name: str) -> bytes | None:
    src = SshByteSource(ssh, root)
    size = src.size(name)
    if size is None:
        return None
    step, out = 4 << 20, bytearray()
    for off in range(0, size, step):
        out += src.read(name, off, min(step, size - off))
    return bytes(out)


def original(ssh: list[str], game_root: str, want: str) -> bytes:
    """The build's own background: the staging copy, made once from the override (by hash)."""
    kept = _read(ssh, ORIGINAL_DIR, MOS_NAME)
    if kept is not None:
        if sha256(kept) != want:
            sys.exit(f'a cópia guardada em {ORIGINAL_DIR} não é o fundo da build')
        return kept
    current = _read(ssh, game_root + r'\override', MOS_NAME)
    if current is None or sha256(current) != want:
        sys.exit(f'o {MOS_NAME} do override não é o fundo da build: nada guardado')
    run_ps(ssh, f"New-Item -ItemType Directory -Force -Path '{ORIGINAL_DIR}' | Out-Null", timeout=60)
    write_file_chunked(ssh, f"(Join-Path '{ORIGINAL_DIR}' '{MOS_NAME}')", current, timeout=600)
    print(f'fundo original guardado em {ORIGINAL_DIR}')
    return current


def icons(classes: dict) -> dict[str, dict]:
    """resref -> class, x, y of every shown area of the generated map (none under same_place)."""
    wmp = (install_dir(classes) / 'worldmap.generated.wmp').read_bytes()
    same = json.loads(CORRECTIONS.read_text(encoding='utf-8')).get('same_place', {})
    cls = {e['resref'].upper(): e['class'] for e in classes['areas']}
    _, off = struct.unpack_from('<2I', wmp, 8)
    n, at = struct.unpack_from('<2I', wmp, off + 0x20)
    out = {}
    for i in range(n):
        rec = wmp[at + 0xF0 * i: at + 0xF0 * (i + 1)]
        r = rec[0:8].split(b'\0')[0].decode('latin-1').upper()
        if r in same or r not in cls:
            continue
        x, y = struct.unpack_from('<2I', rec, 0x38)
        out.setdefault(r, {'class': cls[r], 'x': x, 'y': y})
    return out


def sheet(path: Path, pairs: list[tuple[bytes, ...]], cw: int, ch: int) -> None:
    cols = max(len(p) for p in pairs)
    w, h = cols * (cw + 6), len(pairs) * (ch + 6)
    buf = bytearray(b'\x10' * (w * h * 3))
    for i, imgs in enumerate(pairs):
        for j, img in enumerate(imgs):
            for y in range(ch):
                o = ((i * (ch + 6) + y) * w + j * (cw + 6)) * 3
                buf[o:o + cw * 3] = img[y * cw * 3:(y + 1) * cw * 3]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(write_png(bytes(buf), w, h))


def _box(center: tuple[int, int], cw: int, ch: int) -> tuple[int, int, int, int]:
    return center[0] - cw // 2, center[1] - ch // 2, center[0] - cw // 2 + cw, center[1] - ch // 2 + ch


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--candidates', metavar='NAME')
    mode.add_argument('--install', action='store_true')
    mode.add_argument('--revert', action='store_true')
    args = ap.parse_args()

    ssh = ssh_from_env('INFINITY_LAB_SSH')
    recipe = json.loads(RETOUCH.read_text(encoding='utf-8'))
    target = args.game_root + r'\override'

    if args.revert:
        if game_running(ssh):
            sys.exit('o jogo está aberto: feche-o antes')
        base = original(ssh, args.game_root, recipe['base_mos_sha256'])
        write_file_chunked(ssh, f"(Join-Path '{target}' '{MOS_NAME}')", base, timeout=600)
        print(f'fundo original de volta ao override ({sha256(base)[:12]})')
        return 0

    base = original(ssh, args.game_root, recipe['base_mos_sha256'])
    classes = json.loads(CLASSES.read_text(encoding='utf-8'))
    shown = icons(classes)
    m0 = read_mos(base)
    bands = find_scrolls(m0, SCAN)
    if args.candidates:
        item = next((e for e in recipe.get('erase', []) if e.get('name') == args.candidates), None)
        if item is None:
            sys.exit(f'não há faixa {args.candidates!r} no arquivo de retoque')
        mask = mask_of(m0, tuple(item['box']), tuple(recipe.get('grow')))
        forb = forbidden_zone(m0, [b.box for b in bands] + [tuple(item['box'])],
                              [(v['x'], v['y']) for v in shown.values()])
        found = best_donors(m0, mask, forb, k=5)
        c = ((item['box'][0] + item['box'][2]) // 2, (item['box'][1] + item['box'][3]) // 2)
        imgs = [crop_rgb(m0, _box(c, 220, 120))]
        for d in found:
            mm = read_mos(base)
            fill(mm, mask, d)
            imgs.append(crop_rgb(mm, _box(c, 220, 120)))
        out = EVIDENCE / f'candidatos-{args.candidates}.png'
        sheet(out, [tuple(imgs)], 220, 120)
        print(f'candidatos {found}; folha: {out}')
        return 0

    try:
        data, summary = apply_retouch(base, recipe)
    except RetouchError as exc:
        sys.exit(f'retoque recusado: {exc}')
    print(f"faixas apagadas: {len(summary['erased'])} {summary['erased']}; "
          f"ladrilhos mudados: {summary['tiles']}; fundo: {summary['sha256'][:12]}")
    if KINGDOMS.exists():
        kingdoms = json.loads(KINGDOMS.read_text(encoding='utf-8'))
        font_file = FONTS / kingdoms['style']['font_file']
        if not font_file.exists():
            sys.exit(f'falta a fonte {font_file} (licença OFL; fica fora do repositório)')
        mk = read_mos(data)
        try:
            ks = apply_kingdoms(mk, kingdoms, font_file.read_bytes())
        except RetouchError as exc:
            sys.exit(f'nomes dos reinos recusados: {exc}')
        data = mk.to_bytes()
        print(f"reinos: blocos {ks['blocks']}; nomes {ks['names']}; faixas pequenas apagadas "
              f"{ks['erased']}; ladrilhos repintados: {ks['painted_tiles']}; fundo: {sha256(data)[:12]}"
              + (f"; blocos sem aprovação, de fora: {ks['skipped']}" if ks['skipped'] else ''))

    if args.install:
        if not (recipe.get('curation') or {}).get('checked_by'):
            sys.exit('a lista de retoque ainda não tem a aprovação do mantenedor (curation.checked_by)')
        if game_running(ssh):
            sys.exit('o jogo está aberto: feche-o antes de instalar')
        write_file_chunked(ssh, f"(Join-Path '{target}' '{MOS_NAME}')", data, timeout=600)
        print(f'instalado no override: {MOS_NAME}')
        return 0

    names = {}
    names_file = install_dir(classes) / 'world-label-names.json'
    if names_file.exists():
        raw = json.loads(names_file.read_text(encoding='utf-8'))
        names = raw.get('names', raw)
    print(f'{len(bands)} faixas pintadas na região dos ícones; perto de uma localidade (≤ {NEAR} px):')
    for b in bands:
        cx, cy = b.center
        near = sorted((math.hypot(v['x'] - cx, v['y'] - cy), r) for r, v in shown.items()
                      if v['class'] in ('LOCALITY', 'SEA_CROSSING'))
        if near and near[0][0] <= NEAR:
            d, r = near[0]
            print(f'  {list(b.box)}  {r} {names.get(r, "")} a {round(d)} px')
    m1 = read_mos(data)
    pairs = []
    for e in recipe.get('erase', []):
        c = ((e['box'][0] + e['box'][2]) // 2, (e['box'][1] + e['box'][3]) // 2)
        pairs.append((crop_rgb(m0, _box(c, 300, 170)), crop_rgb(m1, _box(c, 300, 170))))
    if pairs:
        out = EVIDENCE / 'retoque-folha.png'
        sheet(out, pairs, 300, 170)
        print(f'folha de antes e depois: {out}')
    if KINGDOMS.exists():
        kpairs = []
        for block in json.loads(KINGDOMS.read_text(encoding='utf-8')).get('blocks', []):
            for lab in block.get('labels', []):
                c = tuple(lab['center'])
                kpairs.append((crop_rgb(m0, _box(c, 640, 220)), crop_rgb(m1, _box(c, 640, 220))))
        if kpairs:
            out = EVIDENCE / 'reinos-folha.png'
            sheet(out, kpairs, 640, 220)
            print(f'folha dos nomes dos reinos: {out}')
    print('use --install com o jogo fechado')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

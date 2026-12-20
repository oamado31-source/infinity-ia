#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""ADR-0149 (lab only): build a new area of ours from its recipe, check it, and install it.

  python tools/windows-lab/build_new_area.py --recipe knowledge/areas/ia0090-sala-de-teste.json
  python tools/windows-lab/build_new_area.py --recipe ... --apply      # game closed

A rendered recipe (ADR-0150) needs its picture first: tools/area-author/render_area.py RECIPE.
A collage (ADR-0161) is composed here from the build's own areas, read over SSH; the picture and a
copy with the search map and the walls marked go to the same folder, for the maintainer to check.

Builds every file from the recipe (no game byte), writes them with a manifest to
~/.infinity-ai/areas/<AREA>/, and checks them against every resource name of the lab build (read
from the KEY over SSH), so no name of ours collides. With --apply, and the game closed, copies
them to the lab's override. Refuses names that are not ours.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.areas import AreaError  # noqa: E402
from infinity_ai.areas.build import build_area_files, manifest  # noqa: E402
from infinity_ai.areas.check import check_area  # noqa: E402
from infinity_ai.areas.collage import (compose, load_source, source_bytes,  # noqa: E402
                                       source_from_bytes)
from infinity_ai.areas.maps import map_size  # noqa: E402
from infinity_ai.areas.png import read_png, write_png  # noqa: E402
from infinity_ai.areas.preview import mark  # noqa: E402
from infinity_ai.areas.recipe import parse_recipe  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources, _read_whole  # noqa: E402
from lab_ssh import (  # noqa: E402
    SshByteSource, run_ps, ssh_from_env, write_file_chunked,
)

OUT = Path.home() / '.infinity-ai' / 'areas'
CACHE = Path.home() / '.infinity-ai' / 'cache' / 'collage-sources'
TYPES = {'are': 0x3F2, 'wed': 0x3E9, 'tis': 0x3EB, 'pvrz': 0x404, 'bmp': 0x001}


def collage_sources(plan, source: SshByteSource, refresh: bool = False):
    """{area: SourceArea} of every source of the collage, and the sha256 inputs of each (its ARE,
    WED and maps), for the manifest: a later build with other bytes is told apart. A decoded
    source is kept in CACHE under the hash of those small files, so the next build reads only
    them over SSH (seconds) and not the picture (a minute or more)."""
    import hashlib
    from infinity_ai.areas.are import read_are_summary
    res = _Resources(source)
    seen: dict[tuple[str, str], bytes] = {}

    def fetch(ref: str, ext: str) -> bytes | None:
        key = (ref.upper(), ext)
        if key in seen:
            return seen[key]
        data = res.get(ref.upper(), TYPES[ext], ext)
        if data is not None and ext in ('are', 'wed', 'bmp'):
            seen[key] = data
        return data

    areas = {}
    for name in plan.sources():
        are = fetch(name, 'are')
        if are is None:
            raise AreaError('MISSING_REF', f'{name}.ARE')
        wed = read_are_summary(are)['wed']
        small = [are, fetch(wed, 'wed')] + [fetch(f'{wed}{m}', 'bmp') for m in ('SR', 'HT', 'LM')]
        key = hashlib.sha256(b''.join(d or b'' for d in small)).hexdigest()[:16]
        path = CACHE / f'{name}-{key}.bin'
        if path.exists() and not refresh:
            print(f'{name}: do cache local')
            areas[name] = source_from_bytes(path.read_bytes())
            continue
        print(f'lendo {name} na VM...')
        areas[name] = load_source(name, fetch)
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source_bytes(areas[name]))
    inputs = {f'{ref}.{ext.upper()}': data for (ref, ext), data in seen.items()
              if data is not None}
    return areas, inputs


def build_names(source: SshByteSource) -> set[str]:
    """Every resource name in the build's KEY (all types), upper case."""
    key = _read_whole(source, 'chitin.key')
    _n_bif, n_res, _off_bif, off_res = struct.unpack_from('<4I', key, 8)
    return {key[off_res + 14 * i: off_res + 14 * i + 8].split(b'\0')[0].decode('latin-1').upper()
            for i in range(n_res)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--recipe', required=True, type=Path)
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--apply', action='store_true', help='copy to the override (game closed)')
    ap.add_argument('--refresh', action='store_true',
                    help='collage: read the source areas again, ignoring the local cache')
    args = ap.parse_args()
    raw = args.recipe.read_bytes()
    sources: dict[str, bytes] = {}
    try:
        recipe = parse_recipe(json.loads(raw), args.recipe.parent)
        picture = files = None
        if recipe.scene_path is not None:             # ADR-0150: the picture Blender rendered
            png = args.out / recipe.area / 'picture.png'
            if not png.exists():
                print(f'renderize antes: python tools/area-author/render_area.py {args.recipe}')
                return 2
            sources = {'scene': recipe.scene_path.read_bytes(), 'picture.png': png.read_bytes()}
            _w, _h, picture = read_png(sources['picture.png'])
        if recipe.collage is None:
            files = build_area_files(recipe, picture)
    except (ValueError, AreaError) as exc:
        print(f'recusado: {getattr(exc, "code", "RECIPE")}: {getattr(exc, "detail", exc)}')
        return 2
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    source = SshByteSource(ssh, args.game_root)
    collage = None
    if recipe.collage is not None:                   # ADR-0161: composed from the build's areas
        try:
            areas, inputs = collage_sources(recipe.collage, source, args.refresh)
            collage = compose(recipe.collage, recipe.width_px, recipe.height_px, areas)
            files = build_area_files(recipe, None, collage)
        except AreaError as exc:
            print(f'recusado: {exc.code}: {exc.detail}')
            return 2
        sources = inputs
        for piece, cut in sorted(collage.dropped_walls.items()):
            boxes = ', '.join(f'[{x0},{y0}..{x1},{y1}]' for x0, y0, x1, y1 in cut[:12])
            more = f' e mais {len(cut) - 12}' if len(cut) > 12 else ''
            print(f'aviso WALL_CUT: {piece}: {len(cut)} parede(s) da origem cortada(s) pela '
                  f'borda ou pelo mask, ficaram de fora (caixas na origem: {boxes}{more})')
        for piece, (gain, offset) in sorted((collage.colours or {}).items()):
            print(f'cor {piece}: gain {list(gain)} offset {list(offset)}')
        for piece, gain in sorted((collage.ground_gains or {}).items()):
            print(f'chão em volta de {piece}: contraste {list(gain)}')
    report = check_area(recipe, files, build_names(source))
    for code, detail in report.errors:
        print(f'ERRO {code}: {detail}')
    for code, detail in report.warnings:
        print(f'aviso {code}: {detail}')
    if not report.ok:
        return 2
    out = args.out / recipe.area
    out.mkdir(parents=True, exist_ok=True)
    for name, data in sorted(files.items()):
        (out / name).write_bytes(data)
        print(f'{name} ({len(data)} bytes)')
    (out / 'manifest.json').write_bytes(manifest(raw, recipe, files, sources))
    if collage is not None:                          # the previews (game data: local only)
        w, h = recipe.width_px, recipe.height_px
        (out / 'picture.png').write_bytes(write_png(collage.rgb, w, h))
        mw, mh = map_size(w, h)
        from infinity_ai.areas.build import terrain_codes
        marked = bytearray(collage.rgb)
        mark(marked, w, h, (mw, mh, terrain_codes(recipe, collage.codes)[2]),
             [wall for _id, wall in collage.walls])
        (out / 'picture-mapa.png').write_bytes(write_png(bytes(marked), w, h))
        print(f'prévias: {out / "picture.png"} e {out / "picture-mapa.png"}')
    print(f'gerado em {out}')
    if not args.apply:
        print('(nada gravado na VM; use --apply com o jogo fechado)')
        return 0
    running = run_ps(ssh, "(Get-Process -Name Baldur,InfinityLoader -ErrorAction SilentlyContinue"
                          " | Measure-Object).Count", timeout=60).strip()
    if running != '0':
        print('feche o jogo antes: o motor so acha arquivos do override presentes na abertura')
        return 2
    for name, data in sorted(files.items()):
        # in checked chunks: one SSH call per file timed out at 60 s (lab, 2026-12-20)
        write_file_chunked(ssh, f"Join-Path '{args.game_root}' 'override\\{name}'", data)
        print(f'gravado: override\\{name}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

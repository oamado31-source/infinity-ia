# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.3r: generate the world map screen files from a world map view (no game access).

Writes INFAIMUN.MOS, INFAIMUN.menu and INFAIMUN.lua (to install in the game's override with the
game closed) and a PNG preview, next to the view, outside the repository.

  python tools/windows-lab/build_world_map_screen.py --view ~/.infinity-ai/knowledge/install-<fp>/world-map-view.<rev>.json
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.geography.world_map_screen import (  # noqa: E402
    MASK_RESREF, RESREF, build_mos, build_title_mask, preview_png, render_background, render_data,
    render_menu, short_name,
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--view', required=True, type=Path)
    args = ap.parse_args()
    path = args.view.resolve()
    if ROOT in path.parents:
        ap.error('the view must stay outside the repository')
    view = json.loads(path.read_text(encoding='utf-8'))
    if view.get('schema') != 'infinity-ai.world-map-view.v1':
        ap.error('not a world map view')
    pack = load_partition(view['year_dr'])
    ids = [r['id'] for r in view['regions']] + [p['id'] for p in view['places']]
    names = {i: short_name(pack.entries[i].title) for i in ids}
    cv = render_background(view)
    out = path.parent / f"world-map-screen.{view['view_revision'][7:23]}"
    out.mkdir(exist_ok=True)
    (out / f'{RESREF}.MOS').write_bytes(build_mos(cv))
    (out / f'{MASK_RESREF}.MOS').write_bytes(build_title_mask())
    (out / f'{RESREF}.menu').write_text(render_menu(view, names), encoding='utf-8')
    (out / f'{RESREF}.lua').write_text(render_data(view, names), encoding='utf-8')
    (out / 'preview.png').write_bytes(preview_png(cv))
    for f in sorted(out.iterdir()):
        print(f'{f.name} {f.stat().st_size}')
    print(f'screen files saved locally: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

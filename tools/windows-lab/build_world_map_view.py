# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2r (ADR-0156): check the world map manifest and build what the screen shows.

No SSH and no game access. Without --state, it only checks the manifest against the canon (every
region grey). With the atlas state of a build, it writes the view next to that state, outside the
repository: each region coloured or grey, with its places and roads.

  python tools/windows-lab/build_world_map_view.py
  python tools/windows-lab/build_world_map_view.py --state ~/.infinity-ai/knowledge/install-<fp>/atlas-state.<rev>.json
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.geography.routes import RouteError  # noqa: E402
from infinity_ai.geography.world_map import WorldMapError, build_world_view  # noqa: E402

MANIFEST = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'mapa-mundi.v1.json'
ROUTES = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'rotas.v1.json'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--manifest', type=Path, default=MANIFEST)
    ap.add_argument('--state', type=Path)
    ap.add_argument('--routes', type=Path, default=ROUTES, help='ADR-0157 routes manifest')
    args = ap.parse_args()
    doc = json.loads(args.manifest.read_text(encoding='utf-8'))
    state = json.loads(args.state.read_text(encoding='utf-8')) if args.state else None
    routes = json.loads(args.routes.read_text(encoding='utf-8')) if args.routes else None
    try:
        view = build_world_view(doc, load_partition(doc['year_dr']), state, routes)
    except (WorldMapError, RouteError) as exc:
        print(f'{len(exc.problems)} problema(s) no mapa-múndi:')
        for p in exc.problems:
            print('  ' + p)
        return 1
    print(json.dumps(view['summary'], sort_keys=True))
    for r in view['regions']:
        print(f"{r['id']}: {r['status']}" + (' (colorida)' if r['coloured'] else ' (cinza)'))
    for rt in view['routes']:
        print(f"{rt['id']}: {rt['from_region']} -> {rt['to_region']} ({rt['worldmap']}, "
              f"chegada {rt['arrival']['resref']}, partidas {rt['departures']})")
    print('view_revision=' + view['view_revision'])
    if args.state:
        out = args.state.resolve().parent / f"world-map-view.{view['view_revision'][7:23]}.json"
        if ROOT in out.parents:
            ap.error('the view must stay outside the repository')
        out.write_text(json.dumps(view, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'view saved locally: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

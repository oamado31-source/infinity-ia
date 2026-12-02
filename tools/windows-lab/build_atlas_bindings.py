# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.1: bind the curated subareas to this build's areas from the local reports.

No SSH and no game access: it only joins the reports already collected for one build.

  DIR=~/.infinity-ai/knowledge/install-<fp>
  python tools/windows-lab/build_atlas_bindings.py \
    --registry $DIR/atlas-registry.1369.pt_BR.<rev>.json --audit $DIR/area-resource-audit.<rev>.json \
    --dependencies $DIR/area-dependencies.<rev>.json --pages $DIR/area-pages.<rev>.json \
    --worldmaps $DIR/worldmaps.pt_BR.json
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from infinity_ai.geography.bindings import bind_subareas, write_bindings  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('registry', 'audit', 'dependencies', 'pages', 'worldmaps'):
        ap.add_argument('--' + name, required=True, type=Path)
    args = ap.parse_args()
    paths = {n: getattr(args, n).resolve() for n in
             ('registry', 'audit', 'dependencies', 'pages', 'worldmaps')}
    if len({p.parent for p in paths.values()}) != 1 or any(ROOT in p.parents for p in paths.values()):
        ap.error('all reports must be in the same local install directory outside the repository')
    docs = {n: json.loads(p.read_text(encoding='utf-8')) for n, p in paths.items()}
    report = bind_subareas(docs['registry'], docs['audit'], docs['dependencies'], docs['pages'],
                           docs['worldmaps'],
                           build_fingerprint=docs['registry']['build_fingerprint'])
    out = write_bindings(report, paths['registry'].parent)
    print(json.dumps(report['summary'], sort_keys=True))
    for b in report['bindings']:
        print(f"{b['subarea_id']} -> {b['resref']}: {b['binding_status']}"
              + (f" ({','.join(b['issues'])})" if b['issues'] else '')
              + (' no mapa' if b['evidence']['worldmap'] else ''))
    print('bindings_revision=' + report['bindings_revision'])
    print(f'bindings saved locally: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

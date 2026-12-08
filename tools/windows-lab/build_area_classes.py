# SPDX-License-Identifier: Apache-2.0
"""ADR-0158: propose a class for every area of the world map, for the maintainer to curate.

No SSH and no game access: it only reads the reports already collected for one build, and writes
the proposal next to them, outside the repository.

  DIR=~/.infinity-ai/knowledge/install-<fp>
  python tools/windows-lab/build_area_classes.py \
    --worldmaps $DIR/worldmaps.pt_BR.json --audit $DIR/area-resource-audit.<rev>.json \
    --areas $DIR/areas.pt_BR.json --registry $DIR/atlas-registry.1369.pt_BR.<rev>.json \
    [--curation $DIR/area-classes-curadoria.rascunho.json --checked-at 2026-12-07]

With --curation, the maintainer's decisions are merged over the proposal and the result, which
keeps only area resrefs, classes and rule codes, goes to knowledge/geography/1369-DR/.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from infinity_ai.geography.area_classes import (  # noqa: E402
    classify_areas, merge_curation, render_markdown, write_proposal)

CURATED = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'classificacao-areas.v1.json'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('worldmaps', 'audit', 'areas', 'registry'):
        ap.add_argument('--' + name, required=True, type=Path)
    ap.add_argument('--world-map', default='WORLDMAP')
    ap.add_argument('--curation', type=Path, help="the maintainer's decisions (local draft)")
    ap.add_argument('--checked-at', help='date of the decisions, with --curation')
    args = ap.parse_args()
    paths = {n: getattr(args, n).resolve() for n in ('worldmaps', 'audit', 'areas', 'registry')}
    if len({p.parent for p in paths.values()}) != 1 or any(ROOT in p.parents for p in paths.values()):
        ap.error('all reports must be in the same local install directory outside the repository')
    docs = {n: json.loads(p.read_text(encoding='utf-8')) for n, p in paths.items()}
    report = classify_areas(docs['worldmaps'], docs['audit'], docs['areas'], docs['registry'],
                            world_map=args.world_map)
    out = write_proposal(report, paths['worldmaps'].parent)
    page = out.with_suffix('.md')
    page.write_text(render_markdown(report) + '\n', encoding='utf-8')
    print(json.dumps(report['summary'], sort_keys=True))
    print('proposal_revision=' + report['proposal_revision'])
    print(f'proposal saved locally: {out}')
    print(f'review page saved locally: {page}')
    if args.curation:
        if not args.checked_at:
            ap.error('--checked-at is required with --curation')
        draft = json.loads(args.curation.read_text(encoding='utf-8'))
        cur = merge_curation(report, draft, checked_at=args.checked_at)
        CURATED.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(cur['summary'], sort_keys=True))
        print(f'curated classes written: {CURATED.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

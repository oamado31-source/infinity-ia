# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2: the technical atlas state of a build (subareas, localities, regions).

No SSH and no game access. Writes the state report next to the other reports of the build,
outside the repository. The game's maps are never changed (ADR-0156).

  DIR=~/.infinity-ai/knowledge/install-<fp>
  python tools/windows-lab/build_atlas_state.py --bindings $DIR/atlas-bindings.<rev>.json \
    --registry $DIR/atlas-registry.1369.pt_BR.<rev>.json \
    [--homologations knowledge/geography/1369-DR/<file>.json ...]

--homologations can be repeated (one file per curation); their records are read together.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from infinity_ai.geography.atlas_state import (  # noqa: E402
    derive_state, merge_homologations, write_state)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('bindings', 'registry'):
        ap.add_argument('--' + name, required=True, type=Path)
    ap.add_argument('--homologations', type=Path, action='append', default=[])
    args = ap.parse_args()
    paths = {n: getattr(args, n).resolve() for n in ('bindings', 'registry')}
    if len({p.parent for p in paths.values()}) != 1 or any(ROOT in p.parents for p in paths.values()):
        ap.error('the build reports must be in the same local install directory outside the repository')
    docs = {n: json.loads(p.read_text(encoding='utf-8')) for n, p in paths.items()}
    homologations = merge_homologations(
        [json.loads(p.read_text(encoding='utf-8')) for p in args.homologations])
    state = derive_state(docs['bindings'], docs['registry'], homologations=homologations)
    out = write_state(state, paths['bindings'].parent)
    print(json.dumps(state['summary'], sort_keys=True))
    for loc in state['localities']:
        print(f"{loc['locality_id']} ({loc['region_id']}): {loc['atlas_status']} "
              f"({loc['active']}/{loc['subareas']})")
    print('state_revision=' + state['state_revision'])
    print(f'state saved locally: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.2: the atlas state for the game master and the in-game file INFAIATL.lua.

No SSH and no game access. Writes the state report and the generated Lua file next to the other
reports of the build (outside the repository); installing the file is P4.3, with the game closed.

  DIR=~/.infinity-ai/knowledge/install-<fp>
  python tools/windows-lab/build_atlas_state.py --bindings $DIR/atlas-bindings.<rev>.json \
    --registry $DIR/atlas-registry.1369.pt_BR.<rev>.json --worldmaps $DIR/worldmaps.pt_BR.json \
    [--homologations knowledge/geography/1369-DR/<file>.json] [--policy GREY_UNREVEALED|CLASSIC]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from infinity_ai.geography.atlas_state import (  # noqa: E402
    POLICY_CLASSIC, POLICY_GREY, derive_state, write_state,
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('bindings', 'registry', 'worldmaps'):
        ap.add_argument('--' + name, required=True, type=Path)
    ap.add_argument('--homologations', type=Path)
    ap.add_argument('--policy', default=POLICY_GREY, choices=(POLICY_GREY, POLICY_CLASSIC))
    args = ap.parse_args()
    paths = {n: getattr(args, n).resolve() for n in ('bindings', 'registry', 'worldmaps')}
    if len({p.parent for p in paths.values()}) != 1 or any(ROOT in p.parents for p in paths.values()):
        ap.error('the build reports must be in the same local install directory outside the repository')
    docs = {n: json.loads(p.read_text(encoding='utf-8')) for n, p in paths.items()}
    homologations = (json.loads(args.homologations.read_text(encoding='utf-8'))
                     if args.homologations else None)
    state = derive_state(docs['bindings'], docs['registry'], docs['worldmaps'],
                         homologations=homologations, policy=args.policy)
    out, lua = write_state(state, paths['bindings'].parent)
    print(json.dumps(state['summary'], sort_keys=True))
    for loc in state['localities']:
        print(f"{loc['locality_id']}: {loc['atlas_status']} ({loc['active']}/{loc['subareas']})")
    print('state_revision=' + state['state_revision'])
    print(f'state saved locally: {out}')
    print(f'game file (install in P4.3, game closed): {lua}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

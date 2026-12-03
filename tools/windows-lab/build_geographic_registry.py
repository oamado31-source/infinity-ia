# SPDX-License-Identifier: Apache-2.0
"""Build a private, diagnostic atlas registry from previously collected local reports."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.geography.hierarchy import apply_hierarchy, merge_curations  # noqa: E402
from infinity_ai.geography.registry import build_registry, write_registry  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--areas', required=True, type=Path)
    ap.add_argument('--worldmaps', required=True, type=Path)
    ap.add_argument('--year', type=int, default=1369)
    ap.add_argument('--hierarchy', type=Path, action='append', default=[],
                    help='explicit versioned curation manifest; repeat for one per region')
    args = ap.parse_args()
    try:
        areas_path, wmp_path = args.areas.resolve(), args.worldmaps.resolve()
        if areas_path.parent != wmp_path.parent:
            raise ValueError('reports must belong to the same local install directory')
        if ROOT in areas_path.parents or ROOT in wmp_path.parents:
            raise ValueError('game-derived reports must stay outside the repository')
        pack = load_partition(args.year)
        report = build_registry(pack,
                                json.loads(areas_path.read_text(encoding='utf-8')),
                                json.loads(wmp_path.read_text(encoding='utf-8')))
        if args.hierarchy:
            report = apply_hierarchy(pack, report, merge_curations(
                [json.loads(p.read_text(encoding='utf-8')) for p in args.hierarchy]))
        revision = report['registry_revision'].split(':', 1)[1]
        target = areas_path.parent / (
            f"atlas-registry.{args.year}.{report['language']}.{revision[:16]}.json")
        if target.exists():
            if json.loads(target.read_text(encoding='utf-8')) != report:
                raise ValueError('existing registry differs; refusing overwrite')
        else:
            write_registry(report, target)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(f'registry error: {exc}', file=sys.stderr)
        return 1
    print(json.dumps(report['summary'], ensure_ascii=False, sort_keys=True))
    print(f"unresolved_canon_ids={len(report['unresolved_canon_ids'])}")
    print(f"unobserved_canon_area_refs={len(report['unobserved_canon_area_refs'])}")
    print(f"registry_revision={report['registry_revision']}")
    print(f'registry saved locally: {target}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

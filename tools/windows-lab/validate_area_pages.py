# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.1: read the PVRZ pages and auxiliary maps of selected areas (read-only).

  export INFINITY_LAB_SSH='ssh -i ~/.ssh/<key> -o IdentitiesOnly=yes -o BatchMode=yes -l "<user>" <vm-ip>'
  python tools/windows-lab/validate_area_pages.py \
    --dependencies ~/.infinity-ai/knowledge/install-<fp>/area-dependencies.<rev>.json \
    --areas AR0020,AR0300,AR0400,AR0406,AR0500,AR0700,AR0800,AR0900,AR1000
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from infinity_ai.bridge.manifest import build_fingerprint  # noqa: E402
from infinity_ai.gamedata.area_pages import validate_area_pages, write_area_pages  # noqa: E402
from lab_ssh import SshByteSource, live_manifest, ssh_from_env  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--dependencies', required=True, type=Path)
    ap.add_argument('--areas', required=True, help='comma-separated area RESREFs')
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    args = ap.parse_args()
    dep = args.dependencies.resolve()
    if ROOT in dep.parents:
        ap.error('the dependency report must stay outside the repository')
    dependencies = json.loads(dep.read_text(encoding='utf-8'))
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    fp = build_fingerprint(live_manifest(ssh, args.game_root, 'inventory-manifest.json'))
    report = validate_area_pages(SshByteSource(ssh, args.game_root), dependencies,
                                 [a.strip() for a in args.areas.split(',') if a.strip()],
                                 build_fingerprint=fp)
    if fp != build_fingerprint(live_manifest(ssh, args.game_root, 'inventory-manifest.json')):
        raise ValueError('build changed during collection; report not saved')
    out = write_area_pages(report, dep.parent)
    print(json.dumps(report['summary'], sort_keys=True))
    for area in report['areas']:
        print(f"{area['resref']}: {area['status']} pages {area['pages_ok']}/{len(area['pages'])}"
              + (f" issues {','.join(area['issues'])}" if area['issues'] else ''))
    print('pages_revision=' + report['pages_revision'])
    print(f'pages saved locally: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

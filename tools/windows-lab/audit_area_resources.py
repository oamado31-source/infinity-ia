# SPDX-License-Identifier: Apache-2.0
"""Audit ARE resources in the lab copy against the existing local inventory."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.bridge.manifest import build_fingerprint
from infinity_ai.gamedata.area_audit import audit_areas, write_audit
from lab_ssh import SshByteSource, live_manifest, ssh_from_env


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--areas', type=Path, required=True)
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    args = ap.parse_args()
    path = args.areas.resolve()
    if ROOT in path.parents:
        ap.error('inventory must stay outside the repository')
    inventory = json.loads(path.read_text(encoding='utf-8'))
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    fingerprint = build_fingerprint(live_manifest(ssh, args.game_root, 'inventory-manifest.json'))
    report = audit_areas(SshByteSource(ssh, args.game_root), inventory,
                         build_fingerprint=fingerprint)
    after = build_fingerprint(live_manifest(ssh, args.game_root, 'inventory-manifest.json'))
    if after != fingerprint:
        raise ValueError('build changed during collection; report not saved')
    target = write_audit(report, path.parent)
    print(json.dumps(report['summary'], sort_keys=True))
    print('audit_revision=' + report['audit_revision'])
    print(f'audit saved locally: {target}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

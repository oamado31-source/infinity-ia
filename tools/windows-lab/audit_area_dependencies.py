# SPDX-License-Identifier: Apache-2.0
"""Read selected map dependencies for the previously audited build."""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from infinity_ai.bridge.manifest import build_fingerprint
from infinity_ai.gamedata.area_dependencies import audit_dependencies, write_dependencies
from lab_ssh import SshByteSource, live_manifest, ssh_from_env


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--audit',required=True,type=Path)
    ap.add_argument('--registry',required=True,type=Path)
    ap.add_argument('--game-root',default=r'C:\InfinityLab\BG2EE-P1')
    args=ap.parse_args()
    a,r=args.audit.resolve(),args.registry.resolve()
    if a.parent!=r.parent or ROOT in a.parents or ROOT in r.parents:
        ap.error('reports must be in the same local install directory outside the repository')
    audit=json.loads(a.read_text(encoding='utf-8'))
    registry=json.loads(r.read_text(encoding='utf-8'))
    ssh=ssh_from_env('INFINITY_LAB_SSH')
    fp=build_fingerprint(live_manifest(ssh,args.game_root,'inventory-manifest.json'))
    result=audit_dependencies(SshByteSource(ssh,args.game_root),audit,registry,build_fingerprint=fp)
    if fp!=build_fingerprint(live_manifest(ssh,args.game_root,'inventory-manifest.json')):
        raise ValueError('build changed during collection; report not saved')
    out=write_dependencies(result,a.parent)
    print(json.dumps(result['summary'],sort_keys=True))
    print('dependency_revision='+result['dependency_revision'])
    print(f'dependencies saved locally: {out}')
    return 0


if __name__=='__main__':
    sys.exit(main())

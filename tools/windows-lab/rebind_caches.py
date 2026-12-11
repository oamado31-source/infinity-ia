# SPDX-License-Identifier: Apache-2.0
"""CR-2026-039 / ADR-0153 lab helper: carry the local caches to a new build fingerprint.

Appending our lines to the lab's dialog.tlk changes the build fingerprint (the tlk is one of the
game's files), and every local cache checks it: the encyclopedia, the knowledge, the resources,
the creature registry and the quest catalog. Their content stays valid (only lines were appended
at the end; no string of the game moved), so they are copied to the new fingerprint with only that
field changed, and the creature registries are merged. The old folders stay as they were.

  python tools/windows-lab/rebind_caches.py sha256:<old> sha256:<new>
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HOME = Path.home() / '.infinity-ai'


def short(fp: str) -> str:
    return 'install-' + fp.split(':', 1)[-1][:16]


# The caches of the other tools (dialogue, encyclopedia, creatures). The atlas files (knowledge/)
# are read by the curated build of the area classes, never by the live fingerprint (S3m, 2026-12-10).
OTHER_KINDS = ('encyclopedia', 'resources', 'templates')


def other_caches(fp: str, home: Path = HOME) -> list[str]:
    """The kinds of cache, other than the atlas's, that exist for build `fp`: only these need
    rebind() when a change to dialog.tlk moves the live fingerprint."""
    return [k for k in OTHER_KINDS if (home / k / short(fp)).exists()]


def rebind(old: str, new: str, home: Path = HOME) -> list[str]:
    """Copy every cache folder of `old` to `new` (fingerprint field replaced); merge the creature
    registry (entries of `new` win); update the quest catalog. Returns what changed."""
    done: list[str] = []
    if old == new:
        return done
    o, n = short(old), short(new)
    for kind in ('encyclopedia', 'knowledge', 'resources'):
        src, dst = home / kind / o, home / kind / n
        if not src.exists() or dst.exists():
            continue
        shutil.copytree(src, dst)
        for f in dst.rglob('*.json'):
            text = f.read_text(encoding='utf-8')
            if old in text:
                f.write_text(text.replace(old, new), encoding='utf-8')
        done.append(kind)
    old_t, new_t = home / 'templates' / o / 'templates.json', home / 'templates' / n / 'templates.json'
    if old_t.exists():
        base = json.loads(old_t.read_text())
        cur = json.loads(new_t.read_text()) if new_t.exists() else {**base, 'templates': []}
        mine = {e['resref']: e for e in cur['templates']}
        merged = [mine.pop(e['resref'], e) for e in base['templates']] + list(mine.values())
        cur.update(build_fingerprint=new, templates=merged)
        new_t.parent.mkdir(parents=True, exist_ok=True)
        new_t.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + '\n')
        done.append(f'templates ({len(merged)})')
    cat = home / 'quests' / 'catalog.json'
    if cat.exists() and old in cat.read_text(encoding='utf-8'):
        cat.write_text(cat.read_text(encoding='utf-8').replace(old, new), encoding='utf-8')
        done.append('catalog')
    return done


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    print('migrado:', rebind(sys.argv[1], sys.argv[2]) or 'nada')

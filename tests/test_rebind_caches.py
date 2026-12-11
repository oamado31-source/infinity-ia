# SPDX-License-Identifier: Apache-2.0
"""ADR-0153 / CR-2026-039: the local caches carried to the new build fingerprint."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'windows-lab'))

from rebind_caches import other_caches, rebind, short  # noqa: E402

OLD, NEW = 'sha256:' + 'a' * 64, 'sha256:' + 'b' * 64


class RebindTests(unittest.TestCase):
    def test_caches_follow_the_fingerprint_and_the_old_stay(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / 'knowledge' / short(OLD)).mkdir(parents=True)
            (home / 'knowledge' / short(OLD) / 'areas.json').write_text(
                json.dumps({'build_fingerprint': OLD, 'areas': [1]}))
            (home / 'templates' / short(OLD)).mkdir(parents=True)
            (home / 'templates' / short(OLD) / 'templates.json').write_text(json.dumps(
                {'build_fingerprint': OLD, 'templates': [{'resref': 'IAPIRCV', 'v': 1},
                                                         {'resref': 'IADORAN', 'v': 1}]}))
            (home / 'templates' / short(NEW)).mkdir(parents=True)
            (home / 'templates' / short(NEW) / 'templates.json').write_text(json.dumps(
                {'build_fingerprint': NEW, 'templates': [{'resref': 'IADORAN', 'v': 2}]}))
            done = rebind(OLD, NEW, home)
            self.assertIn('knowledge', done)
            moved = json.loads((home / 'knowledge' / short(NEW) / 'areas.json').read_text())
            self.assertEqual(moved, {'build_fingerprint': NEW, 'areas': [1]})
            self.assertTrue((home / 'knowledge' / short(OLD) / 'areas.json').exists())
            reg = json.loads((home / 'templates' / short(NEW) / 'templates.json').read_text())
            self.assertEqual({e['resref']: e['v'] for e in reg['templates']},
                             {'IAPIRCV': 1, 'IADORAN': 2})          # the rebuilt one wins
            self.assertEqual(rebind(OLD, OLD, home), [])

    def test_only_the_other_tools_caches_ask_for_a_rebind(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / 'knowledge' / short(OLD)).mkdir(parents=True)     # the atlas: never
            self.assertEqual(other_caches(OLD, home), [])
            (home / 'templates' / short(OLD)).mkdir(parents=True)
            (home / 'encyclopedia' / short(OLD)).mkdir(parents=True)
            self.assertEqual(other_caches(OLD, home), ['encyclopedia', 'templates'])
            self.assertEqual(other_caches(NEW, home), [])


if __name__ == '__main__':
    unittest.main()

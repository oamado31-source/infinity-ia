# SPDX-License-Identifier: Apache-2.0
"""CR-2026-039: our people's names appended to a TLK, the game's strings untouched."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.tlk import TlkError, append_strings, strings  # noqa: E402


def tlk(texts):
    """A small TLK V1 made here (no game data)."""
    table, blob = bytearray(), bytearray()
    for t in texts:
        raw = t.encode('utf-8')
        table += struct.pack('<H8sIIII', 1 if raw else 0, b'', 0, 0, len(blob), len(raw))
        blob += raw
    base = 18 + 26 * len(texts)
    return b'TLK V1  ' + struct.pack('<HII', 0, len(texts), base) + bytes(table) + bytes(blob)


class TlkTests(unittest.TestCase):
    def test_names_are_appended_and_the_old_strings_stay(self):
        old = tlk(['', 'Comerciante', 'Pescador', 'Mãe'])
        new, refs = append_strings(old, ['Doran Vell', 'Tobin', 'Pescador'])
        self.assertEqual(strings(new)[:4], ['', 'Comerciante', 'Pescador', 'Mãe'])   # untouched
        self.assertEqual(strings(new)[4:], ['Doran Vell', 'Tobin'])
        self.assertEqual(refs, {'Doran Vell': 4, 'Tobin': 5, 'Pescador': 2})          # reused
        self.assertEqual(new[-len('Tobin'):], b'Tobin')
        self.assertTrue(new.startswith(b'TLK V1  '))

    def test_running_twice_adds_nothing(self):
        once, refs = append_strings(tlk(['a']), ['Saelra Maré-Rubra'])
        twice, again = append_strings(once, ['Saelra Maré-Rubra'])
        self.assertEqual(once, twice)
        self.assertEqual(refs, again)
        self.assertEqual(strings(twice), ['a', 'Saelra Maré-Rubra'])

    def test_not_a_tlk_is_refused(self):
        with self.assertRaises(TlkError):
            append_strings(b'XXXX', ['Tobin'])
        broken = bytearray(tlk(['a']))
        struct.pack_into('<I', broken, 0x0E, 99)          # the table and the data disagree
        with self.assertRaises(TlkError):
            strings(bytes(broken))


if __name__ == '__main__':
    unittest.main()

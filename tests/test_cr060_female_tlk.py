# SPDX-License-Identifier: Apache-2.0
"""CR-2026-060: dialogf.tlk (a female protagonist's text) kept in step with dialog.tlk."""
import json
import struct
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools' / 'windows-lab'))
sys.path.insert(0, str(ROOT / 'tests'))

from infinity_ai.gamedata.tlk import (TlkError, append_strings, mirror, plain_tail,  # noqa: E402
                                      replace_string, strings)
from test_tlk_names import tlk  # noqa: E402

import tlk_names  # noqa: E402


def entry(data, i):
    return struct.unpack_from('<H8sIIII', data, 18 + 26 * i)


class MirrorTests(unittest.TestCase):
    def test_the_missing_tail_is_copied_and_the_female_lines_stay(self):
        male = tlk(['', 'Ele é bravo', 'Comum', 'Saelra', 'Guarda do lorde'])
        female = tlk(['', 'Ela é brava', 'Comum'])
        out = mirror(male, female)
        self.assertEqual(strings(out), ['', 'Ela é brava', 'Comum', 'Saelra', 'Guarda do lorde'])
        self.assertTrue(out.startswith(female[:10]))                 # signature and language
        self.assertEqual(mirror(male, out), out)                     # running twice adds nothing

    def test_a_plain_tail_is_the_same_bytes_as_the_lab_append(self):
        male = tlk(['a', 'b', 'Tobin', 'Doran Vell'])
        female = tlk(['a', 'B'])
        self.assertEqual(plain_tail(male, female), ['Tobin', 'Doran Vell'])
        self.assertEqual(mirror(male, female), append_strings(female, ['Tobin', 'Doran Vell'])[0])

    def test_sound_and_flags_go_along(self):
        male = bytearray(tlk(['a', 'grito']))
        struct.pack_into('<H8s', male, 18 + 26, 3, b'SND01')
        out = mirror(bytes(male), tlk(['a']))
        self.assertEqual(entry(out, 1)[:2], (3, b'SND01\0\0\0'))
        self.assertIsNone(plain_tail(bytes(male), tlk(['a'])))      # not plain: whole file

    def test_checked_entries_follow_the_default_text(self):
        male = replace_string(tlk(['Unreachable', 'Ele', 'Hours']), 0, 'Inacessível')
        male = replace_string(male, 2, 'Horas')
        female = tlk(['Unreachable', 'Ela', 'Hours'])
        self.assertEqual(strings(mirror(male, female, (0, 2))), ['Inacessível', 'Ela', 'Horas'])
        self.assertEqual(strings(mirror(male, female)), ['Unreachable', 'Ela', 'Hours'])

    def test_a_female_longer_than_the_default_is_refused(self):
        with self.assertRaises(TlkError):
            mirror(tlk(['a']), tlk(['a', 'b']))
        with self.assertRaises(TlkError):
            mirror(tlk(['a']), tlk(['a']), (5,))


class FakeVm:
    """The lab's two TLK files, and the PowerShell the tool sends, played here."""

    def __init__(self, files):
        self.files, self.calls = dict(files), []

    def size(self, rel):
        return len(self.files[rel]) if rel in self.files else None

    def read(self, rel, off, n):
        return self.files[rel][off:off + n]

    def run_ps(self, ssh, script, timeout=300, stdin=None):
        self.calls.append(script.strip().split('\n')[0][:40])
        rel = 'lang/pt_BR/dialogf.tlk'
        if script.startswith('Test-Path'):
            return 'True' if rel + '.infai-orig' in self.files else 'False'
        if script.startswith('Copy-Item'):
            self.files[rel + '.infai-orig'] = self.files[rel]
            return ''
        if '$names' in script:                  # APPEND_PS: the plain append, no dedupe
            data, texts = self.files[rel], json.loads(stdin)
            for t in texts:
                data = append_strings(data, [t])[0] if t not in strings(data) else data + b'!'
            self.files[rel] = data
            return ''
        raise AssertionError(script)

    def write(self, ssh, target, data, timeout=120):
        self.calls.append('write_file_chunked')
        self.files['lang/pt_BR/dialogf.tlk'] = data


class SyncFemaleTests(unittest.TestCase):
    def run_sync(self, vm, male, check=()):
        reg = {}
        with mock.patch.object(tlk_names, 'SshByteSource', lambda ssh, root: vm), \
                mock.patch.object(tlk_names, 'run_ps', vm.run_ps), \
                mock.patch.object(tlk_names, 'write_file_chunked', vm.write):
            ok = tlk_names.sync_female([], r'C:\G', 'pt_BR', male, reg, check)
        return ok, reg

    def test_a_plain_tail_is_appended_in_the_vm_and_the_original_kept_once(self):
        male, female = tlk(['a', 'b', 'Tobin']), tlk(['a', 'B'])
        vm = FakeVm({'lang/pt_BR/dialogf.tlk': female})
        ok, reg = self.run_sync(vm, male)
        self.assertTrue(ok)
        self.assertEqual(vm.files['lang/pt_BR/dialogf.tlk'], mirror(male, female))
        self.assertEqual(vm.files['lang/pt_BR/dialogf.tlk.infai-orig'], female)
        self.assertIn('female_original_sha256', reg)
        self.assertNotIn('write_file_chunked', vm.calls)
        ok, reg = self.run_sync(vm, male)                       # in step: nothing written
        self.assertTrue(ok)
        self.assertEqual(reg, {})

    def test_a_checked_entry_writes_the_whole_file(self):
        male = replace_string(tlk(['Unreachable', 'x']), 0, 'Inacessível')
        vm = FakeVm({'lang/pt_BR/dialogf.tlk': tlk(['Unreachable', 'x'])})
        ok, _ = self.run_sync(vm, male, (0,))
        self.assertTrue(ok)
        self.assertIn('write_file_chunked', vm.calls)
        self.assertEqual(strings(vm.files['lang/pt_BR/dialogf.tlk']), ['Inacessível', 'x'])

    def test_a_language_without_a_female_file_needs_nothing(self):
        vm = FakeVm({})
        self.assertEqual(self.run_sync(vm, tlk(['a'])), (True, {}))
        self.assertEqual(vm.calls, [])

    def test_a_write_that_does_not_match_is_reported(self):
        male, female = tlk(['a', 'Tobin', 'Tobin']), tlk(['a'])   # the VM append differs
        vm = FakeVm({'lang/pt_BR/dialogf.tlk': female})
        ok, _ = self.run_sync(vm, male)
        self.assertFalse(ok)


if __name__ == '__main__':
    unittest.main()

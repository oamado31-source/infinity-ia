# SPDX-License-Identifier: Apache-2.0
"""The Sunset Vale (quests 2 and 3 of the maintainer's campaign): Corm Orp, Darkhold, Hluthvar
and their people are regional knowledge of the Vale; only the halfling goddess is known
everywhere."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.canon.gate import CanonStatus, assess  # noqa: E402
from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.memory.common_knowledge import identity_knowledge, named_in, realm_of  # noqa: E402

PACK = load_partition(1369)
BUILD = frozenset(a for e in PACK.entries.values() for a in e.area_resrefs)
VALE = {'region:sunset-vale', 'place:corm-orp', 'place:darkhold', 'char:alliya-macanester',
        'char:dundast-hultel',
        # quest 3, A Vigília de Hluthvar (checked 2026-12-20)
        'place:hluthvar', 'place:house-of-the-guardian', 'place:watchful-eye',
        'char:maurandyr', 'char:irythimm-trist'}


def known(**kw):
    return identity_knowledge(PACK, campaign_year=1369, build_areas=BUILD, **kw)


class SunsetValeTests(unittest.TestCase):
    def test_the_lote_passes_the_gate(self):
        for entry_id in VALE | {'char:sheela-peryroyl'}:
            with self.subTest(entry=entry_id):
                gate = assess(PACK, entry_id, campaign_year=1369, build_areas=BUILD)
                self.assertIs(gate.status, CanonStatus.CANON_OK)

    def test_a_vale_of_the_sword_coast(self):
        self.assertEqual(PACK.get('region:sunset-vale').region_id, 'region:sword-coast')
        for entry_id in VALE - {'region:sunset-vale'}:
            self.assertEqual(PACK.get(entry_id).region_id, 'region:sunset-vale')
        self.assertEqual(PACK.get('char:sheela-peryroyl').region_id, 'region:faerun')
        self.assertEqual(realm_of(PACK, 'region:sunset-vale'), 'region:sword-coast')

    def test_someone_of_the_vale_knows_it_and_someone_of_athkatla_does_not(self):
        vale, _ = known(homeland=None, home='region:sunset-vale')
        self.assertTrue(VALE <= set(vale))
        athkatla, _ = known(homeland=None, home='region:athkatla')
        self.assertFalse((VALE - {'region:sunset-vale'}) & set(athkatla))
        self.assertIn('char:sheela-peryroyl', athkatla)     # the goddess is known everywhere

    def test_either_name_finds_the_entry(self):
        cases = {'region:sunset-vale': ('Conhece o Vale do Pôr do Sol?', 'E o Sunset Vale?'),
                 'place:corm-orp': ('Já foi a Corm Orp?',),
                 'place:darkhold': ('O que sabe de Darkhold?',),
                 'place:hluthvar': ('Já foi a Hluthvar?',),
                 'place:house-of-the-guardian': ('E a Casa do Guardião?',),
                 'place:watchful-eye': ('Conhece o Olho Vigilante?',),
                 'char:maurandyr': ('Quem é Maurandyr?',),
                 'char:irythimm-trist': ('O Trist vende cavalos?',)}
        for entry_id, questions in cases.items():
            for question in questions:
                with self.subTest(question=question):
                    self.assertIn(entry_id, named_in(PACK, PACK.entries, question))


if __name__ == '__main__':
    unittest.main()

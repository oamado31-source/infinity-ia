# SPDX-License-Identifier: Apache-2.0
"""SPEC-017 F5: the sea fare rule (knowledge/geography/1369-DR/passagens-por-mar.v1.json)."""
from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEO = ROOT / 'knowledge' / 'geography' / '1369-DR'


class SeaFaresFileTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((GEO / 'passagens-por-mar.v1.json').read_text(encoding='utf-8'))
        self.corrections = json.loads((GEO / 'correcoes-mapa.v1.json').read_text(encoding='utf-8'))
        self.sources = {p.stem for p in (ROOT / 'knowledge' / 'sources').glob('*.json')}

    def test_the_classes_add_up(self):
        for name, c in self.doc['rule']['classes'].items():
            with self.subTest(cls=name):
                self.assertEqual(c['per_day_cp'], sum(c['parts'].values()))
        self.assertEqual(self.doc['rule']['classes']['deck']['per_day_cp'], 15)    # 5 pc + 1 pp
        self.assertEqual(self.doc['rule']['classes']['cabin']['per_day_cp'], 80)   # 5 pp + 3 pp

    def test_each_route_is_a_map_link_with_its_fares(self):
        links = {(l['from'], l['to']): l['hours'] for l in self.corrections['links']}
        per_day = self.doc['rule']['hours_per_sea_day']
        classes = self.doc['rule']['classes']
        for r in self.doc['routes']:
            with self.subTest(route=(r['from'], r['to'])):
                self.assertEqual(links[(r['from'], r['to'])], r['hours'])
                self.assertEqual(r['days'], math.ceil(r['hours'] / per_day))
                self.assertEqual(r['deck_cp'], r['days'] * classes['deck']['per_day_cp'])
                self.assertEqual(r['cabin_cp'], r['days'] * classes['cabin']['per_day_cp'])

    def test_the_f5_decisions(self):
        d = self.doc['decided_for_f5']
        self.assertEqual((d['validity'], d['seller']), ('one_trip', 'port_npc_or_ours'))
        self.assertEqual(d['decided_by'], 'mantenedor')
        self.assertFalse(any('viagem só' in item for item in self.doc['open_for_f5']))

    def test_sources_and_curation(self):
        for e in self.doc['rule']['evidence']:
            self.assertIn(e['source_id'], self.sources)
        self.assertEqual(self.doc['curation']['checked_by'], 'mantenedor')


if __name__ == '__main__':
    unittest.main()

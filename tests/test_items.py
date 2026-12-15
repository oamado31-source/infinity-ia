# SPDX-License-Identifier: Apache-2.0
"""ADR-0160 (piece 3): items of ours, copied from a mould of the game with our texts."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.actions.gateway import ActionError  # noqa: E402
from infinity_ai.actions.items import build_item, item_texts, parse_items  # noqa: E402

LETTER = {'resref': 'iacarta', 'like': 'OHNNOTE2', 'name': 'Carta de Hluthvar',
          'description': 'Uma carta selada.'}
SYMBOL = {'resref': 'IASIMBOL', 'like': 'BELT13', 'name': 'Símbolo Sagrado de Helm',
          'description': 'Um olho aberto numa manopla.', 'lore': 5}


def mould() -> bytes:
    """A game item with a price, an enchantment, flags, one ability and two equip effects."""
    d = bytearray(0x72 + 0x38 + 2 * 0x30)
    d[0:8] = b'ITM V1  '
    struct.pack_into('<II', d, 0x08, 111, 222)
    d[0x10:0x18] = b'OTHER\0\0\0'
    struct.pack_into('<IH', d, 0x18, 0x02 | 0x04 | 0x10 | 0x40, 10)            # flags, type ring
    d[0x3A:0x42] = b'IHELMSYM'                                                 # inventory icon
    struct.pack_into('<I', d, 0x34, 500)
    struct.pack_into('<H', d, 0x38, 1)
    struct.pack_into('<H', d, 0x42, 50)
    struct.pack_into('<I', d, 0x4C, 1)                                         # weight
    struct.pack_into('<II', d, 0x50, 333, 444)
    struct.pack_into('<I', d, 0x60, 2)
    struct.pack_into('<IHIHH', d, 0x64, 0x72, 1, 0x72 + 0x38, 0, 2)
    return bytes(d)


class ItemTests(unittest.TestCase):
    def test_our_item_keeps_the_mould_look_with_our_texts_and_nothing_that_acts(self):
        letter, = parse_items([LETTER])
        refs = {t: 900 + i for i, t in enumerate(item_texts((letter,)))}
        d = build_item(mould(), letter, refs)
        self.assertEqual(len(d), 0x72)
        self.assertEqual(struct.unpack_from('<II', d, 0x08), (900, 900))       # one name
        self.assertEqual(struct.unpack_from('<II', d, 0x50), (901, 901))       # one text
        self.assertEqual(d[0x10:0x18], bytes(8))                               # no replacement
        flags, kind = struct.unpack_from('<IH', d, 0x18)
        self.assertEqual((flags, kind), (0x04 | 0x08, 10))                     # movable, shown
        self.assertEqual(d[0x3A:0x42], b'IHELMSYM')                            # the mould's icon
        self.assertEqual(struct.unpack_from('<I', d, 0x34)[0], 0)              # no price
        self.assertEqual(struct.unpack_from('<H', d, 0x42)[0], 0)              # lore 0
        self.assertEqual(struct.unpack_from('<I', d, 0x4C)[0], 1)              # the mould's weight
        self.assertEqual(struct.unpack_from('<I', d, 0x60)[0], 0)              # no enchantment
        self.assertEqual(struct.unpack_from('<IHIHH', d, 0x64), (0x72, 0, 0x72, 0, 0))

    def test_unidentified_texts_and_lore_when_given(self):
        item, = parse_items([dict(SYMBOL, unidentified_name='Símbolo',
                                  unidentified_description='Pesado.')])
        refs = {t: i for i, t in enumerate(item_texts((item,)))}
        d = build_item(mould(), item, refs)
        self.assertEqual(struct.unpack_from('<II', d, 0x08),
                         (refs['Símbolo'], refs['Símbolo Sagrado de Helm']))
        self.assertEqual(struct.unpack_from('<H', d, 0x42)[0], 5)

    def test_an_armour_shield_or_helmet_of_ours_may_set_its_own_colours_and_nothing_else(self):
        shield, = parse_items([dict(LETTER, resref='IAESCUDO', colors={'major': 28, 'metal': 30})])
        m = bytearray(mould())
        struct.pack_into('<H', m, 0x1C, 12)                                    # a shield
        d = build_item(bytes(m), shield, {t: 1 for t in item_texts((shield,))})
        self.assertEqual(struct.unpack_from('<IHIHH', d, 0x64), (0x72, 0, 0x72, 0, 2))
        effs = [struct.unpack_from('<HBBIIB', d, 0x72 + 0x30 * k) for k in range(2)]
        self.assertEqual(effs, [(7, 1, 0, 30, 0x20, 2), (7, 1, 0, 28, 0x22, 2)])
        self.assertEqual(len(d), 0x72 + 0x60)
        with self.assertRaises(ActionError):                                    # a ring: no look
            build_item(mould(), shield, {t: 1 for t in item_texts((shield,))})
        for bad in ({'cape': 3}, {'major': 256}, {'major': True}, ['major']):
            with self.assertRaises(ActionError, msg=bad):
                parse_items([dict(LETTER, colors=bad)])

    def test_refusals(self):
        for bad in ([dict(LETTER, resref='CARTA')], [dict(LETTER, like='IACARTA')],
                    [dict(LETTER, name='')], [dict(LETTER, lore=101)], [LETTER, LETTER],
                    [dict(LETTER, lore=True)], {'x': 1}):
            with self.assertRaises(ActionError, msg=bad):
                parse_items(bad)
        self.assertEqual(parse_items(None), ())
        letter, = parse_items([LETTER])
        with self.assertRaises(ActionError):
            build_item(b'CRE V1.0' + bytes(0x80), letter, {t: 1 for t in item_texts((letter,))})
        with self.assertRaises(ActionError):
            build_item(mould(), letter, {})


if __name__ == '__main__':
    unittest.main()

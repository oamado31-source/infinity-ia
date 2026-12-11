# SPDX-License-Identifier: Apache-2.0
"""The kingdom names on the world map: the TrueType reader and rasteriser, the ink, the dashed
borders, the tile palettes and the curated blocks."""
import hashlib
import struct
import unittest

from infinity_ai.geography.map_lettering import (
    KINGDOMS_SCHEMA, FontError, apply_kingdoms, dashed, median_cut, paint, read_font, render,
    stamp,
)
from infinity_ai.geography.map_retouch import RetouchError, read_mos

from test_map_retouch import BEIGE, GROUND, RIVER, build_mos, scene


def tiny_font() -> bytes:
    """A TrueType font of 1000 units per em with two glyphs: .notdef (empty) and 'A', a square
    from (100, 0) to (600, 500) whose top edge bulges up through an off-curve point; 'A' advances
    700 and the pair A-A kerns by -100."""
    pts = [(100, 0, 1), (100, 500, 1), (350, 700, 0), (600, 500, 1), (600, 0, 1)]
    flags, xs, ys, px, py = bytearray(), bytearray(), bytearray(), 0, 0
    for x, y, on in pts:
        flags.append(on)
        xs += struct.pack('>h', x - px)
        ys += struct.pack('>h', y - py)
        px, py = x, y
    glyph_a = (struct.pack('>hhhhh', 1, 100, 0, 600, 700) + struct.pack('>H', len(pts) - 1)
               + struct.pack('>H', 0) + bytes(flags) + bytes(xs) + bytes(ys))
    if len(glyph_a) % 2:
        glyph_a += b'\0'
    glyf = glyph_a
    loca = struct.pack('>3H', 0, 0, len(glyph_a) // 2)
    head = (struct.pack('>IIIIHH', 0x10000, 0x10000, 0, 0x5F0F3CF5, 0, 1000) + bytes(16)
            + struct.pack('>hhhhHHhhh', 0, 0, 700, 700, 0, 8, 2, 0, 0))
    hhea = struct.pack('>Ihhh', 0x10000, 800, -200, 0) + bytes(24) + struct.pack('>H', 2)
    maxp = struct.pack('>IH', 0x5000, 2)
    hmtx = struct.pack('>HhHh', 500, 0, 700, 100)
    segs = [(0x41, 0x41, 1 - 0x41), (0xFFFF, 0xFFFF, 1)]
    seg = struct.pack('>HHHH', 2 * 2, 4, 1, 0)
    sub = (seg + b''.join(struct.pack('>H', e) for e, _, _ in segs) + b'\0\0'
           + b''.join(struct.pack('>H', s) for _, s, _ in segs)
           + b''.join(struct.pack('>h', d) for _, _, d in segs) + b'\0\0\0\0')
    fmt4 = struct.pack('>HHH', 4, 6 + len(sub), 0) + sub
    cmap = struct.pack('>HHHHI', 0, 1, 3, 1, 12) + fmt4
    kern = struct.pack('>HH', 0, 1) + struct.pack('>HHH', 0, 14 + 6, 1) + struct.pack('>HHHH', 1, 6, 0, 0) \
        + struct.pack('>HHh', 1, 1, -100)
    tables = {'cmap': cmap, 'glyf': glyf, 'head': head, 'hhea': hhea, 'hmtx': hmtx,
              'kern': kern, 'loca': loca, 'maxp': maxp}
    n = len(tables)
    out = struct.pack('>IHHHH', 0x10000, n, 0, 0, 0)
    off = 12 + 16 * n
    body = b''
    for tag in sorted(tables):
        data = tables[tag]
        out += struct.pack('>4sIII', tag.encode(), 0, off + len(body), len(data))
        body += data + b'\0' * (-len(data) % 4)
    return out + body


class FontTests(unittest.TestCase):
    def test_a_file_that_is_not_truetype_is_refused(self):
        with self.assertRaises(FontError):
            read_font(b'OTTO' + bytes(40))

    def test_the_character_map_the_advance_and_the_kerning_are_read(self):
        f = read_font(tiny_font())
        self.assertEqual(f.units, 1000)
        self.assertEqual(f.glyph_id('A'), 1)
        self.assertEqual(f.glyph_id('B'), 0)
        self.assertEqual(f.advance(1), 700)
        self.assertEqual(f.kerning[(1, 1)], -100)

    def test_the_glyph_fills_its_square_and_its_curve(self):
        f = read_font(tiny_font())
        m = render(f, 'A', 100, pad=0)            # 0.1 px per unit; baseline at y = 80
        self.assertEqual(m.at(35, 60), 255)       # inside the square
        self.assertEqual(m.at(3, 60), 0)          # left of it
        self.assertGreater(m.at(35, 27), 0)       # the bulge above the square's top (y = 30)
        self.assertEqual(m.at(12, 25), 0)         # outside the bulge, near the corner

    def test_kerning_and_tracking_move_the_second_letter(self):
        f = read_font(tiny_font())
        plain = render(f, 'AA', 100, pad=0).width
        spaced = render(f, 'AA', 100, tracking=0.2, pad=0).width
        self.assertEqual(spaced - plain, 20)
        self.assertLess(plain, 2 * 70)            # the -100 kerning pulls the pair together


class InkTests(unittest.TestCase):
    def test_the_ink_and_the_halo_blend_over_the_ground(self):
        f = read_font(tiny_font())
        mask = render(f, 'A', 100, pad=6)
        layer = {}
        stamp(layer, lambda x, y: GROUND, mask, (50, 50), (120, 20, 20), opacity=1.0,
              halo=(240, 230, 200), halo_opacity=0.5, halo_r=3)
        x0, y0 = 50 - mask.width // 2, 50 - mask.height // 2
        self.assertEqual(layer[(x0 + 6 + 35, y0 + 6 + 60)], (120, 20, 20))
        edge = layer[(x0 + 6 + 8, y0 + 6 + 60)]   # just left of the letter: halo only
        self.assertGreater(sum(edge), sum(GROUND))

    def test_the_dashed_line_has_gaps_and_skips_its_breaks(self):
        layer = {}
        dashed(layer, lambda x, y: GROUND, [(0, 10), (100, 10)], (0, 0, 0), width=3, dash=10,
               gap=10, opacity=1.0, breaks=[(60, 0, 79, 20)])
        on = [x for x in range(100) if (x, 10) in layer]
        self.assertIn(5, on)
        self.assertNotIn(15, on)                  # a gap
        self.assertIn(45, on)
        self.assertNotIn(65, on)                  # a dash inside the break
        self.assertNotIn((10, 14), layer)         # 3 px wide

    def test_a_border_stops_at_the_sea(self):
        from infinity_ai.geography.map_lettering import is_water
        sea, ground = (49, 64, 98), GROUND
        layer = {}
        dashed(layer, lambda x, y: sea if x < 50 else ground, [(0, 10), (100, 10)], (0, 0, 0),
               width=3, dash=100, gap=1, opacity=1.0,
               skip=lambda x, y: is_water(sea if x < 50 else ground))
        self.assertNotIn((20, 10), layer)
        self.assertIn((70, 10), layer)
        self.assertTrue(is_water((96, 157, 159)))       # the shallows
        self.assertFalse(is_water((123, 146, 148)))     # snow
        self.assertFalse(is_water((65, 85, 90)))        # a river, crossed by the line

    def test_median_cut_keeps_at_most_the_asked_colours(self):
        colours = {(r, g, 50): 1 + r % 3 for r in range(0, 256, 8) for g in range(0, 256, 8)}
        pal = median_cut(colours, 16)
        self.assertLessEqual(len(pal), 16)
        few = {(1, 2, 3): 5, (9, 9, 9): 1}
        self.assertEqual(sorted(median_cut(few, 16)), sorted(few))

    def test_painting_gives_the_tile_a_palette_with_the_ink(self):
        raw = build_mos(scene())
        m = read_mos(raw)
        layer = {(x, y): (130, 10, 10) for x in range(20, 28) for y in range(20, 28)}
        tiles = paint(m, layer)
        self.assertEqual(tiles, 1)
        self.assertEqual(m.rgb(24, 24), (130, 10, 10))
        self.assertEqual(m.rgb(5, 5), GROUND)
        out = m.to_bytes()
        self.assertEqual(len(out), len(raw))
        self.assertEqual(out[-16 * 16:], raw[-16 * 16:])      # a far tile stays byte for byte


class KingdomTests(unittest.TestCase):
    def recipe(self, font: bytes, **kw):
        r = {'schema': KINGDOMS_SCHEMA,
             'style': {'font_file': 'tiny.ttf', 'font_sha256': hashlib.sha256(font).hexdigest(),
                       'ink': [120, 20, 20], 'halo': None},
             'grow': [2, 2, 2, 2],
             'blocks': [{'name': 'bloco', 'curation': {'checked_by': 'mantenedor'},
                         'erase': [{'name': 'faixa', 'box': [50, 40, 109, 55], 'donor': [0, -36]}],
                         'labels': [{'name': 'A', 'text': 'A', 'center': [130, 70], 'size': 40}],
                         'borders': [{'name': 'linha', 'points': [[0, 90], [159, 90]]}]},
                        {'name': 'rascunho', 'labels': [{'name': 'B', 'text': 'A',
                                                         'center': [20, 20], 'size': 40}]}]}
        r.update(kw)
        return r

    def test_only_approved_blocks_are_written(self):
        font = tiny_font()
        m = read_mos(build_mos(scene()))
        s = apply_kingdoms(m, self.recipe(font), font)
        self.assertEqual(s['blocks'], ['bloco'])
        self.assertEqual(s['skipped'], ['rascunho'])
        self.assertEqual(s['names'], ['A'])
        self.assertEqual(s['erased'], ['faixa'])
        self.assertNotEqual(m.rgb(130, 72), GROUND)          # the letter
        self.assertEqual(m.rgb(20, 20), GROUND)              # the draft's letter is not there

    def test_a_region_name_takes_the_region_ink(self):
        font = tiny_font()
        r = self.recipe(font)
        r['style']['region_ink'] = [10, 20, 200]
        r['blocks'][0]['labels'][0]['kind'] = 'region'
        m = read_mos(build_mos(scene()))
        apply_kingdoms(m, r, font)
        c = m.rgb(130, 72)
        self.assertGreater(c[2], c[0])                       # blue, not the red ink

    def test_an_erase_item_can_grow_less_than_the_recipe(self):
        font = tiny_font()
        r = self.recipe(font, grow=[2, 2, 2, 8])
        r['blocks'][0]['erase'][0]['grow'] = [2, 2, 2, 0]
        m = read_mos(build_mos(scene(river_y=58)))          # a river just below the band
        apply_kingdoms(m, r, font)
        self.assertEqual({m.rgb(x, 59) for x in range(55, 100)}, {RIVER})
        self.assertNotEqual(m.rgb(80, 47), BEIGE)            # the band itself is gone

    def test_the_same_inputs_give_the_same_image(self):
        font = tiny_font()
        a, b = read_mos(build_mos(scene())), read_mos(build_mos(scene()))
        apply_kingdoms(a, self.recipe(font), font)
        apply_kingdoms(b, self.recipe(font), font)
        self.assertEqual(a.to_bytes(), b.to_bytes())

    def test_another_font_or_schema_is_refused(self):
        font = tiny_font()
        m = read_mos(build_mos(scene()))
        with self.assertRaises(RetouchError):
            apply_kingdoms(m, self.recipe(font), font + b'\0')
        with self.assertRaises(RetouchError):
            apply_kingdoms(m, self.recipe(font, schema='x'), font)


if __name__ == '__main__':
    unittest.main()

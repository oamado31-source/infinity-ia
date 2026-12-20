# SPDX-License-Identifier: Apache-2.0
"""ADR-0161: a new exterior made of pieces of the build's own areas. Synthetic areas only."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.areas import AreaError  # noqa: E402
from infinity_ai.areas.build import build_area_files, terrain_codes  # noqa: E402
from infinity_ai.areas.check import check_area  # noqa: E402
from infinity_ai.areas.collage import (SourceArea, compose, parse_collage,  # noqa: E402
                                       source_bytes, source_from_bytes)
from infinity_ai.areas.maps import read_bmp  # noqa: E402
from infinity_ai.areas.maps import map_size  # noqa: E402
from infinity_ai.areas.recipe import parse_recipe  # noqa: E402
from infinity_ai.areas.wed import Wall  # noqa: E402

SCHEMA = ROOT / 'knowledge' / 'areas' / 'area-recipe.v1.schema.json'


def area(name, w, h, colour, code=5, walls=(), block=None):
    """A flat area of one colour; `block` = (x, y, w, h) drawn white and marked obstacle (0)."""
    rgb = bytearray(bytes(colour) * (w * h))
    mw, mh = map_size(w, h)
    codes = [code] * (mw * mh)
    if block:
        bx, by, bw, bh = block
        for y in range(by, by + bh):
            rgb[(y * w + bx) * 3:(y * w + bx + bw) * 3] = b'\xff' * (bw * 3)
        for j in range(by // 12, (by + bh) // 12):
            for i in range(bx // 16, (bx + bw) // 16):
                codes[j * mw + i] = 0
    return SourceArea(name, w, h, bytes(rgb), tuple(codes), tuple(walls))


def px(rgb, w, x, y):
    o = (y * w + x) * 3
    return tuple(rgb[o:o + 3])


def recipe_doc(pieces, size=(4, 3)):
    return {
        'schema': 'infinity-ai.area-recipe.v1', 'area': 'IA0199', 'title': 'Praça de teste',
        'version': 1, 'kind': 'exterior', 'size': {'width': size[0], 'height': size[1]},
        'floor': {'terrain': 'grass'},
        'picture': {'kind': 'collage', 'base': {'source': 'CHAO', 'rect': [0, 0, 64, 48]},
                    'pieces': pieces},
        'entrances': [{'name': 'Sul', 'x': 40, 'y': 170}],
        'passages': [{'id': 'leste', 'x': 220, 'y': 170}],
        'light': {'rgb': [200, 200, 200]},
        'provenance': {'author': 'claude-code', 'decision': 'ADR-0161 (teste)'},
    }


GROUND = area('CHAO', 128, 96, (20, 120, 20))
HOUSE = area('CASA', 256, 192, (90, 60, 30), code=4, block=(64, 48, 64, 48),
             walls=[Wall(((64, 95), (127, 95), (127, 48), (64, 48))),     # inside the piece
                    Wall(((0, 50), (100, 50), (100, 40)))])               # crosses its edge


class ParseTests(unittest.TestCase):
    def test_off_grid_rects_and_positions_are_refused(self):
        for bad in ([[0, 0, 60, 48], [0, 0]], [[0, 5, 64, 48], [0, 0]], [[0, 0, 64, 48], [8, 0]]):
            with self.assertRaises(AreaError) as cm:
                parse_collage({'kind': 'collage',
                               'base': {'source': 'CHAO', 'rect': [0, 0, 64, 48]},
                               'pieces': [{'id': 'p', 'source': 'CASA', 'rect': bad[0],
                                           'at': bad[1]}]}, 256, 192)
            self.assertEqual(cm.exception.code, 'OFF_GRID')

    def test_a_piece_past_the_border_and_unknown_keys_are_refused(self):
        base = {'source': 'CHAO', 'rect': [0, 0, 64, 48]}
        with self.assertRaises(AreaError) as cm:
            parse_collage({'kind': 'collage', 'base': base, 'pieces': [
                {'id': 'p', 'source': 'CASA', 'rect': [0, 0, 128, 96], 'at': [160, 120]}]},
                256, 192)
        self.assertEqual(cm.exception.code, 'PIECE_OUTSIDE')
        with self.assertRaises(AreaError):
            parse_collage({'kind': 'collage', 'base': base, 'pieces': [
                {'id': 'p', 'source': 'CASA', 'rect': [0, 0, 64, 48], 'at': [0, 0],
                 'mirror': True}]}, 256, 192)

    def test_the_recipe_keeps_only_names_and_rectangles(self):
        doc = recipe_doc([{'id': 'casa', 'source': 'casa', 'rect': [32, 24, 128, 96],
                           'at': [64, 48], 'feather': 16}])
        recipe = parse_recipe(doc)
        self.assertEqual(recipe.collage.sources(), ('CASA', 'CHAO'))
        self.assertEqual(set(doc['picture']['pieces'][0]),
                         {'id', 'source', 'rect', 'at', 'feather'})
        try:
            import jsonschema
        except ImportError:
            self.skipTest('jsonschema not installed')
        jsonschema.validate(doc, json.loads(SCHEMA.read_text(encoding='utf-8')))


class ComposeTests(unittest.TestCase):
    def plan(self, **piece):
        p = {'id': 'casa', 'source': 'CASA', 'rect': [32, 24, 128, 96], 'at': [64, 48]}
        p.update(piece)
        return parse_collage({'kind': 'collage', 'base': {'source': 'CHAO',
                                                          'rect': [0, 0, 64, 48]},
                              'pieces': [p]}, 256, 192)

    def test_the_base_repeats_and_a_hard_piece_is_copied_exactly(self):
        c = compose(self.plan(), 256, 192, {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(px(c.rgb, 256, 0, 0), (20, 120, 20))
        self.assertEqual(px(c.rgb, 256, 250, 190), (20, 120, 20))
        for x, y in ((64, 48), (100, 60), (191, 143)):
            self.assertEqual(px(c.rgb, 256, x, y), px(HOUSE.rgb, 256, x - 32, y - 24))
        mw = map_size(256, 192)[0]
        # the source's block (64..128 x 48..96) lands at 96..160 x 72..120
        self.assertEqual(c.codes[(72 // 12) * mw + 96 // 16], 0)
        self.assertEqual(c.codes[(60 // 12) * mw + 70 // 16], 4)     # the piece's own floor
        self.assertEqual(c.codes[0], 5)                               # the base's grass

    def test_walls_inside_move_with_the_piece_and_cut_walls_are_counted(self):
        c = compose(self.plan(), 256, 192, {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual([w.points for _id, w in c.walls],
                         [((96, 119), (159, 119), (159, 72), (96, 72))])
        self.assertEqual(c.walls[0][0], 'casa-w0')
        self.assertEqual(c.dropped_walls, {'casa': [(0, 40, 100, 50)]})
        c = compose(self.plan(walls=False), 256, 192, {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(c.walls, ())

    def test_the_feather_blends_only_the_border(self):
        c = compose(self.plan(feather=16), 256, 192, {'CHAO': GROUND, 'CASA': HOUSE})
        edge = px(c.rgb, 256, 64, 100)                # first column of the piece: mostly ground
        self.assertNotEqual(edge, (90, 60, 30))
        self.assertNotEqual(edge, (20, 120, 20))
        self.assertGreater(edge[1], 90)
        self.assertEqual(px(c.rgb, 256, 64 + 20, 100), (90, 60, 30))

    def test_a_mask_keeps_the_ground_outside_it(self):
        mask = [[24, 12], [104, 12], [104, 84], [24, 84]]         # the middle of the piece
        c = compose(self.plan(mask=mask), 256, 192, {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(px(c.rgb, 256, 64 + 4, 48 + 4), (20, 120, 20))
        self.assertEqual(px(c.rgb, 256, 64 + 60, 48 + 40), px(HOUSE.rgb, 256, 32 + 60, 24 + 40))
        mw = map_size(256, 192)[0]
        self.assertEqual(c.codes[(48 // 12) * mw + 64 // 16], 5)
        self.assertEqual(len(c.dropped_walls['casa']), 1)

    def test_a_missing_source_is_refused(self):
        with self.assertRaises(AreaError) as cm:
            compose(self.plan(), 256, 192, {'CHAO': GROUND})
        self.assertEqual(cm.exception.code, 'MISSING_REF')


    def test_a_faded_border_brings_no_hidden_obstacle(self):
        # the source's block sits 0..16 px inside a piece cut tight around it: with feather 16
        # its cells are faded, so they keep the ground below and do not block
        c = compose(self.plan(rect=[64, 48, 64, 48], at=[96, 72], feather=16), 256, 192,
                    {'CHAO': GROUND, 'CASA': HOUSE})
        mw = map_size(256, 192)[0]
        self.assertEqual(c.codes[(72 // 12) * mw + 96 // 16], 5)
        self.assertEqual(c.codes[(96 // 12) * mw + 128 // 16], 0)      # the middle still blocks

    def test_a_side_on_the_area_border_does_not_fade(self):
        c = compose(self.plan(rect=[0, 0, 128, 96], at=[0, 0], feather=32), 256, 192,
                    {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(px(c.rgb, 256, 0, 40), px(HOUSE.rgb, 256, 0, 40))
        self.assertEqual(px(c.rgb, 256, 40, 0), px(HOUSE.rgb, 256, 40, 0))
        self.assertNotEqual(px(c.rgb, 256, 127, 40), px(HOUSE.rgb, 256, 127, 40))

    def test_a_wall_a_few_pixels_outside_the_mask_still_comes(self):
        mask = [[32, 24], [94, 24], [94, 71], [32, 71]]       # the wall: 32..95 x 24..71
        c = compose(self.plan(mask=mask), 256, 192, {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(len(c.walls), 1)
        p = {'id': 'casa', 'source': 'CASA', 'rect': [32, 24, 128, 96], 'at': [64, 48],
             'mask': mask, 'wall_slack': 0}
        plan = parse_collage({'kind': 'collage', 'base': {'source': 'CHAO',
                                                          'rect': [0, 0, 64, 48]},
                              'pieces': [p]}, 256, 192)
        self.assertEqual(compose(plan, 256, 192, {'CHAO': GROUND, 'CASA': HOUSE}).walls, ())

    def test_a_random_base_mixes_its_rectangles_without_a_grid(self):
        two = area('CHAO', 128, 96, (20, 120, 20))
        rgb = bytearray(two.rgb)
        for y in range(48, 96):
            rgb[(y * 128 + 64) * 3:(y * 128 + 128) * 3] = bytes((40, 90, 30)) * 64
        two = SourceArea('CHAO', 128, 96, bytes(rgb), two.codes, ())
        raw = {'kind': 'collage', 'pieces': [],
               'base': {'source': 'CHAO', 'rects': [[0, 0, 64, 48], [64, 48, 64, 48]],
                        'seed': 7, 'feather': 16}}
        a = compose(parse_collage(raw, 256, 192), 256, 192, {'CHAO': two})
        b = compose(parse_collage(raw, 256, 192), 256, 192, {'CHAO': two})
        self.assertEqual(a.rgb, b.rgb)                                  # same seed, same picture
        colours = {px(a.rgb, 256, x, y) for x in range(0, 256, 8) for y in range(0, 192, 6)}
        self.assertIn((20, 120, 20), colours)
        self.assertIn((40, 90, 30), colours)
        self.assertGreater(len(colours), 2)                             # the seams are blended
        raw['base']['seed'] = 8
        self.assertNotEqual(compose(parse_collage(raw, 256, 192), 256, 192,
                                    {'CHAO': two}).rgb, a.rgb)

    def test_scatter_drops_soft_blocks_at_random(self):
        two = area('CHAO', 128, 96, (20, 120, 20))
        rgb = bytearray(two.rgb)
        for y in range(48, 96):
            rgb[(y * 128 + 64) * 3:(y * 128 + 128) * 3] = bytes((40, 90, 30)) * 64
        two = SourceArea('CHAO', 128, 96, bytes(rgb), two.codes, ())
        base = {'source': 'CHAO', 'rects': [[0, 0, 64, 48], [64, 48, 64, 48]], 'seed': 7,
                'feather': 16}
        plain = compose(parse_collage({'kind': 'collage', 'pieces': [], 'base': base},
                                      256, 192), 256, 192, {'CHAO': two})
        base['scatter'] = 20
        a = compose(parse_collage({'kind': 'collage', 'pieces': [], 'base': base}, 256, 192),
                    256, 192, {'CHAO': two})
        b = compose(parse_collage({'kind': 'collage', 'pieces': [], 'base': base}, 256, 192),
                    256, 192, {'CHAO': two})
        self.assertEqual(a.rgb, b.rgb)
        self.assertNotEqual(a.rgb, plain.rgb)
        self.assertEqual(a.codes, plain.codes)                    # the same grass underfoot
        for bad in (-1, 2001, 1.5):
            base['scatter'] = bad
            with self.assertRaises(AreaError):
                parse_collage({'kind': 'collage', 'pieces': [], 'base': base}, 256, 192)

    def test_a_rough_edge_is_narrow_and_keeps_the_maps(self):
        sources = {'CHAO': GROUND, 'CASA': HOUSE}
        soft = compose(self.plan(feather=32), 256, 192, sources)
        rough = compose(self.plan(feather=32, rough=6), 256, 192, sources)
        self.assertEqual(rough.rgb, compose(self.plan(feather=32, rough=6), 256, 192,
                                            sources).rgb)          # the noise has a seed

        def counts(c):
            mixed = ground = house = 0
            for y in range(48, 48 + 96):
                for x in range(64, 64 + 32):                     # the left feather
                    v = px(c.rgb, 256, x, y)
                    if v == (20, 120, 20):
                        ground += 1
                    elif v == (90, 60, 30):
                        house += 1
                    else:
                        mixed += 1
            return mixed, ground, house
        s_mixed, s_ground, _ = counts(soft)
        r_mixed, r_ground, r_house = counts(rough)
        self.assertLess(r_mixed * 2, s_mixed)            # the blend is a few px, not the feather
        self.assertGreater(r_ground, 0)
        self.assertGreater(r_house, 0)
        self.assertEqual(s_ground, 0)
        self.assertEqual(rough.codes, soft.codes)        # the maps follow the plain fade
        self.assertEqual(px(rough.rgb, 256, 64 + 40, 48 + 40), (255, 255, 255))   # the middle
        for bad in ({'rough': 6}, {'feather': 32, 'rough': 2}, {'feather': 32, 'rough': 49},
                    {'feather': 32, 'rough': 6.5}):
            with self.assertRaises(AreaError):
                self.plan(**bad)

    def test_sharpen_lifts_edges_and_leaves_flat_ground(self):
        sources = {'CHAO': GROUND, 'CASA': HOUSE}
        plain = compose(self.plan(), 256, 192, sources)
        sharp = compose(self.plan(sharpen=1.5), 256, 192, sources)
        # the source's white block lands at 96..160 x 72..120: next to it the brown darkens
        self.assertEqual(px(plain.rgb, 256, 95, 100), (90, 60, 30))
        self.assertLess(px(sharp.rgb, 256, 95, 100)[0], 90)
        self.assertEqual(px(sharp.rgb, 256, 70, 60), (90, 60, 30))
        self.assertEqual(px(sharp.rgb, 256, 120, 100), (255, 255, 255))
        self.assertEqual(sharp.codes, plain.codes)
        for bad in (-1, 3.5, 'x'):
            with self.assertRaises(AreaError):
                self.plan(sharpen=bad)
        base = {'source': 'CHAO', 'rects': [[0, 0, 64, 48]], 'feather': 16, 'rough': 8,
                'sharpen': 1.0}
        plan = parse_collage({'kind': 'collage', 'pieces': [], 'base': base}, 256, 192)
        self.assertEqual((plan.base_rough, plan.base_sharpen), (8, 1.0))
        compose(plan, 256, 192, {'CHAO': GROUND})

    def test_solid_parts_never_fade_nor_match(self):
        sources = {'CHAO': GROUND, 'CASA': HOUSE}
        # the mask's edge runs through the white block (local 32..96 x 24..72): without solid
        # its right part fades and is matched to the ground
        mask = [[0, 0], [80, 0], [80, 96], [0, 96]]
        loose = compose(self.plan(mask=mask, feather=24, ground_match=24), 256, 192, sources)
        solid = [[32, 24], [96, 24], [96, 72], [32, 72]]
        kept = compose(self.plan(mask=mask, feather=24, ground_match=24, solid=[solid]),
                       256, 192, sources)
        for x in (64 + 70, 64 + 78, 64 + 90):
            self.assertNotEqual(px(loose.rgb, 256, x, 48 + 40), (255, 255, 255))
            self.assertEqual(px(kept.rgb, 256, x, 48 + 40), (255, 255, 255))
        self.assertEqual(px(kept.rgb, 256, 64 + 120, 48 + 40), (20, 120, 20))   # past both
        for bad in ([[[0, 0], [10, 0]]], [[[0, 0], [10, 0], [500, 10]]], 'x'):
            with self.assertRaises(AreaError):
                self.plan(mask=mask, solid=bad)

    def test_heights_and_lights_come_from_the_source(self):
        mw, mh = map_size(256, 192)
        lit = SourceArea('CASA', 256, 192, HOUSE.rgb, HOUSE.codes, HOUSE.walls,
                         tuple([3] * (mw * mh)), tuple([(200, 150, 90)] * (mw * mh)))
        c = compose(self.plan(), 256, 192, {'CHAO': GROUND, 'CASA': lit})
        self.assertEqual(c.heights[(72 // 12) * mw + 96 // 16], 3)
        self.assertEqual(c.heights[0], 8)
        self.assertEqual(c.lights[(72 // 12) * mw + 96 // 16], (200, 150, 90))
        recipe = parse_recipe(recipe_doc([{'id': 'casa', 'source': 'CASA',
                                           'rect': [32, 24, 128, 96], 'at': [64, 48]}]))
        files = build_area_files(recipe, None, c)
        _w, _h, _bpp, ht = read_bmp(files['IA0199HT.BMP'])
        self.assertEqual(ht[(72 // 12) * mw + 96 // 16], 3)

    def test_the_cache_gives_back_the_same_source(self):
        mw, mh = map_size(256, 192)
        lit = SourceArea('CASA', 256, 192, HOUSE.rgb, HOUSE.codes, HOUSE.walls,
                         tuple([3] * (mw * mh)), tuple([(200, 150, 90)] * (mw * mh)))
        self.assertEqual(source_from_bytes(source_bytes(lit)), lit)
        self.assertEqual(source_from_bytes(source_bytes(GROUND)), GROUND)

    def test_the_feather_can_differ_per_side(self):
        # left fades 32 px, the other sides are hard
        c = compose(self.plan(feather=[32, 0, 0, 0]), 256, 192, {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertNotEqual(px(c.rgb, 256, 64 + 8, 60), (90, 60, 30))
        self.assertEqual(px(c.rgb, 256, 64 + 40, 60), (90, 60, 30))
        self.assertEqual(px(c.rgb, 256, 64 + 127, 60), (90, 60, 30))     # right: hard
        self.assertEqual(px(c.rgb, 256, 100, 48), (90, 60, 30))            # top: hard

    def test_auto_colour_brings_the_ring_to_the_ground_below(self):
        dark = area('ESCURO', 256, 192, (10, 60, 10), code=4, block=(64, 48, 64, 48))
        p = {'id': 'casa', 'source': 'ESCURO', 'rect': [32, 24, 128, 96], 'at': [64, 48],
             'feather': 16, 'colour': 'auto'}
        plan = parse_collage({'kind': 'collage', 'base': {'source': 'CHAO',
                                                          'rect': [0, 0, 64, 48]},
                              'pieces': [p]}, 256, 192)
        c = compose(plan, 256, 192, {'CHAO': GROUND, 'ESCURO': dark})
        self.assertEqual(c.colours['casa'], ((1.4, 1.4, 1.4), (0, 0, 0)))  # 2x, clamped
        self.assertEqual(px(c.rgb, 256, 64 + 20, 48 + 20), (14, 84, 14))
        self.assertEqual(px(c.rgb, 256, 64 + 50, 48 + 40), (255, 255, 255))   # white stays

    def test_explicit_colour_and_bad_colours(self):
        c = compose(self.plan(colour={'gain': [1, 0.5, 1], 'offset': [10, 0, -30]}), 256, 192,
                    {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(px(c.rgb, 256, 64 + 2, 48 + 2), (100, 30, 0))
        self.assertEqual(c.codes, compose(self.plan(), 256, 192,
                                          {'CHAO': GROUND, 'CASA': HOUSE}).codes)
        for bad in ('manual', {'gain': [3, 1, 1]}, {'offset': [0, 0, 99]}, {'gain': [1, 1]},
                    {'tint': [1, 1, 1]}):
            with self.assertRaises(AreaError):
                self.plan(colour=bad)
        with self.assertRaises(AreaError):                 # per-side feather needs no mask
            self.plan(feather=[8, 8, 8, 8], mask=[[0, 0], [64, 0], [64, 48]])

    def test_the_ground_match_brings_the_ring_to_the_ground_below(self):
        mask = [[16, 12], [112, 12], [112, 84], [16, 84]]    # the block (32..96 x 24..72) + 16
        c = compose(self.plan(mask=mask, feather=4, ground_match=16), 256, 192,
                    {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(c.ground_gains['casa'], (1.0, 1.0, 1.0))     # flat on flat
        self.assertEqual(px(c.rgb, 256, 64 + 24, 48 + 40), (20, 120, 20))     # the ring
        self.assertEqual(px(c.rgb, 256, 64 + 64, 48 + 48), (255, 255, 255))   # deep: untouched
        plain = compose(self.plan(mask=mask, feather=4), 256, 192,
                        {'CHAO': GROUND, 'CASA': HOUSE})
        self.assertEqual(px(plain.rgb, 256, 64 + 24, 48 + 40), (90, 60, 30))   # the halo
        self.assertEqual(c.codes, plain.codes)                                  # maps: same

    def test_the_ground_match_calms_busy_ground_on_a_smooth_base(self):
        rgb = bytearray(HOUSE.rgb)
        for i in range(0, len(rgb), 3):                     # stripes: 40 and 140 in every channel
            rgb[i:i + 3] = b'\x28\x28\x28' if i // 3 % 3 == 0 else b'\x8c\x8c\x8c'
        busy = SourceArea('CASA', 256, 192, bytes(rgb), HOUSE.codes, HOUSE.walls)
        mask = [[16, 12], [112, 12], [112, 84], [16, 84]]
        c = compose(self.plan(mask=mask, feather=4, ground_match=16), 256, 192,
                    {'CHAO': GROUND, 'CASA': busy})
        self.assertEqual(c.ground_gains['casa'], (0.2, 0.2, 0.2))       # flat base: the floor
        a, b = px(c.rgb, 256, 64 + 24, 48 + 40), px(c.rgb, 256, 64 + 25, 48 + 40)
        self.assertLessEqual(abs(a[0] - b[0]), 20)                       # 100 apart before
        self.assertLessEqual(abs(a[1] - 120), 15)                        # the base's green

    def test_the_ground_match_keeps_the_texture_below(self):
        rgb = bytearray(GROUND.rgb)                       # a striped base: 20 and 120 in red
        for i in range(0, len(rgb), 3):
            if i // 3 % 3 == 0:
                rgb[i] = 120
        striped = SourceArea('CHAO', 128, 96, bytes(rgb), GROUND.codes, ())
        mask = [[16, 12], [112, 12], [112, 84], [16, 84]]
        c = compose(self.plan(mask=mask, feather=4, ground_match=16), 256, 192,
                    {'CHAO': striped, 'CASA': HOUSE})
        under = compose(self.plan(rect=[0, 0, 16, 12], at=[240, 180]), 256, 192,
                        {'CHAO': striped, 'CASA': HOUSE})            # the base alone there
        for x in range(64 + 20, 64 + 26):                 # the ring: exactly the base's stripes
            self.assertEqual(px(c.rgb, 256, x, 48 + 40), px(under.rgb, 256, x, 48 + 40))

    def test_a_ground_match_needs_a_mask(self):
        mask = [[16, 12], [112, 12], [112, 84], [16, 84]]
        for bad in ({'ground_match': 24}, {'ground_match': 2, 'mask': mask},
                    {'ground_match': True, 'mask': mask}):
            with self.assertRaises(AreaError):
                self.plan(**bad)

    def test_an_area_off_the_grid_is_refused(self):
        with self.assertRaises(AreaError) as cm:
            parse_collage({'kind': 'collage', 'pieces': [],
                           'base': {'source': 'CHAO', 'rect': [0, 0, 64, 48]}}, 1920, 1472)
        self.assertEqual(cm.exception.code, 'AREA_GRID')


class BuildTests(unittest.TestCase):
    def test_a_collage_builds_and_passes_the_checker(self):
        recipe = parse_recipe(recipe_doc([{'id': 'casa', 'source': 'CASA',
                                           'rect': [32, 24, 128, 96], 'at': [64, 48],
                                           'feather': 16}]))
        with self.assertRaises(AreaError) as cm:
            build_area_files(recipe)
        self.assertEqual(cm.exception.code, 'NO_PICTURE')
        c = compose(recipe.collage, recipe.width_px, recipe.height_px,
                    {'CHAO': GROUND, 'CASA': HOUSE})
        files = build_area_files(recipe, None, c)
        report = check_area(recipe, files, {'CHAO', 'CASA'})
        self.assertEqual(report.errors, [])
        self.assertEqual(terrain_codes(recipe, c.codes)[2], c.codes)


if __name__ == '__main__':
    unittest.main()

# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 4 (D3): the painted name bands taken off the world map's background."""
import struct
import unittest

from infinity_ai.geography.map_retouch import (
    SCHEMA, RetouchError, apply_retouch, best_donor, fill, find_scrolls, forbidden_zone, mask_of,
    read_mos, sha256,
)

GROUND, BEIGE, INK, RIVER = (100, 120, 90), (185, 190, 150), (8, 4, 0), (65, 85, 90)


def palette() -> list[tuple[int, int, int]]:
    """256 colours: the four of the scene, then a ramp of greens and greys around the ground."""
    cols = [GROUND, BEIGE, INK, RIVER]
    for i in range(252):
        cols.append((60 + (i * 7) % 140, 70 + (i * 11) % 140, 50 + (i * 5) % 120))
    return cols


def build_mos(pixels: list[list[tuple[int, int, int]]], block: int = 16) -> bytes:
    h, w = len(pixels), len(pixels[0])
    cols, rows = -(-w // block), -(-h // block)
    pal = palette()
    index = {c: i for i, c in enumerate(pal)}
    head = b'MOS V1  ' + struct.pack('<HHHHII', w, h, cols, rows, block, 24)
    pals = b''.join(bytes((b, g, r, 0)) for r, g, b in pal) * (cols * rows)
    tiles, offsets, at = [], [], 0
    for r in range(rows):
        for c in range(cols):
            tw, th = min(block, w - c * block), min(block, h - r * block)
            data = bytes(index[pixels[r * block + y][c * block + x]] for y in range(th) for x in range(tw))
            offsets.append(at)
            tiles.append(data)
            at += len(data)
    return head + pals + struct.pack(f'<{len(offsets)}I', *offsets) + b''.join(tiles)


def scene(w=160, h=96, band=(50, 40, 109, 55), ink=True, river_y=None):
    px = [[GROUND] * w for _ in range(h)]
    if river_y is not None:
        for x in range(w):
            for y in range(river_y, river_y + 4):
                px[y][x] = RIVER
    x0, y0, x1, y1 = band
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[y][x] = BEIGE
    if ink:
        for x in range(x0 + 6, x1 - 6, 3):
            for y in range(y0 + 4, y1 - 3):
                px[y][x] = INK
    return px


class MosTests(unittest.TestCase):
    def test_the_file_comes_back_byte_for_byte(self):
        raw = build_mos(scene())
        self.assertEqual(read_mos(raw).to_bytes(), raw)

    def test_a_colour_of_the_tile_s_palette_is_written_as_itself(self):
        m = read_mos(build_mos(scene()))
        for c in palette()[:40:3]:
            m.set_rgb(3, 3, c)
            self.assertEqual(m.rgb(3, 3), c)

    def test_a_file_that_is_not_a_mos_is_refused(self):
        with self.assertRaises(RetouchError):
            read_mos(b'BAM V1  ' + bytes(40))


class FindTests(unittest.TestCase):
    def test_a_band_with_lettering_is_found(self):
        m = read_mos(build_mos(scene()))
        found = find_scrolls(m, stride=2)
        self.assertEqual(len(found), 1)
        x0, y0, x1, y1 = found[0].box
        self.assertTrue(x0 <= 52 and x1 >= 107 and y0 <= 42 and y1 >= 53)

    def test_beige_without_lettering_is_snow_not_a_band(self):
        m = read_mos(build_mos(scene(ink=False)))
        self.assertEqual(find_scrolls(m, stride=2), [])

    def test_a_band_cut_in_two_by_its_lettering_is_one(self):
        px = scene()
        for y in range(40, 56):                    # a black column right through the band
            px[y][80] = INK
            px[y][81] = INK
        found = find_scrolls(read_mos(build_mos(px)), stride=1)
        self.assertEqual(len(found), 1)


class FillTests(unittest.TestCase):
    def test_the_hole_takes_the_ground_and_far_tiles_stay(self):
        raw = build_mos(scene())
        m = read_mos(raw)
        band = find_scrolls(m, stride=2)[0]
        mask = mask_of(m, band.box, (2, 2, 2, 2))
        forb = forbidden_zone(m, [band.box], [])
        donor = best_donor(m, mask, forb, radius=60, step=4)
        self.assertIsNotNone(donor)
        fill(m, mask, donor)
        self.assertFalse(any(m.rgb(x, y) in (BEIGE, INK) for x, y in mask))
        out = m.to_bytes()
        self.assertEqual(out[-16 * 16:], raw[-16 * 16:])      # the last tile, far from the band

    def test_the_donor_never_comes_from_a_forbidden_place(self):
        m = read_mos(build_mos(scene()))
        band = find_scrolls(m, stride=2)[0]
        mask = mask_of(m, band.box, (2, 2, 2, 2))
        everywhere = {(x, y) for y in range(m.height) for x in range(m.width)}
        self.assertIsNone(best_donor(m, mask, everywhere, radius=60, step=4))

    def test_a_river_under_the_band_keeps_its_tone_at_the_border(self):
        m = read_mos(build_mos(scene(w=320, river_y=60)))
        band = find_scrolls(m, stride=2)[0]
        mask = mask_of(m, band.box, (2, 2, 2, 8))     # the hole reaches the river's top edge
        donor = best_donor(m, mask, forbidden_zone(m, [band.box], []), radius=160, step=4)
        self.assertIsNotNone(donor)
        fill(m, mask, donor)
        near_river = m.rgb(80, max(y for _, y in mask))
        self.assertLess(sum(near_river), sum(BEIGE))


    def test_the_grain_mode_leaves_the_donor_s_shadow_out(self):
        px = scene(w=320)
        for y in range(36, 60):                    # a dark road crossing where the donor will be
            for x in range(200, 206):
                px[y][x] = RIVER
        raw = build_mos(px)
        mask = mask_of(read_mos(raw), (50, 40, 109, 55), (2, 2, 2, 2))
        whole, grain = read_mos(raw), read_mos(raw)
        fill(whole, mask, (130, 0))
        fill(grain, mask, (130, 0), detail=4)

        def darkest(m):
            return min(sum(m.rgb(x, y)) for x, y in mask)
        self.assertLess(darkest(whole), sum(GROUND) - 60)          # the road comes along
        self.assertGreater(darkest(grain), darkest(whole) + 40)    # only its edges' grain does


class PaleGroundTests(unittest.TestCase):
    """Snow and light grass look like a band: with edges='donor' the border still counts as
    ground where it matches the donor, so the patch keeps the tone around it."""
    LIGHT, DARK = BEIGE, GROUND                     # light snow passes for a band

    def mean(self, m, pts):
        return sum(sum(m.rgb(*p)) / 3 for p in pts) / len(pts)

    def patch(self, edges):
        px = [[self.DARK if (x * 7 + y * 13) % 11 == 0 else self.LIGHT for x in range(96)]
              for y in range(96)]                   # light snow with a sparse darker grain
        m = read_mos(build_mos(px))
        hole = {(x, y) for x in range(30, 66) for y in range(40, 56)}
        for x, y in hole:
            m.set_rgb(x, y, INK)                    # the band that was there
        fill(m, hole, (3, 24), detail=4, edges=edges)
        return self.mean(m, hole)

    def test_the_patch_keeps_the_tone_of_pale_ground(self):
        ground = (10 * sum(self.LIGHT) + sum(self.DARK)) / 33
        self.assertLess(abs(self.patch('donor') - ground), 10)
        self.assertGreater(ground - self.patch('colour'), 40)       # the old way: much darker


    def test_a_fixed_edge_holds_pale_ground_whatever_the_donor(self):
        """edges='fixed': every border pixel is ground (the mask covers the whole band), so a
        donor of another tone (here a darker field below) cannot carry its tone into the patch."""
        px = [[self.LIGHT if y < 70 else self.DARK for x in range(96)] for y in range(96)]
        m0 = read_mos(build_mos(px))
        hole = {(x, y) for x in range(30, 66) for y in range(40, 56)}
        results = {}
        for edges in ('donor', 'fixed'):
            m = read_mos(build_mos(px))
            for x, y in hole:
                m.set_rgb(x, y, INK)
            fill(m, hole, (0, 32), edges=edges)
            results[edges] = self.mean(m, hole)
        light = self.mean(m0, hole)
        self.assertLess(abs(results['fixed'] - light), 6)
        self.assertGreater(light - results['donor'], 30)
        with self.assertRaises(RetouchError):
            fill(m, hole, (0, 32), edges='other')

class ApplyTests(unittest.TestCase):
    def recipe(self, raw, **kw):
        r = {'schema': SCHEMA, 'base_mos_sha256': sha256(raw), 'grow': [2, 2, 2, 2],
             'erase': [{'name': 'faixa', 'box': [50, 40, 109, 55], 'donor': [0, -36]}]}
        r.update(kw)
        return r

    def test_the_same_base_and_list_give_the_same_image(self):
        raw = build_mos(scene())
        a, summary = apply_retouch(raw, self.recipe(raw))
        b, _ = apply_retouch(raw, self.recipe(raw))
        self.assertEqual(a, b)
        self.assertEqual(summary['erased'], ['faixa'])
        self.assertGreater(summary['tiles'], 0)
        m = read_mos(a)
        self.assertFalse(any(m.rgb(x, y) == BEIGE for y in range(40, 56) for x in range(50, 110)))

    def test_another_base_image_is_refused(self):
        raw = build_mos(scene())
        with self.assertRaises(RetouchError):
            apply_retouch(raw, self.recipe(raw, base_mos_sha256='0' * 64))

    def test_a_band_without_a_donor_or_with_one_outside_is_refused(self):
        raw = build_mos(scene())
        with self.assertRaises(RetouchError):
            apply_retouch(raw, self.recipe(raw, erase=[{'name': 'x', 'box': [50, 40, 109, 55]}]))
        with self.assertRaises(RetouchError):
            apply_retouch(raw, self.recipe(raw, erase=[{'name': 'x', 'box': [50, 40, 109, 55],
                                                        'donor': [0, -200]}]))

    def test_another_schema_is_refused(self):
        raw = build_mos(scene())
        with self.assertRaises(RetouchError):
            apply_retouch(raw, self.recipe(raw, schema='x'))


if __name__ == '__main__':
    unittest.main()

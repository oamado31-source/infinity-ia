# SPDX-License-Identifier: Apache-2.0
"""Synthetic tests for BG2/EE WED, TIS and overlay composition."""
from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from infinity_ai.areas.dxt import decode_dxt1_rgba, decode_dxt5_rgba  # noqa: E402
from infinity_ai.areas.preview import render_area  # noqa: E402
from infinity_ai.areas.tis import page_name, read_palette_tis, write_pvrz  # noqa: E402
from infinity_ai.areas.wed import read_wed  # noqa: E402


def make_are(transparency: int = 128) -> bytes:
    data = bytearray(0x11C)
    data[:8] = b"AREAV1.0"
    data[8:16] = b"AR2903\0\0"
    data[0x82] = transparency
    return bytes(data)


def make_wed(*, flags: int = 0x02, secondary: int = -1) -> bytes:
    names = ("AR2903", "AR2903A", "AR2903B", "AR2903C", "AR2903D")
    overlays_offset = 0x20
    secondary_header = overlays_offset + 5 * 0x18
    cursor = secondary_header + 0x14
    specs = []
    for index, name in enumerate(names):
        count = 1 if index == 0 else 12
        indices = [0] if index == 0 else list(range(12))
        tilemap_offset = cursor
        cursor += 10
        lookup_offset = cursor
        cursor += 2 * len(indices)
        specs.append((name, tilemap_offset, lookup_offset, count, indices))
    groups_offset = cursor
    cursor += 4
    polygon_lookup_offset = cursor
    data = bytearray(cursor)
    data[:8] = b"WED V1.3"
    struct.pack_into(
        "<IIIIII", data, 8, 5, 0, overlays_offset, secondary_header,
        groups_offset, groups_offset,
    )
    for index, (name, tilemap_offset, lookup_offset, count, indices) in enumerate(specs):
        struct.pack_into(
            "<HH8sHHII", data, overlays_offset + index * 0x18,
            1, 1, name.encode("ascii"), 0, 0, tilemap_offset, lookup_offset,
        )
        secondary_raw = 0xFFFF if index or secondary < 0 else secondary
        cell_flags = flags if index == 0 else 0
        animation_speed = 0 if index == 0 else 15
        struct.pack_into(
            "<HHHBBH", data, tilemap_offset, 0, count, secondary_raw,
            cell_flags, animation_speed, 0,
        )
        struct.pack_into(f"<{len(indices)}H", data, lookup_offset, *indices)
    struct.pack_into(
        "<IIIII", data, secondary_header, 0, polygon_lookup_offset,
        polygon_lookup_offset, groups_offset, polygon_lookup_offset,
    )
    struct.pack_into("<HH", data, groups_offset, 0, 0)
    return bytes(data)


def make_pvrz_tis(name: str, colours: list[tuple[int, int, int]]):
    width = len(colours) * 64
    rgb = bytearray(width * 64 * 3)
    for y in range(64):
        for index, colour in enumerate(colours):
            start = (y * width + index * 64) * 3
            rgb[start:start + 64 * 3] = bytes(colour) * 64
    tis = (
        b"TIS V1  "
        + struct.pack("<IIII", len(colours), 12, 24, 64)
        + b"".join(struct.pack("<III", 0, index * 64, 0)
                   for index in range(len(colours)))
    )
    return tis, {page_name(name, 0): write_pvrz(bytes(rgb), width, 64)}


def make_palette_tis(colours: list[tuple[int, int, int]], *, transparent_first_pixel=False):
    dim = 64
    tile_size = 1024 + dim * dim
    records = bytearray()
    for colour in colours:
        r, g, b = colour
        palette = bytearray(1024)
        palette[:4] = bytes((0, 255, 0, 0))       # BGRA green-key transparent entry
        palette[4:8] = bytes((b, g, r, 255))      # BGRA opaque colour at index 1
        pixels = bytearray([1]) * (dim * dim)
        if transparent_first_pixel:
            pixels[0] = 0
        records += palette + pixels
    return (
        b"TIS V1  " + struct.pack("<IIII", len(colours), tile_size, 24, dim) + records
    )


def make_fetch(*, flags=0x02, secondary=-1, transparency=128):
    area = make_are(transparency)
    wed = make_wed(flags=flags, secondary=secondary)
    base_tis, pages = make_pvrz_tis("AR2903", [(0, 0, 255), (255, 0, 0)])
    overlays = {
        "AR2903A": make_palette_tis([(0, 255, 0), (255, 0, 0)] + [(0, 255, 0)] * 10),
        "AR2903B": make_palette_tis([(255, 0, 0)] * 12),
        "AR2903C": make_palette_tis([(255, 255, 0)] * 12),
        "AR2903D": make_palette_tis([(0, 255, 255)] * 12),
    }
    resources = {
        ("AR2903", "are"): area,
        ("AR2903", "wed"): wed,
        ("AR2903", "tis"): base_tis,
        **{(name, "tis"): data for name, data in overlays.items()},
        **{(name, "pvrz"): data for name, data in pages.items()},
    }

    def fetch(name: str, extension: str):
        return resources.get((name.upper(), extension.lower()))

    return fetch


def centre_pixel(rgb: bytes) -> tuple[int, int, int]:
    offset = (32 * 64 + 32) * 3
    return tuple(rgb[offset:offset + 3])


class DxtAlphaTests(unittest.TestCase):
    def test_dxt1_transparent_index_has_zero_alpha(self):
        block = struct.pack("<HHI", 0, 0xFFFF, 0xFFFFFFFF)
        rgba = decode_dxt1_rgba(block, 4, 4)
        self.assertEqual(rgba[:4], bytes((0, 0, 0, 0)))
        self.assertEqual(rgba[-1], 0)

    def test_dxt5_alpha_block_is_decoded(self):
        alpha_bits = sum(6 << (3 * i) for i in range(16))
        alpha = bytes((0, 255)) + alpha_bits.to_bytes(6, "little")
        colour = struct.pack("<HHI", 0, 0, 0)
        rgba = decode_dxt5_rgba(alpha + colour, 4, 4)
        self.assertEqual(rgba[3], 0)
        self.assertEqual(rgba[7], 0)


class WedAndPaletteTests(unittest.TestCase):
    def test_pvrz_page_names_keep_the_optional_night_suffix(self):
        self.assertEqual(page_name("AR2600N", 1), "A2600N01")

    def test_reads_all_five_tilemaps_and_animation_frames(self):
        wed = read_wed(make_wed(flags=0x08, secondary=1))
        self.assertEqual(len(wed.tilemaps), 5)
        base = wed.tilemaps[0][0]
        self.assertEqual(base.primary_indices, (0,))
        self.assertEqual(base.secondary_index, 1)
        self.assertEqual(base.overlay_flags, 0x08)
        water = wed.tilemaps[3][0]
        self.assertEqual(water.primary_indices, tuple(range(12)))
        self.assertEqual(water.animation_speed, 15)

    def test_palette_tis_preserves_green_key_transparency(self):
        data = make_palette_tis([(0, 255, 0)] * 12, transparent_first_pixel=True)
        dim, tiles = read_palette_tis(data)
        self.assertEqual(dim, 64)
        self.assertEqual(tiles[0][:4], bytes((0, 0, 0, 0)))
        self.assertEqual(tiles[0][4:8], bytes((0, 255, 0, 255)))


class AreaCompositorTests(unittest.TestCase):
    def test_selected_overlay_is_blended_with_the_primary_tile(self):
        width, height, rgb = render_area(
            "AR2903", make_fetch(flags=0x02, secondary=-1), overlay_transparency=128
        )
        self.assertEqual((width, height), (64, 64))
        self.assertEqual(centre_pixel(rgb), (0, 126, 127))

    def test_secondary_tile_is_used_in_the_bg2_blended_composition(self):
        _width, _height, rgb = render_area(
            "AR2903", make_fetch(flags=0x02, secondary=1), overlay_transparency=128
        )
        self.assertEqual(centre_pixel(rgb), (126, 0, 127))

    def test_overlay_flag_selects_the_matching_overlay_index(self):
        _width, _height, rgb = render_area(
            "AR2903", make_fetch(flags=0x08), overlay_transparency=128
        )
        self.assertEqual(centre_pixel(rgb), (126, 126, 127))

    def test_animation_frame_selects_the_overlay_tis_frame(self):
        _width, _height, rgb = render_area(
            "AR2903", make_fetch(flags=0x02), animation_frame=1, overlay_transparency=128
        )
        self.assertEqual(centre_pixel(rgb), (126, 0, 127))

    def test_zero_are_transparency_uses_engine_default(self):
        _width, _height, rgb = render_area("AR2903", make_fetch(flags=0x02, transparency=0))
        self.assertEqual(centre_pixel(rgb), (0, 126, 127))


if __name__ == "__main__":
    unittest.main()

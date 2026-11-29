# SPDX-License-Identifier: Apache-2.0
"""Synthetic tests for the read-only BG2:EE area compositor diagnostics."""
from __future__ import annotations

import struct
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "windows-lab"))

from area_compositor_diagnostics import (  # noqa: E402
    FMT_DXT1,
    FMT_DXT5,
    NO_PAGE,
    PVR3,
    inspect_area,
    parse_tis,
    parse_wed,
    pvrz_resref,
    pvrz_stats,
)


def make_wed() -> bytes:
    overlay_offset = 0x20
    secondary_offset = overlay_offset + 0x18
    map_offset = 0x60
    lookup_offset = map_offset + 2 * 10
    data = bytearray(lookup_offset + 4 * 2)
    data[:8] = b"WED V1.3"
    struct.pack_into(
        "<IIIIII", data, 8,
        1, 0, overlay_offset, secondary_offset, secondary_offset + 20,
        secondary_offset + 20,
    )
    struct.pack_into(
        "<HH8sHHII", data, overlay_offset,
        2, 1, b"AR2903\0\0", 4, 0, map_offset, lookup_offset,
    )
    struct.pack_into("<HHhBB2s", data, map_offset, 0, 3, 9, 4, 15, b"\0\0")
    struct.pack_into("<HHhBB2s", data, map_offset + 10, 3, 1, -1, 0, 0, b"\0\0")
    struct.pack_into("<4H", data, lookup_offset, 1, 2, 3, 4)
    return bytes(data)


def make_tis() -> bytes:
    return (
        b"TIS V1  "
        + struct.pack("<IIII", 2, 12, 0x18, 64)
        + struct.pack("<III", 0, 0, 0)
        + struct.pack("<III", NO_PAGE, 0, 0)
    )


def make_area_tis() -> bytes:
    entries = [(0, 0, 0), (NO_PAGE, 0, 0)] + [(0, 0, 0)] * 8
    return (
        b"TIS V1  "
        + struct.pack("<IIII", len(entries), 12, 0x18, 64)
        + b"".join(struct.pack("<III", *entry) for entry in entries)
    )


def make_palette_tis() -> bytes:
    tile_count = 2
    dimension = 64
    tile_size = 1024 + dimension * dimension
    records = bytearray(tile_count * tile_size)
    # First tile is fully transparent; second tile has ten transparent pixels.
    first_pixels = 1024
    second_pixels = tile_size + 1024
    records[first_pixels:first_pixels + dimension * dimension] = bytes(dimension * dimension)
    records[second_pixels:second_pixels + dimension * dimension] = bytes([1]) * (dimension * dimension)
    records[second_pixels:second_pixels + 10] = bytes(10)
    return (
        b"TIS V1  "
        + struct.pack("<IIII", tile_count, tile_size, 0x18, dimension)
        + bytes(records)
    )


def make_are() -> bytes:
    data = bytearray(0x11C)
    data[:8] = b"AREAV1.0"
    data[8:16] = bytes.fromhex("4152323930330000")
    return bytes(data)


def make_pvrz(pixel_format: int, body: bytes, width: int = 4, height: int = 4) -> bytes:
    header = struct.pack(
        "<IIQIIIIIIIII",
        PVR3, 0, pixel_format, 0, 0, height, width, 1, 1, 1, 1, 0,
    )
    raw = header + body
    return struct.pack("<I", len(raw)) + zlib.compress(raw)


class ResrefTests(unittest.TestCase):
    def test_pvrz_names_include_optional_night_marker(self):
        self.assertEqual(pvrz_resref("AR2903", 0), "A290300")
        self.assertEqual(pvrz_resref("AR2600N", 1), "A2600N01")


class WedDiagnosticsTests(unittest.TestCase):
    def test_reads_per_cell_primary_secondary_overlay_and_animation_fields(self):
        report = parse_wed(make_wed())
        self.assertEqual(report["overlay_count"], 1)
        overlay = report["overlays"][0]
        self.assertEqual((overlay["width_tiles"], overlay["height_tiles"]), (2, 1))
        self.assertEqual(overlay["tis"], "AR2903")
        self.assertEqual(overlay["animated_cell_count"], 1)
        animated = overlay["animated_cells_sample"][0]
        self.assertEqual(animated["frames"], [1, 2, 3])
        self.assertEqual(animated["secondary_index"], 9)
        self.assertEqual(animated["overlay_flags"], 4)
        self.assertEqual(animated["animation_speed_raw"], 15)
        self.assertEqual(overlay["overlay_flag_bit_counts"], {"2": 1})
        self.assertEqual(overlay["overlay_flag_cells"], {"2": [0]})
        self.assertEqual(overlay["secondary_tile_cells"], 1)
        self.assertEqual(overlay["secondary_indices_min"], 9)
        self.assertEqual(overlay["secondary_indices_max"], 9)
        self.assertEqual(overlay["secondary_indices_unique_count"], 1)


class TisDiagnosticsTests(unittest.TestCase):
    def test_reports_pvrz_pages_and_no_page_tiles(self):
        report = parse_tis(make_tis())
        self.assertEqual(report["storage_format"], "pvrz")
        self.assertEqual(report["tile_count"], 2)
        self.assertEqual(report["page_count"], 1)
        self.assertEqual(report["page_histogram"], {"0": 1})
        self.assertEqual(report["no_page_tiles"], 1)
        self.assertEqual(report["no_page_tile_indices"], [1])

    def test_reads_palette_based_tiles_and_transparent_index_zero(self):
        report = parse_tis(make_palette_tis())
        self.assertEqual(report["storage_format"], "palette")
        self.assertEqual(report["tile_size"], 5120)
        self.assertEqual(report["tile_dimension"], 64)
        self.assertEqual(report["palette_format"], "BGRA")
        self.assertEqual(report["transparent_palette_index"], 0)
        self.assertEqual(report["transparent_index_pixel_count"], 4096 + 10)
        self.assertEqual(report["tiles_with_transparency"], 2)
        self.assertEqual(report["page_indices"], [])

    def test_maps_no_page_tiles_to_primary_cells_and_reports_secondary_usage(self):
        def fetch(resref: str, extension: str):
            if extension == "are":
                return make_are()
            if extension == "wed":
                return make_wed()
            if extension == "tis":
                return make_area_tis()
            if extension == "pvrz":
                return make_pvrz(FMT_DXT1, struct.pack("<HHI", 0, 1, 0xFFFFFFFF))
            raise AssertionError(f"Unexpected resource fetch: {resref}.{extension}")

        report = inspect_area("AR2903", fetch)
        overlay = report["overlays"][0]
        usage = overlay["tis_usage"]
        self.assertEqual(usage["primary_reference_count"], 4)
        self.assertEqual(usage["primary_unique_tile_count"], 4)
        self.assertEqual(usage["secondary_reference_count"], 1)
        self.assertEqual(usage["secondary_index_min"], 9)
        self.assertEqual(usage["secondary_index_max"], 9)
        self.assertEqual(usage["primary_no_page_cell_count"], 1)
        self.assertEqual(usage["primary_no_page_cells"], [{
            "cell": 0, "x": 0, "y": 0, "tile_indices": [1],
        }])
        self.assertEqual(usage["secondary_no_page_cell_count"], 0)

    def test_palette_tis_does_not_attempt_to_fetch_pvrz_pages(self):
        calls = []

        def fetch(resref: str, extension: str):
            calls.append((resref, extension))
            if extension == "are":
                return make_are()
            if extension == "wed":
                return make_wed()
            if extension == "tis":
                return make_palette_tis()
            raise AssertionError(f"Unexpected resource fetch: {resref}.{extension}")

        report = inspect_area("AR2903", fetch)
        overlay = report["overlays"][0]
        self.assertEqual(overlay["tis_status"], "loaded")
        self.assertEqual(overlay["tis"]["storage_format"], "palette")
        self.assertEqual(overlay["pvrz_status"], "not_applicable_palette_based_tis")
        self.assertEqual(overlay["pvrz_pages"], [])
        self.assertFalse(any(extension == "pvrz" for _resref, extension in calls))


class PvrzDiagnosticsTests(unittest.TestCase):
    def test_counts_dxt1_transparent_index_pixels(self):
        body = struct.pack("<HHI", 0, 1, 0xFFFFFFFF)
        report = pvrz_stats(make_pvrz(FMT_DXT1, body))
        self.assertEqual(report["pixel_format_name"], "DXT1")
        self.assertEqual(report["transparent_pixels_in_blocks"], 16)

    def test_counts_dxt5_zero_alpha_pixels(self):
        alpha_bits = sum(6 << (3 * i) for i in range(16))
        alpha_block = bytes((0, 255)) + alpha_bits.to_bytes(6, "little")
        colour_block = struct.pack("<HHI", 0, 0, 0)
        report = pvrz_stats(make_pvrz(FMT_DXT5, alpha_block + colour_block))
        self.assertEqual(report["pixel_format_name"], "DXT5")
        self.assertEqual(report["transparent_pixels_in_blocks"], 16)

    def test_counts_dxt5_partial_alpha_pixels(self):
        alpha_bits = sum(2 << (3 * i) for i in range(16))
        alpha_block = bytes((0, 255)) + alpha_bits.to_bytes(6, "little")
        colour_block = struct.pack("<HHI", 0, 0, 0)
        report = pvrz_stats(make_pvrz(FMT_DXT5, alpha_block + colour_block))
        self.assertEqual(report["transparent_pixels_in_blocks"], 0)
        self.assertEqual(report["partial_alpha_pixels"], 16)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Inspect BG2:EE area composition inputs without exporting game graphics.

Usage:
  python tools/windows-lab/area_compositor_diagnostics.py AR2903
  python tools/windows-lab/area_compositor_diagnostics.py AR2900 AR2901 AR2902 AR2903 AR2904 AR2905

The report contains WED tilemap/overlay/animation metadata and supports both palette-based
TIS tiles and PVRZ-backed TIS tiles. It does not write files or modify the game installation.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.areas.are import read_are_summary  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources  # noqa: E402
from lab_ssh import SshByteSource, ssh_from_env  # noqa: E402

TYPES = {"are": 0x3F2, "wed": 0x3E9, "tis": 0x3EB, "pvrz": 0x404}
TILEMAP_SIZE = 10
OVERLAY_SIZE = 0x18
TIS_HEADER_SIZE = 0x18
PVR3 = 0x03525650
FMT_DXT1 = 7
FMT_DXT5 = 11
NO_PAGE = 0xFFFFFFFF


def pvrz_resref(tis_name: str, page: int) -> str:
    """Return the EE PVRZ resref, including the optional night marker."""
    name = tis_name.upper()
    if len(name) >= 6 and name[0].isalpha():
        area_digits = name[2:6]
        night = "N" if name.endswith("N") else ""
        if len(area_digits) == 4 and area_digits.isdigit():
            return f"{name[0]}{area_digits}{night}{page:02d}"
    if len(name) < 5:
        raise ValueError(f"Unexpected TIS resref: {tis_name!r}")
    return f"{name[0]}{name[-4:]}{page:02d}"


def parse_wed(data: bytes) -> dict:
    if len(data) < 0x20 or data[:8] != b"WED V1.3":
        raise ValueError("Not a WED V1.3 resource")
    overlay_count, door_count, overlay_offset, secondary_offset, door_offset, door_cells_offset = (
        struct.unpack_from("<IIIIII", data, 8)
    )
    if overlay_count > 8:
        raise ValueError(f"Unsupported WED overlay count: {overlay_count}")

    overlays = []
    for overlay_index in range(overlay_count):
        pos = overlay_offset + overlay_index * OVERLAY_SIZE
        if pos + OVERLAY_SIZE > len(data):
            raise ValueError(f"Overlay {overlay_index} header is outside WED")
        width, height, raw_name, unique_tiles, movement_type, map_offset, lookup_offset = (
            struct.unpack_from("<HH8sHHII", data, pos)
        )
        tis_name = raw_name.split(b"\0", 1)[0].decode("ascii", errors="replace").upper()
        cell_count = width * height
        cells = []
        flags_hist = Counter()
        speed_hist = Counter()
        primary_count_hist = Counter()
        secondary_count = 0
        secondary_indices = []
        animated = []
        primary_indices = []
        overlay_bit_counts = Counter()
        overlay_flag_cells = {}
        tilemap_cells = []

        if cell_count:
            if map_offset + cell_count * TILEMAP_SIZE > len(data):
                raise ValueError(f"Overlay {overlay_index} tilemap is outside WED")
            for cell_index in range(cell_count):
                cell_pos = map_offset + cell_index * TILEMAP_SIZE
                primary_start, primary_count, secondary_index, flags, anim_speed = (
                    struct.unpack_from("<HHhBB", data, cell_pos)
                )
                rendering_flags = struct.unpack_from("<H", data, cell_pos + 8)[0]
                if lookup_offset + (primary_start + primary_count) * 2 > len(data):
                    raise ValueError(
                        f"Overlay {overlay_index} lookup range outside WED at cell {cell_index}"
                    )
                indices = [
                    struct.unpack_from("<H", data, lookup_offset + 2 * (primary_start + n))[0]
                    for n in range(primary_count)
                ]
                primary_indices.extend(indices)
                flags_hist[flags] += 1
                speed_hist[anim_speed] += 1
                primary_count_hist[primary_count] += 1
                if secondary_index >= 0:
                    secondary_count += 1
                    secondary_indices.append(secondary_index)
                tilemap_cells.append({
                    "cell": cell_index,
                    "x": cell_index % width,
                    "y": cell_index // width,
                    "primary_indices": indices,
                    "secondary_index": secondary_index,
                    "overlay_flags": flags,
                })
                for bit in range(1, 8):
                    if flags & (1 << bit):
                        overlay_bit_counts[str(bit)] += 1
                        overlay_flag_cells.setdefault(str(bit), []).append(cell_index)
                if primary_count > 1:
                    animated.append({
                        "cell": cell_index,
                        "x": cell_index % width,
                        "y": cell_index // width,
                        "frames": indices,
                        "secondary_index": secondary_index,
                        "overlay_flags": flags,
                        "animation_speed_raw": anim_speed,
                        "rendering_flags": rendering_flags,
                    })
                cells.append({
                    "cell": cell_index,
                    "primary_start": primary_start,
                    "primary_count": primary_count,
                    "primary_indices": indices,
                    "secondary_index": secondary_index,
                    "overlay_flags": flags,
                    "animation_speed_raw": anim_speed,
                    "rendering_flags": rendering_flags,
                })

        overlays.append({
            "index": overlay_index,
            "width_tiles": width,
            "height_tiles": height,
            "tis": tis_name,
            "unique_tiles_header": unique_tiles,
            "movement_type": movement_type,
            "tilemap_offset": map_offset,
            "lookup_offset": lookup_offset,
            "cell_count": cell_count,
            "primary_count_histogram": dict(sorted(primary_count_hist.items())),
            "secondary_tile_cells": secondary_count,
            "secondary_indices_min": min(secondary_indices) if secondary_indices else None,
            "secondary_indices_max": max(secondary_indices) if secondary_indices else None,
            "secondary_indices_unique_count": len(set(secondary_indices)),
            "secondary_indices_sample": sorted(set(secondary_indices))[:24],
            "overlay_flags_histogram": dict(sorted(flags_hist.items())),
            "overlay_flag_bit_counts": dict(sorted(overlay_bit_counts.items())),
            "overlay_flag_cells": overlay_flag_cells,
            "animation_speed_histogram": dict(sorted(speed_hist.items())),
            "_tilemap_cells": tilemap_cells,
            "animated_cell_count": len(animated),
            "animated_cells_sample": animated[:40],
            "primary_indices_min": min(primary_indices) if primary_indices else None,
            "primary_indices_max": max(primary_indices) if primary_indices else None,
            "primary_indices_count": len(primary_indices),
        })

    return {
        "overlay_count": overlay_count,
        "door_count": door_count,
        "secondary_header_offset": secondary_offset,
        "door_offset": door_offset,
        "door_tile_cells_offset": door_cells_offset,
        "overlays": overlays,
    }


def parse_tis(data: bytes) -> dict:
    """Parse either palette-based TIS tiles (5120 bytes at 64x64) or PVRZ tile refs (12 bytes)."""
    if len(data) < TIS_HEADER_SIZE or data[:8] != b"TIS V1  ":
        raise ValueError("Not a TIS V1 resource")
    tile_count, tile_size, tile_offset, tile_dimension = struct.unpack_from("<IIII", data, 8)
    if tile_count <= 0 or tile_dimension <= 0:
        raise ValueError(
            f"Invalid TIS header: tile_count={tile_count}, dimension={tile_dimension}"
        )
    if tile_offset < TIS_HEADER_SIZE:
        raise ValueError(f"Invalid TIS tile data offset: {tile_offset}")

    expected_palette_tile_size = 1024 + tile_dimension * tile_dimension
    if tile_size == 12:
        storage_format = "pvrz"
    elif tile_size == expected_palette_tile_size:
        storage_format = "palette"
    else:
        raise ValueError(
            f"Unsupported TIS layout: tile_size={tile_size}, dimension={tile_dimension}"
        )

    data_end = tile_offset + tile_count * tile_size
    if data_end > len(data):
        raise ValueError(
            f"TIS tile data extends beyond resource: end={data_end}, size={len(data)}"
        )

    base = {
        "storage_format": storage_format,
        "tile_count": tile_count,
        "tile_size": tile_size,
        "tile_offset": tile_offset,
        "tile_dimension": tile_dimension,
        "resource_size": len(data),
        "trailing_bytes": len(data) - data_end,
    }

    if storage_format == "palette":
        # Each legacy tile is 256 BGRA palette entries (1024 bytes) followed by
        # width*height 8-bit palette indices. Palette index zero is transparent.
        transparent_pixels = 0
        tiles_with_transparency = 0
        tile_samples = []
        pixel_count = tile_dimension * tile_dimension
        for tile_index in range(tile_count):
            record_offset = tile_offset + tile_index * tile_size
            pixels_offset = record_offset + 1024
            count = data[pixels_offset:pixels_offset + pixel_count].count(0)
            transparent_pixels += count
            if count:
                tiles_with_transparency += 1
            if tile_index < 12:
                tile_samples.append({
                    "tile": tile_index,
                    "record_offset": record_offset,
                    "palette_offset": record_offset,
                    "pixel_data_offset": pixels_offset,
                    "transparent_index_pixels": count,
                })
        return {
            **base,
            "palette_format": "BGRA",
            "palette_entries_per_tile": 256,
            "palette_bytes_per_tile": 1024,
            "pixel_bytes_per_tile": tile_dimension * tile_dimension,
            "transparent_palette_index": 0,
            "transparent_index_pixel_count": transparent_pixels,
            "tiles_with_transparency": tiles_with_transparency,
            "page_count": 0,
            "page_histogram": {},
            "no_page_tiles": 0,
            "entries_sample": tile_samples,
            "page_indices": [],
        }

    entries = [
        struct.unpack_from("<III", data, tile_offset + i * tile_size)
        for i in range(tile_count)
    ]
    pages = Counter(page for page, _x, _y in entries if page != NO_PAGE)
    return {
        **base,
        "page_count": len(pages),
        "page_histogram": {str(k): pages[k] for k in sorted(pages)},
        "no_page_tiles": sum(1 for page, _x, _y in entries if page == NO_PAGE),
        "no_page_tile_indices": [
            i for i, (page, _x, _y) in enumerate(entries) if page == NO_PAGE
        ],
        "entries_sample": [
            {"tile": i, "page": page, "x": x, "y": y}
            for i, (page, x, y) in enumerate(entries[:12])
        ],
        "page_indices": sorted(pages),
    }


def pvrz_stats(data: bytes) -> dict:
    if len(data) < 8:
        raise ValueError("PVRZ is too short")
    declared_size = struct.unpack_from("<I", data, 0)[0]
    raw = zlib.decompress(data[4:])
    if len(raw) < 52:
        raise ValueError("PVRZ has no complete PVR3 header")
    version, _flags, pixel_format, _colour_space, _channel_type, height, width, _depth, _surfaces, _faces, _mips, metadata_size = (
        struct.unpack_from("<IIQIIIIIIIII", raw, 0)
    )
    if version != PVR3:
        raise ValueError(f"Unexpected PVR version: {version:#x}")
    body = raw[52 + metadata_size:]
    block_bytes = 8 if pixel_format == FMT_DXT1 else 16 if pixel_format == FMT_DXT5 else 0
    if not block_bytes:
        return {
            "width": width,
            "height": height,
            "pixel_format": pixel_format,
            "pixel_format_name": "unknown",
            "declared_uncompressed_size": declared_size,
            "actual_uncompressed_size": len(raw),
            "body_bytes": len(body),
        }

    blocks_x = (width + 3) // 4
    blocks_y = (height + 3) // 4
    expected = blocks_x * blocks_y * block_bytes
    if len(body) < expected:
        raise ValueError(f"Compressed body is short: {len(body)} < {expected}")

    transparent_pixels = 0
    partial_alpha_pixels = 0
    block_count = blocks_x * blocks_y
    if pixel_format == FMT_DXT1:
        for pos in range(0, expected, 8):
            c0, c1, indices = struct.unpack_from("<HHI", body, pos)
            if c0 <= c1:
                transparent_pixels += sum(
                    1 for i in range(16) if ((indices >> (2 * i)) & 3) == 3
                )
        format_name = "DXT1"
    else:
        for pos in range(0, expected, 16):
            a0, a1 = body[pos], body[pos + 1]
            alpha_bits = int.from_bytes(body[pos + 2:pos + 8], "little")
            if a0 > a1:
                alpha = [
                    a0, a1,
                    (6 * a0 + a1) // 7,
                    (5 * a0 + 2 * a1) // 7,
                    (4 * a0 + 3 * a1) // 7,
                    (3 * a0 + 4 * a1) // 7,
                    (2 * a0 + 5 * a1) // 7,
                    (a0 + 6 * a1) // 7,
                ]
            else:
                alpha = [
                    a0, a1,
                    (4 * a0 + a1) // 5,
                    (3 * a0 + 2 * a1) // 5,
                    (2 * a0 + 3 * a1) // 5,
                    (a0 + 4 * a1) // 5,
                    0, 255,
                ]
            for i in range(16):
                value = alpha[(alpha_bits >> (3 * i)) & 7]
                if value == 0:
                    transparent_pixels += 1
                elif value < 255:
                    partial_alpha_pixels += 1
        format_name = "DXT5"

    return {
        "width": width,
        "height": height,
        "pixel_format": pixel_format,
        "pixel_format_name": format_name,
        "declared_uncompressed_size": declared_size,
        "actual_uncompressed_size": len(raw),
        "compressed_body_bytes": len(body),
        "expected_compressed_body_bytes": expected,
        "block_count": block_count,
        "transparent_pixels_in_blocks": transparent_pixels,
        "partial_alpha_pixels": partial_alpha_pixels,
    }


def inspect_area(area: str, fetch, *, inspect_pages: bool = True) -> dict:
    are_data = fetch(area, "are")
    if are_data is None:
        raise ValueError(f"Missing {area}.ARE")
    wed_name = read_are_summary(are_data)["wed"]
    wed_data = fetch(wed_name, "wed")
    if wed_data is None:
        raise ValueError(f"Missing {wed_name}.WED")

    wed_info = parse_wed(wed_data)
    result = {"area": area, "wed": wed_name, **wed_info}
    for overlay in result["overlays"]:
        tilemap_cells = overlay.pop("_tilemap_cells", [])
        tis_name = overlay["tis"]
        if not tis_name:
            overlay["tis_status"] = "no TIS reference"
            continue
        tis_data = fetch(tis_name, "tis")
        if tis_data is None:
            overlay["tis_status"] = "missing"
            continue
        tis_info = parse_tis(tis_data)
        overlay["tis_status"] = "loaded"
        overlay["tis"] = {
            k: v for k, v in tis_info.items()
            if k not in ("page_indices", "no_page_tile_indices")
        }
        primary_refs = [
            tile_index
            for cell in tilemap_cells
            for tile_index in cell["primary_indices"]
        ]
        secondary_refs = [
            cell["secondary_index"]
            for cell in tilemap_cells
            if cell["secondary_index"] >= 0
        ]
        overlay["tis_usage"] = {
            "primary_reference_count": len(primary_refs),
            "primary_unique_tile_count": len(set(primary_refs)),
            "primary_index_min": min(primary_refs) if primary_refs else None,
            "primary_index_max": max(primary_refs) if primary_refs else None,
            "secondary_reference_count": len(secondary_refs),
            "secondary_unique_tile_count": len(set(secondary_refs)),
            "secondary_index_min": min(secondary_refs) if secondary_refs else None,
            "secondary_index_max": max(secondary_refs) if secondary_refs else None,
            "secondary_indices_sample": sorted(set(secondary_refs))[:24],
        }
        if tis_info["storage_format"] == "pvrz":
            no_page = set(tis_info["no_page_tile_indices"])
            primary_no_page = [
                {
                    "cell": cell["cell"],
                    "x": cell["x"],
                    "y": cell["y"],
                    "tile_indices": [
                        tile_index for tile_index in cell["primary_indices"]
                        if tile_index in no_page
                    ],
                }
                for cell in tilemap_cells
                if any(tile_index in no_page for tile_index in cell["primary_indices"])
            ]
            secondary_no_page = [
                {
                    "cell": cell["cell"],
                    "x": cell["x"],
                    "y": cell["y"],
                    "tile_index": cell["secondary_index"],
                }
                for cell in tilemap_cells
                if cell["secondary_index"] in no_page
            ]
            overlay["tis_usage"].update({
                "primary_no_page_cell_count": len(primary_no_page),
                "primary_no_page_cells": primary_no_page,
                "secondary_no_page_cell_count": len(secondary_no_page),
                "secondary_no_page_cells": secondary_no_page,
            })
        if tis_info["storage_format"] == "palette":
            overlay["pvrz_status"] = "not_applicable_palette_based_tis"
            overlay["pvrz_pages"] = []
            continue
        if not inspect_pages:
            continue
        page_results = []
        for page in tis_info["page_indices"]:
            resref = pvrz_resref(tis_name, page)
            page_data = fetch(resref, "pvrz")
            if page_data is None:
                page_results.append({"page": page, "resref": resref, "status": "missing"})
                continue
            try:
                stats = pvrz_stats(page_data)
                page_results.append({
                    "page": page,
                    "resref": resref,
                    "status": "loaded",
                    **stats,
                })
            except Exception as exc:
                page_results.append({
                    "page": page,
                    "resref": resref,
                    "status": "invalid",
                    "error": str(exc),
                })
        overlay["pvrz_pages"] = page_results
        overlay["pvrz_format_histogram"] = dict(sorted(Counter(
            p.get("pixel_format_name", p.get("status", "unknown")) for p in page_results
        ).items()))
        overlay["missing_pvrz_pages"] = [
            p["resref"] for p in page_results if p["status"] == "missing"
        ]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("areas", nargs="+")
    parser.add_argument(
        "--game-root", default=r"C:\InfinityLab\BG2EE-P1",
        help="BG2:EE installation root on the Windows lab machine",
    )
    parser.add_argument(
        "--skip-pvrz", action="store_true",
        help="inspect WED/TIS metadata only; do not fetch/decompress PVRZ pages",
    )
    args = parser.parse_args()

    source = SshByteSource(ssh_from_env("INFINITY_LAB_SSH"), args.game_root)
    resources = _Resources(source)

    def fetch(resref: str, extension: str) -> bytes | None:
        return resources.get(resref.upper(), TYPES[extension], extension)

    reports = []
    failed = False
    for area in (value.upper() for value in args.areas):
        try:
            reports.append(inspect_area(area, fetch, inspect_pages=not args.skip_pvrz))
        except Exception as exc:
            failed = True
            reports.append({"area": area, "error": f"{type(exc).__name__}: {exc}"})

    print(json.dumps({
        "tool": "area_compositor_diagnostics",
        "writes_game_files": False,
        "exports_game_graphics": False,
        "reports": reports,
    }, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

# SPDX-License-Identifier: Apache-2.0
"""ADR-0149: draw an area (ours or the game's) from its files, for a local preview.

The game preview follows the BG2/EE WED compositor: primary and secondary tiles are composed
with the selected overlay tile, and palette TIS animation tiles are supported. Search-map and
wall diagnostics can optionally be drawn over the result. Game graphics remain local and are
never written to the repository (CR-2026-030).
"""
from __future__ import annotations

import struct
from typing import Callable

from . import AreaError
from .maps import CELL_H, CELL_W, IMPASSABLE, read_bmp
from .tis import (
    NO_PAGE, TILE, page_name, read_palette_tis, read_pvrz_rgba, read_tis,
)
from .wed import read_wed

Fetch = Callable[[str, str], 'bytes | None']        # (resref, extension) -> bytes
_BLACK_TILE = bytes((0, 0, 0, 255)) * (TILE * TILE)


def _load_tileset(tis_name: str, fetch: Fetch) -> tuple[bool, tuple[bytes, ...]]:
    """Load all 64x64 tiles of either a PVRZ-backed or palette-based TIS."""
    data = fetch(tis_name, 'tis')
    if data is None:
        raise AreaError('MISSING_REF', f'{tis_name}.TIS')
    if data[:8] != b'TIS V1  ' or len(data) < 24:
        raise AreaError('BAD_TIS', f'{tis_name}: invalid header')
    count, tile_size, _offset, dim = struct.unpack_from('<IIII', data, 8)
    if dim != TILE:
        raise AreaError('BAD_TIS', f'{tis_name}: expected {TILE}x{TILE} tiles, got {dim}x{dim}')
    if tile_size == 12:
        entries = read_tis(data)
        pages = {}
        for page in sorted({entry[0] for entry in entries if entry[0] != NO_PAGE}):
            resref = page_name(tis_name, page)
            page_data = fetch(resref, 'pvrz')
            if page_data is None:
                raise AreaError('MISSING_REF', f'{resref}.PVRZ')
            pages[page] = read_pvrz_rgba(page_data)
        tiles = []
        for page, x, y in entries:
            if page == NO_PAGE:
                # Near Infinity's TIS V2 decoder returns an opaque black placeholder for NO_PAGE.
                tiles.append(_BLACK_TILE)
                continue
            if page not in pages:
                raise AreaError('MISSING_REF', f'{page_name(tis_name, page)}.PVRZ')
            pw, ph, pixels = pages[page]
            if x + TILE > pw or y + TILE > ph:
                raise AreaError('BAD_TIS', f'{tis_name} tile outside PVRZ page {page}')
            tile = bytearray(TILE * TILE * 4)
            for row in range(TILE):
                src = ((y + row) * pw + x) * 4
                dst = row * TILE * 4
                tile[dst:dst + TILE * 4] = pixels[src:src + TILE * 4]
            tiles.append(bytes(tile))
        if len(tiles) != count:
            raise AreaError('BAD_TIS', f'{tis_name}: tile count mismatch')
        return False, tuple(tiles)
    if tile_size == 1024 + dim * dim:
        _tile_dim, tiles = read_palette_tis(data)
        if len(tiles) != count:
            raise AreaError('BAD_TIS', f'{tis_name}: palette tile count mismatch')
        return True, tiles
    raise AreaError('BAD_TIS', f'{tis_name}: unsupported tile size {tile_size}')


def _tile_rgb(tile: bytes | None) -> bytes:
    if tile is None:
        return bytes(TILE * TILE * 3)
    rgb = bytearray(TILE * TILE * 3)
    for i in range(TILE * TILE):
        src, dst = i * 4, i * 3
        rgb[dst:dst + 3] = tile[src:src + 3]
    return bytes(rgb)


def _blend_bg2_tile(primary: bytes | None, secondary: bytes | None, overlay: bytes,
                    transparency: int, base_is_paletted: bool) -> bytes:
    """Match Near Infinity's BG2 blended-overlay pixel composition."""
    out = bytearray(TILE * TILE * 3)
    alpha_src, alpha_dst = transparency, 255 - transparency
    for i in range(TILE * TILE):
        pos = i * 4
        if primary is None:
            pr = pg = pb = 0
            pa = False
        else:
            pr, pg, pb, p_alpha = primary[pos:pos + 4]
            pa = p_alpha != 0
        if secondary is None:
            sr = sg = sb = 0
            sa = False
        else:
            sr, sg, sb, s_alpha = secondary[pos:pos + 4]
            sa = s_alpha != 0
        or_, og, ob = overlay[pos:pos + 3]

        if pa and not sa:
            if base_is_paletted:
                fr = (pr * alpha_src + or_ * alpha_dst) >> 8
                fg = (pg * alpha_src + og * alpha_dst) >> 8
                fb = (pb * alpha_src + ob * alpha_dst) >> 8
            elif secondary is not None:
                fr, fg, fb = pr, pg, pb
            else:
                fr = (pr * alpha_src + or_ * alpha_dst) >> 8
                fg = (pg * alpha_src + og * alpha_dst) >> 8
                fb = (pb * alpha_src + ob * alpha_dst) >> 8
        elif pa and sa:
            fr = (pr * alpha_src + sr * alpha_dst) >> 8
            fg = (pg * alpha_src + sg * alpha_dst) >> 8
            fb = (pb * alpha_src + sb * alpha_dst) >> 8
        elif not pa and not sa:
            fr, fg, fb = or_, og, ob
        else:
            fr = (sr * alpha_src + or_ * alpha_dst) >> 8
            fg = (sg * alpha_src + og * alpha_dst) >> 8
            fb = (sb * alpha_src + ob * alpha_dst) >> 8
        dst = i * 3
        out[dst:dst + 3] = bytes((fr, fg, fb))
    return bytes(out)


def _overlay_index(flags: int) -> int:
    """Return the first selected WED overlay bit (bit 1 maps to overlay 1)."""
    for bit in range(1, 8):
        if flags & (1 << bit):
            return bit
    return 0


def _area_overlay_transparency(are_data: bytes) -> int:
    # BG2:EE stores this unsigned byte at ARE offset 0x82; zero means the 50% default.
    value = are_data[0x82] if len(are_data) > 0x82 else 0
    return value or 128


def render_area(area: str, fetch: Fetch, *, search: bool = False, walls: bool = False,
                animation_frame: int = 0, overlay_transparency: int | None = None
                ) -> tuple[int, int, bytes]:
    """Render the area using BG2/EE primary, secondary and selected-overlay composition.

    `animation_frame` selects the frame of animated TIS cells (zero is the initial frame).
    `overlay_transparency` overrides the ARE value for diagnostics; otherwise the BG2:EE ARE
    setting is used, with zero mapped to the engine's 128 (50%) default.
    """
    from .are import read_are_summary
    if not isinstance(animation_frame, int) or animation_frame < 0:
        raise AreaError('ANIMATION_FRAME', f'{animation_frame!r}')
    are = fetch(area, 'are')
    if are is None:
        raise AreaError('MISSING_REF', f'{area}.ARE')
    wed_name = read_are_summary(are)['wed']
    wed_data = fetch(wed_name, 'wed')
    if wed_data is None:
        raise AreaError('MISSING_REF', f'{wed_name}.WED')
    wed = read_wed(wed_data)
    if not wed.overlays or not wed.tilemaps:
        raise AreaError('BAD_WED', f'{wed_name}: no overlay tilemaps')
    w_tiles, h_tiles, _base_tis_name = wed.overlays[0]
    if w_tiles <= 0 or h_tiles <= 0 or len(wed.tilemaps[0]) != w_tiles * h_tiles:
        raise AreaError('BAD_WED', f'{wed_name}: invalid base overlay dimensions')

    tilesets = []
    for index, (ow, oh, tis_name) in enumerate(wed.overlays):
        if ow <= 0 or oh <= 0 or not tis_name:
            tilesets.append((False, ()))
        else:
            tilesets.append(_load_tileset(tis_name, fetch))
    base_is_paletted, base_tiles = tilesets[0]
    if overlay_transparency is None:
        overlay_transparency = _area_overlay_transparency(are)
    if (not isinstance(overlay_transparency, int)
            or not 0 <= overlay_transparency <= 255):
        raise AreaError('OVERLAY_TRANSPARENCY', f'{overlay_transparency!r}')

    width, height = w_tiles * TILE, h_tiles * TILE
    rgb = bytearray(width * height * 3)
    for cell_index, cell in enumerate(wed.tilemaps[0]):
        primary = None
        if cell.primary_indices:
            primary_index = cell.primary_indices[animation_frame % len(cell.primary_indices)]
            if 0 <= primary_index < len(base_tiles):
                primary = base_tiles[primary_index]
        secondary = (base_tiles[cell.secondary_index]
                     if 0 <= cell.secondary_index < len(base_tiles) else None)

        overlay_index = _overlay_index(cell.overlay_flags)
        overlay_tile = None
        if 0 < overlay_index < len(tilesets) and overlay_index < len(wed.tilemaps):
            overlay_tiles = tilesets[overlay_index][1]
            overlay_cells = wed.tilemaps[overlay_index]
            if overlay_tiles and overlay_cells and overlay_cells[0].primary_indices:
                frames = overlay_cells[0].primary_indices
                frame_index = frames[animation_frame % len(frames)]
                if 0 <= frame_index < len(overlay_tiles):
                    overlay_tile = overlay_tiles[frame_index]

        if overlay_tile is not None:
            cell_rgb = _blend_bg2_tile(
                primary, secondary, overlay_tile, overlay_transparency, base_is_paletted
            )
        else:
            cell_rgb = _tile_rgb(primary)
        cx, cy = (cell_index % w_tiles) * TILE, (cell_index // w_tiles) * TILE
        for row in range(TILE):
            src = row * TILE * 3
            dst = ((cy + row) * width + cx) * 3
            rgb[dst:dst + TILE * 3] = cell_rgb[src:src + TILE * 3]

    if search:
        sr = fetch(f'{wed_name}SR', 'bmp')
        if sr is not None:
            mw, mh, _bpp, codes = read_bmp(sr)
            for y in range(height):
                j = min(mh - 1, y // CELL_H)
                for x in range(width):
                    if codes[j * mw + min(mw - 1, x // CELL_W)] in IMPASSABLE:
                        o = (y * width + x) * 3
                        rgb[o] = min(255, rgb[o] // 2 + 128)
                        rgb[o + 1] //= 2
                        rgb[o + 2] //= 2
    if walls:
        for wall in wed.walls:
            pts = list(wall.points)
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                steps = max(abs(x2 - x1), abs(y2 - y1), 1)
                for s in range(steps + 1):
                    x, y = x1 + (x2 - x1) * s // steps, y1 + (y2 - y1) * s // steps
                    if 0 <= x < width and 0 <= y < height:
                        o = (y * width + x) * 3
                        rgb[o:o + 3] = b'\xff\xe0\x20'
    return width, height, bytes(rgb)

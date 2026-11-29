# SPDX-License-Identifier: Apache-2.0
"""ADR-0149: the area picture as a TIS V2 and its PVRZ pages.

A TIS V2 (the EE's) holds, per 64x64 tile, 12 bytes: the page and the tile's x, y in it. A page
is a PVRZ: the uncompressed size (dword) and a zlib-compressed PVR3 texture, DXT1 here. The page
name comes from the TIS name: its first letter, its last four characters and the page number in
two digits (measured in the lab: AR0310 -> A031000). Our TIS names have six characters (`IA` and
four digits), so our pages are `I` + four digits + two digits, and no page of the game starts
with `I` (measured 2026-11-27). Pages are powers of two up to 1024, as the game's (1024x512 for
AR0515).
"""
from __future__ import annotations

import struct
import zlib

from . import AreaError
from .dxt import decode_dxt1, decode_dxt1_rgba, decode_dxt5, decode_dxt5_rgba, encode_dxt1

TILE = 64
PAGE_TILES = 16                # 16x16 tiles = a 1024x1024 page at most
TIS_HEADER = 0x18
PVR3 = 0x03525650
FMT_DXT1, FMT_DXT5 = 7, 11
NO_PAGE = 0xFFFFFFFF


def page_name(tis_name: str, page: int) -> str:
    tis_name = tis_name.upper()
    area_code = tis_name[2:]
    if (len(area_code) not in (4, 5) or (len(area_code) == 5 and not area_code.endswith('N'))
            or not 0 <= page <= 99):
        raise AreaError('PAGE_NAME', f'{tis_name} page {page}')
    return f'{tis_name[0]}{area_code}{page:02d}'


def _pow2(n: int) -> int:
    p = 64
    while p < n:
        p *= 2
    return p


def write_pvrz(rgb: bytes, width: int, height: int) -> bytes:
    data = encode_dxt1(rgb, width, height)
    header = struct.pack('<IIQIIIIIIIII', PVR3, 0, FMT_DXT1, 0, 0, height, width, 1, 1, 1, 1, 0)
    raw = header + data
    return struct.pack('<I', len(raw)) + zlib.compress(raw, 9)


def read_pvrz(data: bytes) -> tuple[int, int, bytes]:
    """(width, height, RGB) of a page."""
    if len(data) < 8:
        raise AreaError('BAD_PVRZ', 'too short')
    raw = zlib.decompress(data[4:])
    if len(raw) < 52:
        raise AreaError('BAD_PVRZ', 'no header')
    version, _f, fmt, _cs, _ct, height, width, _d, _s, _fa, _m, meta = \
        struct.unpack_from('<IIQIIIIIIIII', raw, 0)
    if version != PVR3 or fmt not in (FMT_DXT1, FMT_DXT5):
        raise AreaError('BAD_PVRZ', f'version {version:#x} format {fmt}')
    body = raw[52 + meta:]
    decode = decode_dxt1 if fmt == FMT_DXT1 else decode_dxt5
    return width, height, decode(body, width, height)


def read_pvrz_rgba(data: bytes) -> tuple[int, int, bytes]:
    """Decode a PVRZ page as (width, height, RGBA), retaining DXT transparency."""
    if len(data) < 8:
        raise AreaError('BAD_PVRZ', 'too short')
    raw = zlib.decompress(data[4:])
    if len(raw) < 52:
        raise AreaError('BAD_PVRZ', 'no header')
    version, _f, fmt, _cs, _ct, height, width, _d, _s, _fa, _m, meta = \
        struct.unpack_from('<IIQIIIIIIIII', raw, 0)
    if version != PVR3 or fmt not in (FMT_DXT1, FMT_DXT5):
        raise AreaError('BAD_PVRZ', f'version {version:#x} format {fmt}')
    body = raw[52 + meta:]
    decode = decode_dxt1_rgba if fmt == FMT_DXT1 else decode_dxt5_rgba
    return width, height, decode(body, width, height)


MARGIN = 4                     # pixels of the block's edge repeated past it (one DXT block)


def build_tis(name: str, rgb: bytes, w_tiles: int, h_tiles: int
              ) -> tuple[bytes, dict[str, bytes]]:
    """(TIS file, {page name: PVRZ}) for a picture of w_tiles x h_tiles tiles, row by row.

    Each page holds a block of up to 16x16 tiles exactly as they sit in the picture, so the
    neighbour of a tile in the page is its neighbour in the picture; past the block's right and
    bottom edges the edge pixels are repeated. When the engine scales the picture it blends a
    tile's border with the page's next pixels: tiles laid in a row of 16 regardless of the
    picture showed lines at every tile seam (lab, 2026-11-27). The game's pages hold blocks too
    (AR0310, AR0515)."""
    width = w_tiles * TILE
    if len(rgb) != width * h_tiles * TILE * 3:
        raise AreaError('BAD_PICTURE', f'{len(rgb)} bytes for {w_tiles}x{h_tiles} tiles')
    entries: list[tuple[int, int, int] | None] = [None] * (w_tiles * h_tiles)
    pages: dict[str, bytes] = {}
    index = 0
    for by in range(0, h_tiles, PAGE_TILES):
        for bx in range(0, w_tiles, PAGE_TILES):
            bw, bh = min(PAGE_TILES, w_tiles - bx), min(PAGE_TILES, h_tiles - by)
            used_w, used_h = bw * TILE, bh * TILE
            pw = _pow2(used_w + (MARGIN if used_w % 1024 else 0))
            ph = _pow2(used_h + (MARGIN if used_h % 1024 else 0))
            pw, ph = min(pw, 1024), min(ph, 1024)
            page = bytearray(pw * ph * 3)
            for row in range(used_h):
                src = ((by * TILE + row) * width + bx * TILE) * 3
                line = rgb[src:src + used_w * 3]
                extra = min(MARGIN, pw - used_w)
                line += line[-3:] * extra                     # repeat the right edge
                dst = row * pw * 3
                page[dst:dst + len(line)] = line
            last = page[(used_h - 1) * pw * 3:used_h * pw * 3]
            for row in range(used_h, min(ph, used_h + MARGIN)):  # repeat the bottom edge
                page[row * pw * 3:(row + 1) * pw * 3] = last
            for ty in range(bh):
                for tx in range(bw):
                    entries[(by + ty) * w_tiles + bx + tx] = (index, tx * TILE, ty * TILE)
            pages[page_name(name, index)] = write_pvrz(bytes(page), pw, ph)
            index += 1
    header = b'TIS V1  ' + struct.pack('<IIII', len(entries), 12, TIS_HEADER, TILE)
    return header + b''.join(struct.pack('<III', *e) for e in entries), pages


def read_tis(data: bytes) -> list[tuple[int, int, int]]:
    """The (page, x, y) of every tile of a TIS V2 file."""
    if data[:8] != b'TIS V1  ' or len(data) < TIS_HEADER:
        raise AreaError('BAD_TIS', 'no header')
    count, size, offset, dim = struct.unpack_from('<IIII', data, 8)
    if size != 12 or dim != TILE or len(data) < offset + 12 * count:
        raise AreaError('BAD_TIS', f'tile size {size}, dimension {dim}')
    return [struct.unpack_from('<III', data, offset + 12 * i) for i in range(count)]


def read_palette_tis(data: bytes) -> tuple[int, tuple[bytes, ...]]:
    """Read legacy palette TIS tiles as RGBA, following the engine's green-key rule.

    Each tile stores 256 BGRA palette entries followed by one byte per pixel. The first palette
    entry is transparent only when its RGB value is the legacy green sentinel (0, 255, 0); in that
    case its stored alpha is retained and its visible RGB is changed to black. All other entries
    are treated as opaque, as in Near Infinity's TisV1Decoder.
    """
    if data[:8] != b'TIS V1  ' or len(data) < TIS_HEADER:
        raise AreaError('BAD_TIS', 'no palette header')
    count, tile_size, offset, dim = struct.unpack_from('<IIII', data, 8)
    expected_tile_size = 1024 + dim * dim
    if tile_size != expected_tile_size or dim <= 0 or offset < TIS_HEADER:
        raise AreaError('BAD_TIS', f'palette tile size {tile_size}, dimension {dim}')
    if len(data) < offset + count * tile_size:
        raise AreaError('BAD_TIS', 'truncated palette tiles')
    tiles = []
    for tile_index in range(count):
        record = offset + tile_index * tile_size
        palette = []
        for colour_index in range(256):
            b, g, r, a = struct.unpack_from('<4B', data, record + colour_index * 4)
            if colour_index == 0 and (r, g, b) == (0, 255, 0):
                palette.append((0, 0, 0, a))
            else:
                palette.append((r, g, b, 255))
        pixels_offset = record + 1024
        pixels = data[pixels_offset:pixels_offset + dim * dim]
        rgba = bytearray(dim * dim * 4)
        for i, palette_index in enumerate(pixels):
            rgba[i * 4:i * 4 + 4] = bytes(palette[palette_index])
        tiles.append(bytes(rgba))
    return dim, tuple(tiles)


def render_tis(entries: list[tuple[int, int, int]], pages: dict[int, tuple[int, int, bytes]],
               w_tiles: int, h_tiles: int, lookup: list[int] | None = None) -> bytes:
    """The picture (RGB) from tile entries and decoded pages {page: (w, h, rgb)}; `lookup` maps
    each cell to its tile (the WED's), cell order when absent. A missing page draws black."""
    width = w_tiles * TILE
    out = bytearray(width * h_tiles * TILE * 3)
    for cell in range(w_tiles * h_tiles):
        t = lookup[cell] if lookup else cell
        if t >= len(entries):
            continue
        page, px, py = entries[t]
        if page == NO_PAGE or page not in pages:
            continue
        pw, _ph, prgb = pages[page]
        cx, cy = (cell % w_tiles) * TILE, (cell // w_tiles) * TILE
        for row in range(TILE):
            src = ((py + row) * pw + px) * 3
            dst = ((cy + row) * width + cx) * 3
            out[dst:dst + TILE * 3] = prgb[src:src + TILE * 3]
    return bytes(out)

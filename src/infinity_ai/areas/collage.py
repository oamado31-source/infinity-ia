# SPDX-License-Identifier: Apache-2.0
"""ADR-0161: a new exterior made of pieces of the build's own areas ("kitbash").

The recipe (`picture: {kind: collage, base, pieces}`) names only a source area and a rectangle for
each piece, never pixels. In the lab the sources are read from the build and composed here:

- the **base** is ground from one area: one rectangle repeated, or several rectangles of the same
  size drawn at random (`rects`, with a `seed`), each row shifted by half a block and each block
  fading into its neighbours over `feather` pixels, so the repetition does not show as a grid;
  with `scatter`, the rows shift at random and that many more blocks, faded to an ellipse, are
  dropped at random places on top, so the tufts of a small rectangle do not line up in rows;
- each **piece** (a building, a stretch of wall, a square) is copied at `at`, over what is below
  it, in the recipe's order; its border fades into what is below over `feather` pixels (one
  number, or one per side: left, top, right, bottom; never on a side that lies on the area's own
  border), and an optional `mask` (a polygon in the piece's own pixels) cuts it to a shape;
- a piece's `colour` brings it to the base's light and grade: `auto` scales each channel so that
  the ground around the piece (its faded border, or what its mask leaves out) has the mean of
  what lies below it there, or an explicit `{gain, offset}`; areas of different builds differ
  most in this;
- a masked piece's `ground_match` takes out the halo: the ring within `depth` px of the mask's
  edge is measured against what lies below it (what would show without the piece), and there
  each pixel becomes the ground below plus the piece's own detail scaled to that spread (fully
  over the first two thirds, back to the piece over the last), so the ring keeps the base's
  own texture. In the NWNforBG areas the halo is contrast, not colour: busy ground (spread
  near 45) on a smooth base (near 8). Ground is also too textured for a colour key: its own
  spread is as large as its distance to a roof;
- `rough` (a piece's or the base's) turns a faded border into a rough one: where the linear fade
  reaches a smooth noise the piece ends, over that many px instead of the whole feather. A wide
  fade averages two textures and reads as a blur; a rough edge keeps both at full contrast and
  wanders like a patch of ground. The maps still follow the linear fade;
- a piece's `solid` polygons (a building, a tree: in the piece's own pixels) stay fully
  opaque and out of the ground match, so only ground fades or is matched; a tower or a tree
  near the edge of the mask no longer turns translucent;
- `sharpen` (a piece's or the base's) is an unsharp mask for a source rendered softer than the
  others (in NWNforBG the town of NW4000 is about four times as sharp as NW3000 and NW3100);
- each cell of the search, height and light maps takes the source's value where the piece is
  nearly opaque (`OPAQUE`), so a building still blocks and its door step is still floor, and no
  hidden obstacle comes in with a faded border;
- the source's walls that fall inside a piece (and its mask, give or take `wall_slack` pixels)
  move with it, so whoever walks behind the building is hidden; the others are reported.

Rectangles, positions and the area itself sit on the search map's grid (16 x 12 px): a piece's
cells then match the source's exactly. Nothing is mirrored: the game's light always comes from
the same side. The picture is game data: it lives only in ~/.infinity-ai and the lab's override
(CR-2026-030).
"""
from __future__ import annotations

import json
import random
import struct
import zlib
from dataclasses import dataclass
from typing import Callable

from . import AreaError
from .maps import CELL_H, CELL_W, FLAT, map_size, read_bmp
from .wed import Wall

MAX_FEATHER = 96
MAX_SLACK = 32
MAX_SCATTER = 2000
AUTO_GAIN = (0.7, 1.4)           # the auto colour match never scales a channel beyond this
GAIN = (0.5, 2.0)
MAX_OFFSET = 64
BAND = 16                        # a hard piece's colour is matched on this band of its border
MIN_GROUND = 64                  # outside-the-mask samples the auto colour prefers
MATCH_CONTRAST = (0.2, 1.5)      # the ground match's contrast ratio stays within this
ROUGH = (4, 48)                  # a rough edge's band, px
NOISE_STEP = 4                   # the rough edges' noise is kept at this resolution
# (cell width, cell height, weight) of the value noise: wider than tall, so a rough border
# runs along the ground like the game's own patches, not up and down
NOISE_OCTAVES = ((112, 40, 0.6), (36, 14, 0.4))
MAX_SHARPEN = 3.0
SHARPEN_RADIUS = 2               # the unsharp mask's box blur reaches this far
OPAQUE = 230                     # a cell takes the piece's map values from this opacity up
DEFAULT_LIGHT = (128, 128, 128)
_RESREF_OK = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_#')


@dataclass(frozen=True)
class Piece:
    piece_id: str
    source: str
    rect: tuple[int, int, int, int]                   # x, y, w, h in the source
    at: tuple[int, int]                               # where its top-left goes in our area
    feather: tuple[int, int, int, int] = (0, 0, 0, 0)  # left, top, right, bottom
    mask: tuple[tuple[int, int], ...] | None = None   # polygon in the piece's own pixels
    walls: bool = True
    wall_slack: int = 16
    colour: object = None            # None, 'auto' or ((gain r, g, b), (offset r, g, b))
    ground_match: int | None = None                    # depth in px, masked pieces only
    rough: int | None = None                           # band of a rough edge, px
    sharpen: float = 0.0                               # unsharp mask amount
    solid: tuple[tuple[tuple[int, int], ...], ...] = ()   # polygons that never fade


@dataclass(frozen=True)
class CollagePlan:
    base_source: str
    base_rects: tuple[tuple[int, int, int, int], ...]
    pieces: tuple[Piece, ...]
    base_seed: int = 0
    base_feather: int = 0
    base_scatter: int = 0
    base_rough: int | None = None
    base_sharpen: float = 0.0

    @property
    def base_rect(self) -> tuple[int, int, int, int]:
        return self.base_rects[0]

    def sources(self) -> tuple[str, ...]:
        return tuple(sorted({self.base_source, *(p.source for p in self.pieces)}))


@dataclass(frozen=True)
class SourceArea:
    """What a piece needs of a source area: its picture, its maps and its walls."""
    name: str
    width: int
    height: int
    rgb: bytes
    codes: tuple[int, ...]               # search map, map_size(width, height), top to bottom
    walls: tuple[Wall, ...]
    heights: tuple[int, ...] | None = None              # height map (0..15), same cells
    lights: tuple[tuple[int, int, int], ...] | None = None   # light map colour of each cell


@dataclass(frozen=True)
class Collage:
    rgb: bytes
    codes: list[int]
    walls: tuple[tuple[str, Wall], ...]
    dropped_walls: dict[str, list[tuple[int, int, int, int]]]   # piece id -> bboxes (in source)
    heights: list[int] | None = None
    lights: list[tuple[int, int, int]] | None = None
    colours: dict[str, tuple[tuple[float, ...], tuple[int, ...]]] | None = None   # applied
    ground_gains: dict[str, tuple[float, ...]] | None = None    # ring contrast ratios


# ----------------------------------------------------------------------------- parsing

def _int(v: object, lo: int, hi: int) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def _resref(v: object, where: str) -> str:
    if not (isinstance(v, str) and 1 <= len(v) <= 8 and set(v.upper()) <= _RESREF_OK):
        raise AreaError('COLLAGE', f'{where}: source precisa ser o nome de uma área (até 8)')
    return v.upper()


def _rect(v: object, where: str) -> tuple[int, int, int, int]:
    if not (isinstance(v, list) and len(v) == 4 and all(_int(n, 0, 32767) for n in v)
            and v[2] > 0 and v[3] > 0):
        raise AreaError('COLLAGE', f'{where}: rect = [x, y, largura, altura]')
    x, y, w, h = v
    if x % CELL_W or w % CELL_W or y % CELL_H or h % CELL_H:
        raise AreaError('OFF_GRID', f'{where}: x e largura em múltiplos de {CELL_W}, y e altura '
                                    f'em múltiplos de {CELL_H} (a grade do mapa de busca)')
    return x, y, w, h


def _feather(v: object, where: str, mask: bool) -> tuple[int, int, int, int]:
    if _int(v, 0, MAX_FEATHER):
        return (v, v, v, v)
    if (isinstance(v, list) and len(v) == 4 and all(_int(n, 0, MAX_FEATHER) for n in v)
            and not mask):
        return tuple(v)
    raise AreaError('COLLAGE', f'{where}: feather de 0 a {MAX_FEATHER}, ou [esquerda, topo, '
                               'direita, base] num recorte sem mask')


def _num(v: object, lo: float, hi: float) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi


def _colour(v: object, where: str) -> object:
    if v is None or v == 'auto':
        return v
    if (isinstance(v, dict) and set(v) <= {'gain', 'offset'} and v
            and all(isinstance(v.get(k, [0, 0, 0]), list) and len(v.get(k, [0, 0, 0])) == 3
                    for k in ('gain', 'offset'))):
        gain = v.get('gain', [1, 1, 1])
        offset = v.get('offset', [0, 0, 0])
        if (all(_num(g, *GAIN) for g in gain)
                and all(_int(o, -MAX_OFFSET, MAX_OFFSET) for o in offset)):
            return tuple(float(g) for g in gain), tuple(offset)
    raise AreaError('COLLAGE', f'{where}: colour = "auto" ou {{gain: [r, g, b] de {GAIN[0]} a '
                               f'{GAIN[1]}, offset: [r, g, b] de -{MAX_OFFSET} a {MAX_OFFSET}}}')


def _rough(v: object, where: str, feather) -> int | None:
    if v is None:
        return None
    if not _int(v, *ROUGH):
        raise AreaError('COLLAGE', f'{where}: rough = largura da borda irregular, de {ROUGH[0]} '
                                   f'a {ROUGH[1]} px')
    if not any(feather):
        raise AreaError('COLLAGE', f'{where}: rough precisa de feather (é nele que a borda '
                                   'irregular corre)')
    return v


def _sharpen(v: object, where: str) -> float:
    if not _num(v, 0, MAX_SHARPEN):
        raise AreaError('COLLAGE', f'{where}: sharpen de 0 a {MAX_SHARPEN}')
    return float(v)


def _base(base: object) -> tuple[tuple, int, int, int]:
    if not (isinstance(base, dict) and 'source' in base
            and (set(base) == {'source', 'rect'}
                 or set(base) <= {'source', 'rects', 'seed', 'feather', 'scatter', 'rough',
                                  'sharpen'}
                 and 'rects' in base)):
        raise AreaError('COLLAGE', 'base = {source, rect} ou {source, rects, seed, feather, '
                                   'scatter, rough, sharpen}')
    if 'rect' in base:
        return (_rect(base['rect'], 'base'),), 0, 0, 0
    raw = base['rects']
    if not (isinstance(raw, list) and raw):
        raise AreaError('COLLAGE', 'base.rects: uma lista de retângulos')
    rects = tuple(_rect(r, f'base.rects[{i}]') for i, r in enumerate(raw))
    if len({(r[2], r[3]) for r in rects}) != 1:
        raise AreaError('COLLAGE', 'base.rects: todos do mesmo tamanho')
    seed, feather = base.get('seed', 0), base.get('feather', 0)
    if not _int(seed, 0, 2 ** 31) or not _int(feather, 0, MAX_FEATHER):
        raise AreaError('COLLAGE', f'base: seed 0+ e feather de 0 a {MAX_FEATHER}')
    w, h = rects[0][2], rects[0][3]
    fx, fy = _step_overlap(feather)
    if fx >= w or fy >= h:
        raise AreaError('COLLAGE', 'base: o feather precisa ser menor que o retângulo')
    scatter = base.get('scatter', 0)
    if not _int(scatter, 0, MAX_SCATTER):
        raise AreaError('COLLAGE', f'base: scatter de 0 a {MAX_SCATTER}')
    return rects, seed, feather, scatter


def parse_collage(raw: object, width_px: int, height_px: int) -> CollagePlan:
    if not (isinstance(raw, dict) and set(raw) == {'kind', 'base', 'pieces'}):
        raise AreaError('COLLAGE', 'picture = {kind: collage, base, pieces}')
    if width_px % CELL_W or height_px % CELL_H:
        raise AreaError('AREA_GRID', f'uma área de recortes precisa de largura múltipla de '
                                     f'{CELL_W} e altura múltipla de {CELL_H} px (a altura em '
                                     f'tiles múltipla de 3), para a última linha ter recorte')
    b_rects, b_seed, b_feather, b_scatter = _base(raw['base'])
    b_src = _resref(raw['base']['source'], 'base')
    b_rough = _rough(raw['base'].get('rough'), 'base', (b_feather,))
    b_sharpen = _sharpen(raw['base'].get('sharpen', 0), 'base')
    if not isinstance(raw['pieces'], list):
        raise AreaError('COLLAGE', 'pieces precisa ser uma lista')
    pieces, seen = [], set()
    keys = {'id', 'source', 'rect', 'at', 'feather', 'mask', 'walls', 'wall_slack', 'colour',
            'ground_match', 'rough', 'sharpen', 'solid'}
    for i, p in enumerate(raw['pieces']):
        where = f'pieces[{i}]'
        if not (isinstance(p, dict) and {'id', 'source', 'rect', 'at'} <= set(p) <= keys
                and isinstance(p['id'], str) and 0 < len(p['id']) <= 48):
            raise AreaError('COLLAGE', f'{where}: id, source, rect, at [, feather, mask, walls, '
                                       'wall_slack, colour, ground_match, rough, sharpen, '
                                       'solid]')
        if p['id'] in seen:
            raise AreaError('COLLAGE', f'{where}: id repetido {p["id"]}')
        seen.add(p['id'])
        rect = _rect(p['rect'], where)
        at = p['at']
        if not (isinstance(at, list) and len(at) == 2 and all(_int(n, 0, 32767) for n in at)):
            raise AreaError('COLLAGE', f'{where}: at = [x, y]')
        if at[0] % CELL_W or at[1] % CELL_H:
            raise AreaError('OFF_GRID', f'{where}: at em múltiplos de {CELL_W} e {CELL_H}')
        if at[0] + rect[2] > width_px or at[1] + rect[3] > height_px:
            raise AreaError('PIECE_OUTSIDE', f'{where}: o recorte passa da borda da área')
        slack = p.get('wall_slack', 16)
        if not _int(slack, 0, MAX_SLACK):
            raise AreaError('COLLAGE', f'{where}: wall_slack de 0 a {MAX_SLACK}')
        feather = _feather(p.get('feather', 0), where, p.get('mask') is not None)
        mask = p.get('mask')
        if mask is not None:
            if not (isinstance(mask, list) and len(mask) >= 3 and all(
                    isinstance(q, list) and len(q) == 2 and _int(q[0], 0, rect[2])
                    and _int(q[1], 0, rect[3]) for q in mask)):
                raise AreaError('COLLAGE', f'{where}: mask = polígono de 3 pontos ou mais, '
                                           'dentro do recorte')
            mask = tuple((q[0], q[1]) for q in mask)
        solid = p.get('solid', [])
        if not (isinstance(solid, list) and all(
                isinstance(poly, list) and len(poly) >= 3 and all(
                    isinstance(q, list) and len(q) == 2 and _int(q[0], 0, rect[2])
                    and _int(q[1], 0, rect[3]) for q in poly) for poly in solid)):
            raise AreaError('COLLAGE', f'{where}: solid = lista de polígonos de 3 pontos ou '
                                       'mais, dentro do recorte')
        solid = tuple(tuple((q[0], q[1]) for q in poly) for poly in solid)
        if not isinstance(p.get('walls', True), bool):
            raise AreaError('COLLAGE', f'{where}: walls true ou false')
        key = p.get('ground_match')
        if key is not None and not (_int(key, 3, 160) and mask is not None):
            raise AreaError('COLLAGE', f'{where}: ground_match = profundidade de 3 a 160 px, só '
                                       'num recorte com mask')
        pieces.append(Piece(p['id'], _resref(p['source'], where), rect, (at[0], at[1]),
                            feather, mask, p.get('walls', True), slack,
                            _colour(p.get('colour'), where), key,
                            _rough(p.get('rough'), where, feather),
                            _sharpen(p.get('sharpen', 0), where), solid))
    return CollagePlan(b_src, b_rects, tuple(pieces), b_seed, b_feather, b_scatter, b_rough,
                       b_sharpen)


# ----------------------------------------------------------------------------- reading sources

Fetch = Callable[[str, str], 'bytes | None']


def bmp_palette(data: bytes) -> list[tuple[int, int, int]]:
    """The palette of a 4- or 8-bit BMP, as RGB."""
    colours = struct.unpack_from('<I', data, 46)[0] or (1 << struct.unpack_from('<H', data, 28)[0])
    start = 14 + struct.unpack_from('<I', data, 14)[0]
    return [(data[start + 4 * i + 2], data[start + 4 * i + 1], data[start + 4 * i])
            for i in range(colours)]


def _fit(values: list, sw: int, sh: int, mw: int, mh: int, pad) -> list:
    """A map of sw x sh cells fitted to mw x mh (a few areas round their maps down)."""
    if (sw, sh) == (mw, mh):
        return list(values)
    out = [pad] * (mw * mh)
    for j in range(min(sh, mh)):
        for i in range(min(sw, mw)):
            out[j * mw + i] = values[j * sw + i]
    return out


def load_source(area: str, fetch: Fetch) -> SourceArea:
    """A game area of the lab build, through `fetch(resref, ext)` (as in area_preview)."""
    from .are import read_are_summary
    from .preview import render_area
    from .wed import read_wed
    width, height, rgb = render_area(area, fetch)
    are = fetch(area, 'are')
    wed_name = read_are_summary(are)['wed']
    mw, mh = map_size(width, height)
    sr = fetch(f'{wed_name}SR', 'bmp')
    if sr is None:
        raise AreaError('MISSING_REF', f'{wed_name}SR.BMP')
    sw, sh, _bpp, codes = read_bmp(sr)
    codes = _fit(codes, sw, sh, mw, mh, 0)
    heights = lights = None
    ht = fetch(f'{wed_name}HT', 'bmp')
    if ht is not None:
        hw, hh, _bpp, hv = read_bmp(ht)
        heights = tuple(_fit(hv, hw, hh, mw, mh, FLAT))
    lm = fetch(f'{wed_name}LM', 'bmp')
    if lm is not None:
        lw, lh, _bpp, lv = read_bmp(lm)
        pal = bmp_palette(lm)
        lights = tuple(_fit([pal[v] if v < len(pal) else DEFAULT_LIGHT for v in lv],
                            lw, lh, mw, mh, DEFAULT_LIGHT))
    walls = read_wed(fetch(wed_name, 'wed')).walls
    return SourceArea(area, width, height, rgb, tuple(codes), tuple(walls), heights, lights)


def source_bytes(src: SourceArea) -> bytes:
    """A source area as one compressed blob, for the local cache (game data: ~/.infinity-ai)."""
    head = json.dumps({'name': src.name, 'width': src.width, 'height': src.height,
                       'codes': list(src.codes),
                       'heights': None if src.heights is None else list(src.heights),
                       'lights': None if src.lights is None else [list(c) for c in src.lights],
                       'walls': [[list(map(list, w.points)), w.flags, w.height]
                                 for w in src.walls]}).encode()
    return zlib.compress(struct.pack('<I', len(head)) + head + src.rgb, 6)


def source_from_bytes(data: bytes) -> SourceArea:
    raw = zlib.decompress(data)
    n = struct.unpack_from('<I', raw)[0]
    d = json.loads(raw[4:4 + n])
    rgb = raw[4 + n:]
    if len(rgb) != d['width'] * d['height'] * 3:
        raise AreaError('CACHE', f'cache de {d["name"]} corrompido')
    return SourceArea(d['name'], d['width'], d['height'], rgb, tuple(d['codes']),
                      tuple(Wall(tuple(map(tuple, pts)), flags, h) for pts, flags, h in d['walls']),
                      None if d['heights'] is None else tuple(d['heights']),
                      None if d['lights'] is None else tuple(map(tuple, d['lights'])))


# ----------------------------------------------------------------------------- composing

def _inside(poly, x: float, y: float) -> bool:
    inside = False
    for i, (x1, y1) in enumerate(poly):
        x2, y2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def _near(poly, x: float, y: float, slack: int) -> bool:
    """Inside the polygon, or within `slack` pixels of it (checked in 8 directions)."""
    if _inside(poly, x, y):
        return True
    for s in (slack // 2, slack):
        if s and any(_inside(poly, x + dx * s, y + dy * s)
                     for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
            return True
    return False


def _step_overlap(feather: int) -> tuple[int, int]:
    """The base blocks' overlap: the feather rounded up to the grid."""
    return -(-feather // CELL_W) * CELL_W, -(-feather // CELL_H) * CELL_H


def _ramp(d: int, f: int) -> int:
    return 255 if f == 0 or d >= f else d * 255 // f


def _alpha(w: int, h: int, feather, mask, open_sides: tuple[bool, bool, bool, bool]
           ) -> list[int] | None:
    """0..255 per pixel of a w x h piece, or None when it is wholly opaque. `feather` is one
    number or (left, top, right, bottom); `open_sides` (same order): a side on the area's own
    border does not fade."""
    if isinstance(feather, int):
        feather = (feather,) * 4
    fl, ft, fr, fb = (0 if o else f for f, o in zip(feather, open_sides))
    if mask is None:
        if not (fl or ft or fr or fb):
            return None
        cols = [min(_ramp(x + 1, fl), _ramp(w - x, fr)) for x in range(w)]
        return [min(cols[x], _ramp(y + 1, ft), _ramp(h - y, fb))
                for y in range(h) for x in range(w)]
    return _fade(_mask_dist(w, h, mask, open_sides), max(feather))


def _fade(dist: list[int], feather: int) -> list[int]:
    f = max(1, feather)
    return [0 if d <= 0 else (255 if d >= f else d * 255 // f) for d in dist]


def _mask_dist(w: int, h: int, mask, open_sides) -> list[int]:
    """Per pixel, the chamfer distance to the outside of the mask (0 outside it)."""
    big = w + h
    left, top, right, bottom = open_sides
    # chamfer distance to the outside of the mask; the piece's border counts as outside
    # unless it lies on the area's border
    dist = [0] * (w * h)
    for y in range(h):
        row = y * w
        for x in range(w):
            if _inside(mask, x + 0.5, y + 0.5):
                dist[row + x] = big
    edge_l, edge_t = (big if left else 0), (big if top else 0)
    edge_r, edge_b = (big if right else 0), (big if bottom else 0)
    for y in range(h):
        row = y * w
        for x in range(w):
            d = dist[row + x]
            if d:
                up = dist[row - w + x] if y else edge_t
                lf = dist[row + x - 1] if x else edge_l
                dist[row + x] = min(d, up + 1, lf + 1)
    for y in range(h - 1, -1, -1):
        row = y * w
        for x in range(w - 1, -1, -1):
            d = dist[row + x]
            if d:
                down = dist[row + w + x] if y < h - 1 else edge_b
                rt = dist[row + x + 1] if x < w - 1 else edge_r
                dist[row + x] = min(d, down + 1, rt + 1)
    return dist


class _Noise:
    """Smooth value noise in 0..1 over the canvas, kept every NOISE_STEP px; it repeats past the
    canvas, so a piece can read it at its own offset."""

    def __init__(self, width: int, height: int, seed: int) -> None:
        gw, gh = width // NOISE_STEP + 1, height // NOISE_STEP + 1
        rng = random.Random(seed)
        field = [0.0] * (gw * gh)
        for cell_w, cell_h, weight in NOISE_OCTAVES:
            lw = gw * NOISE_STEP // cell_w + 2
            lh = gh * NOISE_STEP // cell_h + 2
            lat = [rng.random() for _ in range(lw * lh)]
            xs = []
            for i in range(gw):
                f = i * NOISE_STEP / cell_w
                ix = int(f)
                t = f - ix
                xs.append((ix, t * t * (3 - 2 * t)))
            for j in range(gh):
                f = j * NOISE_STEP / cell_h
                iy = int(f)
                ty = f - iy
                ty = ty * ty * (3 - 2 * ty)
                r0, r1 = lat[iy * lw:(iy + 1) * lw], lat[(iy + 1) * lw:(iy + 2) * lw]
                base = j * gw
                for i, (ix, tx) in enumerate(xs):
                    top = r0[ix] + (r0[ix + 1] - r0[ix]) * tx
                    bot = r1[ix] + (r1[ix + 1] - r1[ix]) * tx
                    field[base + i] += weight * (top + (bot - top) * ty)
        # the sum of smooth octaves bunches near the middle: spread it back over 0..1
        self.values = [min(0.95, max(0.05, 0.5 + (v - 0.5) * 2.4)) for v in field]
        self.gw, self.gh = gw, gh


def _roughen(alpha: list[int], w: int, ox: int, oy: int, band: int, feather: int,
             noise: _Noise) -> list[int]:
    """A soft border made rough: where the linear fade reaches the noise the piece ends, over
    `band` px instead of the whole feather, so both sides keep their full contrast and the
    border wanders like a patch of ground. Fully clear and fully opaque pixels do not change."""
    k = max(1, feather) / band
    vals, gw, gh = noise.values, noise.gw, noise.gh
    out = list(alpha)
    for i, a in enumerate(alpha):
        if 0 < a < 255:
            y, x = divmod(i, w)
            # bilinear between the kept samples, so the border has no 4 px steps
            fx, fy = (ox + x) / NOISE_STEP, (oy + y) / NOISE_STEP
            ix, iy = int(fx), int(fy)
            tx, ty = fx - ix, fy - iy
            r0, r1 = iy % gh * gw, (iy + 1) % gh * gw
            c0, c1 = ix % gw, (ix + 1) % gw
            top = vals[r0 + c0] + (vals[r0 + c1] - vals[r0 + c0]) * tx
            bot = vals[r1 + c0] + (vals[r1 + c1] - vals[r1 + c0]) * tx
            n = top + (bot - top) * ty
            v = 0.5 + (a / 255 - n) * k
            out[i] = 0 if v <= 0 else (255 if v >= 1 else int(v * 255))
    return out


def _unsharp(rgb: bytearray, width: int, rect, amount: float) -> None:
    """Unsharp mask on `rect` of `rgb` (width px wide), in place: each value moves away from
    the mean of its (2 * SHARPEN_RADIUS + 1)^2 box by `amount` times the distance."""
    x, y, w, h = rect
    rad = SHARPEN_RADIUS
    lo = [max(0, c - rad) for c in range(w)]
    hi = [min(w, c + rad + 1) for c in range(w)]
    ncol = [hi[c] - lo[c] for c in range(w)]
    for k in range(3):
        rows = []
        for r in range(h):
            o = ((y + r) * width + x) * 3 + k
            rows.append(list(rgb[o:o + w * 3:3]))
        hsum = []
        for row in rows:
            acc = [0]
            for v in row:
                acc.append(acc[-1] + v)
            hsum.append([acc[hi[c]] - acc[lo[c]] for c in range(w)])
        run = [0] * w
        for r in range(min(h, rad)):
            run = [a + b for a, b in zip(run, hsum[r])]
        for r in range(h):
            if r + rad < h:
                run = [a + b for a, b in zip(run, hsum[r + rad])]
            if r - rad - 1 >= 0:
                run = [a - b for a, b in zip(run, hsum[r - rad - 1])]
            nrow = min(h, r + rad + 1) - max(0, r - rad)
            o = ((y + r) * width + x) * 3 + k
            rgb[o:o + w * 3:3] = bytes(
                min(255, max(0, round(v + amount * (v - s / (n * nrow)))))
                for v, s, n in zip(rows[r], run, ncol))


def _sharpened(src: SourceArea, rects, amount: float) -> SourceArea:
    """`src` with each of `rects` sharpened (the rest as it was)."""
    rgb = bytearray(src.rgb)
    for rect in dict.fromkeys(rects):
        _unsharp(rgb, src.width, rect, amount)
    return SourceArea(src.name, src.width, src.height, bytes(rgb), src.codes, src.walls,
                      src.heights, src.lights)


def _fill(w: int, h: int, polys) -> bytearray:
    """1 inside any of `polys` (scanline, pixel centres), else 0."""
    out = bytearray(w * h)
    for poly in polys:
        n = len(poly)
        for y in range(h):
            cy = y + 0.5
            xs = []
            for i in range(n):
                (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
                if (y0 <= cy < y1) or (y1 <= cy < y0):
                    xs.append(x0 + (cy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            row = y * w
            for a, b in zip(xs[::2], xs[1::2]):
                lo, hi = max(0, int(a + 0.5)), min(w, int(b + 0.5))
                if lo < hi:
                    out[row + lo:row + hi] = b'\x01' * (hi - lo)
    return out


class _Canvas:
    def __init__(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.mw, self.mh = map_size(width, height)
        self.rgb = bytearray(width * height * 3)
        self.codes = [0] * (self.mw * self.mh)
        self.heights = [FLAT] * (self.mw * self.mh)
        self.lights: list[tuple[int, int, int]] = [DEFAULT_LIGHT] * (self.mw * self.mh)

    def paste(self, src: SourceArea, rect, ax: int, ay: int, alpha: list[int] | None,
              map_alpha: list[int] | None = None) -> None:
        """Copy `rect` of `src` to (ax, ay), clipped to the canvas, blending by `alpha`; the
        maps follow `map_alpha` (by default `alpha`)."""
        if map_alpha is None:
            map_alpha = alpha
        x, y, w, h = rect
        x0, y0 = max(0, -ax), max(0, -ay)                  # first visible column/row of the piece
        x1, y1 = min(w, self.width - ax), min(h, self.height - ay)
        if x0 >= x1 or y0 >= y1:
            return
        rgb, width = self.rgb, self.width
        for r in range(y0, y1):
            so = ((y + r) * src.width + x) * 3
            do = ((ay + r) * width + ax) * 3
            if alpha is None:
                rgb[do + x0 * 3:do + x1 * 3] = src.rgb[so + x0 * 3:so + x1 * 3]
                continue
            arow = alpha[r * w:(r + 1) * w]
            c = x0
            while c < x1:
                a = arow[c]
                end = c + 1
                if a in (0, 255):
                    while end < x1 and arow[end] == a:
                        end += 1
                if a == 255:
                    rgb[do + c * 3:do + end * 3] = src.rgb[so + c * 3:so + end * 3]
                elif a:
                    for k in range(3):
                        s, d = src.rgb[so + c * 3 + k], rgb[do + c * 3 + k]
                        rgb[do + c * 3 + k] = (s * a + d * (255 - a) + 127) // 255
                c = end
        smw = map_size(src.width, src.height)[0]
        for j in range(h // CELL_H):
            cj = (ay + j * CELL_H) // CELL_H
            if not 0 <= cj < self.mh:
                continue
            for i in range(w // CELL_W):
                ci = (ax + i * CELL_W) // CELL_W
                if not 0 <= ci < self.mw:
                    continue
                if map_alpha is not None and map_alpha[(j * CELL_H + CELL_H // 2) * w
                                                       + i * CELL_W + CELL_W // 2] < OPAQUE:
                    continue
                s = (y // CELL_H + j) * smw + x // CELL_W + i
                d = cj * self.mw + ci
                self.codes[d] = src.codes[s]
                if src.heights is not None:
                    self.heights[d] = src.heights[s]
                if src.lights is not None:
                    self.lights[d] = src.lights[s]


def _ring(w: int, h: int, alpha: list[int] | None, open_sides, dist: list[int] | None = None
          ) -> list[tuple[int, int]]:
    """Where a piece's ground meets what lies below: what its mask leaves out (the source's
    own ground, never the building), its faded border, or (a hard piece) a band of BAND px on
    the sides that do not lie on the area's border."""
    if dist is not None:
        out = [(x, y) for y in range(0, h, 2) for x in range(0, w, 2) if dist[y * w + x] == 0]
        if len(out) >= MIN_GROUND:
            return out
    if alpha is not None:
        return [(x, y) for y in range(0, h, 2) for x in range(0, w, 2) if alpha[y * w + x] < 255]
    left, top, right, bottom = open_sides
    return [(x, y) for y in range(0, h, 2) for x in range(0, w, 2)
            if (not left and x < BAND) or (not right and x >= w - BAND)
            or (not top and y < BAND) or (not bottom and y >= h - BAND)]


def _auto_tone(canvas: _Canvas, src: SourceArea, rect, at, ring, limits=AUTO_GAIN
               ) -> tuple[float, ...]:
    """Per channel, the gain that brings the piece's ring to the mean of the canvas below it."""
    x, y, _w, _h = rect
    ax, ay = at
    sums_p, sums_c, n = [0, 0, 0], [0, 0, 0], 0
    for px, py in ring:
        cx, cy = ax + px, ay + py
        if not (0 <= cx < canvas.width and 0 <= cy < canvas.height):
            continue
        so = ((y + py) * src.width + x + px) * 3
        co = (cy * canvas.width + cx) * 3
        for k in range(3):
            sums_p[k] += src.rgb[so + k]
            sums_c[k] += canvas.rgb[co + k]
        n += 1
    if n < 16:
        return (1.0, 1.0, 1.0)
    lo, hi = limits
    return tuple(round(min(hi, max(lo, c / p)) if p >= 4 * n else 1.0, 3)
                 for p, c in zip(sums_p, sums_c))


def _toned(src: SourceArea, rect, gain, offset) -> SourceArea:
    """The piece's rectangle of `src` as an area of its own, each channel scaled and shifted."""
    x, y, w, h = rect
    luts = [bytes(min(255, max(0, round(v * g + o))) for v in range(256))
            for g, o in zip(gain, offset)]
    rgb = bytearray(w * h * 3)
    for r in range(h):
        so = ((y + r) * src.width + x) * 3
        row = src.rgb[so:so + w * 3]
        do = r * w * 3
        for k in range(3):
            rgb[do + k:do + w * 3:3] = row[k::3].translate(luts[k])
    smw = map_size(src.width, src.height)[0]
    cx, cy, cw, ch = x // CELL_W, y // CELL_H, w // CELL_W, h // CELL_H

    def crop(values):
        if values is None:
            return None
        return tuple(values[(cy + j) * smw + cx + i] for j in range(ch) for i in range(cw))
    return SourceArea(src.name, w, h, bytes(rgb), crop(src.codes), (), crop(src.heights),
                      crop(src.lights))


def _matched(canvas: _Canvas, piece: SourceArea, at, dist: list[int], depth: int,
             solid: bytearray | None = None) -> tuple[SourceArea, tuple[float, ...]]:
    """`piece` (a w x h area of its own) with its ground ring brought to what lies below it: each
    ring pixel becomes the canvas pixel under it plus the piece's own detail (its distance to the
    ring's mean) scaled by the ratio of the two spreads, so the ring keeps the base's own stones
    and tufts and the halo of busy ground goes; fully over the first two thirds of `depth`, back
    to the piece over the last. Returns the contrast ratio of each channel."""
    w, h = piece.width, piece.height
    ax, ay = at
    start = depth * 2 // 3
    src = [[], [], []]
    below = [[], [], []]
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if 0 < dist[y * w + x] <= start and not (solid and solid[y * w + x]):
                cx, cy = ax + x, ay + y
                if 0 <= cx < canvas.width and 0 <= cy < canvas.height:
                    o, co = (y * w + x) * 3, (cy * canvas.width + cx) * 3
                    for k in range(3):
                        src[k].append(piece.rgb[o + k])
                        below[k].append(canvas.rgb[co + k])
    if len(src[0]) < 16:
        return piece, (1.0, 1.0, 1.0)
    lo, hi = MATCH_CONTRAST
    maps = []
    ratios = []
    for k in range(3):
        sm, cm = sum(src[k]) / len(src[k]), sum(below[k]) / len(below[k])
        ss = (sum((v - sm) ** 2 for v in src[k]) / len(src[k])) ** 0.5
        cs = (sum((v - cm) ** 2 for v in below[k]) / len(below[k])) ** 0.5
        r = round(min(hi, max(lo, cs / ss)) if ss >= 1 else 1.0, 3)
        ratios.append(r)
        maps.append((sm, cm, r))
    rgb = bytearray(piece.rgb)
    below_rgb, cwidth = canvas.rgb, canvas.width
    for y in range(h):
        row = y * w
        cy = ay + y
        if not 0 <= cy < canvas.height:
            continue
        for x in range(w):
            d = dist[row + x]
            if 0 < d <= depth and not (solid and solid[row + x]):
                cx = ax + x
                if not 0 <= cx < cwidth:
                    continue
                t = 16 if d <= start else 16 * (depth - d) // (depth - start)
                if t:
                    o, co = (row + x) * 3, (cy * cwidth + cx) * 3
                    for k in range(3):
                        sm, _cm, r = maps[k]
                        v = rgb[o + k]
                        # the ground below, with the piece's own detail toned down on top
                        target = below_rgb[co + k] + (v - sm) * r
                        rgb[o + k] = min(255, max(0, round(v + (target - v) * t / 16)))
    return SourceArea(piece.name, w, h, bytes(rgb), piece.codes, (), piece.heights,
                      piece.lights), tuple(ratios)


def _lay_base(canvas: _Canvas, plan: CollagePlan, base: SourceArea,
              noise: _Noise | None = None) -> None:
    for r in plan.base_rects:
        if r[0] + r[2] > base.width or r[1] + r[3] > base.height:
            raise AreaError('PIECE_OUTSIDE', f'base: o recorte passa da borda de {base.name}')
    w, h = plan.base_rects[0][2], plan.base_rects[0][3]
    if len(plan.base_rects) == 1 and plan.base_feather == 0:
        for y in range(0, canvas.height, h):             # the plain repeat of one rectangle
            for x in range(0, canvas.width, w):
                canvas.paste(base, plan.base_rects[0], x, y, None)
        return
    fx, fy = _step_overlap(plan.base_feather)
    sx, sy = w - fx, h - fy
    shift = (sx // 2) // CELL_W * CELL_W
    rng = random.Random(plan.base_seed)
    ramps: dict[tuple[bool, bool], list[int] | None] = {}
    y, row = 0, 0
    while y < canvas.height:
        if plan.base_scatter:
            x = -rng.randrange(0, sx, CELL_W)
        else:
            x = -shift if row % 2 else 0
        while x < canvas.width:
            rect = plan.base_rects[rng.randrange(len(plan.base_rects))]
            key = (x <= 0, y <= 0)           # the first block of a row or column does not fade
            if key not in ramps:
                ramps[key] = None if not plan.base_feather else [
                    min(255 if key[0] else min(255, (c + 1) * 255 // fx) if fx else 255,
                        255 if key[1] else min(255, (r + 1) * 255 // fy) if fy else 255)
                    for r in range(h) for c in range(w)]
            ramp = ramps[key]
            if noise is not None and ramp is not None:
                ramp = _roughen(ramp, w, x, y, plan.base_rough, plan.base_feather, noise)
            canvas.paste(base, rect, x, y, ramp)
            x += sx
        y += sy
        row += 1
    if plan.base_scatter:
        blob = _ellipse(w, h)
        for _ in range(plan.base_scatter):
            rect = plan.base_rects[rng.randrange(len(plan.base_rects))]
            bx = rng.randrange(-w // 2, canvas.width) // CELL_W * CELL_W
            by = rng.randrange(-h // 2, canvas.height) // CELL_H * CELL_H
            canvas.paste(base, rect, bx, by, blob if noise is None else
                         _roughen(blob, w, bx, by, plan.base_rough, w // 2, noise))


def _ellipse(w: int, h: int) -> list[int]:
    """Opaque to 40% of the way out, fading to nothing at the rectangle's inscribed ellipse."""
    out = []
    for r in range(h):
        v = (r + 0.5) / h * 2 - 1
        for c in range(w):
            u = (c + 0.5) / w * 2 - 1
            q = (u * u + v * v) ** 0.5
            out.append(255 if q <= 0.4 else max(0, int((1 - q) / 0.6 * 255)))
    return out


def compose(plan: CollagePlan, width: int, height: int,
            sources: dict[str, SourceArea]) -> Collage:
    for name in plan.sources():
        if name not in sources:
            raise AreaError('MISSING_REF', f'área de origem {name}')
    canvas = _Canvas(width, height)
    rough = plan.base_rough or any(p.rough for p in plan.pieces)
    noise = _Noise(width, height, plan.base_seed) if rough else None
    base = sources[plan.base_source]
    if plan.base_sharpen:
        base = _sharpened(base, plan.base_rects, plan.base_sharpen)
    _lay_base(canvas, plan, base, noise if plan.base_rough else None)
    walls: list[tuple[str, Wall]] = []
    dropped: dict[str, list[tuple[int, int, int, int]]] = {}
    colours: dict[str, tuple[tuple[float, ...], tuple[int, ...]]] = {}
    matches: dict[str, tuple[float, ...]] = {}
    for piece in plan.pieces:
        src = sources[piece.source]
        x, y, w, h = piece.rect
        ax, ay = piece.at
        if x + w > src.width or y + h > src.height:
            raise AreaError('PIECE_OUTSIDE', f'{piece.piece_id}: o recorte passa da borda de '
                                             f'{src.name}')
        sides = (ax == 0, ay == 0, ax + w == width, ay + h == height)
        dist = None
        if piece.mask is None:
            alpha = _alpha(w, h, piece.feather, None, sides)
        else:
            dist = _mask_dist(w, h, piece.mask, sides)
            alpha = _fade(dist, max(piece.feather))
        solid = _fill(w, h, piece.solid) if piece.solid else None
        if solid is not None and alpha is not None:
            alpha = [255 if s else a for a, s in zip(alpha, solid)]
        tone = None
        if piece.colour == 'auto':
            tone = (_auto_tone(canvas, src, piece.rect, piece.at,
                               _ring(w, h, alpha, sides, dist)), (0, 0, 0))
        elif piece.colour is not None:
            tone = piece.colour
        if tone is not None:
            colours[piece.piece_id] = tone
        shown = alpha
        if piece.rough and alpha is not None and noise is not None:
            # each piece reads the noise at its own offset, so neighbours do not share a border
            off = zlib.crc32(piece.piece_id.encode())
            shown = _roughen(alpha, w, ax + off % 997, ay + off // 997 % 991, piece.rough,
                             max(piece.feather), noise)
        if tone is None and not piece.sharpen and piece.ground_match is None:
            canvas.paste(src, piece.rect, ax, ay, shown, alpha)
        else:
            own = _toned(src, piece.rect, *(tone or ((1.0, 1.0, 1.0), (0, 0, 0))))
            if piece.sharpen:
                own = _sharpened(own, ((0, 0, w, h),), piece.sharpen)
            if piece.ground_match is not None:
                own, ring_gain = _matched(canvas, own, piece.at, dist, piece.ground_match,
                                          solid)
                matches[piece.piece_id] = ring_gain
            canvas.paste(own, (0, 0, w, h), ax, ay, shown, alpha)
        if not piece.walls:
            continue
        kept, cut = 0, []
        for wall in src.walls:
            pts = wall.points
            if not pts:
                continue
            in_rect = [x <= px < x + w and y <= py < y + h for px, py in pts]
            inside = all(in_rect)
            if inside and piece.mask is not None:
                inside = all(_near(piece.mask, px - x, py - y, piece.wall_slack)
                             for px, py in pts)
            if inside:
                moved = tuple((px - x + ax, py - y + ay) for px, py in pts)
                walls.append((f'{piece.piece_id}-w{kept}', Wall(moved, wall.flags, wall.height)))
                kept += 1
            elif any(in_rect):
                x0, x1, y0, y1 = wall.bbox()
                cut.append((x0, y0, x1, y1))
        if cut:
            dropped[piece.piece_id] = cut
    has_ht = any(s.heights is not None for s in sources.values())
    has_lm = any(s.lights is not None for s in sources.values())
    return Collage(bytes(canvas.rgb), canvas.codes, tuple(walls), dropped,
                   canvas.heights if has_ht else None, canvas.lights if has_lm else None,
                   colours, matches)

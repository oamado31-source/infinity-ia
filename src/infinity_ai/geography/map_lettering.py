# SPDX-License-Identifier: Apache-2.0
"""Lettering for the world map's background: a small TrueType reader and rasteriser.

Pure Python, no dependencies, so the same font and text always give the same pixels. It reads the
`glyf` outlines (simple and composite glyphs), `cmap` (formats 4 and 12), `hmtx` and the old
`kern` table, and fills the outlines by the non-zero rule with sub-pixel sampling. A variable font
gives its default instance. The font files themselves never go into the repository.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass


class FontError(ValueError):
    pass


@dataclass
class Font:
    data: bytes
    tables: dict
    units: int
    loca: list
    advances: list
    cmap: dict
    kerning: dict

    def glyph_id(self, ch: str) -> int:
        return self.cmap.get(ord(ch), 0)

    def advance(self, gid: int) -> int:
        return self.advances[min(gid, len(self.advances) - 1)]

    def contours(self, gid: int, depth: int = 0) -> list[list[tuple[float, float, bool]]]:
        """The glyph's closed contours in font units: (x, y, on_curve) points."""
        if depth > 8 or gid + 1 >= len(self.loca):
            return []
        start, end = self.loca[gid], self.loca[gid + 1]
        if end <= start:
            return []
        base = self.tables['glyf'][0] + start
        d = self.data
        n = struct.unpack_from('>h', d, base)[0]
        if n >= 0:
            return self._simple(base, n)
        out, at = [], base + 10
        while True:
            flags, sub = struct.unpack_from('>HH', d, at)
            at += 4
            if flags & 1:
                a, b = struct.unpack_from('>hh', d, at)
                at += 4
            else:
                a, b = struct.unpack_from('>bb', d, at)
                at += 2
            sx, s01, s10, sy = 1.0, 0.0, 0.0, 1.0
            if flags & 8:
                sx = sy = struct.unpack_from('>h', d, at)[0] / 16384
                at += 2
            elif flags & 0x40:
                sx, sy = (v / 16384 for v in struct.unpack_from('>hh', d, at))
                at += 4
            elif flags & 0x80:
                sx, s01, s10, sy = (v / 16384 for v in struct.unpack_from('>hhhh', d, at))
                at += 8
            dx, dy = (a, b) if flags & 2 else (0, 0)       # point matching is not supported
            for c in self.contours(sub, depth + 1):
                out.append([(x * sx + y * s10 + dx, x * s01 + y * sy + dy, on) for x, y, on in c])
            if not flags & 0x20:
                break
        return out

    def _simple(self, base: int, n: int) -> list:
        d = self.data
        ends = struct.unpack_from(f'>{n}H', d, base + 10)
        count = ends[-1] + 1 if n else 0
        ilen = struct.unpack_from('>H', d, base + 10 + 2 * n)[0]
        at = base + 12 + 2 * n + ilen
        flags = []
        while len(flags) < count:
            f = d[at]
            at += 1
            flags.append(f)
            if f & 8:
                flags.extend([f] * d[at])
                at += 1
        flags = flags[:count]

        def coords(short, same):
            nonlocal at
            vals, v = [], 0
            for f in flags:
                if f & short:
                    step = d[at]
                    at += 1
                    v += step if f & same else -step
                elif not f & same:
                    v += struct.unpack_from('>h', d, at)[0]
                    at += 2
                vals.append(v)
            return vals
        xs = coords(2, 16)
        ys = coords(4, 32)
        out, s = [], 0
        for e in ends:
            out.append([(xs[i], ys[i], bool(flags[i] & 1)) for i in range(s, e + 1)])
            s = e + 1
        return out


def read_font(data: bytes) -> Font:
    if len(data) < 12 or data[:4] not in (b'\x00\x01\x00\x00', b'true'):
        raise FontError('not a TrueType font with glyf outlines')
    n = struct.unpack_from('>H', data, 4)[0]
    tables = {}
    for i in range(n):
        tag, _, off, length = struct.unpack_from('>4sIII', data, 12 + 16 * i)
        tables[tag.decode('latin-1')] = (off, length)
    for need in ('head', 'maxp', 'loca', 'glyf', 'cmap', 'hhea', 'hmtx'):
        if need not in tables:
            raise FontError(f'the font has no {need} table')
    head = tables['head'][0]
    units = struct.unpack_from('>H', data, head + 18)[0]
    long_loca = struct.unpack_from('>h', data, head + 50)[0] == 1
    glyphs = struct.unpack_from('>H', data, tables['maxp'][0] + 4)[0]
    lo = tables['loca'][0]
    if long_loca:
        loca = list(struct.unpack_from(f'>{glyphs + 1}I', data, lo))
    else:
        loca = [v * 2 for v in struct.unpack_from(f'>{glyphs + 1}H', data, lo)]
    metrics = struct.unpack_from('>H', data, tables['hhea'][0] + 34)[0]
    advances = [struct.unpack_from('>H', data, tables['hmtx'][0] + 4 * i)[0] for i in range(metrics)]
    return Font(data, tables, units, loca, advances, _cmap(data, tables['cmap'][0]), _kern(data, tables))


def _cmap(d: bytes, base: int) -> dict:
    n = struct.unpack_from('>H', d, base + 2)[0]
    best = None
    for i in range(n):
        pid, eid, off = struct.unpack_from('>HHI', d, base + 4 + 8 * i)
        fmt = struct.unpack_from('>H', d, base + off)[0]
        if (pid, eid) in ((3, 10), (0, 4), (0, 6)) and fmt == 12:
            best = (12, base + off)
            break
        if (pid, eid) in ((3, 1), (0, 3), (0, 1), (0, 0)) and fmt == 4 and best is None:
            best = (4, base + off)
    if best is None:
        raise FontError('the font has no Unicode character map')
    fmt, at = best
    out = {}
    if fmt == 4:
        segs = struct.unpack_from('>H', d, at + 6)[0] // 2
        ends = struct.unpack_from(f'>{segs}H', d, at + 14)
        starts = struct.unpack_from(f'>{segs}H', d, at + 16 + 2 * segs)
        deltas = struct.unpack_from(f'>{segs}h', d, at + 16 + 4 * segs)
        ro_at = at + 16 + 6 * segs
        ros = struct.unpack_from(f'>{segs}H', d, ro_at)
        for s in range(segs):
            for c in range(starts[s], ends[s] + 1):
                if c == 0xFFFF:
                    continue
                if ros[s] == 0:
                    g = (c + deltas[s]) & 0xFFFF
                else:
                    p = ro_at + 2 * s + ros[s] + 2 * (c - starts[s])
                    g = struct.unpack_from('>H', d, p)[0]
                    g = (g + deltas[s]) & 0xFFFF if g else 0
                if g:
                    out[c] = g
    else:
        groups = struct.unpack_from('>I', d, at + 12)[0]
        for i in range(groups):
            a, b, g = struct.unpack_from('>III', d, at + 16 + 12 * i)
            for c in range(a, b + 1):
                out[c] = g + c - a
    return out


def _kern(d: bytes, tables: dict) -> dict:
    if 'kern' not in tables:
        return {}
    base = tables['kern'][0]
    out = {}
    if struct.unpack_from('>H', d, base)[0] != 0:
        return out
    n, at = struct.unpack_from('>H', d, base + 2)[0], base + 4
    for _ in range(n):
        _, length, cov = struct.unpack_from('>HHH', d, at)
        if cov >> 8 == 0:
            pairs = struct.unpack_from('>H', d, at + 6)[0]
            for i in range(pairs):
                a, b, v = struct.unpack_from('>HHh', d, at + 14 + 6 * i)
                out[(a, b)] = v
        at += length
    return out


def _flatten(contour, scale: float, ox: float, oy: float, steps: int = 6) -> list[tuple[float, float]]:
    """A contour as a closed polyline in pixels (y down): quadratic curves cut in `steps` pieces."""
    pts = [(ox + x * scale, oy - y * scale, on) for x, y, on in contour]
    if not pts:
        return []
    k = next((i for i, p in enumerate(pts) if p[2]), None)
    if k is None:                                  # all off-curve: start at a midpoint
        a, b = pts[0], pts[1 % len(pts)]
        pts = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, True)] + pts[1:] + [pts[0]]
        k = 0
    pts = pts[k:] + pts[:k]
    out = [(pts[0][0], pts[0][1])]
    cur = pts[0]
    ctrl = None
    for p in pts[1:] + [pts[0]]:
        if p[2]:
            if ctrl is None:
                out.append((p[0], p[1]))
            else:
                for s in range(1, steps + 1):
                    t = s / steps
                    u = 1 - t
                    out.append((u * u * cur[0] + 2 * u * t * ctrl[0] + t * t * p[0],
                                u * u * cur[1] + 2 * u * t * ctrl[1] + t * t * p[1]))
                ctrl = None
            cur = p
        else:
            if ctrl is not None:
                mid = ((ctrl[0] + p[0]) / 2, (ctrl[1] + p[1]) / 2, True)
                for s in range(1, steps + 1):
                    t = s / steps
                    u = 1 - t
                    out.append((u * u * cur[0] + 2 * u * t * ctrl[0] + t * t * mid[0],
                                u * u * cur[1] + 2 * u * t * ctrl[1] + t * t * mid[1]))
                cur = mid
            ctrl = p
    return out


@dataclass(frozen=True)
class Mask:
    width: int
    height: int
    alpha: bytes                  # one byte per pixel, 0 to 255

    def at(self, x: int, y: int) -> int:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.alpha[y * self.width + x]
        return 0


def render(font: Font, text: str, size: float, *, tracking: float = 0.0, sub: int = 4,
           pad: int = 2) -> Mask:
    """`text` at `size` pixels per em, with `tracking` extra em between letters: a coverage mask."""
    scale = size / font.units
    polys, pen, prev = [], 0.0, None
    asc = int(struct.unpack_from('>h', font.data, font.tables['hhea'][0] + 4)[0] * scale) + pad
    desc = int(-struct.unpack_from('>h', font.data, font.tables['hhea'][0] + 6)[0] * scale) + pad
    for ch in text:
        gid = font.glyph_id(ch)
        if prev is not None:
            pen += font.kerning.get((prev, gid), 0) * scale
        for c in font.contours(gid):
            polys.append(_flatten(c, scale, pad + pen, asc))
        pen += font.advance(gid) * scale + tracking * size
        prev = gid
    width = max(1, int(pen - tracking * size) + 2 * pad + 1)
    height = asc + desc
    edges = []
    for poly in polys:
        for i in range(len(poly)):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % len(poly)]
            if y0 != y1:
                edges.append((x0, y0, x1, y1, 1 if y1 > y0 else -1))
    acc = [0] * (width * height)
    for sy in range(height * sub):
        y = (sy + 0.5) / sub
        cross = []
        for x0, y0, x1, y1, w in edges:
            lo, hi = (y0, y1) if y0 < y1 else (y1, y0)
            if lo <= y < hi:
                cross.append((x0 + (y - y0) * (x1 - x0) / (y1 - y0), w))
        if not cross:
            continue
        cross.sort()
        row = int(y) * width
        wind = 0
        for i in range(len(cross) - 1):
            wind += cross[i][1]
            if wind == 0:
                continue
            a, b = cross[i][0] * sub, cross[i + 1][0] * sub
            for sx in range(max(0, int(a + 0.5)), min(width * sub, int(b + 0.5))):
                acc[row + sx // sub] += 1
    full = sub * sub
    return Mask(width, height, bytes(min(255, v * 255 // full) for v in acc))


def dilate(mask: Mask, r: int) -> Mask:
    """Each pixel takes the strongest coverage within `r` pixels (a round brush): a halo's shape."""
    w, h, a = mask.width, mask.height, mask.alpha
    disc = [(i, j) for j in range(-r, r + 1) for i in range(-r, r + 1) if i * i + j * j <= r * r]
    out = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            if not a[y * w + x]:
                continue
            v = a[y * w + x]
            for i, j in disc:
                xx, yy = x + i, y + j
                if 0 <= xx < w and 0 <= yy < h and out[yy * w + xx] < v:
                    out[yy * w + xx] = v
    return Mask(w, h, bytes(out))


def stamp(layer: dict, get, mask: Mask, center: tuple[int, int], ink: tuple[int, int, int], *,
          opacity: float = 0.88, halo: tuple[int, int, int] | None = None, halo_opacity: float = 0.3,
          halo_r: int = 3, size: tuple[int, int] | None = None) -> None:
    """Paints `mask` centred on `center` into `layer` ((x, y) -> rgb): a light halo first, then
    the ink, both blended over what is there (`get(x, y)`, or the layer if already painted)."""
    x0 = center[0] - mask.width // 2
    y0 = center[1] - mask.height // 2
    shade = dilate(mask, halo_r) if halo is not None else None
    for y in range(mask.height):
        for x in range(mask.width):
            a = mask.alpha[y * mask.width + x] / 255 * opacity
            hz = shade.alpha[y * mask.width + x] / 255 * halo_opacity if shade else 0.0
            if a <= 0 and hz <= 0:
                continue
            px, py = x0 + x, y0 + y
            if size and not (0 <= px < size[0] and 0 <= py < size[1]):
                continue
            c = layer.get((px, py)) or get(px, py)
            c = [float(v) for v in c]
            if hz:
                c = [c[i] * (1 - hz) + halo[i] * hz for i in range(3)]
            if a:
                c = [c[i] * (1 - a) + ink[i] * a for i in range(3)]
            layer[(px, py)] = tuple(max(0, min(255, int(round(v)))) for v in c)


def median_cut(colors: dict, n: int = 256) -> list[tuple[int, int, int]]:
    """A palette of at most `n` colours for the colour counts in `colors` ({rgb: count})."""
    boxes = [list(colors.items())]
    if len(colors) <= n:
        return [c for c, _ in colors.items()]
    while len(boxes) < n:
        best, k, chan = -1, None, 0
        for i, b in enumerate(boxes):
            if len(b) < 2:
                continue
            for ch in range(3):
                vals = [c[ch] for c, _ in b]
                spread = max(vals) - min(vals)
                if spread > best:
                    best, k, chan = spread, i, ch
        if k is None or best <= 0:
            break
        b = sorted(boxes.pop(k), key=lambda e: e[0][chan])
        total = sum(cnt for _, cnt in b)
        run, cut = 0, 1
        for j, (_, cnt) in enumerate(b):
            run += cnt
            if run * 2 >= total:
                cut = max(1, min(len(b) - 1, j + 1))
                break
        boxes += [b[:cut], b[cut:]]
    out = []
    for b in boxes:
        total = sum(cnt for _, cnt in b)
        out.append(tuple(int(round(sum(c[i] * cnt for c, cnt in b) / total)) for i in range(3)))
    return out


def paint(m, layer: dict) -> int:
    """Writes `layer` into the MOS: each tile it touches gets a new 256-colour palette for its
    pixels (median cut), so the ink has its own colours. Returns the number of tiles."""
    tiles: dict[int, list] = {}
    for (x, y) in layer:
        if 0 <= x < m.width and 0 <= y < m.height:
            tiles.setdefault((y // m.block) * m.cols + x // m.block, []).append((x, y))
    for i in sorted(tiles):
        c, r = i % m.cols, i // m.cols
        tw = min(m.block, m.width - c * m.block)
        th = min(m.block, m.height - r * m.block)
        px = []
        for yy in range(th):
            for xx in range(tw):
                x, y = c * m.block + xx, r * m.block + yy
                px.append(layer.get((x, y)) or m.rgb(x, y))
        counts: dict = {}
        for v in px:
            counts[v] = counts.get(v, 0) + 1
        pal = median_cut(counts, 256)
        pal += [(0, 0, 0)] * (256 - len(pal))
        base = m.pal_off + i * 1024
        for k, (rr, gg, bb) in enumerate(pal):
            m.data[base + 4 * k: base + 4 * k + 4] = bytes((bb, gg, rr, 0))
        near: dict = {}
        start = m.px_off + m._offsets[i]
        for j, v in enumerate(px):
            idx = near.get(v)
            if idx is None:
                idx = min(range(len(pal)), key=lambda k: (pal[k][0] - v[0]) ** 2
                          + (pal[k][1] - v[1]) ** 2 + (pal[k][2] - v[2]) ** 2)
                near[v] = idx
            m.data[start + j] = idx
        m.touched.add(i)
        m._near = {key: val for key, val in m._near.items() if key[0] != i}
    return len(tiles)


def dashed(layer: dict, get, points: list, colour: tuple[int, int, int], *, width: float = 3.0,
           dash: int = 14, gap: int = 9, opacity: float = 0.55,
           size: tuple[int, int] | None = None, breaks=(), skip=None) -> None:
    """A dashed line through `points`, blended into `layer` with soft (anti-aliased) edges. The
    dash pattern runs on across the corners. The line is not drawn inside the `breaks` boxes
    (x0, y0, x1, y1): a painted name it passes over stays clean; nor where `skip(x, y)` is true
    (the sea: a border ends at the coast)."""
    cover: dict = {}
    run = 0.0
    period = dash + gap
    half = width / 2
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        if length == 0:
            continue
        ux, uy = (bx - ax) / length, (by - ay) / length
        x0, x1 = int(min(ax, bx) - width - 1), int(max(ax, bx) + width + 2)
        y0, y1 = int(min(ay, by) - width - 1), int(max(ay, by) + width + 2)
        for y in range(y0, y1):
            for x in range(x0, x1):
                px, py = x + 0.5 - ax, y + 0.5 - ay
                t = px * ux + py * uy
                if t < -half or t > length + half:
                    continue
                along = run + min(max(t, 0.0), length)
                if along % period >= dash:
                    continue
                d = abs(px * uy - py * ux)
                a = max(0.0, min(1.0, half + 0.5 - d))
                if a > cover.get((x, y), 0.0):
                    cover[(x, y)] = a
        run += length
    for (x, y), a in cover.items():
        if size and not (0 <= x < size[0] and 0 <= y < size[1]):
            continue
        if any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in breaks):
            continue
        if skip is not None and skip(x, y):
            continue
        c = layer.get((x, y)) or get(x, y)
        k = a * opacity
        layer[(x, y)] = tuple(int(round(c[i] * (1 - k) + colour[i] * k)) for i in range(3))


KINGDOMS_SCHEMA = 'infinity-ai.world-map-kingdoms.v1'


def is_water(c: tuple[int, int, int]) -> bool:
    """Sea, lake or the light shallows along the coast: blue well above red, and not below green
    (snow and ice are greyer)."""
    return c[2] - c[0] > 35 and c[2] >= c[1] - 10


def apply_kingdoms(m, recipe: dict, font_data: bytes) -> dict:
    """Writes the approved blocks of `recipe` into the MOS `m`: the small kingdom bands out
    (filled as in the retouch), then the borders and the big names. Blocks without the
    maintainer's `checked_by` are left out. Deterministic for the same image, list and font."""
    import hashlib
    from infinity_ai.geography.map_retouch import RetouchError, fill, mask_of
    if recipe.get('schema') != KINGDOMS_SCHEMA:
        raise RetouchError('not a world map kingdoms file')
    style = recipe.get('style') or {}
    if hashlib.sha256(font_data).hexdigest() != style.get('font_sha256'):
        raise RetouchError('the font is not the one the kingdom names were curated with')
    font = read_font(font_data)
    grow = tuple(recipe.get('grow', (8, 3, 8, 14)))
    blocks = [b for b in recipe.get('blocks', []) if (b.get('curation') or {}).get('checked_by')]
    skipped = [b.get('name') for b in recipe.get('blocks', []) if b not in blocks]
    erased = []
    for block in blocks:
        for item in block.get('erase', []):
            mask = mask_of(m, tuple(item['box']), tuple(item.get('grow', grow)))
            fill(m, mask, tuple(item['donor']), detail=int(item.get('detail', 0)),
                 edges=item.get('edges', 'colour'))
            erased.append(item['name'])
    layer: dict = {}
    size = (m.width, m.height)
    line = tuple(style.get('border', (45, 22, 16)))
    for block in blocks:
        for b in block.get('borders', []):
            dashed(layer, m.rgb, [tuple(p) for p in b['points']], line,
                   width=style.get('border_width', 4), dash=style.get('border_dash', 16),
                   gap=style.get('border_gap', 10), opacity=style.get('border_opacity', 0.72),
                   size=size, breaks=[tuple(x) for x in block.get('breaks', [])],
                   skip=lambda x, y: is_water(m.rgb(x, y)))
    names = []
    for block in blocks:
        for lab in block.get('labels', []):
            mask = render(font, lab['text'], lab['size'], tracking=lab.get('tracking', 0.0), pad=8)
            halo = style.get('halo')
            ink = style.get('region_ink', (8, 18, 47)) if lab.get('kind') == 'region' \
                else style.get('ink', (118, 24, 18))
            stamp(layer, m.rgb, mask, tuple(lab['center']), tuple(ink),
                  opacity=style.get('opacity', 0.88), halo=tuple(halo) if halo else None,
                  halo_opacity=style.get('halo_opacity', 0.3), halo_r=style.get('halo_r', 3),
                  size=size)
            names.append(lab['name'])
    tiles = paint(m, layer)
    return {'blocks': [b.get('name') for b in blocks], 'skipped': skipped, 'erased': erased,
            'names': names, 'painted_tiles': tiles}

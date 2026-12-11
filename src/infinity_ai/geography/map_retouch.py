# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 4 (D3): the painted name scrolls taken off the world map's background.

The BP-BGT background (`WORLDMAP.MOS`, MOS V1, 64-pixel tiles with a 256-colour palette each) has
every town's name painted in a beige scroll under its symbol. The engine's own label (pt-BR, with
the state) shows over it under the cursor, so a locality's scroll is filled with the ground around
it: the patch of the same shape, nearby, whose 4-pixel ring best matches the hole's ring wins, so
a river or a road that runs under the scroll goes on. A colour goes back to the nearest one of the
tile's own palette, which never changes; tiles not touched stay byte for byte.

Pure Python. The game's image never goes into the repository (ADR-0158 item 3): the repository
keeps this code and the list of edits (coordinates and decisions only).
"""
from __future__ import annotations

import hashlib
import struct
import zlib
from dataclasses import dataclass, field

SIGNATURE = b'MOS V1  '
HEADER = 24


class RetouchError(ValueError):
    pass


def _is_beige(c: tuple[int, int, int]) -> bool:
    r, g, b = c
    return min(r, g) >= 150 and 105 <= b < g and abs(r - g) < 30


def _is_ink(c: tuple[int, int, int]) -> bool:
    return max(c) < 45                     # the lettering is near black; forest shade is not


def _is_foreign(c: tuple[int, int, int]) -> bool:
    """Not ground: a band, its lettering or a painted symbol's brown roofs and outline."""
    return _is_beige(c) or max(c) < 60 or c[0] > c[1] + 10


@dataclass
class Mos:
    """A MOS V1 held as its own bytes: pixels are palette indices inside them."""
    data: bytearray
    width: int
    height: int
    cols: int
    rows: int
    block: int
    pal_off: int
    px_off: int
    _offsets: list[int] = field(default_factory=list)
    _near: dict = field(default_factory=dict)
    touched: set = field(default_factory=set)

    def _tile(self, x: int, y: int) -> tuple[int, int, int]:
        c, r = x // self.block, y // self.block
        i = r * self.cols + c
        tw = min(self.block, self.width - c * self.block)
        return i, self.px_off + self._offsets[i] + (y % self.block) * tw + (x % self.block), tw

    def rgb(self, x: int, y: int) -> tuple[int, int, int]:
        i, at, _ = self._tile(x, y)
        p = self.pal_off + i * 1024 + 4 * self.data[at]
        return self.data[p + 2], self.data[p + 1], self.data[p]

    def set_rgb(self, x: int, y: int, c: tuple[int, int, int]) -> None:
        i, at, _ = self._tile(x, y)
        key = (i, c)
        idx = self._near.get(key)
        if idx is None:
            base, best, idx = self.pal_off + i * 1024, None, 0
            for k in range(256):
                p = base + 4 * k
                d = ((self.data[p + 2] - c[0]) ** 2 + (self.data[p + 1] - c[1]) ** 2
                     + (self.data[p] - c[2]) ** 2)
                if best is None or d < best:
                    best, idx = d, k
            self._near[key] = idx
        if self.data[at] != idx:
            self.data[at] = idx
            self.touched.add(i)

    def to_bytes(self) -> bytes:
        return bytes(self.data)


def read_mos(raw: bytes) -> Mos:
    data = raw
    if raw[:8] == b'MOSCV1  ':
        data = zlib.decompress(raw[12:])
    if data[:8] != SIGNATURE:
        raise RetouchError('not a MOS V1')
    width, height, cols, rows, block, pal_off = struct.unpack_from('<HHHHII', data, 8)
    n = cols * rows
    if block <= 0 or cols != -(-width // block) or rows != -(-height // block):
        raise RetouchError('MOS: tile grid does not match the size')
    offsets = list(struct.unpack_from(f'<{n}I', data, pal_off + n * 1024))
    m = Mos(bytearray(data), width, height, cols, rows, block, pal_off, pal_off + n * 1028,
            offsets)
    if m.px_off + max(offsets) > len(data):
        raise RetouchError('MOS: truncated')
    return m


def _bbox(points) -> tuple[int, int, int, int]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _dilate(points: set, r: int, m: Mos) -> set:
    out = set()
    for x, y in points:
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                q = (x + dx, y + dy)
                if 0 <= q[0] < m.width and 0 <= q[1] < m.height:
                    out.add(q)
    return out


@dataclass(frozen=True)
class Scroll:
    """A painted name band: its box (inclusive) and how many beige and ink pixels it holds."""
    box: tuple[int, int, int, int]
    beige: int
    ink: int

    @property
    def center(self) -> tuple[int, int]:
        return (self.box[0] + self.box[2]) // 2, (self.box[1] + self.box[3]) // 2


MAX_BAND = (220, 60)        # wider or taller beige is snow, ice or sand, never a name band


def _band(m: Mos, seed: tuple[int, int], seen: set, limit: tuple[int, int, int, int]):
    """Flood the beige component from `seed` (4-neighbours), giving up once it outgrows a band."""
    comp, stack = [], [seed]
    seen.add(seed)
    x0 = x1 = seed[0]
    y0 = y1 = seed[1]
    big = False
    while stack:
        x, y = stack.pop()
        comp.append((x, y))
        x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
        if x1 - x0 >= MAX_BAND[0] or y1 - y0 >= MAX_BAND[1]:
            big = True
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q in seen or not (limit[0] <= q[0] <= limit[2] and limit[1] <= q[1] <= limit[3]):
                continue
            if _is_beige(m.rgb(*q)):
                seen.add(q)
                stack.append(q)
    return comp, (x0, y0, x1, y1), big


def find_scrolls(m: Mos, box: tuple[int, int, int, int] | None = None, *,
                 stride: int = 3) -> list[Scroll]:
    """Every painted name band inside `box` (default: the whole image): a beige component of a
    band's size (40 to 220 px wide, 10 to 60 px tall) with ink inside it."""
    x0, y0, x1, y1 = box or (0, 0, m.width - 1, m.height - 1)
    x1, y1 = min(x1, m.width - 1), min(y1, m.height - 1)
    seen: set = set()
    pieces = []
    for y in range(y0, y1 + 1, stride):
        for x in range(x0, x1 + 1, stride):
            if (x, y) in seen or not _is_beige(m.rgb(x, y)):
                continue
            comp, box, big = _band(m, (x, y), seen, (x0, y0, x1, y1))
            if not big and len(comp) >= 40:
                pieces.append(Scroll(box, len(comp), 0))
    out = []
    for s in _merge(pieces):                 # lettering can cut a band in pieces: join, then judge
        bx0, by0, bx1, by1 = s.box
        w, h = bx1 - bx0 + 1, by1 - by0 + 1
        if s.beige < 120 or not (40 <= w <= MAX_BAND[0] and 10 <= h <= MAX_BAND[1]):
            continue
        ink = sum(1 for yy in range(by0, by1 + 1) for xx in range(bx0, bx1 + 1)
                  if _is_ink(m.rgb(xx, yy)))
        if ink >= 25:
            out.append(Scroll(s.box, s.beige, ink))
    return sorted(out, key=lambda s: (s.box[1], s.box[0]))


def _merge(scrolls: list[Scroll], gap: int = 4) -> list[Scroll]:
    """One band found as two pieces (the lettering can cut it): boxes that touch become one."""
    out = list(scrolls)
    changed = True
    while changed:
        changed = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                a, b = out[i].box, out[j].box
                if a[0] - gap <= b[2] and b[0] - gap <= a[2] and a[1] - gap <= b[3] and b[1] - gap <= a[3]:
                    box = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                    out[i] = Scroll(box, out[i].beige + out[j].beige, out[i].ink + out[j].ink)
                    del out[j]
                    changed = True
                    break
            if changed:
                break
    return out


def forbidden_zone(m: Mos, boxes, icons, *, symbol: int = 50, icon: int = 28) -> set:
    """Where a donor patch may not come from: every band with the painted symbol above it, and
    every icon of the map with its surroundings."""
    out = set()
    for b in boxes:
        for y in range(max(0, b[1] - symbol), min(m.height, b[3] + GROW[3] + 2), 2):
            for x in range(max(0, b[0] - GROW[0] - 2), min(m.width, b[2] + GROW[2] + 3), 2):
                out.update(((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)))
    for x0, y0 in icons:
        for y in range(y0 - icon, y0 + icon + 1):
            for x in range(x0 - icon, x0 + icon + 1):
                out.add((x, y))
    return out


GROW = (8, 3, 8, 14)        # left, top, right, bottom: the curled ends hang under the band


def mask_of(m: Mos, box: tuple[int, int, int, int], grow=GROW) -> set:
    """The band's box grown by `grow` (its outline, shadow and curled ends), inside the image."""
    if isinstance(grow, int):
        grow = (grow,) * 4
    x0, y0 = max(0, box[0] - grow[0]), max(0, box[1] - grow[1])
    x1, y1 = min(m.width - 1, box[2] + grow[2]), min(m.height - 1, box[3] + grow[3])
    return {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


def _ring(mask: set, width: int, m: Mos) -> list:
    grown = _dilate(mask, width, m)
    return sorted(grown - mask)


def _stats(colors) -> tuple[float, float, float, float]:
    n = len(colors)
    mr = sum(c[0] for c in colors) / n
    mg = sum(c[1] for c in colors) / n
    mb = sum(c[2] for c in colors) / n
    lum = [(c[0] + c[1] + c[2]) / 3 for c in colors]
    ml = sum(lum) / n
    sd = (sum((v - ml) ** 2 for v in lum) / n) ** 0.5
    return mr, mg, mb, sd


def _grain(m: Mos, pts, dx: int = 0, dy: int = 0) -> float:
    """The paper's fine grain: the mean step in brightness to the right-hand neighbour."""
    total, n = 0, 0
    for x, y in pts:
        xx, yy = x + dx, y + dy
        if 0 <= xx < m.width - 1 and 0 <= yy < m.height:
            a, b = m.rgb(xx, yy), m.rgb(xx + 1, yy)
            total += abs(a[0] + a[1] + a[2] - b[0] - b[1] - b[2]) / 3
            n += 1
    return total / n if n else 0.0


def best_donors(m: Mos, mask: set, forbidden: set, *, k: int = 1, radius: int = 260, step: int = 6,
                ring_px: int = 6, apart: int = 40) -> list[tuple[int, int]]:
    """The `k` best shifts (dx, dy), at least `apart` pixels from each other, of a patch with the
    hole's shape whose texture looks like the ground around the hole (mean colour, tone spread and
    the paper's fine grain of the ring), nearest first on a tie. The patch never
    covers `forbidden` points (bands, symbols, icons: `forbidden_zone`) nor black lettering."""
    ring = _ring(mask, ring_px, m)
    want = _stats([m.rgb(x, y) for x, y in ring[::3]])
    want_grain = _grain(m, ring[::3])
    ring_sample = ring[::3]
    x0, y0, x1, y1 = _bbox(mask)
    sample = sorted(mask)[::9]
    scored = []
    best_cut = None
    for dy in range(-radius, radius + 1, step):
        for dx in range(-radius, radius + 1, step):
            if abs(dx) <= (x1 - x0) + ring_px and abs(dy) <= (y1 - y0) + ring_px:
                continue                                   # the hole and its ring
            if not (0 <= x0 + dx and x1 + dx < m.width and 0 <= y0 + dy and y1 + dy < m.height):
                continue
            if any((x + dx, y + dy) in forbidden for x, y in sample):
                continue
            cols = [m.rgb(x + dx, y + dy) for x, y in sample]
            if sum(1 for c in cols if max(c) < 35) > 2:
                continue                                   # lettering or a symbol's outline
            s = _stats(cols)
            score = ((s[0] - want[0]) ** 2 + (s[1] - want[1]) ** 2 + (s[2] - want[2]) ** 2
                     + 4 * (s[3] - want[3]) ** 2 + 0.002 * (dx * dx + dy * dy))
            if best_cut is not None and score >= best_cut:
                continue
            score += 30 * (_grain(m, sample, dx, dy) - want_grain) ** 2   # a smooth patch looks blurred
            own = [m.rgb(x + dx, y + dy) for x, y in ring_sample
                   if 0 <= x + dx < m.width and 0 <= y + dy < m.height]
            if own:                     # the clone keeps the donor's light and shade relative to its
                o = _stats(own)         # own border: a patch lighter in the middle shows as a blot
                score += 3 * ((s[0] - o[0]) ** 2 + (s[1] - o[1]) ** 2 + (s[2] - o[2]) ** 2)
            scored.append((score, (dx, dy)))
            if len(scored) >= 10 * k:
                scored.sort()
                best_cut = scored[10 * k - 1][0]
                del scored[10 * k:]
    out: list[tuple[int, int]] = []
    for _, d in sorted(scored):
        if all(abs(d[0] - o[0]) + abs(d[1] - o[1]) >= apart for o in out):
            out.append(d)
            if len(out) == k:
                break
    return out


def best_donor(m: Mos, mask: set, forbidden: set, **kw) -> tuple[int, int] | None:
    found = best_donors(m, mask, forbidden, k=1, **kw)
    return found[0] if found else None


def _detail(m: Mos, pts, dx: int, dy: int, r: int) -> dict:
    """The donor minus its own (2r+1)-square mean: the paper's grain without the broad light and
    shade (roads, slopes) of the place it comes from."""
    xs = [x for x, _ in pts] + [x + 1 for x, _ in pts] + [x - 1 for x, _ in pts]
    ys = [y for _, y in pts] + [y + 1 for _, y in pts] + [y - 1 for _, y in pts]
    x0, x1 = max(0, min(xs) + dx - r), min(m.width - 1, max(xs) + dx + r)
    y0, y1 = max(0, min(ys) + dy - r), min(m.height - 1, max(ys) + dy + r)
    w = x1 - x0 + 2
    sat = [[0, 0, 0] for _ in range(w * (y1 - y0 + 2))]
    for y in range(y0, y1 + 1):
        row = (y - y0 + 1) * w
        for x in range(x0, x1 + 1):
            c = m.rgb(x, y)
            a, b, d = sat[row + x - x0], sat[row - w + x - x0 + 1], sat[row - w + x - x0]
            sat[row + x - x0 + 1] = [c[i] + a[i] + b[i] - d[i] for i in range(3)]

    def at(q):
        sx, sy = q[0] + dx, q[1] + dy
        ax, bx = max(x0, sx - r), min(x1, sx + r)
        ay, by = max(y0, sy - r), min(y1, sy + r)
        n = (bx - ax + 1) * (by - ay + 1)
        A, B = sat[(by - y0 + 1) * w + bx - x0 + 1], sat[(ay - y0) * w + bx - x0 + 1]
        C, D = sat[(by - y0 + 1) * w + ax - x0], sat[(ay - y0) * w + ax - x0]
        c = m.rgb(sx, sy)
        return tuple(c[i] - (A[i] - B[i] - C[i] + D[i]) / n for i in range(3))
    return at


def fill(m: Mos, mask: set, donor: tuple[int, int], *, iterations: int = 300,
         detail: int = 0, edges: str = 'colour') -> None:
    """Seamless clone: the donor's grain (its gradients) inside the hole, with the colours solved
    from the hole's border (Poisson, by over-relaxed Gauss-Seidel), so the patch takes the tone of
    the ground around it. With `detail` > 0 only the donor's fine grain is cloned (its broad light
    and shade, over squares of 2*detail+1 pixels, is left out): for flat ground.

    A border pixel that looks like a band (beige), lettering or a symbol is a free edge. On pale
    ground (snow, light grass) the ground itself looks beige; with `edges='donor'` such a pixel is
    still a fixed edge when it matches the donor's pixel at the same place, i.e. it is ground.
    With `edges='fixed'` every border pixel is a fixed edge: for a mask that already covers the
    whole band, on light grass where neither test tells ground from band (Thesk, block 4)."""
    if edges not in ('colour', 'donor', 'fixed'):
        raise RetouchError(f'unknown edge mode {edges!r}')
    dx, dy = donor
    pts = sorted(mask)
    if detail:
        source = _detail(m, pts, dx, dy, detail)
    else:
        def source(q):
            return m.rgb(q[0] + dx, q[1] + dy)
    g = {p: source(p) for p in pts}
    nb = {}
    for p in pts:
        lst = []
        for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
            if not (0 <= q[0] < m.width and 0 <= q[1] < m.height):
                continue
            if edges != 'fixed' and q not in mask and _is_foreign(m.rgb(*q)):
                c, s = m.rgb(*q), m.rgb(q[0] + dx, q[1] + dy)
                if edges != 'donor' or sum(abs(c[i] - s[i]) for i in range(3)) > 60:
                    continue              # a symbol or band at the border: free (Neumann) edge
            gq = g[q] if q in mask else source(q)
            lst.append((q, q in mask, m.rgb(*q) if q not in mask else None, gq))
        nb[p] = lst
    f = {p: [float(v) for v in m.rgb(p[0] + dx, p[1] + dy)] for p in pts}
    omega = 1.9
    for _ in range(iterations):
        for p in pts:
            gp, acc, k = g[p], [0.0, 0.0, 0.0], 0
            for q, inside, fixed, gq in nb[p]:
                k += 1
                val = f[q] if inside else fixed
                for c in range(3):
                    acc[c] += val[c] + gp[c] - gq[c]
            if k == 0:
                continue
            fp = f[p]
            for c in range(3):
                fp[c] += omega * (acc[c] / k - fp[c])
    for p in pts:
        m.set_rgb(p[0], p[1], tuple(max(0, min(255, int(round(v)))) for v in f[p]))


def crop_rgb(m: Mos, box: tuple[int, int, int, int]) -> bytes:
    x0, y0, x1, y1 = box
    out = bytearray()
    for y in range(y0, y1):
        for x in range(x0, x1):
            inside = 0 <= x < m.width and 0 <= y < m.height
            out += bytes(m.rgb(x, y)) if inside else b'\x10\x10\x10'   # outside: dark grey
    return bytes(out)


SCHEMA = 'infinity-ai.world-map-retouch.v1'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def apply_retouch(raw: bytes, recipe: dict) -> tuple[bytes, dict]:
    """The background with every curated band filled from its curated donor (deterministic: the
    same base and recipe give the same bytes). Refuses another base image."""
    if recipe.get('schema') != SCHEMA:
        raise RetouchError('not a world map retouch file')
    if sha256(raw) != recipe.get('base_mos_sha256'):
        raise RetouchError('the base background is not the one the retouch was made for')
    m = read_mos(raw)
    grow = tuple(recipe.get('grow', GROW))
    done = []
    for item in recipe.get('erase', []):
        box, donor = item.get('box'), item.get('donor')
        if not (isinstance(box, list) and len(box) == 4 and isinstance(donor, list) and len(donor) == 2):
            raise RetouchError(f"band {item.get('name')!r} needs a box and a donor")
        mask = mask_of(m, tuple(box), grow)
        x0, y0, x1, y1 = _bbox(mask)
        dx, dy = donor
        if not (0 <= x0 + dx and x1 + dx < m.width and 0 <= y0 + dy and y1 + dy < m.height):
            raise RetouchError(f"band {item.get('name')!r}: the donor falls outside the image")
        fill(m, mask, (dx, dy), detail=int(item.get('detail', 0)))
        done.append(item.get('name'))
    out = m.to_bytes()
    return out, {'erased': done, 'tiles': len(m.touched), 'sha256': sha256(out)}

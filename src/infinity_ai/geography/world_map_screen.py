# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.3r (ADR-0156): the world map screen inside the game, built from the world map view.

Three generated files, all data, installed in the game's override with the game closed:
- INFAIMUN.MOS: the proof background, drawn here in the style guide's palette (parchment, sepia
  ink, olive wash for a coloured region, grey wash for a grey one), as a MOS V1 whose palette is the
  drawing's own (no colour is lost);
- INFAIMUN.menu: the screen (menu INFAI_MUNDI) and the "Mapa-múndi" button laid over the game's
  region map (menu INFAI_MUNDI_BOTAO, D7);
- INFAIMUN.lua: the names and states of the regions and places, read by M_INFAIA.lua.

This is the proof background of P4.3r, not the final art: there is no coastline data yet, so the
regions are washes around their places. Positions come from the manifest (schematic, ADR-0156).
"""
from __future__ import annotations

import math
import re
import struct

from ..areas.png import write_png

SCREEN_W, SCREEN_H = 1024, 768
MAP_X, MAP_Y = 12, 60            # where the 1000 x 700 frame of the manifest starts on the screen
BLOCK = 64
RESREF = 'INFAIMUN'
MASK_RESREF = 'INFAIMTT'     # the black strip laid over the region map's original title
MASK_AREA = (215, 24, 575, 40)  # inside the black title box of the game's WORLD_MAP (211 22 583 44)

# The style guide's palette (docs/gamedata/atlas-mapa-mundi-estilo.md), as fixed indices.
PALETTE = [
    (0xE6, 0xD5, 0xAE), (0xE1, 0xCF, 0xA6), (0xEA, 0xD9, 0xB4),   # 0-2 parchment
    (0xD6, 0xD2, 0x9C), (0xD0, 0xCC, 0x94), (0xDB, 0xD7, 0xA4),   # 3-5 olive wash (coloured)
    (0xC4, 0xC0, 0xB4), (0xBE, 0xBA, 0xAD), (0xC9, 0xC5, 0xBA),   # 6-8 grey wash
    (0x2E, 0x21, 0x18),                                           # 9 ink
    (0x8A, 0x6A, 0x48),                                           # 10 sepia shade
    (0x6E, 0x6A, 0x62),                                           # 11 grey ink
    (0x3B, 0x2A, 0x1E),                                           # 12 title band
    (0x9F, 0xA2, 0x7A),                                           # 13 olive (forest, hills)
    (0xF3, 0xEB, 0xD8),                                           # 14 cartouche, coloured
    (0xB0, 0xAC, 0xA2),                                           # 15 cartouche, grey
]
PARCHMENT, OLIVE_WASH, GREY_WASH = (0, 1, 2), (3, 4, 5), (6, 7, 8)
INK, SEPIA, GREY_INK, BAND, OLIVE, CART, CART_GREY = 9, 10, 11, 12, 13, 14, 15


# The screen's own words (pt_BR), in the data file so the module carries no text. The world map
# names the campaign's year everywhere it is named, so players know when they are (mantenedor,
# 2026-12-02): '{year}' is filled from the view's year_dr.
TEXTS = {
    'title': 'Mapa-múndi de Faerûn, {year} DR',
    'button': 'Mapa-múndi {year} DR',
    'tip_open': 'Região desenvolvida: abre o mapa da região',
    'tip_planned': 'Região ainda não desenvolvida',
    'not_developed': ': região ainda não desenvolvida.',
    'region_map_title': 'Mapa regional',           # the game's world map is now the region map
    'region_map_button': 'Mapa regional',          # the area map's button that opens it
    # ADR-0157: travel between regions from the world map
    'travel_to': 'Viajar para ',
    'travel_hours': ' horas. Clique de novo para partir.',
    'travel_no_route': ': não há rota daqui.',
    'travel_view_only': 'Para viajar, abra o mapa regional pela borda de uma área.',
    'travel_not_from_here': 'Daqui não se parte para lá; vá até uma área com saída para a estrada.',
    'travel_via_unreachable': 'A viagem não partiu: daqui o mapa regional não leva à passagem.',
    'travel_open_edge': 'Abra o mapa regional pela borda da área para seguir até ',
    'travel_marked': ': a chegada está marcada no mapa regional; clique em Viajar.',
}


class Canvas:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.px = bytearray(w * h)

    def put(self, x: int, y: int, c: int) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y * self.w + x] = c

    def rect(self, x0, y0, x1, y1, c) -> None:
        for y in range(max(0, y0), min(self.h, y1)):
            row = y * self.w
            for x in range(max(0, x0), min(self.w, x1)):
                self.px[row + x] = c

    def frame(self, x0, y0, x1, y1, c, t=1) -> None:
        self.rect(x0, y0, x1, y0 + t, c)
        self.rect(x0, y1 - t, x1, y1, c)
        self.rect(x0, y0, x0 + t, y1, c)
        self.rect(x1 - t, y0, x1, y1, c)

    def disc(self, cx, cy, r, c) -> None:
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c, t=1, dash=0) -> None:
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            if dash and (i // dash) % 2:
                continue
            x = x0 + (x1 - x0) * i / n
            y = y0 + (y1 - y0) * i / n
            if t <= 1:
                self.put(round(x), round(y), c)
            else:
                self.disc(x, y, t / 2, c)

    def polygon(self, pts, c) -> None:
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                for x in range(int(math.ceil(a)), int(b) + 1):
                    self.put(x, y, c)

    def wash(self, cx, cy, rx, ry, shades) -> None:
        """Tint the parchment inside an ellipse, keeping its grain (shade i -> shades[i])."""
        for y in range(max(MAP_Y, int(cy - ry)), min(MAP_Y + 700, int(cy + ry) + 1)):
            for x in range(max(MAP_X, int(cx - rx)), min(MAP_X + 1000, int(cx + rx) + 1)):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    o = y * self.w + x
                    if self.px[o] in PARCHMENT:
                        self.px[o] = shades[PARCHMENT.index(self.px[o])]


def _grain(x: int, y: int) -> int:
    h = (x // 2 * 73856093) ^ (y // 2 * 19349663)
    return PARCHMENT[(h >> 7) % 3]


def _at(item) -> tuple[int, int]:
    return MAP_X + item['x'], MAP_Y + item['y']


def _icon(cv: Canvas, kind: str, x: int, y: int, ink: int) -> None:
    if kind == 'CITY':                               # walls with two towers
        cv.rect(x - 7, y - 3, x + 8, y + 5, ink)
        for tx in (x - 7, x + 4):
            cv.rect(tx, y - 8, tx + 4, y - 2, ink)
            cv.polygon([(tx - 1, y - 8), (tx + 5, y - 8), (tx + 2, y - 12)], ink)
    elif kind == 'TOWN':                             # two houses
        for hx in (x - 5, x + 2):
            cv.rect(hx, y - 2, hx + 5, y + 4, ink)
            cv.polygon([(hx - 1, y - 2), (hx + 6, y - 2), (hx + 2, y - 6)], ink)
    elif kind == 'LANDMARK':                         # a lone keep
        cv.rect(x - 3, y - 6, x + 4, y + 5, ink)
        cv.polygon([(x - 4, y - 6), (x + 5, y - 6), (x, y - 11)], ink)
    elif kind == 'MOUNTAINS':                        # a chain of peaks, west side lit
        for dx, s in ((-14, 7), (-4, 10), (8, 8), (18, 6)):
            cv.polygon([(x + dx - s, y + 5), (x + dx, y + 5 - 2 * s), (x + dx + s, y + 5)], SEPIA)
            cv.polygon([(x + dx, y + 5 - 2 * s), (x + dx + s, y + 5), (x + dx + 2, y + 5)], ink)
    elif kind == 'FOREST':                           # a mass of small round trees
        for dx, dy in ((-10, 0), (-4, -5), (2, 0), (8, -4), (12, 2), (-6, 5), (5, 6)):
            cv.disc(x + dx, y + dy, 3.2, OLIVE)
            cv.put(x + dx, y + dy + 4, ink)
    elif kind == 'HILLS':
        for dx in (-8, 0, 8):
            cv.disc(x + dx, y, 4, OLIVE)


def _compass(cv: Canvas, cx: int, cy: int) -> None:
    for a in range(8):
        ang = a * math.pi / 4
        length = 34 if a % 2 == 0 else 18
        tip = (cx + length * math.sin(ang), cy - length * math.cos(ang))
        left = (cx + 5 * math.sin(ang - math.pi / 2), cy - 5 * math.cos(ang - math.pi / 2))
        right = (cx + 5 * math.sin(ang + math.pi / 2), cy - 5 * math.cos(ang + math.pi / 2))
        cv.polygon([left, tip, (cx, cy)], INK)
        cv.polygon([(cx, cy), tip, right], SEPIA)
    cv.disc(cx, cy, 3, CART)


def render_background(view: dict) -> Canvas:
    cv = Canvas(SCREEN_W, SCREEN_H)
    for y in range(SCREEN_H):
        for x in range(SCREEN_W):
            cv.px[y * SCREEN_W + x] = _grain(x, y)
    cv.rect(0, 0, SCREEN_W, MAP_Y - 4, BAND)
    cv.rect(0, MAP_Y - 4, SCREEN_W, MAP_Y - 2, SEPIA)
    places = {p['id']: p for p in view['places']}
    coloured = {r['id'] for r in view['regions'] if r['coloured']}
    for r in view['regions']:                        # one wash per region, around its places
        pts = [_at(p) for p in view['places'] if p['region_id'] == r['id']]
        pts.append((MAP_X + r['label']['x'], MAP_Y + r['label']['y']))
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        rx = max(60, (max(xs) - min(xs)) / 2 + 45)
        ry = max(45, (max(ys) - min(ys)) / 2 + 40)
        cv.wash(cx, cy, rx, ry, OLIVE_WASH if r['id'] in coloured else GREY_WASH)
    for rd in view['roads']:
        ink = INK if rd['coloured'] else GREY_INK
        hops = [_at(places[t]) for t in rd['through']]
        for a, b in zip(hops, hops[1:]):
            cv.line(a[0], a[1], b[0], b[1], ink, t=2, dash=0 if rd['coloured'] else 5)
    for p in view['places']:
        x, y = _at(p)
        _icon(cv, p['kind'], x, y, INK if p['coloured'] else GREY_INK)
    for r in view['regions']:                        # the cartouche under each region's button
        x, y = MAP_X + r['label']['x'], MAP_Y + r['label']['y']
        cv.rect(x - 70, y - 13, x + 70, y + 13, CART if r['coloured'] else CART_GREY)
        cv.frame(x - 70, y - 13, x + 70, y + 13, INK if r['coloured'] else GREY_INK, t=2)
    cv.frame(MAP_X - 4, MAP_Y, MAP_X + 1004, MAP_Y + 704, INK, t=2)
    _compass(cv, MAP_X + 940, MAP_Y + 640)
    return cv


def build_mos(cv: Canvas, palette=PALETTE) -> bytes:
    """MOS V1 with the drawing's own palette in every block, so no colour is lost."""
    cols, rows = -(-cv.w // BLOCK), -(-cv.h // BLOCK)
    pal = b''.join(bytes((b, g, r, 0)) for r, g, b in palette).ljust(1024, b'\0')
    pixels, offsets = bytearray(), []
    for by in range(rows):
        for bx in range(cols):
            offsets.append(len(pixels))
            for y in range(by * BLOCK, min(cv.h, (by + 1) * BLOCK)):
                row = y * cv.w
                pixels += cv.px[row + bx * BLOCK: row + min(cv.w, (bx + 1) * BLOCK)]
    header = b'MOS V1  ' + struct.pack('<HHHHII', cv.w, cv.h, cols, rows, BLOCK, 0x18)
    return header + pal * (cols * rows) + struct.pack(f'<{cols * rows}I', *offsets) + bytes(pixels)


def build_title_mask() -> bytes:
    """INFAIMTT.MOS: a black strip that covers the region map's original title ("Mapa-múndi").
    The game reads that title once, when its interface loads (2026-12-02 in the game: changing the
    string afterwards changes nothing), so ours is drawn over it instead."""
    return build_mos(Canvas(MASK_AREA[2], MASK_AREA[3]), palette=[(0, 0, 0)])


def preview_png(cv: Canvas) -> bytes:
    rgb = bytearray()
    for i in cv.px:
        rgb += bytes(PALETTE[i])
    return write_png(bytes(rgb), cv.w, cv.h)


def short_name(title: str) -> str:
    """The display name: the canon title without its parenthesised alias."""
    return re.sub(r'\s*\([^)]*\)\s*$', '', title).strip()


def _lua_string(text: str) -> str:
    if any(ord(c) < 32 for c in text):
        raise ValueError('control character in a name')
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'


def texts(view: dict) -> dict[str, str]:
    """The screen's words for this view, with the campaign's year filled in."""
    year = view.get('year_dr')
    if not isinstance(year, int):
        raise ValueError('the view has no campaign year')
    return {key: text.replace('{year}', str(year)) for key, text in TEXTS.items()}


def _resref(value: str) -> str:
    if not re.fullmatch(r'[A-Z0-9_#-]{1,8}', str(value)):
        raise ValueError(f'unsafe resref {value!r}')
    return value


def _region_id(value: str) -> str:
    if not re.fullmatch(r'region:[a-z0-9-]+', str(value)):
        raise ValueError(f'unsafe region id {value!r}')
    return value


def render_data(view: dict, names: dict[str, str]) -> str:
    """INFAIMUN.lua: names and states only, no code."""
    lines = ['-- Infinity AI, SPEC-015 world map screen (generated; do not edit).',
             'INFAI_MUNDI_Data = {',
             f'\trevision = "{view["view_revision"][7:23]}",']
    for key, text in texts(view).items():
        lines.append(f'\t{key} = {_lua_string(text)},')
    lines.append('\tregions = {')
    for r in view['regions']:
        maps = [m['worldmap'] for m in r.get('area_maps', [])]
        wmap = f', worldmap = "{_resref(maps[0])}"' if maps else ''
        areas = ', '.join(f'{_resref(a)} = true' for a in r.get('areas', []))
        lines.append(f'\t\t["{r["id"]}"] = {{ name = {_lua_string(names[r["id"]])}, '
                     f'status = "{r["status"]}", coloured = {"true" if r["coloured"] else "false"}{wmap}, '
                     f'areas = {{ {areas} }} }},')
    lines += ['\t},', '\tplaces = {']
    for p in view['places']:
        lines.append(f'\t\t["{p["id"]}"] = {{ name = {_lua_string(names[p["id"]])}, '
                     f'region = "{p["region_id"]}" }},')
    lines += ['\t},', '\troutes = {']
    by_origin: dict[str, list[dict]] = {}
    for rt in view.get('routes', []):
        by_origin.setdefault(rt['from_region'], []).append(rt)
    for origin, rts in sorted(by_origin.items()):
        lines.append(f'\t\t["{_region_id(origin)}"] = {{')
        for rt in rts:
            a = rt['arrival']
            deps = ', '.join(f'{_resref(k)} = {int(v)}' for k, v in rt['departures'].items())
            lines.append(f'\t\t\t["{_region_id(rt["to_region"])}"] = {{ worldmap = "{_resref(rt["worldmap"])}", '
                         f'area = "{_resref(a["resref"])}", via = "{_resref(rt["via"])}", '
                         f'hours_from_via = {int(rt["hours_from_via"])}, departures = {{ {deps} }} }},')
        lines.append('\t\t},')
    lines += ['\t},', '}', '']
    return '\n'.join(lines)


def render_menu(view: dict, names: dict[str, str] | None = None) -> str:
    """INFAIMUN.menu: the screen and the button over the game's region map. Every text comes
    from INFAIMUN.lua through the module, so no name is written here; the names are only used to
    size each place's label."""
    ids = [r['id'] for r in view['regions']] + [p['id'] for p in view['places']]
    if any(not re.fullmatch(r'(region|place):[a-z0-9-]+', i) for i in ids):
        raise ValueError('refusing an unsafe id')
    out = ['menu', '{', '\tname "INFAI_MUNDI"', '\talign center center', '\tmodal',
           '\tlabel', '\t{', f'\t\tarea 0 0 {SCREEN_W} {SCREEN_H}', f'\t\tmosaic {RESREF}', '\t}',
           '\tlabel', '\t{', '\t\tarea 212 8 600 40', '\t\ttext lua "INFAI_MUNDI_Title()"',
           '\t\ttext style "title"', '\t}',
           '\tbutton', '\t{', '\t\tarea 20 6 44 44', '\t\tbam "MAPBUT"',
           '\t\taction "INFAI_MUNDI_Close()"', '\t}']
    for p in view['places']:
        x, y = _at(p)
        width = 10 + 8 * len((names or {}).get(p['id'], 'x' * 17))
        dx = 30 if p['kind'] in ('MOUNTAINS', 'FOREST') else 12     # past the wide icons
        out += ['\tlabel', '\t{', f'\t\tarea {x + dx} {y - 10} {width} 20',
                f'\t\ttext lua "INFAI_MUNDI_Name(\'{p["id"]}\')"',
                '\t\ttext style "label_parchment"', '\t\ttext align left center', '\t}']
    for r in view['regions']:
        x, y = MAP_X + r['label']['x'], MAP_Y + r['label']['y']
        out += ['\tbutton', '\t{', f'\t\tarea {x - 70} {y - 13} 140 26',
                f'\t\ttext lua "INFAI_MUNDI_Name(\'{r["id"]}\')"',
                '\t\ttext style "label_parchment"',
                f'\t\ttooltip lua "INFAI_MUNDI_Tip(\'{r["id"]}\')"',
                f'\t\taction "INFAI_MUNDI_Click(\'{r["id"]}\')"', '\t}']
    # the message sits right of the southern labels (Tethyr's and its places'), left of the compass
    out += ['\tlabel', '\t{', f'\t\tarea 460 {SCREEN_H - 78} 430 48',
            '\t\ttext lua "INFAI_MUNDI_Message"', '\t\ttext style "normal_parchment"', '\t}',
            '}', '',
            'menu', '{', '\tname "INFAI_MUNDI_BOTAO"', '\talign center center', '\tignoreEsc',
            # two 1-pixel corners give this menu the size of the game's region map (1024 x 768),
            # so the button lands on the same spot; alone, the game centres the button
            '\tlabel', '\t{', '\t\tarea 0 0 1 1', '\t}',
            '\tlabel', '\t{', f'\t\tarea {SCREEN_W - 1} {SCREEN_H - 1} 1 1', '\t}',
            '\tbutton', '\t{', '\t\tarea 13 715 205 44', '\t\tbam GUIOSTUM',
            '\t\ttext lua "INFAI_MUNDI_ButtonText()"', '\t\ttext style "button"',
            '\t\taction "INFAI_MUNDI_Open()"', '\t}',
            # ADR-0156: the game's world map is the region map; its title says so
            '\tlabel', '\t{', '\t\tarea {} {} {} {}'.format(*MASK_AREA), f'\t\tmosaic {MASK_RESREF}', '\t}',
            '\tlabel', '\t{', '\t\tarea 211 22 583 44', '\t\ttext lua "INFAI_MUNDI_RegionTitle()"',
            '\t\ttext style "title"', '\t}', '}', '',
            # the area map's own button to the region map, renamed: ours lies exactly over the
            # game's (AREA_MAP_TITLE, align center top, items from 66 0 to 728 92) and does the same
            'menu', '{', '\tname "INFAI_MUNDI_AREA"', '\talign center top', '\tignoreEsc',
            '\tlabel', '\t{', '\t\tarea 66 0 1 1', '\t}',
            '\tlabel', '\t{', '\t\tarea 727 91 1 1', '\t}',
            '\tbutton', '\t{', '\t\tarea 500 24 200 44', '\t\tbam GUIOSTLM',
            '\t\ttext lua "INFAI_MUNDI_RegionButton()"', '\t\ttext style "button"',
            '\t\taction "INFAI_MUNDI_OpenRegionMap()"', '\t}', '}', '']
    return '\n'.join(out)

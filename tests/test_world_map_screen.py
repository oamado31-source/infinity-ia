# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.3r: the world map screen files, and the screen inside the game module."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import lupa
except ImportError:          # pragma: no cover - the CI installs it (requirements-test.txt)
    lupa = None

from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.gamedata.area_audit import _digest  # noqa: E402
from infinity_ai.geography.world_map import build_world_view  # noqa: E402
from infinity_ai.geography.world_map_screen import (  # noqa: E402
    PALETTE, SCREEN_H, SCREEN_W, build_mos, build_title_mask, render_background, render_data,
    render_menu, short_name,
)
from test_actions import ENGINE, MODULE  # noqa: E402

MANIFEST = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'mapa-mundi.v1.json'


def amn_partial():
    st = {'schema': 'infinity-ai.atlas-state.v2', 'localities': [
        {'locality_id': 'region:athkatla', 'region_id': 'region:amn', 'atlas_status': 'PARTIAL'}]}
    st['state_revision'] = _digest(st)
    return st


class ScreenFilesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = load_partition(1369)
        cls.view = build_world_view(json.loads(MANIFEST.read_text(encoding='utf-8')), cls.pack,
                                    amn_partial())
        ids = [r['id'] for r in cls.view['regions']] + [p['id'] for p in cls.view['places']]
        cls.names = {i: short_name(cls.pack.entries[i].title) for i in ids}

    def test_the_background_is_a_mos_with_our_palette(self):
        cv = render_background(self.view)
        self.assertLess(max(cv.px), len(PALETTE))
        mos = build_mos(cv)
        self.assertEqual(mos[:8], b'MOS V1  ')
        w, h, cols, rows, block, pal = struct.unpack_from('<HHHHII', mos, 8)
        self.assertEqual((w, h, cols, rows, block, pal), (SCREEN_W, SCREEN_H, 16, 12, 64, 0x18))
        self.assertEqual(len(mos), 24 + cols * rows * (1024 + 4) + SCREEN_W * SCREEN_H)

    def test_coloured_and_grey_regions_differ_on_the_background(self):
        grey = build_world_view(json.loads(MANIFEST.read_text(encoding='utf-8')), self.pack)
        self.assertNotEqual(render_background(grey).px, render_background(self.view).px)

    def test_the_menu_carries_no_name_and_only_safe_ids(self):
        menu = render_menu(self.view, self.names)
        self.assertIn('name "INFAI_MUNDI"', menu)
        self.assertIn('name "INFAI_MUNDI_BOTAO"', menu)
        self.assertIn('mosaic INFAIMUN', menu)
        self.assertNotIn('Athkatla', menu)
        self.assertIn("INFAI_MUNDI_Click('region:cormyr')", menu)
        self.assertIn('area 1023 767 1 1', menu)       # the button menu has the region map's size
        self.assertIn('mosaic INFAIMTT', menu)            # the strip over the game's own title
        self.assertIn('name "INFAI_MUNDI_AREA"', menu)    # the area map's button, renamed
        self.assertIn('INFAI_MUNDI_OpenRegionMap()', menu)
        bad = json.loads(json.dumps(self.view))
        bad['places'][0]['id'] = "region:x') os.exit('"
        with self.assertRaises(ValueError):
            render_menu(bad)

    def test_the_title_mask_is_a_black_strip(self):
        mos = build_title_mask()
        w, h = struct.unpack_from('<HH', mos, 8)
        self.assertEqual((w, h), (575, 40))
        self.assertEqual(mos[24:28], b'\0\0\0\0')          # palette entry 0: black

    def test_short_names(self):
        self.assertEqual(short_name('Picos das Nuvens (Cloud Peaks)'), 'Picos das Nuvens')
        self.assertEqual(short_name("Fortaleza de'Arnise"), "Fortaleza de'Arnise")


@unittest.skipIf(lupa is None, 'lupa not installed')
class ScreenModuleTests(unittest.TestCase):
    def setUp(self):
        pack = load_partition(1369)
        view = build_world_view(json.loads(MANIFEST.read_text(encoding='utf-8')), pack, amn_partial())
        ids = [r['id'] for r in view['regions']] + [p['id'] for p in view['places']]
        names = {i: short_name(pack.entries[i].title) for i in ids}
        self.lua = lupa.LuaRuntime()
        self.lua.execute(ENGINE)
        self.lua.execute(MODULE.read_text(encoding='utf-8'))
        self.lua.execute('menus = {}\n'
                         'Infinity_PushMenu = function(n) table.insert(menus, n) end\n'
                         'Infinity_PopMenu = function(n) for i = #menus, 1, -1 do '
                         'if menus[i] == n then table.remove(menus, i) end end end')
        self.lua.globals().files['INFAIMUN'] = render_data(view, names)
        self.g = self.lua.globals()

    def menus(self):
        return list(self.lua.eval('menus').values())

    def test_open_names_and_tips(self):
        self.g.INFAI_MUNDI_Open()
        self.assertEqual(self.menus(), ['INFAI_MUNDI'])
        self.assertEqual(self.g.INFAI_MUNDI_Title(), 'Mapa-múndi de Faerûn, 1369 DR')
        self.assertEqual(self.g.INFAI_MUNDI_ButtonText(), 'Mapa-múndi 1369 DR')
        self.assertEqual(self.g.INFAI_MUNDI_Name('place:arnise-hold'), "Fortaleza de'Arnise")
        self.assertEqual(self.g.INFAI_MUNDI_Tip('region:amn'), 'Região desenvolvida: abre o mapa da região')
        self.assertEqual(self.g.INFAI_MUNDI_Tip('region:cormyr'), 'Região ainda não desenvolvida')
        self.assertEqual(self.g.INFAI_MUNDI_Name('region:nao-existe'), '')

    def test_a_grey_region_refuses_and_a_coloured_one_goes_back(self):
        self.g.INFAI_MUNDI_Open()
        self.g.INFAI_MUNDI_Click('region:cormyr')
        self.assertEqual(self.menus(), ['INFAI_MUNDI'])
        self.assertEqual(self.g.INFAI_MUNDI_Message, 'Cormyr: região ainda não desenvolvida.')
        self.g.INFAI_MUNDI_Click('region:amn')
        self.assertEqual(self.menus(), [])                  # back to the region map

    def test_the_region_map_is_named_as_such(self):
        # 2026-12-02 in the game: the game reads its own title once, so ours is drawn over it
        self.assertEqual(self.g.INFAI_MUNDI_RegionTitle(), 'Mapa regional')
        self.assertEqual(self.g.INFAI_MUNDI_RegionButton(), 'Mapa regional')
        self.lua.execute('opened = {}\n'
                         'worldMapScreen = { StartWorldMap = function(self, n) '
                         'table.insert(opened, "start" .. n) end }\n'
                         'e = { SelectEngine = function(self, x) table.insert(opened, "select") end }')
        self.g.INFAI_MUNDI_OpenRegionMap()
        self.assertEqual(list(self.lua.eval('opened').values()), ['start0', 'select'])

    def test_nothing_opens_without_the_data_file(self):
        self.lua.execute('files["INFAIMUN"] = nil')
        self.g.INFAI_MUNDI_Open()
        self.assertEqual(self.menus(), [])
        self.assertEqual(self.g.INFAI_MUNDI_ButtonText(), '')

    def test_the_button_rides_on_the_games_region_map(self):
        self.lua.execute('''
          funcs = {}
          world_map = { reference_onOpen = { value = 0 }, reference_onClose = { value = 1 } }
          funcs[1] = function() table.insert(menus, "closed-by-game") end
          area_title = { reference_onOpen = { value = 0 }, reference_onClose = { value = 0 } }
          EEex_Menu_Find = function(name)
            if name == "WORLD_MAP" then return world_map end
            if name == "AREA_MAP_TITLE" then return area_title end
          end
          EEex_Menu_GetItemFunction = function(ref) return funcs[ref.value] end
          registry = 100
          EEex_Menu_SetItemFunction = function(ref, f)
            if ref.value == 0 then registry = registry + 1; ref.value = registry end
            funcs[ref.value] = f
          end''')
        self.g.INFAI_MUNDI_Hook()
        self.lua.execute('funcs[world_map.reference_onOpen.value]()')
        self.assertEqual(self.menus(), ['INFAI_MUNDI_BOTAO'])
        self.g.INFAI_MUNDI_Open()
        self.lua.execute('funcs[world_map.reference_onClose.value]()')
        self.assertEqual(self.menus(), ['closed-by-game'])  # ours popped, the game's still ran
        self.lua.execute('funcs[area_title.reference_onOpen.value]()')
        self.assertEqual(self.menus(), ['closed-by-game', 'INFAI_MUNDI_AREA'])
        self.lua.execute('funcs[area_title.reference_onClose.value]()')
        self.assertEqual(self.menus(), ['closed-by-game'])


if __name__ == '__main__':
    unittest.main()

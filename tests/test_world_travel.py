# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P6.3 (ADR-0157): routes between regions, and the travel inside the game module."""
import copy
import json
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
from infinity_ai.geography.routes import RouteError, check_routes, offered_routes  # noqa: E402
from infinity_ai.geography.world_map import build_world_view  # noqa: E402
from infinity_ai.geography.world_map_screen import render_data, short_name  # noqa: E402
from test_actions import ENGINE, MODULE  # noqa: E402

GEO = ROOT / 'knowledge' / 'geography' / '1369-DR'
ROUTES = json.loads((GEO / 'rotas.v1.json').read_text(encoding='utf-8'))
MANIFEST = json.loads((GEO / 'mapa-mundi.v1.json').read_text(encoding='utf-8'))

AMN = {'AR0020': 'subarea:athkatla-gates-exterior', 'AR2000': 'subarea:trademeet-exterior',
       'AR1100': 'subarea:umar-hills-exterior'}


def state(tethyr=True, coast=False):
    subs = [{'subarea_id': s, 'resref': r, 'locality_id': 'region:athkatla' if r == 'AR0020'
             else 'region:trademeet' if r == 'AR2000' else 'region:umar-hills',
             'atlas_status': 'ACTIVE'} for r, s in AMN.items()]
    locs = [{'locality_id': 'region:athkatla', 'region_id': 'region:amn', 'atlas_status': 'ACTIVE'},
            {'locality_id': 'region:trademeet', 'region_id': 'region:amn', 'atlas_status': 'ACTIVE'},
            {'locality_id': 'region:umar-hills', 'region_id': 'region:amn', 'atlas_status': 'ACTIVE'}]
    subs.append({'subarea_id': 'subarea:marching-mountains-exterior', 'resref': 'AR5200',
                 'locality_id': 'region:marching-mountains',
                 'atlas_status': 'ACTIVE' if tethyr else 'PLANNED'})
    locs.append({'locality_id': 'region:marching-mountains', 'region_id': 'region:tethyr',
                 'atlas_status': 'ACTIVE' if tethyr else 'PLANNED'})
    if coast:   # P5.1: Beregost (BG3300), on the EET's shared region map
        subs.append({'subarea_id': 'subarea:beregost-exterior', 'resref': 'BG3300',
                     'locality_id': 'region:beregost', 'atlas_status': 'ACTIVE'})
        locs.append({'locality_id': 'region:beregost', 'region_id': 'region:sword-coast',
                     'atlas_status': 'ACTIVE'})
    st = {'schema': 'infinity-ai.atlas-state.v2', 'subareas': subs, 'localities': locs}
    st['state_revision'] = _digest(st)
    return st


class RouteTests(unittest.TestCase):
    def test_the_shipped_routes_are_valid_and_go_both_ways(self):
        self.assertEqual(check_routes(ROUTES), [])
        pairs = {(r['from_region'], r['to_region']) for r in ROUTES['routes']}
        self.assertEqual(pairs, {('region:amn', 'region:tethyr'), ('region:tethyr', 'region:amn')})
        for r in ROUTES['routes']:
            self.assertEqual(r['via'], 'AR3000')                 # Watcher's Keep, on both maps
            self.assertEqual({e['source_id'] for e in r['evidence']}, {'game-data-local'})

    def test_the_schema_accepts_the_shipped_routes(self):
        try:
            from jsonschema import Draft202012Validator
        except ImportError:                                   # pragma: no cover
            self.skipTest('jsonschema not installed')
        schema = json.loads((ROOT / 'src/infinity_ai/geography/schemas/world-routes.v1.schema.json')
                            .read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
        self.assertEqual(list(Draft202012Validator(schema).iter_errors(ROUTES)), [])

    def test_duration_needs_a_source_and_a_way_back(self):
        bad = copy.deepcopy(ROUTES)
        bad['routes'][0]['evidence'] = []
        self.assertIn('route:amn-tethyr: evidence', check_routes(bad))
        one_way = copy.deepcopy(ROUTES)
        one_way['routes'] = one_way['routes'][:1]
        self.assertTrue(any('no way back' in p for p in check_routes(one_way)))
        with self.assertRaises(RouteError):
            offered_routes(bad, [], state())

    def test_offered_only_to_a_homologated_arrival_from_homologated_departures(self):
        pack = load_partition(1369)
        view = build_world_view(MANIFEST, pack, state(), ROUTES)
        by_id = {r['id']: r for r in view['routes']}
        go = by_id['route:amn-tethyr']
        self.assertEqual(go['worldmap'], 'WORLDM25')
        self.assertEqual(go['arrival'], {'resref': 'AR5200', 'x': 1312, 'y': 1875, 'facing': 8})
        self.assertEqual(go['departures'], {'AR0020': 48, 'AR1100': 52, 'AR2000': 48})   # 20/24 + 28
        self.assertEqual(by_id['route:tethyr-amn']['departures'], {'AR5200': 48})        # 28 + 20
        grey = build_world_view(MANIFEST, pack, state(tethyr=False), ROUTES)
        self.assertEqual(grey['routes'], [])            # Tethyr grey: no route either way
        self.assertEqual(build_world_view(MANIFEST, pack, None, ROUTES)['routes'], [])

    def test_the_screen_data_carries_region_maps_and_routes(self):
        pack = load_partition(1369)
        view = build_world_view(MANIFEST, pack, state(), ROUTES)
        ids = [r['id'] for r in view['regions']] + [p['id'] for p in view['places']]
        data = render_data(view, {i: short_name(pack.entries[i].title) for i in ids})
        self.assertIn('worldmap = "WORLDMAP"', data)
        self.assertIn('worldmap = "WORLDM25"', data)
        self.assertIn('["region:amn"] = {', data)
        self.assertIn('area = "AR5200", via = "AR3000", hours_from_via = 28', data)
        bad = copy.deepcopy(view)
        bad['routes'][0]['arrival']['resref'] = 'AR5200") os.exit("'
        with self.assertRaises(ValueError):
            render_data(bad, {i: short_name(pack.entries[i].title) for i in ids})


TRAVEL_ENGINE = """
current_wm = "WORLDMAP"
pending_wm = nil
-- region maps: resref, position on the map, flags (4 = reachable: the game only selects those)
maps = { WORLDMAP = { { r = "AR0020", x = 10, y = 10, f = 15 }, { r = "AR2000", x = 50, y = 60, f = 15 },
                      { r = "AR1100", x = 70, y = 20, f = 15 }, { r = "AR3000", x = 30, y = 90, f = 15 } },
         WORLDM25 = { { r = "AR4000", x = 5, y = 5, f = 7 }, { r = "AR3000", x = 61, y = 69, f = 7 },
                      { r = "AR5200", x = 605, y = 66, f = 0 } } }
local function entry(r) for i, a in ipairs(maps[current_wm]) do if a.r == r then return i, a end end end
flags = {}
screen = { m_ptMapView = { x = -162, y = -36 }, m_nSelectedArea = 4294967295 }
EngineGlobals.g_pBaldurChitin = { m_pEngineWorldMap = screen }
EEex_EngineGlobal_CBaldurChitin = { m_pObjectGame = {
  m_cWorldMap = { m_cResRef = { get = function() return current_wm end },
                  m_ppAreas = "areas", m_pData = { } } } }
setmetatable(EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_cWorldMap.m_pData,
             { __index = function(_, k) if k == "m_nAreas" then return #maps[current_wm] end end })
CWorldMapArea = { sizeof = 1 }
EEex_UDToPtr = function(x) return x end
EEex_ReadPtr = function() return 0 end
EEex_PtrToUD = function(i) local a = maps[current_wm][i + 1]
  return { m_resCurrentArea = { get = function() return a.r end }, m_mapLocationX = a.x,
           m_mapLocationY = a.y } end
map_open, travel_visible = true, true
Infinity_IsMenuOnStack = function(n) return n == "WORLD_MAP" and map_open end
function open_map()                       -- the player opens the region map; a SetWorldmap applies now
  map_open = true
  if pending_wm then current_wm = pending_wm; pending_wm = nil end
end
traveled = {}
worldMapScreen = {
  IsTravelButtonVisible = function() return travel_visible end,
  OnMapMouseDown = function(self, x, y)
    for i, a in ipairs(maps[current_wm]) do
      if a.x - screen.m_ptMapView.x == x and a.y - screen.m_ptMapView.y == y and
         (((a.f | (flags[string.upper(a.r)] or 0)) & 4) == 4) and travel_visible then
        screen.m_nSelectedArea = i - 1; return end
    end
    screen.m_nSelectedArea = 4294967295
  end,
  TravelToSelected = function(self)       -- the game's own travel: everyone goes, the map closes
    local a = maps[current_wm][screen.m_nSelectedArea + 1]
    table.insert(traveled, a.r)
    area = place(a.r); leader.m_pArea = area; member2.m_pArea = area; map_open = false
  end }
displayed = {}
Infinity_DisplayString = function(s) table.insert(displayed, s) end
function place(resref) return { m_resref = { get = function() return resref end }, sprites = {} } end
member2 = { m_scriptName = { get = function() return "Minsc" end }, m_pos = { x = 1, y = 1 },
            m_baseStats = { m_generalState = 0 }, m_typeAI = { m_EnemyAlly = 2 } }
area = place("AR2000"); leader.m_pArea = area; member2.m_pArea = area
EEex_Sprite_GetInPortrait = function(i) if i == 0 then return leader elseif i == 1 then return member2 end end
local base_exec = EEex_Action_ExecuteResponseStringOnAIBaseInstantly
EEex_Action_ExecuteResponseStringOnAIBaseInstantly = function(s, target)
  local wm = string.match(s, '^SetWorldmap%("([^"]+)"%)$')
  if wm then pending_wm = wm end
  local fa, fb = string.match(s, '^AddWorldmapAreaFlag%("([^"]+)",(%d+)%)$')
  if fa then flags[fa] = (flags[fa] or 0) | tonumber(fb) end
  return base_exec(s, target)
end
"""


@unittest.skipIf(lupa is None, 'lupa not installed')
class TravelModuleTests(unittest.TestCase):
    def setUp(self):
        pack = load_partition(1369)
        view = build_world_view(MANIFEST, pack, state(), ROUTES)
        ids = [r['id'] for r in view['regions']] + [p['id'] for p in view['places']]
        self.lua = lupa.LuaRuntime()
        self.lua.execute(ENGINE)
        self.lua.execute(MODULE.read_text(encoding='utf-8'))
        self.lua.execute('menus = {}\n'
                         'Infinity_PushMenu = function(n) table.insert(menus, n) end\n'
                         'Infinity_PopMenu = function(n) for i = #menus, 1, -1 do '
                         'if menus[i] == n then table.remove(menus, i) end end end')
        self.lua.execute(TRAVEL_ENGINE)
        self.g = self.lua.globals()
        self.g.files['INFAIMUN'] = render_data(view, {i: short_name(pack.entries[i].title) for i in ids})
        self.g.INFAI_MUNDI_Open()

    def tick(self, ms=600):
        self.g.clock = self.g.clock + ms
        self.g.INFAI_ACT_Tick()

    def queued(self):
        return list(self.g.queued.values())

    def test_two_native_legs_through_the_junction(self):
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.assertIn('Viajar para Tethyr: 48 horas', self.g.INFAI_MUNDI_Message)
        self.assertEqual(list(self.g.traveled.values()), [])   # nothing before the second click
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.assertEqual(list(self.g.traveled.values()), ['AR3000'])   # the game travels to the junction
        self.tick()
        self.assertEqual(self.queued(), [])                    # waits for the arrival to settle
        self.tick(3000)
        self.assertEqual(self.queued(), ['SetWorldmap("WORLDM25")'])
        self.assertIn('pela borda da área para seguir até Tethyr', list(self.g.displayed.values())[-1])
        self.tick()
        self.assertIsNone(self.g.flags['AR5200'])             # waits for the map opened from an edge
        self.g.open_map()
        self.tick()
        self.assertEqual(self.g.flags['AR5200'], 7)           # only the arrival lit, 1|2|4
        self.assertEqual(len(list(self.g.flags.keys())), 1)
        self.assertEqual(self.g.screen.m_nSelectedArea, 2)    # selected; the player clicks Viajar
        self.assertIn('clique em Viajar', list(self.g.displayed.values())[-1])
        self.assertIsNone(self.g.INFAI_MUNDI_Travel)
        for s in self.queued():
            self.assertNotIn('LeaveAreaLUA', s)
            self.assertNotIn('AdvanceTime', s)

    def test_from_the_junction_only_the_second_leg(self):
        self.g.area = self.g.place('AR3000')
        self.g.leader.m_pArea = self.g.area
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.assertIn('28 horas', self.g.INFAI_MUNDI_Message)
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.assertEqual(list(self.g.traveled.values()), [])
        self.tick()
        self.tick(3000)
        self.assertEqual(self.queued(), ['SetWorldmap("WORLDM25")'])

    def test_refusals(self):
        self.g.travel_visible = False                     # opened by the button: look only
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.assertIn('pela borda de uma área', self.g.INFAI_MUNDI_Message)
        self.g.travel_visible = True
        self.g.INFAI_MUNDI_Click('region:cormyr')         # grey
        self.assertIn('ainda não desenvolvida', self.g.INFAI_MUNDI_Message)
        self.g.area = self.g.place('AR0406')
        self.g.leader.m_pArea = self.g.area               # inside the Copper Coronet: no departure
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.assertIn('Daqui não se parte', self.g.INFAI_MUNDI_Message)
        self.assertEqual(list(self.g.traveled.values()), [])

    def test_junction_out_of_reach_refused(self):
        self.lua.execute('maps.WORLDMAP[4].f = 3')        # Watcher's Keep not yet reachable here
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.g.INFAI_MUNDI_Click('region:tethyr')
        self.assertEqual(list(self.g.traveled.values()), [])
        self.assertIn('não leva à passagem', list(self.g.displayed.values())[-1])
        self.assertIsNone(self.g.INFAI_MUNDI_Travel)
        self.assertEqual(self.queued(), [])

    def test_lowercase_names_in_the_eet_region_map(self):
        # P5.1d: the EET WORLDMAP stores its area names in lowercase; the arrival must still be
        # found and selected (in the lab the arrival in Trademeet was "not marked" before the fix)
        self.lua.execute('for _, a in ipairs(maps.WORLDMAP) do a.r = string.lower(a.r) end\n'
                         'current_wm = "WORLDM25"\n'
                         'area = place("ar5200"); leader.m_pArea = area; member2.m_pArea = area')
        self.g.INFAI_MUNDI_Click('region:amn')
        self.assertIn('48 horas', self.g.INFAI_MUNDI_Message)
        self.g.INFAI_MUNDI_Click('region:amn')
        self.assertEqual(list(self.g.traveled.values()), ['AR3000'])
        self.tick()
        self.tick(3000)
        self.assertEqual(self.queued(), ['SetWorldmap("WORLDMAP")'])
        self.g.open_map()
        self.tick()
        self.assertEqual(self.g.screen.m_nSelectedArea, 1)    # ar2000, Trademeet, selected
        self.assertIn('clique em Viajar', list(self.g.displayed.values())[-1])
        self.assertIsNone(self.g.INFAI_MUNDI_Travel)

    def test_shared_region_map_leaves_travel_to_the_game(self):
        # P5.1 D1: with EET, the Sword Coast and Amn share one region map; the module tells the
        # region by the party's area, and a click on the other region just goes back to the map
        pack = load_partition(1369)
        view = build_world_view(MANIFEST, pack, state(coast=True), ROUTES)
        coast = {r['id']: r for r in view['regions']}['region:sword-coast']
        self.assertEqual((coast['coloured'], coast['areas']), (True, ['BG3300']))
        ids = [r['id'] for r in view['regions']] + [p['id'] for p in view['places']]
        self.g.files['INFAIMUN'] = render_data(view, {i: short_name(pack.entries[i].title) for i in ids})
        self.g.INFAI_MUNDI_Open()
        self.g.area = self.g.place('BG3300')
        self.g.leader.m_pArea = self.g.area
        self.g.INFAI_MUNDI_Click('region:amn')
        self.assertEqual(list(self.g.menus.values()), [])
        self.assertEqual(list(self.g.traveled.values()), [])
        self.assertEqual(self.queued(), [])

    def test_the_current_region_goes_back_to_its_map(self):
        self.g.INFAI_MUNDI_Click('region:amn')
        self.assertEqual(list(self.g.menus.values()), [])
        self.assertEqual(list(self.g.traveled.values()), [])


@unittest.skipIf(lupa is None, 'lupa not installed')
class MenuLoadingTests(unittest.TestCase):
    """Lab 2026-12-04: a menu file that is not there brings the engine down (0xC0000409), and the
    pcall does not catch it; the module only loads the menus that exist."""

    def run_module(self, present):
        lua = lupa.LuaRuntime()
        lua.execute(ENGINE)
        lua.execute('listeners = {}; loaded = {}; present = {}\n'
                    'EEex_Menu_AddMainFileLoadedListener = function(f) table.insert(listeners, f) end\n'
                    'EEex_Menu_LoadFile = function(n) table.insert(loaded, n) end\n'
                    'EEex_Resource_Fetch = function(n, ext) if ext == "MENU" and present[n] then return {} end end')
        for name in present:
            lua.execute(f'present["{name}"] = true')
        lua.execute(MODULE.read_text(encoding='utf-8'))
        lua.execute('for _, f in ipairs(listeners) do f() end')
        return list(lua.globals().loaded.values())

    def test_missing_world_map_menu_is_not_loaded(self):
        self.assertEqual(self.run_module(['INFAIAM']), ['INFAIAM'])
        self.assertEqual(self.run_module(['INFAIAM', 'INFAIMUN']), ['INFAIAM', 'INFAIMUN'])
        self.assertEqual(self.run_module([]), [])


if __name__ == '__main__':
    unittest.main()

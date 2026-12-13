# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 2 and ADR-0159: the save's world map migration, the labels in the TLK, the
module's state file, and the module writing the map's state in memory (fake engine, Lua)."""
import json
import struct
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import lupa
except ImportError:          # pragma: no cover - the CI installs it (requirements-test.txt)
    lupa = None

from infinity_ai.gamedata.formats import (  # noqa: E402
    GameDataError, parse_wmp, patch_wmp_area_flags, wmp_area_flags_offsets,
)
from infinity_ai.gamedata.sav import (  # noqa: E402
    SavError, SavEntry, build_sav, find_entry, parse_sav, replace_entry,
)
from infinity_ai.gamedata.tlk import TlkError, append_strings, replace_string, strings  # noqa: E402
from infinity_ai.geography.save_migration import (  # noqa: E402
    MigrationError, map_fingerprint, migrate_sav, plan_migration,
)
from infinity_ai.geography.world_state import (  # noqa: E402
    label_texts, render_state, state_areas, unknown_label,
)
from test_actions import ENGINE, MODULE  # noqa: E402


def wmp(areas, captions=None):
    """One map; areas are (resref, flags, x, y); captions: resref -> caption strref."""
    captions = captions or {}
    m = bytearray(0xB8)
    struct.pack_into('<2I', m, 0x20, len(areas), 16 + 0xB8)
    out = b''
    for resref, flags, x, y in areas:
        a = bytearray(0xF0)
        a[0:8] = resref.encode('latin-1').ljust(8, b'\0')
        struct.pack_into('<3I', a, 0x30, flags, 0, x)
        struct.pack_into('<I', a, 0x3C, y)
        struct.pack_into('<2I', a, 0x40, captions.get(resref, 0xFFFFFFFF), 0xFFFFFFFF)
        out += bytes(a)
    return b'WMAPV1.0' + struct.pack('<2I', 1, 16) + bytes(m) + out


def sav(files):
    out = b'SAV V1.0'
    for name, data in files:
        raw = zlib.compress(data)
        n = name.encode('latin-1') + b'\0'
        out += struct.pack('<I', len(n)) + n + struct.pack('<II', len(data), len(raw)) + raw
    return out


def tlk(texts):
    entries, blob = b'', b''
    for s in texts:
        raw = s.encode('utf-8')
        entries += struct.pack('<H8sIIII', 1, b'', 0, 0, len(blob), len(raw))
        blob += raw
    return b'TLK V1  ' + struct.pack('<HII', 0, len(texts), 18 + 26 * len(texts)) + entries + blob


OLD = [('ar0020', 0x1 | 0x4 | 0x8, 946, 1838), ('AR0700', 0x1, 10, 10), ('AR9999', 0x1, 5, 5)]
NEW = [('AR0020', 0x10 | 0x2, 1820, 2975), ('AR0700', 0, 30, 40), ('AR2500', 0, 50, 60),
       ('AR1600', 0, 70, 80), ('NW1000', 0x4, 90, 95)]


class FormatTests(unittest.TestCase):
    def test_sav_round_trip_and_replace(self):
        data = sav([('WORLDMAP.wmp', wmp(OLD)), ('AR0020.are', b'x' * 50)])
        entries = parse_sav(data)
        self.assertEqual([e.name for e in entries], ['WORLDMAP.wmp', 'AR0020.are'])
        self.assertEqual(build_sav(entries), data)
        self.assertEqual(find_entry(entries, 'worldmap.WMP'), 0)
        changed = parse_sav(build_sav(replace_entry(entries, 'WORLDMAP.WMP', b'new')))
        self.assertEqual((changed[0].data, changed[1].data), (b'new', b'x' * 50))
        with self.assertRaises(SavError):
            parse_sav(b'SAV V1.0' + struct.pack('<I', 3) + b'AB\0' + struct.pack('<II', 9, 99))
        with self.assertRaises(SavError):
            parse_sav(b'NOT A SAV')
        with self.assertRaises(SavError):
            replace_entry(entries, 'NOPE.wmp', b'')
        self.assertIsInstance(SavEntry('A', b''), SavEntry)

    def test_wmp_flags_patch_keeps_every_other_byte(self):
        data = wmp(NEW)
        offsets = wmp_area_flags_offsets(data)
        self.assertEqual(sorted(offsets), ['AR0020', 'AR0700', 'AR1600', 'AR2500', 'NW1000'])
        out = patch_wmp_area_flags(data, {'ar0700': 0x7})
        self.assertEqual(len(out), len(data))
        self.assertEqual(parse_wmp(out)[0].areas[1].flags, 0x7)
        diff = [i for i in range(len(data)) if data[i] != out[i]]
        self.assertEqual(diff, [offsets['AR0700']])
        with self.assertRaises(GameDataError):
            patch_wmp_area_flags(data, {'AR0001': 1})

    def test_tlk_replace_keeps_the_rest(self):
        data = tlk(['Unreachable', 'Hours:', 'Beregost'])
        out = replace_string(data, 0, 'Inacessível')
        self.assertEqual(strings(out), ['Inacessível', 'Hours:', 'Beregost'])
        self.assertEqual(out[:len(data)][18 + 26:], data[18 + 26:])      # other entries and texts
        self.assertEqual(replace_string(out, 0, 'Inacessível'), out)     # twice changes nothing
        out2, refs = append_strings(out, ['Beregost', unknown_label('Beregost')])
        self.assertEqual(refs, {'Beregost': 2, 'Beregost (Desconhecida)': 3})
        self.assertEqual(strings(replace_string(out2, 1, 'Horas:'))[1:], ['Horas:', 'Beregost',
                                                                           'Beregost (Desconhecida)'])
        with self.assertRaises(TlkError):
            replace_string(data, 9, 'x')


class MigrationTests(unittest.TestCase):
    def test_plan_keeps_the_save_state_bits_on_the_build_map(self):
        plan = plan_migration(wmp(OLD), wmp(NEW))
        self.assertEqual((plan['old_areas'], plan['new_areas'], plan['matched']), (3, 5, 2))
        self.assertEqual(plan['flags'], {'AR0020': 0x10 | 0x1 | 0x4 | 0x8, 'AR0700': 0x1})
        self.assertEqual(plan['only_old'], ['AR9999'])
        self.assertEqual(plan['only_new'], ['AR1600', 'AR2500', 'NW1000'])
        self.assertFalse(plan['same_map'])

    def test_migrated_save_has_the_build_map_and_the_state(self):
        old = sav([('AR0020.are', b'area'), ('WORLDMAP.wmp', wmp(OLD))])
        out, plan = migrate_sav(old, wmp(NEW))
        entries = parse_sav(out)
        self.assertEqual(entries[0].data, b'area')
        new_map = entries[1].data
        self.assertEqual(map_fingerprint(new_map), map_fingerprint(wmp(NEW)))
        areas = {a.resref: a for a in parse_wmp(new_map)[0].areas}
        self.assertEqual((areas['AR0020'].flags, areas['AR0020'].x), (0x1D, 1820))
        self.assertEqual(areas['NW1000'].flags, 0x4)                       # only on the build map
        with self.assertRaises(MigrationError):                            # already migrated
            migrate_sav(out, wmp(NEW))
        with self.assertRaises(MigrationError):
            migrate_sav(sav([('AR0020.are', b'area')]), wmp(NEW))

    def test_from_the_base_map_only_the_campaign_changes_move(self):
        # base: the build's own map; the save is on it; the generated map closed AR2500 (bit 4)
        base = wmp([('AR0020', 0x1, 1, 1), ('AR2500', 0x5, 2, 2), ('BG2600', 0x1, 3, 3),
                    ('AR0700', 0x5, 4, 4)])
        save = wmp([('AR0020', 0x1 | 0x8, 1, 1), ('AR2500', 0x5, 2, 2), ('BG2600', 0x5, 3, 3),
                    ('AR0700', 0x1, 4, 4)])
        generated = wmp([('AR0700', 0x5, 4, 4), ('BG2600', 0x1, 3, 3), ('AR2500', 0x1, 2, 9),
                         ('AR0020', 0x1, 1, 1)])
        plan = plan_migration(save, generated, base_wmp=base)
        self.assertTrue(plan['delta_from_base'])
        self.assertEqual(plan['flags']['AR0020'], 0x9)      # visited in the campaign: kept
        self.assertEqual(plan['flags']['AR2500'], 0x1)      # reachable only by the build: closed
        self.assertEqual(plan['flags']['BG2600'], 0x5)      # opened by the campaign: stays open
        self.assertEqual(plan['flags']['AR0700'], 0x1)      # closed by the campaign: stays closed
        old = plan_migration(save, generated)               # without the base: a plain copy
        self.assertFalse(old['delta_from_base'])
        self.assertEqual(old['flags']['AR2500'], 0x5)
        other = plan_migration(wmp(OLD), generated, base_wmp=base)   # another map: a plain copy
        self.assertFalse(other['delta_from_base'])
        hide = plan_migration(save, generated, base_wmp=base, reset={'ar0020'})
        self.assertEqual(hide['flags']['AR0020'], 0x1)      # hidden under another: generated bits


CLASSES = {'build_fingerprint': 'sha256:' + '0' * 64, 'areas': [
    {'resref': 'AR0020', 'class': 'LOCALITY'}, {'resref': 'AR0700', 'class': 'LOCALITY'},
    {'resref': 'AR2500', 'class': 'QUEST_PLACE'}, {'resref': 'AR1600', 'class': 'SEA_CROSSING'},
    {'resref': 'NW1000', 'class': 'LOCALITY'}]}
LABELS = {'AR0020': {'known': 900, 'unknown': 901}, 'AR0700': {'known': 902, 'unknown': 903}}
CAPTIONS = {'AR2500': 950, 'AR1600': 960}
NO_LABEL = 4294967295


class StateFileTests(unittest.TestCase):
    def test_state_areas(self):
        areas = state_areas(CLASSES, LABELS)
        self.assertEqual(areas['AR0020'], {'add': 7, 'known': 900, 'unknown': 901})
        self.assertEqual(areas['NW1000'], {'add': 7})                      # no label: bits only
        self.assertEqual(areas['AR1600'], {'add': 1})
        self.assertNotIn('AR2500', areas)                                  # quest place, no caption
        areas = state_areas(CLASSES, LABELS, CAPTIONS)
        self.assertEqual(areas['AR2500'], {'label': 950})                  # its caption, no bits
        self.assertEqual(areas['AR1600'], {'add': 1, 'label': 960})

    def test_a_named_sea_crossing_has_the_two_labels_and_stays_closed(self):
        labels = {**LABELS, 'AR1600': {'known': 904, 'unknown': 905}}
        areas = state_areas(CLASSES, labels, CAPTIONS)
        self.assertEqual(areas['AR1600'], {'add': 1, 'known': 904, 'unknown': 905})   # no bit 4
        self.assertEqual(areas['AR2500'], {'label': 950})     # a quest place keeps its caption

    def test_a_closed_new_place_is_visible_with_its_two_labels(self):
        # CR-2026-050: a place of ours the campaign has not opened yet; no bit 4
        classes = {'areas': CLASSES['areas'] + [
            {'resref': 'IA0101', 'class': 'LOCALITY', 'name': 'Asbravn', 'closed': True},
            {'resref': 'IA0010', 'class': 'LOCALITY', 'name': 'Posto', 'closed': False}]}
        labels = {**LABELS, 'IA0101': {'known': 906, 'unknown': 907},
                  'IA0010': {'known': 908, 'unknown': 909}}
        areas = state_areas(classes, labels)
        self.assertEqual(areas['IA0101'], {'add': 1, 'known': 906, 'unknown': 907})
        self.assertEqual(areas['IA0010'], {'add': 7, 'known': 908, 'unknown': 909})

    def test_label_texts(self):
        self.assertEqual(label_texts('Beregost'), ('Beregost', 'Beregost (Desconhecida)'))
        self.assertEqual(label_texts(''), (' ', '(Desconhecida)'))      # left without a name

    def test_render_is_data_only_and_refuses_unsafe_values(self):
        text = render_state(CLASSES, parse_wmp(wmp(NEW, CAPTIONS))[0], LABELS, ['AR0700'])
        self.assertIn('count = 5,', text)
        self.assertIn('["AR2500"] = { label = 950 },', text)
        self.assertIn('["AR1600"] = { add = 1, label = 960 },', text)
        self.assertIn('"AR0020", 1820, 2975', text)
        self.assertIn('["AR0700"] = true,', text)
        self.assertNotIn('function', text)
        bad = json.loads(json.dumps(CLASSES))
        bad['areas'][0]['resref'] = 'AR0020") os.exit("'
        with self.assertRaises(ValueError):
            render_state(bad, parse_wmp(wmp(NEW))[0], LABELS)
        with self.assertRaises(ValueError):                                # quest place known
            render_state(CLASSES, parse_wmp(wmp(NEW, CAPTIONS))[0], LABELS, ['AR2500'])
        with self.assertRaises(ValueError):
            render_state(CLASSES, parse_wmp(wmp(NEW))[0], {'AR0020': {'known': 'x', 'unknown': 1}})
        with self.assertRaises(ValueError):                                # not on the map
            render_state(CLASSES, parse_wmp(wmp(NEW[:2]))[0], LABELS)
        gone = json.loads(json.dumps(CLASSES))                             # removed in slice 3a
        gone['areas'].append({'resref': 'PF0062', 'class': 'REMOVE'})
        on_map = NEW + [('PF0062', 0x4, 5, 5)]
        text = render_state(gone, parse_wmp(wmp(on_map, {**CAPTIONS, 'PF0062': 970}))[0], LABELS)
        self.assertIn('["PF0062"] = { label = 970 }', text)               # still on the map
        text = render_state(gone, parse_wmp(wmp(NEW, CAPTIONS))[0], LABELS)
        self.assertNotIn('PF0062', text)                                   # off the map: left out
        text = render_state(CLASSES, parse_wmp(wmp(NEW, CAPTIONS))[0], LABELS, hidden={'ar0700'})
        self.assertNotIn('["AR0700"]', text)                               # under another icon
        self.assertIn('"AR0700",', text)                                   # still in the map

    def test_a_first_version_names_the_versions_it_gives_way_to(self):
        world = parse_wmp(wmp(NEW, CAPTIONS))[0]
        text = render_state(CLASSES, world, LABELS, versions={'nw1000': ['ar2500']})
        self.assertIn('["NW1000"] = { add = 7, gives_way = { "AR2500" } },', text)
        for bad in ({'AR2500': ['NW1000']},             # the first is not a locality the module opens
                    {'NW1000': ['AR0700']},             # a later version the module opens itself
                    {'NW1000': ['PF9999']},             # not on the map
                    {'NW1000': []}):
            with self.assertRaises(ValueError):
                render_state(CLASSES, world, LABELS, versions=bad)


STATE_ENGINE = """
current_wm = "worldmap"
pending = {}
function make(list)
  local out = {}
  for _, a in ipairs(list) do
    out[#out + 1] = { m_resCurrentArea = { get = (function(r) return function() return r end end)(a[1]) },
                      m_mapLocationX = a[2], m_mapLocationY = a[3], m_dwFlags = a[4], m_strLabel = a[5] }
  end
  return out
end
EEex_EngineGlobal_CBaldurChitin = { m_pObjectGame = {
  m_cWorldMap = { m_cResRef = { get = function() return current_wm end },
                  m_ppAreas = "areas", m_pData = {} } } }
setmetatable(EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_cWorldMap.m_pData,
             { __index = function(_, k) if k == "m_nAreas" then return #world end end })
CWorldMapArea = { sizeof = 1 }
EEex_UDToPtr = function(x) return x end
EEex_ReadPtr = function() return 0 end
EEex_PtrToUD = function(i) return world[i + 1] end
screen = { m_nHighlightArea = 4294967295 }
EngineGlobals.g_pBaldurChitin = { m_pEngineWorldMap = screen }
map_open = false
Infinity_IsMenuOnStack = function(n) if n == "WORLD_MAP" and map_open then return 1 end end  -- not a boolean
function hover(i) map_open = i ~= nil; screen.m_nHighlightArea = i or 4294967295 end
displayed = {}
Infinity_DisplayString = function(s) table.insert(displayed, s) end
local base_exec = EEex_Action_ExecuteResponseStringOnAIBaseInstantly
EEex_Action_ExecuteResponseStringOnAIBaseInstantly = function(s, target)
  local fa, fb = string.match(s, '^AddWorldmapAreaFlag%("([^"]+)",(%d+)%)$')
  if fa then table.insert(pending, { fa, tonumber(fb) }) end
  return base_exec(s, target)
end
function flush()                         -- the game's actions show only in the next request
  for _, p in ipairs(pending) do
    for _, a in ipairs(world) do
      if string.upper(a.m_resCurrentArea.get()) == p[1] then a.m_dwFlags = a.m_dwFlags | p[2] end
    end
  end
  pending = {}
end
"""


@unittest.skipIf(lupa is None, 'lupa not installed')
class ModuleStateTests(unittest.TestCase):
    def setUp(self):
        self.lua = lupa.LuaRuntime()
        self.lua.execute(ENGINE)
        self.lua.execute(MODULE.read_text(encoding='utf-8'))
        self.lua.execute(STATE_ENGINE)
        self.g = self.lua.globals()
        self.g.files['INFAIWMS'] = render_state(CLASSES, parse_wmp(wmp(NEW, CAPTIONS))[0], LABELS,
                                                ['AR0700'])
        self.now = 10_000

    def world(self, areas):
        rows = ', '.join(f'{{ "{r.lower() if r == "AR0020" else r}", {x}, {y}, {f}, {lab} }}'
                         for r, f, x, y, lab in areas)
        self.lua.execute(f'world = make({{ {rows} }})')

    def step(self, ms=6000):
        self.lua.execute('flush()')
        self.now += ms
        self.g.INFAI_WMS_Tick(self.now)

    def area(self, i):
        a = self.g.world[i]
        return a.m_dwFlags, a.m_strLabel

    def printed(self):
        return [self.g.printed[i] for i in range(1, len(self.g.printed) + 1)]

    def queued(self):
        return [self.g.queued[i] for i in range(1, len(self.g.queued) + 1)]

    def build_map(self):
        self.world([(r, f, x, y, 5) for r, f, x, y in NEW])

    def labels(self):
        return [self.area(i)[1] for i in range(1, 6)]

    def hover(self, i=None):
        self.lua.execute(f'hover({"nil" if i is None else i})')
        self.g.INFAI_WMS_HoverTick()

    def test_applies_then_checks_then_writes_nothing_more(self):
        self.build_map()
        self.step()
        # the map is closed: every label it knows is lit; the locality without labels keeps its own
        self.assertEqual(self.labels(), [901, 902, 950, 960, 5])
        self.assertEqual(self.area(3)[0], 0)                # the quest place: no bits
        flags = sorted(q for q in self.queued() if q.startswith('AddWorldmapAreaFlag'))
        self.assertEqual(flags, sorted(
            ['AddWorldmapAreaFlag("AR0020",1)', 'AddWorldmapAreaFlag("AR0020",4)',
             'AddWorldmapAreaFlag("AR0700",1)', 'AddWorldmapAreaFlag("AR0700",2)',
             'AddWorldmapAreaFlag("AR0700",4)', 'AddWorldmapAreaFlag("AR1600",1)',
             'AddWorldmapAreaFlag("NW1000",1)', 'AddWorldmapAreaFlag("NW1000",2)']))
        self.step(1000)                                     # the next request: checked
        self.assertIn('INFAI-WMS ok | bits 8 | legendas 4', self.printed())
        self.assertEqual(self.area(3)[0], 0)                # the quest place: untouched
        self.assertEqual(self.area(4)[0], 1)                # the sea crossing: visible only
        before = len(self.queued())
        self.step()
        self.step()
        self.assertEqual(len(self.queued()), before)        # idempotent: nothing more to write

    def test_the_mod_s_later_version_keeps_the_first_closed(self):
        self.g.files['INFAIWMS'] = render_state(CLASSES, parse_wmp(wmp(NEW, CAPTIONS))[0], LABELS,
                                                ['AR0700'], versions={'NW1000': ['AR2500']})
        self.build_map()
        self.step()
        self.assertIn('AddWorldmapAreaFlag("NW1000",1)', self.queued())   # not revealed yet: opens
        self.step(1000)
        self.lua.execute('world[3].m_dwFlags = 5')                          # the mod reveals the later
        self.lua.execute('world[5].m_dwFlags = 0')                          # and hides the first
        before = len(self.queued())
        self.step()
        self.step()
        self.assertFalse(any('"NW1000"' in q for q in self.queued()[before:]))
        self.assertEqual(self.area(5)[0], 0)                                # stays as the mod left it
        self.assertEqual(self.area(3)[0], 5)                                # the later version: untouched

    def test_the_label_follows_the_cursor(self):
        self.build_map()
        self.step(); self.step(1000)
        self.hover(0)                                        # the map opens over an unknown locality
        self.assertEqual(self.labels(), [901, -1, -1, -1, 5])
        self.lua.execute('for _, a in ipairs(world) do if a.m_strLabel == -1 then a.m_strLabel = 4294967295 end end')
        self.hover(1)
        self.assertEqual(self.labels(), [-1, 902, NO_LABEL, NO_LABEL, 5])        # known locality
        self.hover(2)
        self.assertEqual(self.labels(), [-1, -1, 950, NO_LABEL, 5])              # quest place: caption
        self.hover(4)
        self.assertEqual(self.labels(), [-1, -1, -1, NO_LABEL, 5])               # nothing to show
        self.hover(3)
        before = len(self.queued())
        self.step()                                          # the check keeps the map as it is
        self.assertEqual(self.labels(), [-1, -1, -1, 960, 5])
        self.assertEqual(len(self.queued()), before)
        self.hover(None)                                     # the map closed: every label lit again
        self.assertEqual(self.labels(), [901, 902, 950, 960, 5])
        self.step()
        self.assertEqual(self.labels(), [901, 902, 950, 960, 5])
        self.assertEqual(self.area(3)[0], 0)                 # the quest place: still no bits

    def test_the_map_opens_with_no_area_under_the_cursor(self):
        self.build_map()
        self.step(); self.step(1000)
        self.lua.execute('map_open = true')
        self.g.INFAI_WMS_HoverTick()
        self.assertEqual(self.labels(), [-1, -1, -1, -1, 5])

    def test_a_visit_shows_the_name(self):
        self.build_map()
        self.step(); self.step(1000)
        self.lua.execute('world[1].m_dwFlags = world[1].m_dwFlags | 8')
        self.step()
        self.assertEqual(self.area(1)[1], 900)
        self.hover(0)
        self.assertEqual(self.area(1)[1], 900)

    def test_no_label_is_written_before_the_map_matches(self):
        self.world([(r, f, x, y, 5) for r, f, x, y in OLD])
        self.step()
        self.hover(0)
        self.assertEqual([self.area(i) for i in (1, 2, 3)], [(13, 5), (1, 5), (1, 5)])

    def test_a_load_with_another_map_stops_the_cursor(self):
        self.build_map()
        self.step(); self.step(1000)
        self.world([(r, f, x, y, 5) for r, f, x, y in OLD])  # loaded before the next check
        self.hover(0)
        self.assertEqual([self.area(i) for i in (1, 2, 3)], [(13, 5), (1, 5), (1, 5)])

    def test_an_old_map_is_never_written(self):
        self.world([(r, f, x, y, 5) for r, f, x, y in OLD])
        self.step(); self.step()
        self.assertEqual([q for q in self.queued() if 'Worldmap' in q], [])
        self.assertEqual([self.area(i) for i in (1, 2, 3)], [(13, 5), (1, 5), (1, 5)])
        warned = [p for p in self.printed() if p.startswith('INFAI-WMS mapa-antigo')]
        self.assertEqual(len(warned), 1)                    # once per load
        self.assertEqual(len(self.g.displayed), 1)
        self.assertIn('migre o save', self.g.displayed[1])

    def test_a_moved_area_counts_as_another_map(self):
        rows = [(r, f, x, y, 5) for r, f, x, y in NEW]
        rows[2] = ('AR2500', 0, 51, 60, 5)
        self.world(rows)
        self.step()
        self.assertEqual([q for q in self.queued() if 'Worldmap' in q], [])

    def test_another_active_map_is_left_alone(self):
        self.build_map()
        self.g.current_wm = 'WORLDM25'
        self.step()
        self.assertEqual(self.queued(), [])
        self.assertEqual(self.printed()[-1:], ['INFAI-ACT-DEBUG modulo carregado'])


if __name__ == '__main__':
    unittest.main()

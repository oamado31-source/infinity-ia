# SPDX-License-Identifier: Apache-2.0
"""ADR-0136 (gate P3): the minimal gateway and the EEex action module (simulated engine)."""
import dataclasses
import json
import re
import sys
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.actions.gateway import (  # noqa: E402
    ACT_SCHEMA, CALL, DESPAWN, ESCAPE, PLACEHOLDER_ACT, SPAWN, TEMPLATES_SCHEMA, ActionError,
    ActionReceipt,
    SET_HOSTILE, call_request, confirmed, count_request, despawn_request, escape_request,
    hostile_request, load_templates, make_template, owned_creatures, render_arrival_plan,
    parse_receipt,
    record_requested, record_result, render_request, run_request, spawn_request, templates_path,
    where_request, attack_request, party_where_request, notice_request, set_var_request,
    vars_request, journal_request, render_fight_plan, write_request, cast_request,
)
from infinity_ai.bridge.manifest import modpack_hash  # noqa: E402
from infinity_ai.state.store import ROOT_BRANCH, CampaignStore  # noqa: E402
from test_eeex_probe import FORBIDDEN, strip_lua  # noqa: E402

try:
    import lupa  # type: ignore
except ImportError:
    lupa = None

MODULE = ROOT / 'tools' / 'eeex-probe' / 'M_INFAIA.lua'
MENU = ROOT / 'tools' / 'eeex-probe' / 'INFAIAM.menu'
TEMPLATES = {'IAP3TEST': 'INFAI_P3TEST', 'IATESTE': 'INFAI_TESTE'}
ALLOWED = frozenset({
    'EEex_Resource_Fetch', 'Infinity_DoFile', 'Infinity_GetClockTicks', 'EEex_Area_GetVisible',
    'EEex_Sprite_GetInPortrait', 'EEex_Area_GetAllOfTypeStringInRange',
    'EEex_Action_ExecuteResponseStringOnAIBaseInstantly',  # the game's own INSTANT.IDS actions only
    'EEex_Action_QueueResponseStringOnAIBase',             # EscapeArea() only, it walks (ADR-0144)
    'EEex_Sprite_DisplayTextRef',                          # a line over a head, CALL (ADR-0144)
    'EEex_UDEqual',                                        # is the leader in the area (ADR-0145)
    'EEex_Menu_AddMainFileLoadedListener', 'EEex_Menu_LoadFile', 'Infinity_PushMenu',
    'EEex_GameState_AddInitializedListener', 'EEex_Menu_AddAfterMainFileReloadedListener',
    'EEex_EngineGlobal_CBaldurChitin', 'EEex_Sprite_GetActiveStats',  # read the gold and XP (ADR-0148)
    'Infinity_DisplayString',                              # a quest's failure line, NOTICE (ADR-0152)
    'EEex_Variable_Find',                                  # our quest variables, VARS (ADR-0153)
    # SPEC-015 P4.3r (ADR-0156): the world map screen and its button over the game's region map
    'Infinity_PopMenu', 'EEex_Menu_Find', 'EEex_Menu_GetItemFunction', 'EEex_Menu_SetItemFunction',
    # SPEC-015 P6.3 (ADR-0157): read the active region map's areas (is the arrival on it?)
    'EEex_ReadPtr', 'EEex_UDToPtr', 'EEex_PtrToUD',
    'Infinity_IsMenuOnStack',      # is the region map open (from an area's edge: travel mode)
})


class GatewayTests(unittest.TestCase):
    def test_spawn_only_our_creature_files(self):
        req = spawn_request('iap3test', 'ar0406', templates=TEMPLATES, action_id='abcdef0123')
        self.assertEqual((req.op, req.cre, req.area, req.name, req.x, req.y),
                         (SPAWN, 'IAP3TEST', 'AR0406', 'INFAI_P3TEST', -1, -1))
        for kwargs, code in ((dict(cre='DPMALE'), 'NOT_OUR_TEMPLATE'),
                             (dict(cre='IANOPE'), 'UNKNOWN_TEMPLATE'), (dict(cre='a b'), 'BAD_CRE'),
                             (dict(area='AR 0406'), 'BAD_AREA'), (dict(x=10), 'BAD_POINT'),
                             (dict(x=10, y=99999), 'BAD_POINT'), (dict(facing=16), 'BAD_FACING'),
                             (dict(action_id='X'), 'BAD_ACTION_ID')):
            args = dict(cre='IAP3TEST', area='AR0406', templates=TEMPLATES)
            args.update(kwargs)
            with self.assertRaises(ActionError) as ctx:
                spawn_request(args.pop('cre'), args.pop('area'), **args)
            self.assertEqual(ctx.exception.code, code, kwargs)

    def test_despawn_only_our_creatures(self):
        owned = {'INFAI_P3TEST'}
        req = despawn_request('infai_p3test', 'AR0406', owned=owned, action_id='0123456789')
        self.assertEqual((req.op, req.name), (DESPAWN, 'INFAI_P3TEST'))
        with self.assertRaises(ActionError) as ctx:
            despawn_request('Bernard', 'AR0406', owned=owned)
        self.assertEqual(ctx.exception.code, 'NOT_OURS')
        with self.assertRaises(ActionError) as ctx:
            despawn_request('INFAI_OUTRA', 'AR0406', owned=owned)
        self.assertEqual(ctx.exception.code, 'NOT_OWNED')

    def test_request_file_has_literals_only(self):
        req = spawn_request('IAP3TEST', 'AR0406', x=100, y=200, facing=3, templates=TEMPLATES,
                            action_id='abcdef0123')
        self.assertEqual(render_request(req), (
            'INFAI_ACT_Request = {action_id = "abcdef0123", op = "SPAWN_CREATURE", '
            'area = "AR0406", name = "INFAI_P3TEST", cre = "IAP3TEST", x = 100, y = 200, '
            'facing = 3, count = 1, strref = -1, to_x = -1, to_y = -1, gold = 0, xp = 0, target = ""}\n'))
        bad = req.__class__('abcdef0123', SPAWN, 'AR0406', 'INFAI_P3TEST',
                            'X")DestroySelf(', 0, 0, 0)
        with self.assertRaises(ActionError):
            render_request(bad)
        self.assertIn('action_id = ""', PLACEHOLDER_ACT)

    def test_our_creature_file_carries_our_name_and_the_registry_is_local(self):
        source = bytearray(0x2D4)
        source[:8] = b'CRE V1.0'
        source[0x280:0x286] = b'DPMALE'
        made = make_template(bytes(source), 'INFAI_P3TEST')
        self.assertEqual(made[0x280:0x2A0], b'INFAI_P3TEST'.ljust(32, b'\0'))
        self.assertEqual(made[:0x280], bytes(source[:0x280]))
        with self.assertRaises(ActionError):
            make_template(bytes(source), 'Bernard')
        with self.assertRaises(ActionError):
            make_template(b'BAM V1  ', 'INFAI_P3TEST')
        corpse = bytearray(source)
        corpse[0x20:0x24] = (0x800).to_bytes(4, 'little')      # STATE_DEAD (lab: DPMALE)
        with self.assertRaises(ActionError) as ctx:
            make_template(bytes(corpse), 'INFAI_P3TEST')
        self.assertEqual(ctx.exception.code, 'DEAD_SOURCE_CRE')
        with tempfile.TemporaryDirectory() as tmp:
            build = 'sha256:' + 'ab' * 32
            path = templates_path(build, Path(tmp))
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'schema': TEMPLATES_SCHEMA, 'build_fingerprint': build,
                                        'templates': [{'resref': 'IAP3TEST',
                                                       'script_name': 'INFAI_P3TEST'},
                                                      {'resref': 'DPMALE',
                                                       'script_name': 'INFAI_X'}]}))
            self.assertEqual(load_templates(build, Path(tmp)), {'IAP3TEST': 'INFAI_P3TEST'})
            self.assertEqual(load_templates('sha256:' + 'cd' * 32, Path(tmp)), {})

    def test_receipts_are_parsed_strictly(self):
        line = 'INFO: INFAI-ACT ' + json.dumps({'schema': ACT_SCHEMA, 'action_id': 'abcdef0123',
                                                'status': 'DONE', 'observed': 1, 'reason': None})
        self.assertEqual(parse_receipt(line), ActionReceipt('abcdef0123', 'DONE', 1, None))
        with_before = line.replace('"reason": null', '"reason": null, "before": 0')
        self.assertEqual(parse_receipt(with_before).before, 0)
        totals = line.replace('"reason": null', '"reason": null, "seen": 46, "seen_before": 45')
        self.assertEqual((parse_receipt(totals).seen, parse_receipt(totals).seen_before), (46, 45))
        self.assertIsNone(parse_receipt(line.replace('"reason": null',
                                                     '"reason": null, "seen": -1')))
        for doc in ({'schema': 'x'}, {'schema': ACT_SCHEMA, 'action_id': 'abc', 'status': 'DONE'},
                    {'schema': ACT_SCHEMA, 'action_id': 'abcdef0123', 'status': 'MAYBE'},
                    {'schema': ACT_SCHEMA, 'action_id': 'abcdef0123', 'status': 'DONE',
                     'observed': True},
                    {'schema': ACT_SCHEMA, 'action_id': 'abcdef0123', 'status': 'REFUSED',
                     'reason': 'x; rm'}):
            self.assertIsNone(parse_receipt('INFAI-ACT ' + json.dumps(doc)), doc)

    def test_only_the_hosts_word_confirms_and_ownership_follows_the_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = CampaignStore.open(Path(tmp) / 'c.sqlite3', 'lab')
            self.addCleanup(store.close)
            spawn = spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123')
            with self.assertRaises(ActionError) as ctx:
                record_requested(store, ROOT_BRANCH, spawn, game_time=None)
            self.assertEqual(ctx.exception.code, 'NO_GAME_TIME')
            record_requested(store, ROOT_BRANCH, spawn, game_time=10)
            self.assertEqual(record_result(store, ROOT_BRANCH, spawn, None, game_time=10),
                             'UNCERTAIN')
            accepted = ActionReceipt('abcdef0123', 'ACCEPTED', None)
            self.assertFalse(confirmed(spawn, accepted))
            self.assertEqual(record_result(store, ROOT_BRANCH, spawn,
                                           ActionReceipt('abcdef0123', 'DONE', 0, None, 0),
                                           game_time=10),
                             'UNCERTAIN')               # queued, but nobody there: not done
            self.assertFalse(confirmed(spawn, ActionReceipt('abcdef0123', 'DONE', 1, None, 1,
                                                            46, 45)))
            # ADR-0143: ours rose, the area did not (lab S2d: nothing was created) - not done
            self.assertFalse(confirmed(spawn, ActionReceipt('abcdef0123', 'DONE', 1, None, 0,
                                                            46, 46)))
            self.assertFalse(confirmed(spawn, ActionReceipt('abcdef0123', 'DONE', 1, None, 0)))
            self.assertEqual(record_result(store, ROOT_BRANCH, spawn,
                                           ActionReceipt('abcdef0123', 'DONE', 1, None, 0, 46, 45),
                                           game_time=20),
                             'HOST_CONFIRMED')
            self.assertEqual(owned_creatures(store, ROOT_BRANCH), {'INFAI_P3TEST': 'AR0406'})
            older = store.fork_branch(parent_branch_id=ROOT_BRANCH, fork_game_time=15,
                                      fork_epoch=1)
            self.assertEqual(owned_creatures(store, older), {})        # a save from before
            gone = despawn_request('INFAI_P3TEST', 'AR0406',
                                   owned=set(owned_creatures(store, ROOT_BRANCH)),
                                   action_id='0123456789')
            self.assertEqual(record_result(store, ROOT_BRANCH, gone,
                                           ActionReceipt('0123456789', 'DONE', 0), game_time=30),
                             'HOST_CONFIRMED')
            self.assertEqual(owned_creatures(store, ROOT_BRANCH), {})
            timeless = spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                     action_id='2222222222')
            record_result(store, ROOT_BRANCH, timeless,
                          ActionReceipt('2222222222', 'DONE', 1, None, 0, 46, 45), game_time=None)
            self.assertEqual(owned_creatures(store, ROOT_BRANCH), {})   # off the timeline: ignored
            refused = spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='1111111111')
            self.assertEqual(record_result(store, ROOT_BRANCH, refused,
                                           ActionReceipt('1111111111', 'REFUSED', None,
                                                         'WRONG_AREA'), game_time=40), 'DENIED')

    def test_copies_are_asked_together_and_confirmed_by_both_counts(self):
        """ADR-0143: one request for the copies; both counts must rise by exactly that many."""
        req = spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123',
                            count=3)
        self.assertEqual(req.count, 3)
        self.assertIn('count = 3, strref = -1,', render_request(req))
        self.assertTrue(confirmed(req, ActionReceipt('abcdef0123', 'DONE', 3, None, 0, 48, 45)))
        for observed, before, seen, seen_before in ((2, 0, 47, 45), (3, 0, 47, 45),
                                                    (3, 0, 49, 45), (4, 1, 47, 45)):
            self.assertFalse(confirmed(req, ActionReceipt('abcdef0123', 'DONE', observed, None,
                                                          before, seen, seen_before)))
        for bad in (0, 9, True, '2'):
            with self.assertRaises(ActionError) as ctx:
                spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, count=bad)
            self.assertEqual(ctx.exception.code, 'BAD_COUNT')
        count = count_request('INFAI_P3TEST', 'AR0406', action_id='0123456789')
        with self.assertRaises(ActionError):
            render_request(dataclasses.replace(count, count=2))    # copies only for SPAWN

    def test_call_and_escape_requests_are_strict(self):
        """ADR-0144: CALL only for a pair a curated quest declares (ADR-0148: one of ours too,
        when declared); ESCAPE only for ours that the branch owns; the confirmations."""
        declared = {('DRUNK1', 102877)}
        req = call_request('drunk1', 'ar0406', 102877, declared=declared, action_id='abcdef0123')
        self.assertEqual((req.op, req.name, req.area, req.strref), (CALL, 'DRUNK1', 'AR0406',
                                                                   102877))
        self.assertIn('strref = 102877,', render_request(req))
        own = call_request('INFAI_DORAN', 'AR0406', 102877,
                           declared={('INFAI_DORAN', 102877)}, action_id='abcdef0123')
        self.assertIn('name = "INFAI_DORAN"', render_request(own))
        for args, code in ((('DRUNK1', 'AR0406', 4167), 'CALL_NOT_DECLARED'),
                           (('BERNARD', 'AR0406', 102877), 'CALL_NOT_DECLARED'),
                           (('INFAI_TESTE', 'AR0406', 102877), 'CALL_NOT_DECLARED'),
                           (('DRUNK 1', 'AR0406', 102877), 'BAD_NAME'),
                           (('DRUNK1', 'AR0406', -1), 'BAD_STRREF'),
                           (('DRUNK1', 'AR0406', True), 'BAD_STRREF')):
            with self.assertRaises(ActionError) as ctx:
                call_request(*args, declared=declared)
            self.assertEqual(ctx.exception.code, code, args)
        self.assertTrue(confirmed(req, ActionReceipt('abcdef0123', 'DONE', 1, None, 1)))
        self.assertFalse(confirmed(req, ActionReceipt('abcdef0123', 'REFUSED', 0, 'NOT_FOUND')))
        out = escape_request('INFAI_GREGOR', 'AR0416', owned={'INFAI_GREGOR'},
                             action_id='0123456789')
        self.assertEqual(out.op, ESCAPE)
        for name, code in (('Bernard', 'NOT_OURS'), ('INFAI_OUTRO', 'NOT_OWNED')):
            with self.assertRaises(ActionError) as ctx:
                escape_request(name, 'AR0416', owned={'INFAI_GREGOR'})
            self.assertEqual(ctx.exception.code, code)
        self.assertTrue(confirmed(out, ActionReceipt('0123456789', 'DONE', 0, None, 1, 40, 41)))
        self.assertFalse(confirmed(out, ActionReceipt('0123456789', 'DONE', 1, None, 1, 41, 41)))
        with tempfile.TemporaryDirectory() as tmp:
            store = CampaignStore.open(Path(tmp) / 'c.sqlite3', 'lab')
            self.addCleanup(store.close)
            spawn = spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                  action_id='2222222222')
            record_result(store, ROOT_BRANCH, spawn,
                          ActionReceipt('2222222222', 'DONE', 1, None, 0, 41, 40), game_time=10)
            gone = escape_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'},
                                  action_id='3333333333')
            record_result(store, ROOT_BRANCH, gone,
                          ActionReceipt('3333333333', 'DONE', 0, None, 1, 40, 41), game_time=20)
            self.assertEqual(owned_creatures(store, ROOT_BRANCH), {})     # it walked out

    def test_run_and_where_requests_are_strict(self):
        """ADR-0152: only ours, only those the branch knows; RUN always with a point."""
        req = run_request('INFAI_VIGIA', 'IA0002', to_x=1292, to_y=992, owned={'INFAI_VIGIA'})
        self.assertEqual((req.op, req.to_x, req.to_y), ('RUN', 1292, 992))
        self.assertIn('op = "RUN"', render_request(req))
        for bad in (dict(name='BERNARD'), dict(name='INFAI_OUTRO'), dict(to_x=-1),
                    dict(to_x=40000)):
            args = dict(name='INFAI_VIGIA', to_x=1292, to_y=992) | bad
            with self.subTest(bad=bad), self.assertRaises(ActionError):
                run_request(args['name'], 'IA0002', to_x=args['to_x'], to_y=args['to_y'],
                            owned={'INFAI_VIGIA'})
        owned = {'INFAI_PIRATA', 'INFAI_REFEM', 'INFAI_ILVARA'}
        att = attack_request('INFAI_PIRATA', 'IA0004', targets=['INFAI_REFEM', 'INFAI_ILVARA'],
                             owned=owned)
        self.assertEqual((att.op, att.target), ('ATTACK', 'INFAI_REFEM,INFAI_ILVARA'))
        self.assertIn('target = "INFAI_REFEM,INFAI_ILVARA"', render_request(att))
        for bad in (['BERNARD'], ['INFAI_PIRATA'], ['INFAI_OUTRO'], [], ['INFAI_REFEM'] * 1 + ['A'] * 4):
            with self.subTest(targets=bad), self.assertRaises(ActionError):
                attack_request('INFAI_PIRATA', 'IA0004', targets=bad, owned=owned)
        cast = cast_request('INFAI_PIRATA', 'IA0004', owned=owned,                 # ADR-0160
                            casts=[('bsdark01', 'NEAREST_ENEMY'), ('SPPR103', 'SELF')])
        self.assertEqual((cast.op, cast.text), ('CAST', 'BSDARK01:E,SPPR103:S'))
        self.assertIn('text = "BSDARK01:E,SPPR103:S"', render_request(cast))
        for bad in (dict(casts=[]), dict(casts=[('BSDARK01', 'LEADER')]),
                    dict(casts=[('BS DARK', 'SELF')]), dict(casts=[('X', 'SELF')] * 4),
                    dict(name='BERNARD'), dict(name='INFAI_OUTRO')):
            args = dict(name='INFAI_PIRATA', casts=[('BSDARK01', 'SELF')]) | bad
            with self.subTest(bad=bad), self.assertRaises(ActionError):
                cast_request(args['name'], 'IA0004', casts=args['casts'], owned=owned)
        for text in ('BSDARK01:X', 'BSDARK01', 'A:E,B:E,C:E,D:E', 'BSDARK01:E;Kill()'):
            with self.subTest(text=text), self.assertRaises(ActionError):
                render_request(dataclasses.replace(cast, text=text))
        self.assertTrue(confirmed(cast, ActionReceipt(cast.action_id, 'DONE', 2, None, 2, 3)))
        with self.assertRaises(ActionError):                      # target only on ATTACK
            render_request(dataclasses.replace(run_request('INFAI_PIRATA', 'IA0004', to_x=1, to_y=1,
                                                           owned=owned), target='INFAI_REFEM'))
        where = where_request('IA0002', name='INFAI_VIGIA', owned={'INFAI_VIGIA'})
        self.assertEqual((where.op, where.name), ('WHERE', 'INFAI_VIGIA'))
        self.assertEqual(where_request('IA0002').name, 'INFAI_LEADER')
        with self.assertRaises(ActionError):
            where_request('IA0002', name='INFAI_OUTRO', owned={'INFAI_VIGIA'})

    def test_request_file_does_not_change_the_modpack(self):
        def manifest(*files):
            return {'game': {'override_files': [{'path': p, 'sha256': h * 64} for p, h in files],
                             'weidu_log_sha256': None, 'eeex_markers': [],
                             'mod_setup_markers': []}}
        base = manifest(('override/M_INFAIA.lua', 'a'))
        self.assertEqual(modpack_hash(base), modpack_hash(manifest(
            ('override/M_INFAIA.lua', 'a'), ('override/INFAIACT.lua', 'b'))))


ENGINE = """
printed = {}
print = function(s) table.insert(printed, s) end
clock = 1000
files = {}
queued = {}
templates = { IAP3TEST = "INFAI_P3TEST" }
Infinity_GetClockTicks = function() return clock end
Infinity_DoFile = function(name) local f = files[name]; if f then load(f)() end end
Infinity_PushMenu = function() end
EEex_Resource_Fetch = function() return nil end
EngineGlobals = { dimmDump = function() end }
EEex_Menu_AddMainFileLoadedListener = function() end
EEex_Menu_LoadFile = function() end
EEex_GameState_AddInitializedListener = function() end
EEex_Menu_AddAfterMainFileReloadedListener = function() end
local function sprite(name, x, y)
  return { m_scriptName = { get = function() return name end }, m_pos = { x = x, y = y },
           m_baseStats = { m_generalState = 0 }, m_typeAI = { m_EnemyAlly = 128 } }
end
area = { m_resref = { get = function() return "AR0406" end }, sprites = { sprite("Bernard", 5, 5) } }
leader = sprite("Player1", 100, 200)
leader.m_pArea = area                 -- the party stands in the visible area
EEex_Area_GetVisible = function() return area end
EEex_UDEqual = function(a, b) return a == b end
EEex_Sprite_GetInPortrait = function(i) if i == 0 then return leader end end
EEex_Area_GetAllOfTypeStringInRange = function(a) return a.sprites end
EEex_Action_ExecuteResponseStringOnAIBaseInstantly = function(s, target)
  table.insert(queued, s)
  local cre, x, y = string.match(s, '^CreateCreature%("([^"]+)",%[(%d+)%.(%d+)%]')
  if cre and templates[cre] then table.insert(area.sprites, sprite(templates[cre], tonumber(x), tonumber(y))) end
  if s == "Enemy()" and target.m_typeAI then target.m_typeAI.m_EnemyAlly = 255 end
  if s == "DestroySelf()" then
    for i, sp in ipairs(area.sprites) do if sp == target then table.remove(area.sprites, i) end end
  end
end
shown = {}
EEex_Sprite_DisplayTextRef = function(target, strref, opts)       -- ADR-0144: CALL
  table.insert(shown, target.m_scriptName.get() .. ":" .. strref .. ":" .. tostring(opts.overHead)
               .. ":" .. tostring(opts.playSound))
end
walking = {}
EEex_Action_QueueResponseStringOnAIBase = function(s, target)    -- ADR-0144: EscapeArea()
  table.insert(queued, s)
  if s == "EscapeArea()" then table.insert(walking, target) end
end
function reach_exit()                                         -- the walkers vanish at the exit
  for _, w in ipairs(walking) do
    for i, sp in ipairs(area.sprites) do if sp == w then table.remove(area.sprites, i) end end
  end
  walking = {}
end
"""


@unittest.skipIf(lupa is None, 'lupa not installed')
class ModuleTests(unittest.TestCase):
    def setUp(self):
        self.lua = lupa.LuaRuntime()
        self.lua.execute(ENGINE)
        self.lua.execute(MODULE.read_text(encoding='utf-8'))
        self.g = self.lua.globals()

    def tick(self, ms=600):
        self.g.clock = self.g.clock + ms
        self.g.INFAI_ACT_Tick()

    def acts(self):
        out = []
        for i in range(1, len(self.g.printed) + 1):
            r = parse_receipt(self.g.printed[i])
            if r is not None:
                out.append(r)
        return out

    def serve(self, req):
        self.g.files['INFAIACT'] = render_request(req)

    def queued(self):
        return [self.g.queued[i] for i in range(1, len(self.g.queued) + 1)]

    def test_a_split_party_creates_by_the_member_in_the_area(self):
        """Test 2026-11-30: a scout crossed alone; CreateCreature makes the creature in the area of
        whoever acts, so the one who acts is a party member in this area, never the leader away."""
        self.lua.execute("""
          leader.m_pArea = { m_resref = { get = function() return "IA0002" end } }
          scout = { m_pos = { x = 300, y = 300 }, m_pArea = area }
          EEex_Sprite_GetInPortrait = function(i) if i == 0 then return leader elseif i == 1 then return scout end end
          actors = {}
          local base = EEex_Action_ExecuteResponseStringOnAIBaseInstantly
          EEex_Action_ExecuteResponseStringOnAIBaseInstantly = function(s, target)
            table.insert(actors, target == scout and "scout" or "leader"); base(s, target)
          end""")
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123'))
        self.tick()
        self.assertEqual(self.queued(), ['CreateCreature("IAP3TEST",[360.330],0)'])   # by the scout
        self.assertEqual(list(self.g.actors.values()), ['scout'])
        self.tick(3500)                                                  # its count, then the next
        self.lua.execute('scout.m_pArea = leader.m_pArea')               # nobody of the party here
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0124'))
        self.tick()
        self.assertEqual(self.acts()[-1].reason, 'NO_PARTY')

    def test_our_allies_go_against_a_group_of_ours_that_turned_once(self):
        """CR-2026-053 (lab 2026-12-14): Helmuth turned by his own reply, but Garret, an ally of
        ours 440 px away, stood still until the assassins came; now our allies in the area go."""
        self.g.files['INFAIFGT'] = render_fight_plan(
            [('AR0406', 'INFAI_P3TEST', None, -1, -1, False, -1, -1, 0, False, -1)])
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123'))
        self.tick()
        self.tick(3500)
        self.lua.execute("""
          local function who(name, ea)
            local s = { m_scriptName = { get = function() return name end }, m_pos = { x = 50, y = 50 },
                        m_baseStats = { m_generalState = 0 }, m_typeAI = { m_EnemyAlly = ea } }
            table.insert(area.sprites, s); return s
          end
          garret = who('INFAI_GARRET', 4); guarda = who('GUARDA', 4); neutro = who('INFAI_NEUTRO', 128)""")
        self.tick(5100)                                   # the plans are read again
        self.assertNotIn('Attack("INFAI_P3TEST")', self.queued())     # nobody turned yet
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_scriptName.get() == 'INFAI_P3TEST' "
                         "then sp.m_typeAI.m_EnemyAlly = 255 end end")    # its own Enemy()
        self.tick(300)
        self.assertEqual(self.queued().count('Attack("INFAI_P3TEST")'), 1)   # Garret only
        self.assertIn('INFAI-DIAG aliados contra: INFAI_P3TEST (1)', list(self.g.printed.values()))
        self.tick(300)
        self.assertEqual(self.queued().count('Attack("INFAI_P3TEST")'), 1)   # once

    def test_a_provoked_fighter_turns_its_whole_group_at_once(self):
        """Test 2026-11-30 (maintainer): Entangle from the boat was seen two minutes later, at the
        service's count; now the module turns the provoked group itself, as the game does."""
        self.g.files['INFAIFGT'] = render_fight_plan(
            [('AR0406', 'INFAI_P3TEST', 'INFAI_VIGIA', 400, 300, False, -1, -1, 0, False, 67322)])
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123',
                                 count=2))
        self.tick()
        self.tick(3500)
        self.lua.execute("watcher = { m_scriptName = { get = function() return 'INFAI_VIGIA' end }, "
                         "m_pos = { x = 300, y = 300 }, m_baseStats = { m_generalState = 0 }, "
                         "m_typeAI = { m_EnemyAlly = 128 } }; table.insert(area.sprites, watcher)")
        self.tick(5100)                                   # the plans are read again
        self.assertNotIn('Enemy()', self.queued())        # nobody provoked: nobody turns
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_scriptName.get() == 'INFAI_P3TEST' "
                         "then sp.m_derivedStats = { m_generalState = 0x8000 + 0x8 }; break end end")
        self.tick(300)                                    # one is held (Entangle): the group turns
        self.assertEqual(self.queued().count('Enemy()'), 3)          # the two and the lookout
        ours = [sp for sp in self.g.area.sprites.values() if sp.m_scriptName.get() == 'INFAI_P3TEST']
        self.assertEqual([sp.m_typeAI.m_EnemyAlly for sp in ours], [255, 255])
        self.assertEqual(self.g.area.sprites[1].m_typeAI.m_EnemyAlly, 128)     # never the game's
        self.tick(300)
        self.assertEqual(self.queued().count('Enemy()'), 3)                    # once
        # its lookout turns hostile at once and shouts, standing; it runs 3 s later, once
        self.assertEqual(self.g.watcher.m_typeAI.m_EnemyAlly, 255)
        self.assertIn('INFAI_VIGIA:67322:true:nil', list(self.g.shown.values()))
        self.assertNotIn('MoveToPoint([400.300])', self.queued())
        self.tick(1500)
        self.assertNotIn('MoveToPoint([400.300])', self.queued())         # still shouting
        self.tick(1600)
        self.assertEqual(self.queued().count('MoveToPoint([400.300])'), 1)
        self.tick(300)
        self.assertEqual(self.queued().count('MoveToPoint([400.300])'), 1)
        # the service's shout afterwards is shown too (lab: the module's was not seen)
        self.serve(call_request('INFAI_VIGIA', 'AR0406', 67322, declared={('INFAI_VIGIA', 67322)},
                                action_id='6161616161'))
        self.tick()
        self.assertEqual(list(self.g.shown.values()).count('INFAI_VIGIA:67322:true:nil'), 2)
        self.assertEqual(self.acts()[-1].status, 'DONE')
        # a group that turns on being seen: a visible member in its area, even off the screen
        self.lua.execute("""
          other = { m_resref = { get = function() return "IA0003" end }, sprites = {} }
          local s = { m_scriptName = { get = function() return "INFAI_MEIO" end }, m_pos = { x = 9, y = 9 },
                      m_baseStats = { m_generalState = 0 }, m_typeAI = { m_EnemyAlly = 128 } }
          table.insert(other.sprites, s); meio = s
          scout = { m_pArea = other, m_pos = { x = 5, y = 5 }, m_baseStats = { m_generalState = 0 },
                    m_derivedStats = { m_generalState = 0x10 } }      -- hidden in the shadows
          EEex_Sprite_GetInPortrait = function(i) if i == 0 then return leader elseif i == 1 then return scout end end""")
        self.g.files['INFAIFGT'] = render_fight_plan([('IA0003', 'INFAI_MEIO', None, -1, -1, True)])
        self.tick(5100)
        self.assertEqual(self.g.meio.m_typeAI.m_EnemyAlly, 128)          # hidden: not seen
        self.lua.execute('scout.m_derivedStats.m_generalState = 0')       # out of the shadows
        self.tick(300)
        self.assertEqual(self.g.meio.m_typeAI.m_EnemyAlly, 255)          # seen, off the screen
        # the deck: seen only off the boat (farther than the radius from its point)
        self.lua.execute("meio.m_typeAI.m_EnemyAlly = 128; scout.m_pos = { x = 1480, y = 1150 }")
        self.g.files['INFAIFGT'] = render_fight_plan(
            [('IA0003', 'INFAI_MEIO', None, -1, -1, True, 1463, 1142, 120, True)])
        self.tick(5100)
        self.assertEqual(self.g.meio.m_typeAI.m_EnemyAlly, 128)          # in the boat: not seen
        self.lua.execute('scout.m_pos = { x = 1200, y = 980 }')           # on the deck
        self.tick(300)
        self.assertEqual(self.g.meio.m_typeAI.m_EnemyAlly, 255)
        self.assertRaises(ActionError, render_fight_plan,
                          [('IA0003', 'INFAI_MEIO', None, -1, -1, True, 1463, 1142, 0, True)])
        # the hold: on turning, they run at the hostages at once, once
        self.lua.execute("""
          meio.m_typeAI.m_EnemyAlly = 128
          refem = { m_scriptName = { get = function() return 'INFAI_REFEM' end }, m_pos = { x = 1, y = 1 },
                    m_baseStats = { m_generalState = 0 }, m_typeAI = { m_EnemyAlly = 128 } }
          table.insert(other.sprites, refem)""")
        self.g.files['INFAIFGT'] = render_fight_plan(
            [('IA0003', 'INFAI_MEIO', None, -1, -1, True, -1, -1, 0, False, -1, 'INFAI_REFEM')])
        self.lua.execute("table.remove(other.sprites, 1)")         # just made: not in the area yet
        self.tick(5100)
        self.assertEqual(self.queued().count('Attack("INFAI_REFEM")'), 0)
        self.lua.execute("table.insert(other.sprites, meio)")      # now it is
        self.tick(300)
        self.assertEqual(self.queued().count('Attack("INFAI_REFEM")'), 1)
        self.tick(300)
        self.assertEqual(self.queued().count('Attack("INFAI_REFEM")'), 1)
        self.assertRaises(ActionError, render_fight_plan,
                          [('IA0003', 'INFAI_MEIO', None, -1, -1, False, -1, -1, 0, False, -1, 'Ilvara')])
        self.assertRaises(ActionError, render_fight_plan, [('AR0406', 'Bernard', None, -1, -1)])
        self.assertRaises(ActionError, render_fight_plan, [('AR04-6', 'INFAI_X', None, -1, -1)])
        self.assertRaises(ActionError, render_fight_plan, [('AR0406', 'INFAI_X', 'Bernard', 1, 1)])

    def test_spawn_confirm_repeat_and_despawn(self):
        spawn = spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123')
        self.serve(spawn)
        self.tick()
        self.assertEqual(self.queued(), ['CreateCreature("IAP3TEST",[160.230],0)'])
        self.tick(3500)
        self.assertEqual(self.acts(), [ActionReceipt('abcdef0123', 'ACCEPTED', None),
                                       ActionReceipt('abcdef0123', 'DONE', 1, None, 0, 2, 1)])
        self.tick(3500)                                    # same request still in the file
        self.assertEqual(len(self.queued()), 1)
        gone = despawn_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'},
                               action_id='0123456789')
        self.serve(gone)
        self.tick()
        self.tick(3500)
        self.assertEqual(self.queued()[-1], 'DestroySelf()')
        self.assertEqual(self.acts()[-1], ActionReceipt('0123456789', 'DONE', 0, None, 1, 1, 2))

    def test_copies_are_created_at_the_same_instant(self):
        """ADR-0143: every copy in the same tick, one step to the side; both counts rise by three."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123', count=3))
        self.tick()
        self.assertEqual(self.queued(), ['CreateCreature("IAP3TEST",[160.230],0)',
                                         'CreateCreature("IAP3TEST",[200.230],0)',
                                         'CreateCreature("IAP3TEST",[240.230],0)'])
        self.tick(3500)
        self.assertEqual(self.acts()[-1], ActionReceipt('abcdef0123', 'DONE', 3, None, 0, 4, 1))
        self.g.files['INFAIACT'] = render_request(spawn_request(
            'IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='1111111111')).replace(
            'count = 1', 'count = 9')                                   # beyond the limit
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')
        self.assertEqual(len(self.queued()), 3)

    def test_copies_are_spread_over_their_spots(self):
        """ADR-0152 (lab): the pirates stood in a row; each copy is made at its own point."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123',
                                 count=3, spots=((300, 400), (520, 610), (900, 120))))
        self.tick()
        self.assertEqual(self.queued(), ['CreateCreature("IAP3TEST",[300.400],0)',
                                         'CreateCreature("IAP3TEST",[520.610],0)',
                                         'CreateCreature("IAP3TEST",[900.120],0)'])
        self.tick(3500)
        self.assertEqual(self.acts()[-1].observed, 3)
        with self.assertRaises(ActionError):                   # fewer spots than copies
            spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, count=3, spots=((1, 1),))
        with self.assertRaises(ActionError):                   # spots only on SPAWN
            render_request(dataclasses.replace(count_request('INFAI_P3TEST', 'AR0406'),
                                               spots='1.1'))

    def test_call_shows_a_line_over_a_givers_head_only(self):
        """ADR-0144: display only; the giver of the game, by script name, with the strref."""
        self.serve(call_request('BERNARD', 'AR0406', 102877, declared={('BERNARD', 102877)},
                                action_id='abcdef0123'))
        self.tick()
        self.assertEqual(self.acts()[-1], ActionReceipt('abcdef0123', 'DONE', 1, None, 1))
        self.assertEqual([self.g.shown[i] for i in range(1, len(self.g.shown) + 1)],
                         ['Bernard:102877:true:nil'])
        self.assertEqual(self.queued(), [])                             # nothing else done
        self.serve(call_request('GAROLL', 'AR0406', 102877, declared={('GAROLL', 102877)},
                                action_id='0123456789'))
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'NOT_FOUND')
        self.g.files['INFAIACT'] = render_request(call_request(
            'BERNARD', 'AR0406', 1, declared={('BERNARD', 1)}, action_id='1111111111')).replace(
            'name = "BERNARD"', 'name = "INFAI_P3TEST"')     # ADR-0148: one of ours, if there
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'NOT_FOUND')
        self.g.files['INFAIACT'] = render_request(call_request(
            'BERNARD', 'AR0406', 1, declared={('BERNARD', 1)}, action_id='2222222222')).replace(
            'name = "BERNARD"', 'name = "bernard x"')                   # never a bad name
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')

    def test_escape_walks_to_the_exit_and_holds_when_none_is_left(self):
        """ADR-0144: EscapeArea() queued on ours; counted each second up to 30 s."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123', count=2))
        self.tick()
        self.tick(3500)
        self.serve(escape_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'},
                                  action_id='0123456789'))
        self.tick()
        self.assertEqual(self.queued()[-2:], ['EscapeArea()', 'EscapeArea()'])
        self.tick(1100)
        self.tick(1100)                                                 # still walking
        self.assertEqual(self.acts()[-1].status, 'ACCEPTED')
        self.lua.execute('reach_exit()')
        self.tick(1100)
        self.assertEqual(self.acts()[-1], ActionReceipt('0123456789', 'DONE', 0, None, 2, 1, 3))
        self.assertTrue(confirmed(escape_request('INFAI_P3TEST', 'AR0406',
                                                 owned={'INFAI_P3TEST'},
                                                 action_id='0123456789'), self.acts()[-1]))

    def test_back_to_the_door_then_gone(self):
        """Test 2026-12-01: Doran walks back to the door he came in by and vanishes there."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123'))
        self.tick()
        self.tick(3500)
        door = escape_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'},
                              action_id='0123456789', to_x=217, to_y=1363)
        self.serve(door)
        self.tick()
        self.assertEqual(self.queued()[-1], 'MoveToPoint([217.1363])')
        self.assertNotIn('EscapeArea()', self.queued())
        self.tick(1100)
        self.assertEqual(self.acts()[-1].status, 'ACCEPTED')            # still walking
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_scriptName.get() == "
                         "'INFAI_P3TEST' then sp.m_pos = { x = 220, y = 1360 } end end")
        self.tick(1100)                                                 # at the door: gone
        self.assertEqual(self.queued()[-1], 'DestroySelf()')
        receipt = self.acts()[-1]
        self.assertEqual((receipt.status, receipt.observed), ('DONE', 0))
        self.assertTrue(confirmed(door, receipt))
        with self.assertRaises(ActionError):
            escape_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'}, to_x=-5, to_y=3)

    def test_an_escape_that_never_arrives_answers_at_the_deadline(self):
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123'))
        self.tick()
        self.tick(3500)
        self.serve(escape_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'},
                                  action_id='0123456789'))
        self.tick()
        for _ in range(31):
            self.tick(1000)
        receipt = self.acts()[-1]
        self.assertEqual((receipt.status, receipt.observed), ('DONE', 1))   # stuck: not done
        self.assertFalse(confirmed(escape_request('INFAI_P3TEST', 'AR0406',
                                                  owned={'INFAI_P3TEST'},
                                                  action_id='0123456789'), receipt))

    def test_an_arrival_plan_is_made_the_moment_its_area_loads(self):
        """ADR-0145: the module creates what is missing on loading the planned area, once, and
        answers each entry like a SPAWN; other areas, names not ours and used entries: nothing."""
        plan = render_arrival_plan([
            spawn_request('IAP3TEST', 'AR0409', templates=TEMPLATES, action_id='abcdef0123',
                          count=2),
            spawn_request('IATESTE', 'AR0331', templates=TEMPLATES, action_id='0123456789')])
        self.g.files['INFAIARR'] = plan
        self.tick()                                                    # still in AR0406
        self.assertEqual(self.queued(), [])
        self.lua.execute("""
          local function body(name)
            return { m_scriptName = { get = function() return name end }, m_pos = { x = 0, y = 0 },
                     m_baseStats = { m_generalState = 0 }, m_typeAI = { m_EnemyAlly = 128 } }
          end
          area = { m_resref = { get = function() return "AR0409" end },
                   sprites = { body("Rato"), body("INFAI_P3TEST") } }""")
        self.lua.execute('leader.m_pArea = nil')                       # the party not put yet
        self.tick()                                                    # AR0409 loads
        self.tick(1000)
        self.assertEqual(self.queued(), [])                            # waits for the leader
        self.lua.execute('leader.m_pArea = area')
        self.tick()
        self.assertEqual(self.queued(), ['CreateCreature("IAP3TEST",[160.230],0)'])  # one missing
        self.tick(3500)
        self.assertEqual(self.acts()[-1], ActionReceipt('abcdef0123', 'DONE', 2, None, 1, 3, 2))
        self.lua.execute('area = { m_resref = { get = function() return "AR0400" end }, '
                         'sprites = {} }')
        self.tick()
        self.lua.execute('area = { m_resref = { get = function() return "AR0409" end }, '
                         'sprites = {} }; leader.m_pArea = area')
        self.tick(3500)
        self.tick(3500)                                                # entered again: used
        self.assertEqual(len(self.queued()), 1)
        bad = plan.replace('name = "INFAI_TESTE"', 'name = "Bernard"').replace(
            'abcdef0123', '2222222222')
        self.g.files['INFAIARR'] = bad.replace('AR0331', 'AR0400')
        self.lua.execute('area = { m_resref = { get = function() return "AR0400" end }, '
                         'sprites = {} }; leader.m_pArea = area')
        self.tick(3500)
        self.tick(3500)
        self.assertEqual(len(self.queued()), 1)                         # never a name not ours

    def test_a_spawn_that_walks_repeats_the_order_at_the_check(self):
        """Test 2026-11-30: the walk ordered at the instant of creation was lost (Doran stayed
        at the door); the same order is given again at the count, 3 s later."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, x=160, y=230, to_x=400, to_y=300,
                                 action_id='abcdef0123'))
        self.tick()
        self.tick(3500)
        self.assertEqual(self.queued(), ['CreateCreature("IAP3TEST",[160.230],0)',
                                         'MoveToPoint([400.300])', 'MoveToPoint([400.300])'])
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='1111111111'))
        self.tick()
        self.tick(3500)
        self.assertNotIn('MoveToPoint', self.queued()[-1])          # no point, no walk

    def test_run_and_where_by_name(self):
        """ADR-0152: the lookout runs to a point (MoveToPoint on ours); WHERE reads its point."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123'))
        self.tick()
        self.tick(3500)
        self.serve(run_request('INFAI_P3TEST', 'AR0406', to_x=400, to_y=300,
                               owned={'INFAI_P3TEST'}, action_id='7777777777'))
        self.tick()
        self.assertEqual(self.queued()[-2:], ['Enemy()', 'MoveToPoint([400.300])'])  # it flees,
        self.assertEqual(self.acts()[-1], ActionReceipt('7777777777', 'DONE', 1, None, 1, 2))
        self.assertEqual(self.g.area.sprites[2].m_typeAI.m_EnemyAlly, 255)  # and can be attacked
        self.assertEqual(self.g.area.sprites[1].m_typeAI.m_EnemyAlly, 128)  # never the game's
        self.serve(where_request('AR0406', name='INFAI_P3TEST', owned={'INFAI_P3TEST'},
                                 action_id='8888888888'))
        self.tick()
        r = self.acts()[-1]
        self.assertEqual((r.action_id, r.status, r.observed, r.x, r.y),
                         ('8888888888', 'DONE', 1, 160, 230))
        self.serve(where_request('AR0406', name='INFAI_NINGUEM', owned={'INFAI_NINGUEM'},
                                 action_id='9999999999'))
        self.tick()
        r = self.acts()[-1]
        self.assertEqual((r.status, r.observed, r.x), ('DONE', 0, None))   # none alive: no point
        self.g.files['INFAIACT'] = render_request(run_request(
            'INFAI_P3TEST', 'AR0406', to_x=1, to_y=1, owned={'INFAI_P3TEST'},
            action_id='1212121212')).replace('to_x = 1', 'to_x = -1')     # RUN needs its point
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')

    def test_cast_queues_the_spells_on_ours_alive_in_order(self):
        """ADR-0160: ours with the name cast at the nearest enemy or at themselves (SpellRES)."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123', count=2))
        self.tick()
        self.tick(3500)
        self.g.files['INFAIACT'] = render_request(cast_request(
            'INFAI_P3TEST', 'AR0406', casts=[('SPPR103', 'SELF'), ('BSDARK01', 'NEAREST_ENEMY')],
            owned={'INFAI_P3TEST'}, action_id='9191919191'))
        self.tick(3500)
        self.assertEqual(self.acts()[-1], ActionReceipt('9191919191', 'DONE', 2, None, 2, 3))
        self.assertEqual(self.queued()[-4:], ['SpellRES("SPPR103",Myself)',
                                              'SpellRES("BSDARK01",NearestEnemyOf(Myself))'] * 2)
        self.g.files['INFAIACT'] = render_request(cast_request(
            'INFAI_P3TEST', 'AR0406', casts=[('BSDARK01', 'SELF')], owned={'INFAI_P3TEST'},
            action_id='9292929292')).replace('BSDARK01:S', 'BSDARK01:X')
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')
        self.g.files['INFAIACT'] = render_request(cast_request(
            'INFAI_NINGUEM', 'AR0406', casts=[('BSDARK01', 'SELF')], owned={'INFAI_NINGUEM'},
            action_id='9393939393'))
        self.tick(3500)
        self.assertEqual(self.acts()[-1].observed, 0)                   # none alive: nothing

    def test_a_spawn_may_turn_them_and_queue_their_spells_once_made(self):
        """CR-2026-051: one request makes them, turns them (Enemy()) and queues the spells."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='5151515151',
                                 count=2, hostile=True, casts=[('BSDARK01', 'NEAREST_ENEMY')]))
        self.tick()
        self.assertNotIn('SpellRES', ' '.join(self.queued()))           # none at creation
        self.tick(3500)
        r = self.acts()[-1]
        self.assertEqual((r.action_id, r.status, r.observed, r.before), ('5151515151', 'DONE', 2, 0))
        sprites = self.g.area.sprites
        mine = [sprites[k] for k in sprites if sprites[k].m_typeAI.m_EnemyAlly == 255]
        self.assertEqual(len(mine), 2)                                  # both hostile
        self.assertEqual(self.queued()[-2:], ['SpellRES("BSDARK01",NearestEnemyOf(Myself))'] * 2)
        for bad in ('value = 1', 'text = "BSDARK01:E"'):                # never on other ops
            self.g.files['INFAIACT'] = render_request(count_request(
                'INFAI_P3TEST', 'AR0406', action_id='5252525252')).replace(
                    '}\n', f', {bad}}}\n')
            self.tick(3500)
            self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST', bad)
        with self.assertRaises(ActionError):
            spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, hostile='sim')
        with self.assertRaises(ActionError):
            spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, casts=[('X', 'LEADER')])
        req = spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, hostile=True)
        with self.assertRaises(ActionError):
            render_request(replace(req, value=2))
        with self.assertRaises(ActionError):
            render_request(replace(req, text='Kill(Player1)'))
        self.assertNotIn('value', render_request(spawn_request('IAP3TEST', 'AR0406',
                                                               templates=TEMPLATES)))

    def test_attack_shares_the_attackers_among_living_targets(self):
        """ADR-0152 (adjustment): the pirates of the hold attack the hostages, ours on both sides."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123', count=2))
        self.tick()
        self.tick(3500)
        self.g.files['INFAIACT'] = render_request(attack_request(
            'INFAI_P3TEST', 'AR0406', targets=['INFAI_REFEM', 'INFAI_ILVARA'],
            owned={'INFAI_P3TEST', 'INFAI_REFEM', 'INFAI_ILVARA'}, action_id='3434343434'))
        self.tick(3500)
        self.assertEqual(self.acts()[-1], ActionReceipt('3434343434', 'DONE', 0, None, 2, 3))
        self.assertNotIn('Attack', ' '.join(self.queued()))            # no target alive: nothing
        self.lua.execute("table.insert(area.sprites, { m_scriptName = { get = function() "
                         "return 'INFAI_REFEM' end }, m_pos = { x = 10, y = 10 }, "
                         "m_baseStats = { m_generalState = 0 }, m_typeAI = { m_EnemyAlly = 128 } })")
        self.g.files['INFAIACT'] = render_request(attack_request(
            'INFAI_P3TEST', 'AR0406', targets=['INFAI_REFEM', 'INFAI_ILVARA'],
            owned={'INFAI_P3TEST', 'INFAI_REFEM', 'INFAI_ILVARA'}, action_id='7878787878'))
        self.tick(3500)
        self.assertEqual(self.acts()[-1].observed, 2)                   # both got the order,
        # CR-2026-055: each one's queue cleared first, then the order on the living one
        self.assertEqual(self.queued()[-4:], ['ClearActions(Myself)', 'Attack("INFAI_REFEM")'] * 2)
        self.g.files['INFAIACT'] = render_request(attack_request(
            'INFAI_P3TEST', 'AR0406', targets=['INFAI_X'], owned={'INFAI_P3TEST', 'INFAI_X'},
            action_id='5656565656')).replace('INFAI_X', 'INFAI_P3TEST')   # never itself
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')
        # CR-2026-055 (second test): Attack finds the target only within the attacker's sight;
        # a far one is walked to first (the ogres of the corners stood still)
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_scriptName:get() == "
                         "'INFAI_REFEM' then sp.m_pos = { x = 2000, y = 1500 } end end")
        self.g.files['INFAIACT'] = render_request(attack_request(
            'INFAI_P3TEST', 'AR0406', targets=['INFAI_REFEM'],
            owned={'INFAI_P3TEST', 'INFAI_REFEM'}, action_id='9191919191'))
        self.tick(3500)
        self.assertEqual(self.queued()[-3:], ['ClearActions(Myself)', 'MoveToPoint([2000.1500])',
                                              'Attack("INFAI_REFEM")'])

    def test_where_of_the_party_sees_only_visible_members(self):
        """ADR-0152 (lab): the party member farthest from the boat, hidden ones left out."""
        self.lua.execute("""
            local function member(x, y, state)
              return { m_scriptName = { get = function() return '' end }, m_pos = { x = x, y = y },
                       m_pArea = area, m_baseStats = { m_generalState = 0 },
                       m_derivedStats = { m_generalState = state } }
            end
            members = { [0] = member(1480, 1150, 0), [1] = member(1200, 980, 16),
                        [2] = member(1300, 1050, 0) }
            EEex_Sprite_GetInPortrait = function(i) return members[i] end
        """)
        self.serve(party_where_request('AR0406', to_x=1463, to_y=1142, far=True,
                                       action_id='9191919191'))
        self.tick()
        r = self.acts()[-1]
        self.assertEqual((r.observed, r.x, r.y), (2, 1300, 1050))     # the hidden one is not seen
        self.lua.execute('members[1].m_derivedStats.m_generalState = 0')
        self.serve(party_where_request('AR0406', to_x=1463, to_y=1142, far=True,
                                       action_id='9292929292'))
        self.tick()
        r = self.acts()[-1]
        self.assertEqual((r.observed, r.x, r.y), (3, 1200, 980))      # out of the shadows

    def test_notice_shows_a_quest_line_and_count_tells_the_hostile(self):
        """ADR-0152 (lab): the failure shown at once; a count says how many turned hostile."""
        self.lua.execute('shown_log = {}; Infinity_DisplayString = function(t) table.insert(shown_log, t) end')
        self.serve(notice_request('AR0406', 'Missão fracassada: os reféns morreram.',
                                  action_id='4545454545'))
        self.tick()
        self.assertEqual(self.acts()[-1].observed, 1)
        self.assertEqual(self.g.shown_log[1], 'Missão fracassada: os reféns morreram.')
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES, action_id='abcdef0123',
                                 count=2))
        self.tick()
        self.tick(3500)
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_scriptName.get() == 'INFAI_P3TEST' "
                         "then sp.m_typeAI.m_EnemyAlly = 255; break end end")
        self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id='4646464646'))
        self.tick()
        self.assertEqual((self.acts()[-1].observed, self.acts()[-1].hostile), (2, 1))
        # ADR-0152 (lab): Entangle leaves no one hostile; held (helpless) or with a new effect, provoked
        self.lua.execute(
            "for _, sp in ipairs(area.sprites) do if sp.m_scriptName.get() == 'INFAI_P3TEST' and "
            "sp.m_typeAI.m_EnemyAlly ~= 255 then sp.m_id = 77; sp.m_timedEffectList = { m_nCount = 2 }; "
            "sp.m_derivedStats = { m_generalState = 0 } end end")
        self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id='4747474747'))
        self.tick()
        self.assertEqual(self.acts()[-1].hostile, 1)               # first sight: the baseline
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_id == 77 then "
                         "sp.m_timedEffectList.m_nCount = 3 end end")      # its items' effects arrive
        self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id='4848484847'))
        self.tick()
        self.assertEqual(self.acts()[-1].hostile, 1)               # settling (3 s): the base rises
        self.g.clock = self.g.clock + 3000
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_id == 77 then "
                         "sp.m_timedEffectList.m_nCount = 4 end end")      # a spell landed on it
        self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id='4848484848'))
        self.tick()
        self.assertEqual(self.acts()[-1].hostile, 2)
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_id == 77 then "
                         "sp.m_timedEffectList.m_nCount = 3; sp.m_derivedStats.m_generalState = 0x20 end end")
        self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id='4949494949'))
        self.tick()
        self.assertEqual(self.acts()[-1].hostile, 2)               # held: helpless state
        with self.assertRaises(ActionError):
            notice_request('AR0406', '')

    def test_a_spell_the_party_aims_provokes_ours(self):
        """Test 2026-11-30: Entangle again woke nobody. A party member's spell aimed at one of
        ours, or at a point near it, provokes it; a spell on the party, or far away, does not."""
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123'))
        self.tick()
        self.tick(3500)
        self.lua.execute("for _, sp in ipairs(area.sprites) do if sp.m_scriptName.get() == "
                         "'INFAI_P3TEST' then sp.m_id = 88 end end; leader.m_id = 1")

        def cast(act, x, y, target):
            self.lua.execute(f"leader.m_curAction = {{ m_actionID = {act}, m_dest = {{ x = {x}, "
                             f"y = {y} }}, m_acteeID = {{ m_Instance = {target} }} }}")
            self.tick(250)
            self.lua.execute("leader.m_curAction = { m_actionID = 0, m_dest = { x = 0, y = 0 }, "
                             "m_acteeID = { m_Instance = 0 } }")

        def provoked(aid):
            self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id=aid))
            self.tick()
            return self.acts()[-1].hostile

        cast(31, 0, 0, 1)                                           # a spell on the caster
        cast(95, 1500, 1500, 0)                                     # a point far away
        self.assertEqual(provoked('5050505050'), 0)
        cast(95, 300, 300, 0)                                       # Entangle near it (160,230)
        self.assertEqual(provoked('5151515151'), 1)
        self.assertTrue(any('INFAI-DIAG magia do grupo' in str(self.g.printed[i])
                            for i in range(1, len(self.g.printed) + 1)))

    def test_quest_variables_and_journal(self):
        """ADR-0153: our variables set and read in the save; a line of ours in the game's journal."""
        self.lua.execute("""
            vars = {}
            EEex_EngineGlobal_CBaldurChitin = { m_pObjectGame = { m_variables = vars } }
            EEex_Variable_Find = function(h, n) local v = h[n]; if v == nil then return nil end
              return { m_intValue = v } end
            local prev = EEex_Action_ExecuteResponseStringOnAIBaseInstantly
            EEex_Action_ExecuteResponseStringOnAIBaseInstantly = function(s, t)
              local n, v = string.match(s, '^SetGlobal%("([^"]+)","GLOBAL",(%d)%)$')
              if n then vars[n] = tonumber(v) end
              return prev(s, t)
            end
        """)
        self.serve(set_var_request('AR0406', 'INFAI_S_REFENS_3', 1, action_id='5151515151'))
        self.tick()
        self.assertEqual(self.acts()[-1].observed, 1)
        self.assertEqual(self.queued()[-1], 'SetGlobal("INFAI_S_REFENS_3","GLOBAL",1)')
        self.serve(vars_request('AR0406', ['INFAI_Q_REFENS', 'INFAI_S_REFENS_3'], action_id='5252525252'))
        self.tick()
        self.assertEqual(self.acts()[-1].values, (0, 1))
        self.serve(journal_request('AR0406', 103610, done=True, action_id='5353535353'))
        self.tick()
        self.assertEqual(self.queued()[-1], 'AddJournalEntry(103610,QUEST_DONE)')
        # teste 2026-11-30: the journal lines and the variables in one request, in order
        write = write_request('AR0406', [('journal', 103611, False), ('var', 'INFAI_S_REFENS_1', 1),
                                         ('journal', 103612, False), ('var', 'INFAI_S_REFENS_2', 1)],
                              action_id='5555555555')
        self.serve(write)
        self.tick()
        self.assertEqual(self.queued()[-4:], ['AddJournalEntry(103611,QUEST)',
                                              'SetGlobal("INFAI_S_REFENS_1","GLOBAL",1)',
                                              'AddJournalEntry(103612,QUEST)',
                                              'SetGlobal("INFAI_S_REFENS_2","GLOBAL",1)'])
        receipt = self.acts()[-1]
        self.assertEqual(receipt.values, (1, 1))
        self.assertTrue(confirmed(write, receipt))
        self.assertFalse(confirmed(write, ActionReceipt('5555555555', 'DONE', 2, None, 2,
                                                        values=(1, 0))))
        for bad in ([], [('var', 'Chapter', 1)], [('var', 'INFAI_PARTY', 1)],
                    [('var', 'INFAI_Q_X', 10)], [('journal', -1, False)], [('x', 1)],
                    [('journal', 1, False)] * 17):
            with self.subTest(bad=bad), self.assertRaises(ActionError):
                write_request('AR0406', bad)
        self.g.files['INFAIACT'] = render_request(write_request(
            'AR0406', [('var', 'INFAI_Q_X', 1)], action_id='5656565656')).replace('INFAI_Q_X', 'Chapter')
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')            # the module refuses it too
        for bad in (lambda: set_var_request('AR0406', 'Chapter', 1),          # never the game's
                    lambda: set_var_request('AR0406', 'INFAI_Q_X', 10),
                    lambda: vars_request('AR0406', ['JaheiraCursed'])):
            with self.assertRaises(ActionError):
                bad()
        self.g.files['INFAIACT'] = render_request(set_var_request(
            'AR0406', 'INFAI_Q_X', 1, action_id='5454545454')).replace('INFAI_Q_X', 'Chapter')
        self.tick(3500)
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')

    def test_count_reads_without_queueing(self):
        self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                 action_id='abcdef0123'))
        self.tick()
        self.tick(3500)
        self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id='2222222222'))
        self.tick()
        self.assertEqual(self.acts()[-1], ActionReceipt('2222222222', 'DONE', 1, None, 1, 2, hostile=0))
        self.assertEqual(len(self.queued()), 1)                         # nothing queued
        for i in range(1, len(self.g.area.sprites) + 1):                 # it falls: a corpse
            sp = self.g.area.sprites[i]
            if sp.m_scriptName.get() == 'INFAI_P3TEST':
                sp.m_baseStats.m_generalState = 0x800 | 0x1
        self.serve(count_request('INFAI_P3TEST', 'AR0406', action_id='6666666666'))
        self.tick()
        self.assertEqual(self.acts()[-1], ActionReceipt('6666666666', 'DONE', 0, None, 0, 2, hostile=0))  # the corpse is seen
        self.serve(count_request('INFAI_NINGUEM', 'AR0406', action_id='4444444444'))
        self.tick()
        self.assertEqual(self.acts()[-1], ActionReceipt('4444444444', 'DONE', 0, None, 0, 2, hostile=0))
        self.serve(count_request('INFAI_P3TEST', 'AR0300', action_id='5555555555'))
        self.tick()
        self.assertEqual(self.acts()[-1].reason, 'WRONG_AREA')

    def test_set_hostile_queues_enemy_and_counts_the_hostile(self):
        for action_id in ('abcdef0123', '1234512345'):
            self.serve(spawn_request('IAP3TEST', 'AR0406', templates=TEMPLATES,
                                     action_id=action_id))
            self.tick()
            self.tick(3500)
        req = hostile_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'},
                              action_id='7777777777')
        self.assertEqual(req.op, SET_HOSTILE)
        self.serve(req)
        self.tick()
        self.assertEqual(self.queued()[-2:], ['Enemy()', 'Enemy()'])         # both of ours
        self.tick(3500)
        receipt = self.acts()[-1]
        self.assertEqual((receipt.status, receipt.before, receipt.observed), ('DONE', 2, 2))
        self.assertTrue(confirmed(req, receipt))
        self.assertTrue(confirmed(req, ActionReceipt('7777777777', 'DONE', 1, None, 2)))   # partial
        self.assertFalse(confirmed(req, ActionReceipt('7777777777', 'DONE', 0, None, 0)))
        bernard = self.g.area.sprites[1]
        self.assertEqual(bernard.m_typeAI.m_EnemyAlly, 128)                 # never the game's
        # teste 2026-11-30: one stays calm (held); the order is repeated on it before the answer
        self.lua.execute("""
          local base = EEex_Action_ExecuteResponseStringOnAIBaseInstantly
          stubborn = nil
          for _, sp in ipairs(area.sprites) do
            if sp.m_scriptName.get() == 'INFAI_P3TEST' then sp.m_typeAI.m_EnemyAlly = 128; stubborn = stubborn or sp end
          end
          tries = 0
          EEex_Action_ExecuteResponseStringOnAIBaseInstantly = function(s, target)
            if target == stubborn and s == 'Enemy()' then
              tries = tries + 1
              if tries < 3 then return end
            end
            base(s, target)
          end""")
        again = hostile_request('INFAI_P3TEST', 'AR0406', owned={'INFAI_P3TEST'},
                                action_id='7878787878')
        self.serve(again)
        self.tick()
        self.tick(3500)
        self.assertEqual(self.acts()[-1].status, 'ACCEPTED')                  # still repeating
        self.tick(1100)
        self.tick(1100)
        receipt = self.acts()[-1]
        self.assertEqual((receipt.status, receipt.before, receipt.observed), ('DONE', 2, 2))
        self.assertEqual(self.g.tries, 3)
        nobody = hostile_request('INFAI_NINGUEM', 'AR0406', owned={'INFAI_NINGUEM'},
                                 action_id='8888888888')
        self.serve(nobody)
        self.tick()
        self.assertEqual(self.acts()[-1].reason, 'NOT_FOUND')
        with self.assertRaises(ActionError):
            hostile_request('Bernard', 'AR0406', owned={'Bernard'})

    def test_refusals(self):
        self.g.files['INFAIACT'] = ('INFAI_ACT_Request = {action_id = "abcdef0123", '
                                    'op = "DESPAWN", area = "AR0406", name = "Bernard", '
                                    'cre = "", x = -1, y = -1, facing = 0}')
        self.tick()
        self.assertEqual(self.acts()[-1].reason, 'BAD_REQUEST')        # not one of ours
        elsewhere = spawn_request('IAP3TEST', 'AR0300', templates=TEMPLATES, action_id='1111111111')
        self.serve(elsewhere)
        self.tick()
        self.assertEqual(self.acts()[-1].reason, 'WRONG_AREA')
        missing = despawn_request('INFAI_SUMIU', 'AR0406', owned={'INFAI_SUMIU'},
                                  action_id='3333333333')
        self.serve(missing)
        self.tick()
        self.assertEqual(self.acts()[-1].reason, 'NOT_FOUND')
        self.assertEqual(self.queued(), [])
        self.g.files['INFAIACT'] = PLACEHOLDER_ACT
        self.tick()
        self.assertEqual(len(self.acts()), 3)


class StaticTests(unittest.TestCase):
    def setUp(self):
        self.raw = MODULE.read_text(encoding='utf-8')
        self.code = strip_lua(self.raw)

    def test_only_allowlisted_engine_functions(self):
        used = set(re.findall(r'\b(?:EEex|Infinity)_\w+', self.code))
        self.assertEqual(used - ALLOWED, set())

    def test_no_forbidden_capabilities(self):
        self.assertIsNone(FORBIDDEN.search(self.code), FORBIDDEN.search(self.code))

    def test_actions_come_from_fixed_templates(self):
        self.assertEqual(re.findall(r"string\.format\('(\w+)\(", self.raw),
                         ['CreateCreature', 'MoveToPoint', 'Attack', 'SpellRES', 'LeaveAreaLUA',
                          'SetGlobal', 'AddJournalEntry', 'GiveGoldForce', 'AddexperienceParty',
                          # ADR-0157: travel between regions, each from one fixed template
                          'AddWorldmapAreaFlag', 'SetWorldmap'])
        # ADR-0153: our variables and the journal, each from one fixed template
        self.assertEqual(self.raw.count('SetGlobal("%s","GLOBAL",%d)'), 1)
        self.assertEqual(self.raw.count('AddJournalEntry(%d,%s)'), 1)
        # ADR-0152 (adjustment): ours attack ours by script name, from one fixed template
        self.assertEqual(self.raw.count('Attack("%s")'), 1)
        # ADR-0160: our spells from one fixed template (SpellRES casts only what is memorized),
        # at the nearest enemy or at itself, and never a forced spell
        self.assertEqual(self.raw.count('SpellRES("%s",%s)'), 1)
        self.assertEqual(re.findall(r'"(Myself|NearestEnemyOf\(Myself\))"', self.raw),
                         ['Myself', 'NearestEnemyOf(Myself)'])
        self.assertNotRegex(self.raw, r'["\'](?:Really)?ForceSpell|["\']Spell\(')
        # ADR-0148: the walk and the reward, each from one fixed template, numbers only
        self.assertEqual(self.raw.count("'MoveToPoint([%d.%d])'"), 1)
        self.assertEqual(self.raw.count("'GiveGoldForce(%d)'"), 1)
        self.assertEqual(self.raw.count("'AddexperienceParty(%d)'"), 1)
        # ADR-0146: a passage only into or out of an area of ours, from one fixed template
        self.assertEqual(self.raw.count('LeaveAreaLUA("%s","",[%d.%d],%d)'), 1)
        # ADR-0157: the atlas travel uses the game's own world map travel; it only switches the
        # region map and lights the arrival
        self.assertEqual(self.raw.count('\'SetWorldmap("%s")\''), 1)
        self.assertEqual(self.raw.count('\'AddWorldmapAreaFlag("%s",%d)\''), 1)
        self.assertNotIn(':set(', self.code)
        # ADR-0158, item 9: the only engine fields the module writes are the five proven in S3c
        written = set(re.findall(r'\.(m_\w+)\s*=(?!=)', self.code))
        self.assertLessEqual(written, {'m_strLabel', 'm_strAreaName', 'm_mapLocationX',
                                       'm_mapLocationY', 'm_dwFlags'})
        self.assertEqual(written, {'m_strLabel'})
        self.assertNotIn('AdvanceTime', self.code)
        self.assertIn('"^IA%d%d%d%d$"', self.raw)
        self.assertIn('CreateCreature("%s",[%d.%d],%d)', self.raw)     # ACTION.IDS: no name
        self.assertIn('"^IA[A-Z0-9]+$"', self.raw)                       # only our files
        # EEex does "bCheckForLineOfSight or 1": false would turn the check ON (lab, S1x)
        self.assertIn('"[ANYONE]", INFAI_ACT_RANGE, 0, 0)', self.raw)
        self.assertNotRegex(self.code, r'GetAllOfTypeStringInRange\([^)]*false')
        # the engine's search radius is a signed 16-bit value: 65535 would be -1 (lab, S1x)
        self.assertLessEqual(int(re.search(r'INFAI_ACT_RANGE = (\d+)', self.raw).group(1)), 32767)
        self.assertEqual(self.raw.count('"DestroySelf()"'), 1)
        self.assertEqual(self.raw.count('"Enemy()"'), 1)                   # ADR-0142
        self.assertEqual(self.raw.count('"ClearActions(Myself)"'), 1)     # CR-2026-055
        # INSTANT.IDS actions run at once: a queue on the leader is lost in a fight (lab, ADR-0142);
        # only EscapeArea() (ADR-0144) and MoveToPoint() (ADR-0148), which walk, and SpellRES()
        # (ADR-0160), which takes the casting time, are queued, on our own creatures
        self.assertEqual(self.raw.count('QueueResponseString'), 4)
        self.assertEqual(self.raw.count('EEex_Action_QueueResponseStringOnAIBase, action, sprite'), 2)
        self.assertIn('EEex_Action_QueueResponseStringOnAIBase, "EscapeArea()", sprite', self.raw)
        self.assertEqual(self.raw.count('"EscapeArea()"'), 1)
        # CALL only shows a line of dialog.tlk over a head (ADR-0144): one call, no other option
        self.assertEqual(self.raw.count('EEex_Sprite_DisplayTextRef'), 1)
        self.assertIn('EEex_Sprite_DisplayTextRef, sprite, strref, { overHead = true })',
                      self.raw)
        self.assertNotRegex(self.code, r'SetGlobal|ActionOverride|StartCutScene|GiveItem|Kill\(|Ally\(')

    def test_never_assigns_to_engine_state(self):
        for src_line in self.code.splitlines():
            for lhs in re.findall(r'([\w.\[\]:]+)\s*=(?!=)', src_line):
                if src_line.strip().startswith(('if ', 'elseif ', 'for ')):
                    continue
                if lhs == 'overHead' and '{ overHead = true }' in src_line:
                    continue              # a key of the options table of CALL, not engine state
                if src_line.strip() == 'buildQuestsTable = function()':
                    continue              # the one hook, ADR-0153: test_quest_tab_hook below
                if re.fullmatch(r'ud\.(m_strLabel|m_strAreaName|m_mapLocationX|m_mapLocationY|'
                                r'm_dwFlags)', lhs):
                    continue              # ADR-0158, item 9: the five proven world map fields
                with self.subTest(line=src_line.strip()):
                    self.assertNotRegex(lhs, r'\.m_|:|EngineGlobals')
                    root = lhs.split('.')[0].split('[')[0]
                    self.assertTrue(root.startswith(('INFAI_', 'infai_')) or root.islower(), lhs)

    def test_quest_tab_hook(self):
        # ADR-0153 (test): the only game function the module wraps. The game's table is built
        # first, as it was; then ours are added from INFAIJRL; wrapped once.
        self.assertEqual(self.code.count('buildQuestsTable = function()'), 1)
        self.assertIn('INFAI_JRL_Base = buildQuestsTable', self.raw)
        self.assertRegex(self.raw, r'buildQuestsTable = function\(\)\s+INFAI_JRL_Base\(\)\s+'
                                   r'pcall\(infai_jrl_add\)\s+end')
        self.assertIn('if INFAI_JRL_Base ~= nil or type(buildQuestsTable) ~= "function"', self.raw)

    def test_menu_is_bound_to_the_module(self):
        menu = MENU.read_text(encoding='utf-8')
        self.assertIn('INFAI_ACT_Menu', menu)
        self.assertIn('INFAI_ACT_Tick()', menu)
        self.assertIn('"INFAIAM"', self.raw)


if __name__ == '__main__':
    unittest.main()

# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 3a: the generated world map, on synthetic WMP files (no game data)."""
from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.formats import GameDataError, parse_are_entrances, parse_wmp  # noqa: E402
from infinity_ai.geography.save_migration import plan_migration  # noqa: E402
from infinity_ai.geography.world_map_build import (  # noqa: E402
    MapBuildError, build_world_map, sha256,
)

DIRS = {'north': 0x50, 'west': 0x58, 'south': 0x60, 'east': 0x68}


def wmp(areas, links):
    """areas: (resref, flags, x, y, caption, {direction: [link indexes]});
    links: (target index, hours). Each link record carries a marker in its unused tail."""
    head = bytearray(0xB8)
    head[0:8] = b'MAPIMG\0\0'
    off_areas = 16 + 0xB8
    off_links = off_areas + 0xF0 * len(areas)
    struct.pack_into('<4I', head, 0x20, len(areas), off_areas, off_links, len(links))
    out = b''
    for resref, flags, x, y, caption, ranges in areas:
        a = bytearray(0xF0)
        a[0:8] = resref.encode('latin-1').ljust(8, b'\0')
        struct.pack_into('<6I', a, 0x30, flags, 0, x, y, caption, 0xFFFFFFFF)
        a[0xEF] = 0x5A                                   # a byte the reader does not interpret
        for d, idx in ranges.items():
            struct.pack_into('<2I', a, DIRS[d], idx[0] if idx else 0, len(idx))
        out += bytes(a)
    for n, (target, hours) in enumerate(links):
        link = bytearray(0xD8)
        struct.pack_into('<I', link, 0, target)
        struct.pack_into('<I', link, 0x24, hours // 4)
        link[0xD7] = n                                   # the marker
        out += bytes(link)
    return b'WMAPV1.0' + struct.pack('<2I', 1, 16) + bytes(head) + out


# AR0020 (top) <-> AR0700 (bottom); PF0062 alone; AR2500 a quest place, reachable in the build.
AREAS = [
    ('AR0020', 0x5, 100, 50, 7, {'south': [0, 1]}),
    ('AR0700', 0x5, 120, 300, 8, {'north': [2]}),
    ('PF0062', 0x4, 500, 500, 9, {}),
    ('AR2500', 0x5, 300, 200, 10, {'east': [3]}),
]
LINKS = [(1, 40), (3, 12), (0, 40), (1, 8)]
CLASSES = {'areas': [
    {'resref': 'AR0020', 'class': 'LOCALITY'}, {'resref': 'AR0700', 'class': 'LOCALITY'},
    {'resref': 'PF0062', 'class': 'REMOVE'}, {'resref': 'AR2500', 'class': 'QUEST_PLACE'}]}


def corrections(base, **over):
    c = {'schema': 'infinity-ai.map-corrections.v1', 'base_wmp_sha256': sha256(base),
         'remove': ['PF0062'], 'move': {'AR0700': [130, 310]}, 'close_quest_places': True,
         'order': 'y_desc'}
    c.update(over)
    return c


def links_of(m, area):
    """(direction, target resref, hours, marker) of one area's links."""
    out = []
    for rng in area.link_ranges:
        for k in range(rng.first_index, rng.first_index + rng.count):
            link = m.links[k]
            out.append((rng.direction, m.areas[link.target_area_index].resref.upper(),
                        link.travel_time_div4 * 4))
    return sorted(out)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.base = wmp(AREAS, LINKS)
        self.out, self.summary = build_world_map(self.base, CLASSES, corrections(self.base),
                                                 {'AR0020': 900, 'AR2500': 950})
        self.m = parse_wmp(self.out)[0]
        self.areas = {a.resref.upper(): a for a in self.m.areas}

    def test_order_removal_and_links_keep_their_targets(self):
        self.assertEqual([a.resref for a in self.m.areas], ['AR0700', 'AR2500', 'AR0020'])
        self.assertEqual(links_of(self.m, self.areas['AR0020']),
                         [('south', 'AR0700', 40), ('south', 'AR2500', 12)])
        self.assertEqual(links_of(self.m, self.areas['AR0700']), [('north', 'AR0020', 40)])
        self.assertEqual(links_of(self.m, self.areas['AR2500']), [('east', 'AR0700', 8)])
        self.assertEqual(self.summary['removed'], ['PF0062'])
        self.assertEqual((self.summary['areas'], self.summary['links']), (3, 4))

    def test_corrections_on_the_areas(self):
        self.assertEqual((self.areas['AR0700'].x, self.areas['AR0700'].y), (130, 310))
        self.assertEqual(self.areas['AR2500'].flags, 0x1)          # quest place: no bit 4
        self.assertEqual(self.areas['AR0020'].flags, 0x5)          # locality: as it was
        self.assertEqual(self.summary['closed'], ['AR2500'])
        self.assertEqual(self.areas['AR0020'].caption_strref, 900)  # its pt-BR label
        self.assertEqual(self.areas['AR2500'].caption_strref, 10)   # not a locality: untouched
        self.assertEqual(self.areas['AR0700'].caption_strref, 8)    # no name given: untouched

    def test_unread_bytes_are_kept(self):
        off_areas = struct.unpack_from('<I', self.out, 16 + 0x24)[0]
        off_links = struct.unpack_from('<I', self.out, 16 + 0x28)[0]
        self.assertTrue(all(self.out[off_areas + 0xF0 * i + 0xEF] == 0x5A for i in range(3)))
        markers = sorted(self.out[off_links + 0xD8 * i + 0xD7] for i in range(4))
        self.assertEqual(markers, [0, 1, 2, 3])                     # every link record kept
        self.assertEqual(self.out[16:24], self.base[16:24])         # the map's own fields

    def test_same_input_same_output(self):
        again, _ = build_world_map(self.base, CLASSES, corrections(self.base),
                                   {'AR0020': 900, 'AR2500': 950})
        self.assertEqual(again, self.out)

    def test_keep_order_without_changes_reads_the_same(self):
        out, _ = build_world_map(self.base, CLASSES, corrections(
            self.base, remove=[], move={}, close_quest_places=False, order='keep'))
        a, b = parse_wmp(out)[0], parse_wmp(self.base)[0]
        self.assertEqual(a.areas, b.areas)
        self.assertEqual(a.links, b.links)

    def test_same_place_hides_one_under_the_other(self):
        areas = AREAS + [('IW1000', 0x7, 700, 90, 11, {})]
        classes = {'areas': CLASSES['areas'] + [{'resref': 'IW1000', 'class': 'LOCALITY'}]}
        base = wmp(areas, LINKS)
        out, summary = build_world_map(base, classes, corrections(
            base, same_place={'IW1000': 'AR0700'}), {'AR0020': 900, 'IW1000': 990})
        got = {a.resref.upper(): a for a in parse_wmp(out)[0].areas}
        hidden = got['IW1000']
        self.assertEqual((hidden.x, hidden.y), (130, 310))          # under the moved AR0700
        self.assertEqual(hidden.flags, 0)                            # never shown
        self.assertIsNone(hidden.caption_strref)                     # no label (-1)
        self.assertEqual(summary['hidden'], ['IW1000'])
        for bad in ({'IW1000': 'IW1000'}, {'IW1000': 'PF0062'}, {'ZZ0001': 'AR0700'},
                    {'AR0700': 'AR0020'}):                           # self, removed, unknown, moved
            with self.assertRaises(MapBuildError):
                build_world_map(base, classes, corrections(base, same_place=bad))

    def test_refusals(self):
        with self.assertRaises(MapBuildError):                      # another base file
            build_world_map(self.base + b'x', CLASSES, corrections(self.base))
        with self.assertRaises(MapBuildError):                      # still a link target
            build_world_map(self.base, CLASSES, corrections(self.base, remove=['AR2500']))
        with self.assertRaises(MapBuildError):                      # not on the map
            build_world_map(self.base, CLASSES, corrections(self.base, move={'ZZ0001': [1, 1]}))
        with self.assertRaises(MapBuildError):
            build_world_map(self.base, CLASSES, corrections(self.base, order='random'))
        with self.assertRaises(MapBuildError):
            build_world_map(self.base, CLASSES, {**corrections(self.base), 'schema': 'x'})


# Slice 3b: NW1000 and IW1000 linked to each other; IW1000 hidden under AR0700; NW1100 alone.
ROAD_AREAS = AREAS + [
    ('NW1000', 0x5, 600, 60, 12, {'west': [4]}),
    ('IW1000', 0x5, 700, 90, 11, {'east': [5]}),
    ('NW1100', 0x5, 610, 70, 13, {}),
]
ROAD_LINKS = LINKS + [(5, 12), (4, 12)]
ROAD_CLASSES = {'areas': CLASSES['areas'] + [
    {'resref': r, 'class': 'LOCALITY'} for r in ('NW1000', 'IW1000', 'NW1100')]}
ENTRANCES = {'AR0020': ['EXIT_E'], 'AR0700': ['FROMN'], 'NW1000': ['EXITW']}


def road_links(m, area):
    """(direction, target resref, hours, entrance, default entry) of one area's links."""
    out = []
    for rng in area.link_ranges:
        for k in range(rng.first_index, rng.first_index + rng.count):
            link = m.links[k]
            out.append((rng.direction, m.areas[link.target_area_index].resref.upper(),
                        link.travel_time_div4 * 4, link.target_entrance, link.default_entrance))
    return sorted(out)


class RoadTests(unittest.TestCase):
    def setUp(self):
        self.base = wmp(ROAD_AREAS, ROAD_LINKS)

    def build(self, **over):
        return self.build_on(self.base, **over)

    def build_on(self, base, **over):
        c = corrections(base, same_place={'IW1000': 'AR0700'}, **over)
        out, summary = build_world_map(base, ROAD_CLASSES, c, None, ENTRANCES)
        m = parse_wmp(out)[0]
        return m, {a.resref.upper(): a for a in m.areas}, summary

    def test_hidden_links_move_to_the_area_shown(self):
        m, areas, summary = self.build()
        self.assertIn(('east', 'NW1000', 12), [r[:3] for r in road_links(m, areas['AR0700'])])
        into = [r for r in road_links(m, areas['NW1000']) if r[1] == 'AR0700']
        self.assertEqual(into, [('west', 'AR0700', 12, 'FROMN', 0)])
        self.assertEqual(summary['transferred'], [('AR0700', 'NW1000'), ('NW1000', 'AR0700')])
        self.assertEqual(summary['components'], [3, 1])            # NW1100 still alone

    def test_a_new_road_both_ways(self):
        m, areas, summary = self.build(links=[
            {'from': 'AR0020', 'to': 'NW1100', 'hours': 16, 'entrance_to': 'FROMWEST'}])
        self.assertIn(('east', 'NW1100', 16, 'FROMWEST', 8), road_links(m, areas['AR0020']))
        self.assertEqual(road_links(m, areas['NW1100']), [('west', 'AR0020', 16, 'EXIT_E', 2)])
        self.assertEqual(summary['added'], [['AR0020', 'NW1100', 16]])
        self.assertEqual(summary['components'], [4])

    def test_one_way_road(self):
        m, areas, _ = self.build(links=[{'from': 'NW1100', 'to': 'AR0020', 'hours': 4,
                                         'two_way': False}])
        self.assertEqual(road_links(m, areas['NW1100']), [('west', 'AR0020', 4, 'EXIT_E', 2)])
        self.assertNotIn('NW1100', [r[1] for r in road_links(m, areas['AR0020'])])

    def test_the_missing_direction_of_a_one_way_link(self):
        # NW1000 -> AR0020 exists, AR0020 -> NW1000 does not (a one-way link, as in the PoF)
        base = wmp(ROAD_AREAS, LINKS + [(0, 8), (4, 12)])
        m, areas, _ = self.build_on(base, links=[{'from': 'AR0020', 'to': 'NW1000', 'hours': 8,
                                                  'two_way': False, 'entrance_to': 'X'}])
        self.assertIn(('east', 'NW1000', 8, 'X', 8), road_links(m, areas['AR0020']))
        self.assertIn(('west', 'AR0020', 8), [r[:3] for r in road_links(m, areas['NW1000'])])
        for bad in ({'from': 'AR0020', 'to': 'NW1000', 'hours': 8, 'entrance_to': 'X'},  # both ways
                    {'from': 'NW1000', 'to': 'AR0020', 'hours': 8, 'two_way': False}):  # exists
            with self.subTest(bad=bad), self.assertRaises(MapBuildError):
                self.build_on(base, links=[bad])

    def test_retime_changes_both_directions(self):
        m, areas, summary = self.build(retime=[{'from': 'AR0700', 'to': 'AR0020', 'hours': 48}])
        self.assertIn(('south', 'AR0700', 48), [r[:3] for r in road_links(m, areas['AR0020'])])
        self.assertEqual([r[:3] for r in road_links(m, areas['AR0700']) if r[1] == 'AR0020'],
                         [('north', 'AR0020', 48)])
        self.assertEqual(summary['retimed'], [['AR0700', 'AR0020', 48]])

    def test_the_way_back_of_a_one_way_road_of_the_game(self):
        # NW1000 -> AR0020 in the game, 8 h, with encounters; no way back.
        base = bytearray(wmp(ROAD_AREAS, LINKS + [(0, 8), (4, 12)]))
        off_links = struct.unpack_from('<I', base, 16 + 0x28)[0]
        game = off_links + 0xD8 * 4                          # the NW1000 -> AR0020 record
        base[game + 0x2C:game + 0x34] = b'RNDENC1\0'
        struct.pack_into('<I', base, game + 0x54, 30)
        base = bytes(base)
        m, areas, summary = self.build_on(base, reverse=[{'from': 'NW1000', 'to': 'AR0020'}])
        back = [k for rng in areas['AR0020'].link_ranges
                for k in range(rng.first_index, rng.first_index + rng.count)
                if m.areas[m.links[k].target_area_index].resref.upper() == 'NW1000']
        self.assertEqual(len(back), 1)
        link = m.links[back[0]]
        self.assertEqual(link.travel_time_div4 * 4, 8)                     # the game's hours
        self.assertEqual(link.random_encounter_probability, 30)            # and its encounters
        self.assertEqual(link.random_encounter_resrefs[0], 'RNDENC1')
        self.assertIn(('east', 'NW1000', 8, 'EXITW', 8),                   # NW1000's own entrance
                      road_links(m, areas['AR0020']))
        self.assertEqual(summary['reversed'], [['AR0020', 'NW1000', 8]])
        m2, areas2, _ = self.build_on(base, reverse=[
            {'from': 'NW1000', 'to': 'AR0020', 'entrance_from': 'FROMWM'}])
        self.assertIn(('east', 'NW1000', 8, 'FROMWM', 8), road_links(m2, areas2['AR0020']))
        for bad in ({'from': 'AR0020', 'to': 'NW1000'},             # no game link that way
                    {'from': 'AR0700', 'to': 'AR0020'},             # already both ways
                    {'from': 'NW1000', 'to': 'AR2500'},             # quest place
                    {'from': 'NW1000', 'to': 'ZZ0001'}):            # not on the map
            with self.subTest(bad=bad), self.assertRaises(MapBuildError):
                self.build_on(base, reverse=[bad])

    def test_refusals(self):
        bad_links = [
            {'from': 'AR0020', 'to': 'AR2500', 'hours': 8},         # quest place
            {'from': 'AR0020', 'to': 'IW1000', 'hours': 8},         # hidden
            {'from': 'AR0020', 'to': 'PF0062', 'hours': 8},         # removed
            {'from': 'AR0020', 'to': 'AR0700', 'hours': 8},         # already linked
            {'from': 'AR0020', 'to': 'NW1100', 'hours': 6},         # not a multiple of 4
            {'from': 'AR0020', 'to': 'ZZ0001', 'hours': 8},         # not on the map
            {'from': 'NW1000', 'to': 'NW1100', 'hours': 0},         # no entrance known for NW1100
        ]
        for bad in bad_links:
            with self.subTest(bad=bad), self.assertRaises(MapBuildError):
                self.build(links=[bad])
        for bad in ({'from': 'AR0020', 'to': 'NW1100', 'hours': 8},   # no link to retime
                    {'from': 'AR0020', 'to': 'AR0700', 'hours': 6}):
            with self.subTest(bad=bad), self.assertRaises(MapBuildError):
                self.build(retime=[bad])

    def test_a_save_with_the_same_areas_and_other_links_is_migrated(self):
        old, _ = build_world_map(self.base, ROAD_CLASSES,
                                 corrections(self.base, same_place={'IW1000': 'AR0700'}),
                                 None, ENTRANCES)
        new, _ = build_world_map(self.base, ROAD_CLASSES, corrections(
            self.base, same_place={'IW1000': 'AR0700'},
            links=[{'from': 'NW1100', 'to': 'NW1000', 'hours': 0, 'entrance_to': 'X',
                    'entrance_from': 'Y'}]),
            None, ENTRANCES)
        self.assertTrue(plan_migration(old, old)['same_map'])
        self.assertFalse(plan_migration(old, new)['same_map'])


# The sea slice: AR0020 a port; PF0041 an island (sea crossing, reachable in the build) with its
# twin PF4001 at the same point; PF0014 a sea crossing with only the way out to PF0033.
SEA_AREAS = AREAS + [
    ('PF0041', 0x5, 20, 40, 20, {'east': [4]}),
    ('PF4001', 0x5, 20, 40, 21, {}),
    ('PF0033', 0x5, 400, 60, 22, {}),
    ('PF0014', 0x5, 380, 30, 23, {'east': [5]}),
]
SEA_LINKS = LINKS + [(5, 8), (6, 12)]
SEA_CLASSES = {'areas': CLASSES['areas'] + [
    {'resref': 'PF0041', 'class': 'SEA_CROSSING'}, {'resref': 'PF4001', 'class': 'SEA_CROSSING'},
    {'resref': 'PF0033', 'class': 'LOCALITY'}, {'resref': 'PF0014', 'class': 'SEA_CROSSING'}]}
SEA_ENTRANCES = {'AR0020': ['EXIT_E'], 'PF0041': ['ExitNE'], 'PF0014': ['ExitS']}


class SeaTests(unittest.TestCase):
    def build(self, **over):
        base = wmp(SEA_AREAS, SEA_LINKS)
        c = corrections(base, close_sea_crossings=True, same_place={'PF4001': 'PF0041'}, **over)
        out, summary = build_world_map(base, SEA_CLASSES, c, {'PF0041': 960, 'AR0020': 900},
                                       SEA_ENTRANCES)
        m = parse_wmp(out)[0]
        return m, {a.resref.upper(): a for a in m.areas}, summary

    def test_sea_crossings_start_closed_with_their_label(self):
        _, areas, summary = self.build()
        self.assertEqual(areas['PF0041'].flags, 0x1)               # visible, not reachable
        self.assertEqual(areas['PF0014'].flags, 0x1)
        self.assertEqual(areas['AR2500'].flags, 0x1)               # the quest place too
        self.assertEqual(areas['AR0020'].flags, 0x5)               # the port as it was
        self.assertEqual(summary['closed_sea'], ['PF0014', 'PF0041'])
        self.assertEqual(areas['PF0041'].caption_strref, 960)      # its pt-BR label
        self.assertEqual(areas['PF4001'].flags, 0)                 # hidden under PF0041

    def test_without_the_switch_they_stay_as_in_the_build(self):
        base = wmp(SEA_AREAS, SEA_LINKS)
        out, summary = build_world_map(base, SEA_CLASSES, corrections(base), None, SEA_ENTRANCES)
        areas = {a.resref.upper(): a for a in parse_wmp(out)[0].areas}
        self.assertEqual(areas['PF0041'].flags, 0x5)
        self.assertEqual(summary['closed_sea'], [])

    def test_the_route_from_the_port(self):
        m, areas, summary = self.build(links=[
            {'from': 'AR0020', 'to': 'PF0041', 'hours': 120},
            {'from': 'PF0033', 'to': 'PF0014', 'hours': 12, 'two_way': False}])
        self.assertIn(('west', 'PF0041', 120, 'ExitNE', 2), road_links(m, areas['AR0020']))
        self.assertIn(('east', 'AR0020', 120, 'EXIT_E', 8), road_links(m, areas['PF0041']))
        self.assertIn(('north', 'PF0014', 12, 'ExitS', 4), road_links(m, areas['PF0033']))
        self.assertEqual(summary['added'], [['AR0020', 'PF0041', 120], ['PF0033', 'PF0014', 12]])
        # by land the island stays apart; the sea joins it to the port's group
        self.assertEqual(summary['land_components'], [2, 1])
        self.assertEqual(summary['components'], [3, 2])


def place(resref='IA0010', access='OPEN', **over):
    p = {'resref': resref, 'name': 'Posto do Manto Vermelho', 'x': 400, 'y': 120,
         'class': 'LOCALITY', 'access': access, 'icon_like': 'AR0020',
         'links': [{'to': 'AR0700', 'hours': 168, 'entrance_from': 'ExitN', 'entrance_to': 'EXIT_E',
                    'evidence': {'kind': 'estimate'}}] if access == 'OPEN' else [],
         'evidence': {'kind': 'campaign'}}
    p.update(over)
    return p


class NewPlaceTests(unittest.TestCase):
    """CR-2026-050: new places of ours on the map, open or closed."""

    def setUp(self):
        base = bytearray(wmp(AREAS, LINKS))
        struct.pack_into('<2I', base, 16 + 0x08, 1000, 800)        # the picture's size
        self.base = bytes(base)

    def build(self, places, captions=None):
        return build_world_map(self.base, CLASSES, corrections(self.base, add=places),
                               {'AR0020': 900, **(captions or {})})

    def test_an_open_place_and_a_closed_one(self):
        out, summary = self.build([place(), place('IA0101', 'CLOSED', name='Asbravn', x=600, y=700)],
                                  {'IA0010': 980, 'IA0101': 981})
        m = parse_wmp(out)[0]
        got = {a.resref.upper(): a for a in m.areas}
        posto, asbravn, like = got['IA0010'], got['IA0101'], got['AR0020']
        self.assertEqual((posto.x, posto.y, posto.flags), (400, 120, 0x7))   # reachable
        self.assertEqual((asbravn.x, asbravn.y, asbravn.flags), (600, 700, 0x1))  # visible only
        self.assertEqual((posto.caption_strref, asbravn.caption_strref), (980, 981))
        self.assertIsNone(posto.tooltip_strref)
        self.assertEqual(posto.icon_index, like.icon_index)
        self.assertEqual(posto.short_name_resref.upper(), 'IA0010')
        self.assertEqual(links_of(m, posto), [('west', 'AR0700', 168)])      # its road, not AR0020's
        self.assertIn(('east', 'IA0010', 168), links_of(m, got['AR0700']))
        self.assertEqual(links_of(m, asbravn), [])
        self.assertEqual([a.resref for a in m.areas],                       # bottom to top
                         ['IA0101', 'AR0700', 'AR2500', 'IA0010', 'AR0020'])
        self.assertEqual(summary['new_places'], [['IA0010', 'OPEN'], ['IA0101', 'CLOSED']])
        self.assertIn(['IA0010', 'AR0700', 168], summary['added'])
        road = [m.links[k] for rg in posto.link_ranges for k in range(rg.first_index,
                                                                      rg.first_index + rg.count)]
        back = [m.links[k] for rg in got['AR0700'].link_ranges
                for k in range(rg.first_index, rg.first_index + rg.count)
                if m.areas[m.links[k].target_area_index].resref == 'IA0010']
        self.assertEqual(back[0].target_entrance, 'ExitN')
        self.assertEqual(road[0].target_entrance, 'EXIT_E')

    def test_refusals(self):
        bad = [
            [place(resref='AR9999')],                                   # not ours
            [place(), place()],                                         # twice
            [place(resref='AR0020')],                                   # not ours, on the map
            [place(name=' ')],
            [place(x=-1)], [place(x=1000)], [place(y=900)],             # off the picture
            [place(access='MAYBE')],
            [place(**{'class': 'QUEST_PLACE'})],
            [place(links=[])],                                          # open without a road
            [place('IA0101', 'CLOSED', links=[{'to': 'AR0700', 'hours': 8, 'evidence': {}}])],
            [place(links=[{'to': 'AR0700', 'hours': 10, 'evidence': {}}])],   # not a multiple of 4
            [place(links=[{'to': 'AR0700', 'hours': 8}])],              # no evidence
            [place(links=[{'to': 'AR2500', 'hours': 8, 'evidence': {}}])],    # a quest place
            [place(links=[{'to': 'PF0062', 'hours': 8, 'evidence': {}}])],    # removed
            [place(icon_like='PF0062')], [place(icon_like='ZZ0000')], [place(icon_like=None)],
            [place(evidence=None)],
        ]
        for places in bad:
            with self.subTest(places=places), self.assertRaises(MapBuildError):
                self.build(places, {'IA0010': 980})

    def test_with_added_extends_the_classes_for_the_tools(self):
        from infinity_ai.geography.world_map_build import with_added
        c = {'add': [place(), place('IA0101', 'CLOSED', name='Asbravn')]}
        got = with_added(CLASSES, c)['areas'][-2:]
        self.assertEqual(got, [
            {'resref': 'IA0010', 'class': 'LOCALITY', 'name': 'Posto do Manto Vermelho', 'closed': False},
            {'resref': 'IA0101', 'class': 'LOCALITY', 'name': 'Asbravn', 'closed': True}])
        self.assertEqual(len(CLASSES['areas']), 4)                      # the curated file untouched
        with self.assertRaises(MapBuildError):
            with_added({'areas': [{'resref': 'IA0010', 'class': 'QUEST_PLACE'}]}, c)

    def test_the_real_corrections_place_the_vale(self):
        import json
        c = json.loads((ROOT / 'knowledge' / 'geography' / '1369-DR'
                        / 'correcoes-mapa.v1.json').read_text(encoding='utf-8'))
        from infinity_ai.geography.world_map_build import added_places
        got = {p['resref']: p for p in added_places(c)}
        self.assertEqual(sorted(got), ['IA0010', 'IA0101', 'IA0102', 'IA0103', 'IA0104', 'IA0105'])
        self.assertEqual([r for r, p in sorted(got.items()) if p['access'] == 'OPEN'], ['IA0010'])
        self.assertEqual([(l['to'], l['hours']) for l in got['IA0010']['links']], [('BD2000', 192)])


class AreEntranceTests(unittest.TestCase):
    def test_entrance_names_in_file_order(self):
        data = bytearray(0x100 + 2 * 0x68)
        data[0:8] = b'AREAV1.0'
        struct.pack_into('<2I', data, 0x68, 0x100, 2)
        data[0x100:0x106] = b'EXIT_N'
        data[0x168:0x16E] = b'FROM_S'
        self.assertEqual(parse_are_entrances(bytes(data)), ('EXIT_N', 'FROM_S'))
        struct.pack_into('<I', data, 0x6C, 3)
        with self.assertRaises(GameDataError):                    # table past the end
            parse_are_entrances(bytes(data))
        with self.assertRaises(GameDataError):
            parse_are_entrances(b'AREAV9.9' + bytes(0x100))


if __name__ == '__main__':
    unittest.main()

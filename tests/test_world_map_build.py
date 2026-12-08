# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 slice 3a: the generated world map, on synthetic WMP files (no game data)."""
from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.formats import parse_wmp  # noqa: E402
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


if __name__ == '__main__':
    unittest.main()

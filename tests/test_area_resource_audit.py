# SPDX-License-Identifier: Apache-2.0
import struct
from test_gamedata import FakeInstall, build_biff, build_key
from infinity_ai.gamedata.area_audit import audit_areas, parse_are_geography, write_audit
from infinity_ai.gamedata.inventory import build_inventory
from infinity_ai.gamedata.formats import AREA_TYPE, WMP_TYPE
from infinity_ai.gamedata.source import GameDataError
from test_gamedata import build_wmp, NO_STRREF

FP = 'sha256:' + 'ab'*32


def area(target='', entrance=''):
    data = bytearray(0x11C + 0x68 + 0xC4)
    data[:8] = b'AREAV1.0'
    data[8:16] = b'ZZMAP'.ljust(8, bytes(1))
    struct.pack_into('<II', data, 0x68, 0x11C, 1)
    data[0x11C:0x120] = b'Gate'
    struct.pack_into('<HHH', data, 0x11C+32, 10, 20, 1)
    if target:
        b = 0x11C+0x68
        struct.pack_into('<H', data, 0x5A, 1)
        struct.pack_into('<I', data, 0x5C, b)
        struct.pack_into('<H', data, b+0x20, 2)
        data[b+0x38:b+0x40] = target.encode().ljust(8, bytes(1))
        data[b+0x40:b+0x60] = entrance.encode().ljust(32, bytes(1))
    return bytes(data)


class AreaAuditTests(FakeInstall):
    def test_real_reader_on_synthetic_install(self):
        wmp = build_wmp([(0, 2, [('AR0300', 0, NO_STRREF), ('AR0700', 1, NO_STRREF)])])
        (self.root/'data'/'AREAS.bif').write_bytes(build_biff([
            (0, AREA_TYPE, area('AR0602', 'Gate')), (1, AREA_TYPE, area()),
            (2, WMP_TYPE, wmp)]))
        (self.root/'override'/'AR9999.ARE').write_bytes(b'unsupported')
        inv = build_inventory(self.source, language='pt_BR', build_fingerprint=FP).to_json()
        result = audit_areas(self.source, inv, build_fingerprint=FP)
        records = {r['resref']:r for r in result['records']}
        self.assertEqual(result['summary']['candidates'], 4)
        self.assertEqual(records['AR0300']['metadata']['travel_regions'][0]['entrance_status'], 'MATCH')
        self.assertEqual(records['AR0700']['status'], 'NOT_LISTED')
        self.assertEqual(records['AR9999']['status'], 'READ_UNSUPPORTED_OR_INVALID')
        self.assertEqual(result['summary']['homologated'], 0)
        self.assertEqual(result, audit_areas(self.source, inv, build_fingerprint=FP))
        output = write_audit(result, self.root)
        self.assertEqual(output, write_audit(result, self.root))
        with self.assertRaises(GameDataError):
            audit_areas(self.source, inv, build_fingerprint='sha256:'+'cd'*32)

    def test_override_precedence(self):
        (self.root/'override'/'AR0300.ARE').write_bytes(area())
        inv = build_inventory(self.source, language='pt_BR', build_fingerprint=FP).to_json()
        rec = next(r for r in audit_areas(self.source, inv, build_fingerprint=FP)['records']
                   if r['resref']=='AR0300')
        self.assertEqual(rec['origin'], 'OVERRIDE')
        self.assertTrue(rec['key_listed'])
        self.assertEqual(rec['status'], 'SELECTED_FIELDS_PARSED')

    def test_bounds(self):
        data = bytearray(area())
        struct.pack_into('<I', data, 0x68, len(data))
        with self.assertRaises(GameDataError):
            parse_are_geography(bytes(data))
        with self.assertRaises(GameDataError):
            parse_are_geography(b'AREAV1.0')

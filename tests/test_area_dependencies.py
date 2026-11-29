# SPDX-License-Identifier: Apache-2.0
import copy
import struct
import unittest
from test_gamedata import FakeInstall, build_key, build_biff, build_wmp, NO_STRREF
from test_area_resource_audit import area, FP
from infinity_ai.gamedata.area_audit import audit_areas, _digest
from infinity_ai.gamedata.inventory import build_inventory
from infinity_ai.gamedata.formats import AREA_TYPE,WMP_TYPE
from infinity_ai.gamedata.area_dependencies import (
    audit_dependencies, parse_wed_dependencies, parse_tis_dependencies,
    pvrz_name, write_dependencies,
)
from infinity_ai.gamedata.source import GameDataError
from infinity_ai.areas.wed import build_wed


class DependencyTests(FakeInstall):
    def test_formats(self):
        wed=build_wed('AR0300N',1,1,[])
        self.assertEqual(parse_wed_dependencies(wed)['overlays'][0]['max_referenced_tile'],0)
        tis=b'TIS V1  '+struct.pack('<4I',2,12,24,64)+struct.pack('<6I',0,0,0,0xffffffff,0,0)
        info=parse_tis_dependencies(tis,'AR0300N')
        self.assertEqual(info['pages'][0]['resref'],'A0300N00')
        self.assertEqual(info['black_tiles'],1)
        self.assertEqual(pvrz_name('IA0004',12),'I000412')
        self.assertIsNone(pvrz_name('ABCDEFGH',0))
        with self.assertRaises(GameDataError):
            parse_tis_dependencies(tis[:-1],'AR0300N')
        with self.assertRaises(GameDataError):
            parse_wed_dependencies(wed[:35])

    def test_audit_and_binding(self):
        wmp=build_wmp([(0,2,[('AR0300',0,NO_STRREF)])])
        (self.root/'data'/'AREAS.bif').write_bytes(build_biff([
            (0,AREA_TYPE,area('AR0602','Gate')),
            (1,AREA_TYPE,area('AR0300','Gate')),
            (2,WMP_TYPE,wmp)]))
        (self.root/'override'/'ZZMAP.WED').write_bytes(build_wed('AR0300N',1,1,[]))
        (self.root/'override'/'AR0300N.TIS').write_bytes(
            b'TIS V1  '+struct.pack('<4I',1,12,24,64)+struct.pack('<3I',0,0,0))
        (self.root/'override'/'A0300N00.PVRZ').write_bytes(b'catalog only')
        inv=build_inventory(self.source,language='pt_BR',build_fingerprint=FP).to_json()
        audit=audit_areas(self.source,inv,build_fingerprint=FP)
        registry={'schema':'infinity-ai.geographic-registry.v2','build_fingerprint':FP,
                  'language':'pt_BR','inputs':{'area_inventory_digest':audit['inventory_digest']},
                  'candidates':[{'resref':r['resref']} for r in audit['records']],
                  'subareas':[{'id':'subarea:synthetic','candidate_refs':[
                      {'resref':'AR0300','status':'LISTED'}]}]}
        registry['registry_revision']=_digest(registry)
        report=audit_dependencies(self.source,audit,registry,build_fingerprint=FP)
        self.assertEqual(report['summary']['wed_parsed'],1)
        self.assertEqual(report['summary']['tis_parsed'],1)
        self.assertEqual(report['summary']['pvrz_catalog_listed'],1)
        self.assertEqual(report['summary']['candidate_bindings'],1)
        self.assertFalse(report['candidate_bindings'][0]['playable'])
        self.assertEqual(report['summary']['homologated'],0)
        self.assertEqual(report['adjacency_hints'][0]['reciprocal_anchor_resrefs'],['AR0300'])
        self.assertEqual(report,audit_dependencies(self.source,audit,registry,build_fingerprint=FP))
        self.assertEqual(write_dependencies(report,self.root),write_dependencies(report,self.root))
        invalid=copy.deepcopy(registry)
        invalid['language']='en_US'
        with self.assertRaises(GameDataError):
            audit_dependencies(self.source,audit,invalid,build_fingerprint=FP)
        (self.root/'override'/'A0300N00.PVRZ').unlink()
        missing=audit_dependencies(self.source,audit,registry,build_fingerprint=FP)
        self.assertEqual(missing['summary']['pvrz_catalog_listed'],0)
        self.assertEqual(missing['candidate_bindings'][0]['visual_chain_status'],'REVIEW_REQUIRED')

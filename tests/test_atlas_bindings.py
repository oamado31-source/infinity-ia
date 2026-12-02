# SPDX-License-Identifier: Apache-2.0
"""SPEC-015 P4.1: a binding is BOUND only when every report of the chain is clean."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.gamedata.area_audit import _digest  # noqa: E402
from infinity_ai.gamedata.source import GameDataError  # noqa: E402
from infinity_ai.geography.bindings import bind_subareas, write_bindings  # noqa: E402

FP = 'sha256:' + 'a' * 64


def signed(doc, key):
    doc = copy.deepcopy(doc)
    doc.pop(key, None)
    doc[key] = _digest(doc)
    return doc


def chain(page_status='PAGES_AND_MAPS_READ', visual='REFERENCES_OBSERVED', are_sha='f' * 64):
    registry = signed({'schema': 'infinity-ai.geographic-registry.v2', 'build_fingerprint': FP,
                       'language': 'pt_BR', 'curation_id': 'c', 'subareas': [
                           {'id': 'subarea:docks'}, {'id': 'subarea:inn'}]}, 'registry_revision')
    audit = signed({'schema': 'infinity-ai.area-resource-audit.v1', 'build_fingerprint': FP,
                    'records': [{'resref': 'AR0300', 'status': 'SELECTED_FIELDS_PARSED',
                                 'sha256': are_sha},
                                {'resref': 'AR0406', 'status': 'SELECTED_FIELDS_PARSED',
                                 'sha256': 'e' * 64}]}, 'audit_revision')
    deps = signed({'schema': 'infinity-ai.area-dependencies.v2', 'build_fingerprint': FP,
                   'inputs': {'registry_revision': registry['registry_revision'],
                              'are_audit_revision': audit['audit_revision']},
                   'areas': [{'resref': 'AR0300', 'visual_chain_status': visual},
                             {'resref': 'AR0406', 'visual_chain_status': 'REFERENCES_OBSERVED'}],
                   'candidate_bindings': [
                       {'subarea_id': 'subarea:docks', 'resref': 'AR0300', 'are_sha256': 'f' * 64},
                       {'subarea_id': 'subarea:inn', 'resref': 'AR0406', 'are_sha256': 'e' * 64}]},
                  'dependency_revision')
    pages = signed({'schema': 'infinity-ai.area-pages.v1', 'build_fingerprint': FP,
                    'inputs': {'dependency_revision': deps['dependency_revision']},
                    'areas': [{'resref': 'AR0300', 'status': page_status, 'pages': ['A030000'],
                               'pages_ok': 1, 'auxiliary_maps': [{'kind': 'SR', 'status': 'READ'}]},
                              {'resref': 'AR0406', 'status': 'PAGES_AND_MAPS_READ', 'pages': [],
                               'pages_ok': 0, 'auxiliary_maps': []}]},
                   'pages_revision')
    worldmaps = {'build_fingerprint': FP, 'resources': [{'resource_resref': 'WORLDMAP', 'maps': [
        {'number': 2, 'areas': [{'resref': 'AR0300', 'flags': 3, 'x': 10, 'y': 20}]}]}]}
    return registry, audit, deps, pages, worldmaps


class BindingTests(unittest.TestCase):
    def test_clean_chain_binds_without_homologating(self):
        report = bind_subareas(*chain(), build_fingerprint=FP)
        self.assertEqual(report['summary']['bound'], 2)
        self.assertEqual(report['summary']['homologated'], 0)
        docks = report['bindings'][0]
        self.assertEqual((docks['subarea_id'], docks['binding_status']), ('subarea:docks', 'BOUND'))
        self.assertFalse(docks['homologated'] or docks['playable'])
        self.assertEqual(docks['evidence']['worldmap'][0]['template_flags'], 3)
        self.assertEqual(report['bindings'][1]['evidence']['worldmap'], [])    # interior
        self.assertEqual(report, bind_subareas(*chain(), build_fingerprint=FP))

    def test_any_dirty_report_requires_review(self):
        for kwargs, issue in (({'page_status': 'REVIEW_REQUIRED'}, 'PAGES_REVIEW'),
                              ({'visual': 'REVIEW_REQUIRED'}, 'VISUAL_CHAIN_REVIEW'),
                              ({'are_sha': 'd' * 64}, 'ARE_HASH_CHANGED')):
            with self.subTest(issue=issue):
                docks = bind_subareas(*chain(**kwargs), build_fingerprint=FP)['bindings'][0]
                self.assertEqual(docks['binding_status'], 'REVIEW_REQUIRED')
                self.assertIn(issue, docks['issues'])

    def test_the_reports_must_form_one_chain_of_one_build(self):
        registry, audit, deps, pages, worldmaps = chain()
        other = signed(dict(pages, inputs={'dependency_revision': 'sha256:' + '0' * 64}),
                       'pages_revision')
        with self.assertRaises(GameDataError):
            bind_subareas(registry, audit, deps, other, worldmaps, build_fingerprint=FP)
        with self.assertRaises(GameDataError):
            bind_subareas(registry, audit, deps, pages, dict(worldmaps, build_fingerprint='x'),
                          build_fingerprint=FP)
        tampered = copy.deepcopy(deps)
        tampered['areas'][0]['visual_chain_status'] = 'REVIEW_REQUIRED'
        with self.assertRaises(GameDataError):
            bind_subareas(registry, audit, tampered, pages, worldmaps, build_fingerprint=FP)

    def test_written_outside_the_repository_only(self):
        report = bind_subareas(*chain(), build_fingerprint=FP)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(write_bindings(report, Path(tmp)), write_bindings(report, Path(tmp)))
            with self.assertRaises(GameDataError):
                write_bindings(report, Path(tmp), repo_root=Path(tmp))


if __name__ == '__main__':
    unittest.main()

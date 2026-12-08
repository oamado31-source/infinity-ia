# SPDX-License-Identifier: Apache-2.0
"""ADR-0158, first slice: a proposed class for every area of a world map, for the maintainer.

The classes are those of ADR-0158 item 7:
- LOCALITY: reachable by travelling there;
- QUEST_PLACE: closed until a quest opens it;
- SEA_CROSSING: reachable only by a crossing at a port.

The proposal comes from rules over the local reports of one build. It is never curation: every
area carries its reasons and a confidence, and the maintainer decides (ADR-0158, consequences).
The links whose encounter probability is 100 or more are listed apart (ADR-0158 item 8).
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

SCHEMA = 'infinity-ai.area-classes-proposal.v1'

LOCALITY = 'LOCALITY'
QUEST_PLACE = 'QUEST_PLACE'
SEA_CROSSING = 'SEA_CROSSING'

HIGH, MEDIUM, LOW = 'HIGH', 'MEDIUM', 'LOW'

# ARE header, area type flags (offset 0x48).
AREA_OUTDOOR = 0x01
AREA_CITY = 0x08
AREA_DUNGEON = 0x20

FORCED_PROBABILITY = 100

# Words in the area name that point to a place that exists because of a story (ADR-0158 item 7).
QUEST_WORDS = (
    'acampamento', 'camp', 'covil', 'lair', 'caverna', 'cave', 'gruta', 'grotto', 'masmorra',
    'dungeon', 'mina', 'mine', 'ruína', 'ruina', 'ruins', 'cripta', 'crypt', 'tumba', 'túmulo',
    'tomb', 'toca', 'ninho', 'nest', 'esconderijo', 'hideout', 'labirinto', 'maze',
    'subterrâneo', 'underdark',
)
SEA_WORDS = ('ilha', 'island', 'isle')


def _has_word(name: str, words: tuple[str, ...]) -> str | None:
    low = name.lower()
    for w in words:
        if w in low:
            return w
    return None


def _world_map(worldmaps: dict, resref: str) -> dict:
    for res in worldmaps['resources']:
        if res['resource_resref'].upper() == resref.upper():
            maps = res['maps']
            if len(maps) != 1:
                raise ValueError(f'{resref}: expected one map, found {len(maps)}')
            return maps[0]
    raise ValueError(f'{resref}: world map not in the inventory')


def _links(world: dict):
    """Yield (source index, link) for every link of the map."""
    for i, area in enumerate(world['areas']):
        for rg in area['link_ranges'].values():
            for j in range(rg['first_index'], rg['first_index'] + rg['count']):
                yield i, world['links'][j]


def _components(world: dict) -> list[int]:
    """Component number of each area, links taken in both directions."""
    n = len(world['areas'])
    nbr: dict[int, set[int]] = defaultdict(set)
    for i, link in _links(world):
        t = link['target_area_index']
        if 0 <= t < n and t != i:
            nbr[i].add(t)
            nbr[t].add(i)
    comp = [-1] * n
    c = 0
    for s in range(n):
        if comp[s] != -1:
            continue
        comp[s] = c
        stack = [s]
        while stack:
            u = stack.pop()
            for v in nbr[u]:
                if comp[v] == -1:
                    comp[v] = c
                    stack.append(v)
        c += 1
    return comp


def forced_encounters(world: dict) -> list[dict]:
    """Every link with an encounter at probability 100 or more (ADR-0158 item 8)."""
    out = []
    for i, link in _links(world):
        encounters = [e.upper() for e in link['random_encounter_resrefs'] if e]
        if encounters and link['random_encounter_probability'] >= FORCED_PROBABILITY:
            out.append({
                'from': world['areas'][i]['resref'].upper(),
                'to': link['target_area_resref'].upper(),
                'encounters': encounters,
                'probability': link['random_encounter_probability'],
                'hours': link['travel_time_div4'] * 4,
            })
    return out


def classify_areas(worldmaps: dict, audit: dict, areas: dict, registry: dict,
                   world_map: str = 'WORLDMAP') -> dict:
    world = _world_map(worldmaps, world_map)
    types = {r['resref'].upper(): (r.get('metadata') or {}).get('area_type_raw')
             for r in audit['records']}
    names = {a['resref'].upper(): a.get('display_name') for a in areas['areas']}
    curated = {ref['resref'].upper(): s['id'] for s in registry.get('subareas', [])
               for ref in s.get('candidate_refs', [])}
    comp = _components(world)
    sizes: dict[int, int] = defaultdict(int)
    for c in comp:
        sizes[c] += 1
    forced = forced_encounters(world)
    forced_from: dict[str, list[dict]] = defaultdict(list)
    for f in forced:
        forced_from[f['from']].append(f)

    records = []
    for i, a in enumerate(world['areas']):
        resref = a['resref'].upper()
        name = names.get(resref) or a.get('caption') or a.get('long_name') or ''
        area_type = types.get(resref)
        isolated = sizes[comp[i]] == 1
        reasons: list[str] = []
        if resref in curated:
            cls, conf = LOCALITY, HIGH
            rule = 'CURATED'
            reasons.append(f'curada como {curated[resref]}')
        elif isolated and area_type is not None and area_type & AREA_CITY:
            cls, conf = LOCALITY, MEDIUM
            rule = 'ISOLATED_CITY'
            reasons.append('cidade isolada no mapa: precisa de ligação')
        elif isolated:
            cls, conf = QUEST_PLACE, LOW
            rule = 'ISOLATED'
            reasons.append('isolada no mapa: sem nenhuma ligação')
        elif (w := _has_word(name, SEA_WORDS)):
            cls, conf, rule = SEA_CROSSING, MEDIUM, 'SEA_WORD'
            reasons.append(f'nome com "{w}"')
        elif area_type is None:
            cls, conf = LOCALITY, LOW
            rule = 'UNKNOWN_TYPE'
            reasons.append('tipo da área desconhecido')
        elif area_type & AREA_DUNGEON or not area_type & AREA_OUTDOOR:
            cls, conf = QUEST_PLACE, HIGH
            rule = 'DUNGEON' if area_type & AREA_DUNGEON else 'INTERIOR'
            reasons.append('masmorra' if area_type & AREA_DUNGEON else 'área interna')
        elif (w := _has_word(name, QUEST_WORDS)):
            cls, conf, rule = QUEST_PLACE, MEDIUM, 'QUEST_WORD'
            reasons.append(f'nome com "{w}"')
        elif area_type & AREA_CITY:
            cls, conf = LOCALITY, HIGH
            rule = 'CITY'
            reasons.append('cidade')
        else:
            cls, conf = LOCALITY, MEDIUM
            rule = 'OUTDOOR'
            reasons.append('área externa')
        conflict = False
        if resref in forced_from:
            encs = sorted({e for f in forced_from[resref] for e in f['encounters']})
            reasons.append('encontro forçado ao sair: ' + ', '.join(encs))
            if cls == LOCALITY:
                conflict = True
                if conf != HIGH:
                    conf = LOW
        records.append({
            'resref': resref,
            'name': name,
            'proposed_class': cls,
            'confidence': conf,
            'rule': rule,
            'reasons': reasons,
            'conflict': conflict,
            'area_type_raw': area_type,
            'worldmap_flags': a['flags'],
            'component': comp[i],
            'component_size': sizes[comp[i]],
            'x': a['x'],
            'y': a['y'],
        })

    summary = {
        'areas': len(records),
        'by_class': {c: sum(r['proposed_class'] == c for r in records)
                     for c in (LOCALITY, QUEST_PLACE, SEA_CROSSING)},
        'by_confidence': {c: sum(r['confidence'] == c for r in records) for c in (HIGH, MEDIUM, LOW)},
        'conflicts': sum(r['conflict'] for r in records),
        'forced_links': len(forced),
        'components': len(sizes),
    }
    report = {
        'schema': SCHEMA,
        'build_fingerprint': worldmaps.get('build_fingerprint'),
        'world_map': world_map,
        'areas': records,
        'forced_encounters': forced,
        'summary': summary,
    }
    body = json.dumps(report, ensure_ascii=False, sort_keys=True).encode('utf-8')
    report['proposal_revision'] = 'sha256:' + hashlib.sha256(body).hexdigest()
    return report


def write_proposal(report: dict, directory: Path) -> Path:
    out = directory / f"area-classes-proposal.{report['proposal_revision'][7:23]}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return out


CLASS_PT = {LOCALITY: 'localidade', QUEST_PLACE: 'lugar de quest', SEA_CROSSING: 'travessia por mar'}
CONF_PT = {HIGH: 'alta', MEDIUM: 'média', LOW: 'baixa'}


def render_markdown(report: dict) -> str:
    """The proposal as a review page for the maintainer (kept outside the repository)."""
    s = report['summary']
    areas = report['areas']
    lines = [
        f"# Proposta de classificação das áreas ({report['world_map']})",
        '',
        f"Build `{report['build_fingerprint']}`, revisão `{report['proposal_revision'][7:23]}`."
        ' Proposta por regras (ADR-0158): a decisão é do mantenedor.',
        '',
        '## Resumo',
        '',
        f"- **Áreas:** {s['areas']}; grupos sem ligação entre si: {s['components']}.",
        '- **Proposta:** ' + ', '.join(f"{CLASS_PT[c]} {n}" for c, n in s['by_class'].items()) + '.',
        '- **Confiança:** ' + ', '.join(f"{CONF_PT[c]} {n}" for c, n in s['by_confidence'].items())
        + '.',
        f"- **Ligações com encontro de 100% ou mais:** {s['forced_links']}; localidades em conflito"
        f" com elas: {s['conflicts']}.",
        '',
    ]

    def table(rows):
        out = ['| Área | Nome | Proposta | Confiança | Motivos |', '|---|---|---|---|---|']
        for a in rows:
            out.append(f"| {a['resref']} | {a['name'] or '—'} | {CLASS_PT[a['proposed_class']]} | "
                       f"{CONF_PT[a['confidence']]}{' ⚠' if a['conflict'] else ''} | "
                       f"{'; '.join(a['reasons'])} |")
        return out

    first = [a for a in areas if a['confidence'] == LOW or a['conflict']]
    lines += ['## Revisar primeiro: confiança baixa ou conflito', '']
    lines += table(sorted(first, key=lambda a: a['resref'])) + ['']

    lines += ['## Encontros de 100% ou mais', '',
              '| De | Para | Encontros | Chance | Horas |', '|---|---|---|---|---|']
    for f in sorted(report['forced_encounters'], key=lambda f: (f['from'], f['to'])):
        lines.append(f"| {f['from']} | {f['to']} | {', '.join(f['encounters'])} | "
                     f"{f['probability']} | {f['hours']} |")
    lines.append('')

    lines += ['## Todas as áreas, por prefixo', '']
    groups: dict[str, list[dict]] = defaultdict(list)
    for a in areas:
        groups[a['resref'][:2]].append(a)
    for prefix in sorted(groups):
        rows = sorted(groups[prefix], key=lambda a: a['resref'])
        lines += [f'### {prefix} ({len(rows)})', ''] + table(rows) + ['']
    return '\n'.join(lines)


CURATION_SCHEMA = 'infinity-ai.area-classes.v1'
REMOVE = 'REMOVE'
CLASSES = (LOCALITY, QUEST_PLACE, SEA_CROSSING, REMOVE)
_KEEP = ('access_via', 'by_sea', 'part_of', 'check_in_game', 'name_to_check', 'fix', 'note', 'reason')


def merge_curation(report: dict, draft: dict, *, checked_at: str) -> dict:
    """The curated classes of every area: the maintainer's decisions over the rule proposal.

    The result keeps only area resrefs, classes and rule codes (no game text), so it can live in
    the repository (REQ-CANON-004).
    """
    decided: dict[str, dict] = {}
    for block in draft['blocks'].values():
        for resref, d in block['areas'].items():
            if resref in decided:
                raise ValueError(f'{resref}: decided in more than one block')
            if d['class'] not in CLASSES:
                raise ValueError(f"{resref}: unknown class {d['class']}")
            decided[resref] = d
    known = {a['resref'] for a in report['areas']}
    if unknown := sorted(set(decided) - known):
        raise ValueError('decisions for areas not in the proposal: ' + ', '.join(unknown))
    entries = []
    for a in sorted(report['areas'], key=lambda a: a['resref']):
        d = decided.get(a['resref'])
        e = {'resref': a['resref'],
             'class': d['class'] if d else a['proposed_class'],
             'decision': 'MAINTAINER' if d else 'RULE',
             'rule': a['rule'],
             'rule_confidence': a['confidence']}
        if d:
            e.update({k: d[k] for k in _KEEP if k in d})
        entries.append(e)
    return {
        'schema': CURATION_SCHEMA,
        'year_dr': 1369,
        'world_map': report['world_map'],
        'build_fingerprint': report['build_fingerprint'],
        'proposal_revision': report['proposal_revision'],
        'forced_encounter_links': len(report['forced_encounters']),
        'areas': entries,
        'summary': {c: sum(e['class'] == c for e in entries) for c in CLASSES},
        'curation': {'curated_by': 'claude-code', 'checked_by': 'mantenedor', 'checked_at': checked_at,
                     'note': 'ADR-0158: decisões do mantenedor nas áreas de confiança baixa, em conflito '
                             'ou isoladas; as demais seguem a proposta por regras.'},
    }

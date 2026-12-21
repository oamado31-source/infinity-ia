# SPDX-License-Identifier: Apache-2.0
"""ADR-0158 D2 lab tool: the world map's labels in the lab's dialog.tlk (game closed).

For every locality and sea crossing of the curated classes (slice 1) it appends two strings: the name and
"Nome (Desconhecida)". The name is the area's own label on the build's map (caption, else
tooltip), read in the VM, unless the maintainer gave one in the local names file
(`world-label-names.json` next to the build's reports; an empty name means no label: a blank when
known, "(Desconhecida)" when not); a locality with neither is listed and gets no label. It also changes two of the game's strings, as D2 decided:
"Unreachable" (5684) becomes "Inacessível" and the map's "Hours" becomes "Horas". Before
writing, the current dialog.tlk is copied once to `dialog.tlk.infai-wm-before`; `--revert` puts
it back, checked by its hash. CR-2026-060: `dialogf.tlk` (a female protagonist's text) follows:
the new strings and the two replaced ones are copied to it, its own copy kept once in
`dialogf.tlk.infai-wm-before`, and `--revert` puts both back. The strrefs go to a local registry next to the build's reports;
the game's file never comes to this machine to stay. Without --apply it only shows the plan.

  python tools/windows-lab/tlk_world_labels.py
  python tools/windows-lab/tlk_world_labels.py --apply
  python tools/windows-lab/tlk_world_labels.py --revert
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from infinity_ai.gamedata.formats import WMP_TYPE, parse_wmp  # noqa: E402
from infinity_ai.gamedata.inventory import _Resources  # noqa: E402
from infinity_ai.gamedata.tlk import append_strings, replace_string, strings  # noqa: E402
from infinity_ai.geography.world_map_build import MapBuildError, with_added  # noqa: E402
from infinity_ai.geography.world_state import label_texts  # noqa: E402
from lab_ssh import SshByteSource, run_ps, ssh_from_env, write_file_chunked  # noqa: E402
from migrate_save_worldmap import game_running  # noqa: E402
from rebind_caches import other_caches  # noqa: E402
from tlk_names import sync_female  # noqa: E402

CLASSES = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'classificacao-areas.v1.json'
CORRECTIONS = ROOT / 'knowledge' / 'geography' / '1369-DR' / 'correcoes-mapa.v1.json'
UNREACHABLE, UNREACHABLE_PT = 'Unreachable', 'Inacessível'
HOURS, HOURS_PT = 'Hours', 'Horas'          # the map adds the colon (S3c: "Hours:")
BACKUP = '.infai-wm-before'


def install_dir(classes: dict) -> Path:
    fp = classes['build_fingerprint'].split(':', 1)[-1][:16]
    return Path.home() / '.infinity-ai' / 'knowledge' / f'install-{fp}'


def names_of(classes: dict, world, texts: list[str], given: dict[str, str]) -> tuple[dict, list]:
    """resref -> name for every locality and sea crossing, and the ones without a name."""
    by_ref = {a.resref.upper(): a for a in world.areas}
    names, missing = {}, []
    for e in classes['areas']:
        if e['class'] not in ('LOCALITY', 'SEA_CROSSING'):
            continue
        key = e['resref'].upper()
        if key in given:                  # the maintainer's name; empty means no label
            names[key] = (given[key] or '').strip()
            continue
        if e.get('name'):                 # a new place of ours names itself (CR-2026-050)
            names[key] = e['name'].strip()
            continue
        name = ''
        a = by_ref.get(key)
        for ref in ((a.caption_strref, a.tooltip_strref) if a else ()):
            if ref is not None and 0 <= ref < len(texts) and texts[ref].strip():
                name = texts[ref].strip()
                break
        if name:
            names[key] = name
        else:
            missing.append(key)
    return names, missing


def find_one(texts: list[str], wanted: tuple[str, ...]) -> list[int]:
    return [i for i, t in enumerate(texts) if t in wanted]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--language', default='pt_BR')
    ap.add_argument('--classes', type=Path, default=CLASSES)
    ap.add_argument('--names', type=Path, help='local JSON {resref: name} from the maintainer')
    ap.add_argument('--unreachable-strref', type=int, default=5684)
    ap.add_argument('--hours-strref', type=int, help='needed when "Hours:" is not unique')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--revert', action='store_true')
    args = ap.parse_args()
    classes = json.loads(args.classes.read_text(encoding='utf-8'))
    try:
        classes = with_added(classes, json.loads(CORRECTIONS.read_text(encoding='utf-8')))
    except MapBuildError as exc:
        sys.exit(f'recusado: {exc}')
    registry = install_dir(classes) / 'world-labels.json'
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    rel = f'lang/{args.language}/dialog.tlk'
    win = f'{args.game_root}\\lang\\{args.language}\\dialog.tlk'
    source = SshByteSource(ssh, args.game_root)

    if args.revert:
        reg = json.loads(registry.read_text(encoding='utf-8'))
        if game_running(ssh):
            sys.exit('o jogo está aberto: feche-o antes')
        run_ps(ssh, f"""
$b = '{win}{BACKUP}'
if ((Get-FileHash -LiteralPath $b -Algorithm SHA256).Hash -ne '{reg['before_sha256'].upper()}') {{ throw 'the backup does not match' }}
Copy-Item -LiteralPath $b -Destination '{win}' -Force
""", timeout=120)
        if reg.get('female_before_sha256'):                          # CR-2026-060
            fwin = win.replace('dialog.tlk', 'dialogf.tlk')
            run_ps(ssh, f"""
$b = '{fwin}{BACKUP}'
if ((Get-FileHash -LiteralPath $b -Algorithm SHA256).Hash -ne '{reg['female_before_sha256'].upper()}') {{ throw 'the backup does not match' }}
Copy-Item -LiteralPath $b -Destination '{fwin}' -Force
""", timeout=120)
        print('dialog.tlk e dialogf.tlk de volta ao que eram antes das legendas do mapa')
        return 0

    tlk = source.read(rel, 0, source.size(rel))
    texts = strings(tlk)
    world = parse_wmp(_Resources(source).get('WORLDMAP', WMP_TYPE, 'wmp'))[0]
    names_file = args.names or install_dir(classes) / 'world-label-names.json'
    given = json.loads(names_file.read_text(encoding='utf-8')) if names_file.exists() else {}
    names, missing = names_of(classes, world, texts, {k.upper(): v for k, v in given.items()})

    if texts[args.unreachable_strref] not in (UNREACHABLE, UNREACHABLE_PT):
        sys.exit(f'a strref {args.unreachable_strref} não é "{UNREACHABLE}": '
                 f'{texts[args.unreachable_strref]!r}')
    hours = [args.hours_strref] if args.hours_strref is not None else find_one(texts, (HOURS, HOURS_PT))
    if len(hours) != 1 or texts[hours[0]] not in (HOURS, HOURS_PT):
        sys.exit(f'"{HOURS}" não é único no TLK: {hours[:10]}; use --hours-strref')

    wanted = [t for n in names.values() for t in label_texts(n)]
    expected, refs = append_strings(tlk, wanted)
    expected = replace_string(expected, args.unreachable_strref, UNREACHABLE_PT)
    expected = replace_string(expected, hours[0], HOURS_PT)
    added = len(strings(expected)) - len(texts)
    print(f'localidades com legenda: {sum(1 for n in names.values() if n)}; sem nome por decisão: '
          f'{sum(1 for n in names.values() if not n)}; sem nome nenhum: {len(missing)}')
    if missing:
        print('  ' + ', '.join(missing))
    print(f'frases novas no dialog.tlk: {added}; "Unreachable" = {args.unreachable_strref}, '
          f'"Hours:" = {hours[0]}')
    if not args.apply:
        print('use --apply com o jogo fechado')
        return 0
    if game_running(ssh):
        sys.exit('o jogo está aberto: feche-o antes de gravar o dialog.tlk')
    before = hashlib.sha256(tlk).hexdigest()
    run_ps(ssh, f"""
$b = '{win}{BACKUP}'
if (-not (Test-Path -LiteralPath $b)) {{ Copy-Item -LiteralPath '{win}' -Destination $b }}
""", timeout=120)
    if expected != tlk:
        write_file_chunked(ssh, f"'{win}'", expected, timeout=300)
    if source.read(rel, 0, source.size(rel)) != expected:
        sys.exit('ATENÇÃO: o dialog.tlk gravado não confere; rode com --revert')
    old = json.loads(registry.read_text(encoding='utf-8')) if registry.exists() else {}
    female = {k: old[k] for k in ('female_before_sha256',) if k in old}
    if not sync_female(ssh, args.game_root, args.language, expected, female,
                       (args.unreachable_strref, hours[0]), BACKUP, 'female_before_sha256'):
        sys.exit('ATENÇÃO: o dialogf.tlk gravado não confere; rode com --revert')
    reg = {'schema': 'infinity-ai.world-labels.v1',
           'build_fingerprint': classes['build_fingerprint'],
           'before_sha256': old.get('before_sha256', before),
           'after_sha256': hashlib.sha256(expected).hexdigest(),
           'unreachable_strref': args.unreachable_strref, 'hours_strref': hours[0],
           'labels': {k: {'known': refs[label_texts(n)[0]], 'unknown': refs[label_texts(n)[1]]}
                      for k, n in sorted(names.items())},
           'missing': missing, **female}
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'dialog.tlk gravado e conferido; registro: {registry}')
    # The dialog.tlk is part of the build fingerprint; the atlas keeps to the curated build.
    fp = classes['build_fingerprint']
    others = other_caches(fp)
    if others:
        print(f'a impressão da instalação mudou e há caches da build {fp[7:19]} ({", ".join(others)}): '
              'leve-os com rebind_caches.py e fixe um manifesto')
    else:
        print(f'a impressão da instalação mudou com o dialog.tlk; o atlas segue a build curada '
              f'{fp[7:19]}, e nenhum outro cache usa essa build')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

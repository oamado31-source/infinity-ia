# SPDX-License-Identifier: Apache-2.0
"""CR-2026-039 lab tool: our people's names in the lab's `dialog.tlk` (game closed).

Reads the curated `display_name` of our people (`npc:infai_*`), keeps a copy of the original
`lang/<language>/dialog.tlk` in the VM once (`dialog.tlk.infai-orig`), and appends only the names
that are not there yet, as mods do: no string of the game is changed. The strref of each name goes
to a local registry (~/.infinity-ai/templates/tlk-names.json); the game's file never leaves the VM
to stay. `--revert` puts the original back, checked by its hash. Then rebuild our creatures with
the names (build_templates.py finds the exact text) and pin a new manifest.

  python tools/windows-lab/tlk_names.py            # append the names
  python tools/windows-lab/tlk_names.py --revert   # put the original back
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

from infinity_ai.canon.pack import load_partition  # noqa: E402
from infinity_ai.gamedata.tlk import append_strings, strings  # noqa: E402
from infinity_ai.personality.identity import load_with_campaigns  # noqa: E402
from lab_ssh import SshByteSource, run_ps, ssh_from_env  # noqa: E402

REGISTRY = Path.home() / '.infinity-ai' / 'templates' / 'tlk-names.json'

# The same append as infinity_ai.gamedata.tlk.append_strings, done in the VM; the result is read
# back and compared with that function's bytes before anything is recorded.
APPEND_PS = r"""
$p = '__TLK__'
$names = [Console]::In.ReadLine() | ConvertFrom-Json
$b = [IO.File]::ReadAllBytes($p)
$count = [BitConverter]::ToUInt32($b, 10); $base = [BitConverter]::ToUInt32($b, 14)
$dataLen = $b.Length - $base
$table = New-Object IO.MemoryStream; $blob = New-Object IO.MemoryStream
foreach ($t in @($names)) {
  $raw = [Text.Encoding]::UTF8.GetBytes([string]$t)
  $e = New-Object byte[] 26
  [BitConverter]::GetBytes([uint16]1).CopyTo($e, 0)
  [BitConverter]::GetBytes([uint32]($dataLen + $blob.Length)).CopyTo($e, 18)
  [BitConverter]::GetBytes([uint32]$raw.Length).CopyTo($e, 22)
  $table.Write($e, 0, 26); $blob.Write($raw, 0, $raw.Length)
}
$n = @($names).Count
$head = [byte[]]($b[0..17])
[BitConverter]::GetBytes([uint32]($count + $n)).CopyTo($head, 10)
[BitConverter]::GetBytes([uint32]($base + 26 * $n)).CopyTo($head, 14)
$out = New-Object IO.MemoryStream
$out.Write($head, 0, 18); $out.Write($b, 18, $base - 18); $table.WriteTo($out)
$out.Write($b, $base, $b.Length - $base); $blob.WriteTo($out)
$tmp = $p + '.infai-tmp'
[IO.File]::WriteAllBytes($tmp, $out.ToArray())
Move-Item -LiteralPath $tmp -Destination $p -Force
"""


def our_names() -> list[str]:
    """D1: only our people with a curated display name."""
    cur = load_with_campaigns(load_partition(1369))        # CR-2026-055
    return sorted(c.display_name for k, c in cur.items()
                  if k.startswith('npc:infai_') and c.display_name)


def append_texts(ssh: list[str], game_root: str, language: str, texts: list[str],
                 reg: dict) -> tuple[bytes | None, dict[str, int]]:
    """Append the texts to the VM's dialog.tlk (game closed): the original copied once, the
    append done in the VM, the result read back and compared byte for byte with the tested
    function. Returns the new file's bytes (None when it does not match) and every strref."""
    rel = f'lang/{language}/dialog.tlk'
    win = f'{game_root}\\lang\\{language}\\dialog.tlk'
    orig = win + '.infai-orig'
    source = SshByteSource(ssh, game_root)
    data = source.read(rel, 0, source.size(rel))
    if run_ps(ssh, f"Test-Path -LiteralPath '{orig}'").strip().lower() != 'true':
        run_ps(ssh, f"Copy-Item -LiteralPath '{win}' -Destination '{orig}'")
        reg['original_sha256'] = hashlib.sha256(data).hexdigest()
    expected, refs = append_strings(data, texts)
    adding = strings(expected)[len(strings(data)):]
    if adding:
        run_ps(ssh, APPEND_PS.replace('__TLK__', win), timeout=600,
               stdin=json.dumps(adding, ensure_ascii=True).encode('ascii'))
    check = source.read(rel, 0, source.size(rel))
    return (check if check == expected else None), refs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--game-root', default=r'C:\InfinityLab\BG2EE-P1')
    ap.add_argument('--language', default='pt_BR', choices=['pt_BR'])     # D2: pt_BR only
    ap.add_argument('--revert', action='store_true')
    args = ap.parse_args()
    ssh = ssh_from_env('INFINITY_LAB_SSH')
    win = f'{args.game_root}\\lang\\{args.language}\\dialog.tlk'
    orig = win + '.infai-orig'
    reg = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
    if args.revert:
        if not reg.get('original_sha256'):
            print('recusado: sem registro do original')
            return 2
        run_ps(ssh, f"Copy-Item -LiteralPath '{orig}' -Destination '{win}' -Force")
        got = run_ps(ssh, f"(Get-FileHash -LiteralPath '{win}' -Algorithm SHA256).Hash").strip().lower()
        ok = got == reg['original_sha256']
        print('original devolvido' if ok else f'ATENCAO: hash diferente do original ({got})')
        return 0 if ok else 1
    new, refs = append_texts(ssh, args.game_root, args.language, our_names(), reg)
    if new is None:
        print('ATENCAO: o arquivo gravado nao confere; rode --revert')
        return 1
    reg.update({'language': args.language, 'names': refs,
                'sha256': hashlib.sha256(new).hexdigest(), 'policy': 'cr-2026-039'})
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + '\n')
    print(f'nomes: {refs}; registro local: {REGISTRY}')
    print('refaca as criaturas com os nomes (build_templates.py) e fixe um manifesto novo')
    return 0


if __name__ == '__main__':
    sys.exit(main())

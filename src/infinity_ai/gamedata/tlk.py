# SPDX-License-Identifier: Apache-2.0
"""CR-2026-039: append our people's names to a TLK V1 (`dialog.tlk`), as mods do.

A TLK V1 is an 18-byte header (signature, language, entry count, offset of the string data), a
table of 26-byte entries (flags, sound, volume and pitch variance, offset relative to the string
data, length) and the strings. Appending keeps every existing entry and string byte for byte:
new entries go at the end of the table, new strings at the end of the data, and the existing
offsets stay valid because they are relative to the string data. Nothing here reads or writes a
file; the lab tool moves the bytes, and the game's file never comes to this machine to stay.
"""
from __future__ import annotations

import struct

HEADER = b'TLK V1  '
HEADER_SIZE, ENTRY_SIZE = 18, 26
TEXT_FLAG = 0x0001                     # the entry has text


class TlkError(ValueError):
    pass


def _header(data: bytes) -> tuple[int, int]:
    if len(data) < HEADER_SIZE or data[:8] != HEADER:
        raise TlkError('not a TLK V1')
    count, base = struct.unpack_from('<II', data, 0x0A)
    if base != HEADER_SIZE + ENTRY_SIZE * count or base > len(data):
        raise TlkError('bad TLK table')
    return count, base


def strings(data: bytes) -> list[str]:
    """Every entry's text (empty when it has none), in strref order."""
    count, base = _header(data)
    out = []
    for i in range(count):
        _, _, _, _, start, length = struct.unpack_from('<H8sIIII', data, HEADER_SIZE + ENTRY_SIZE * i)
        out.append(data[base + start:base + start + length].decode('utf-8', 'replace'))
    return out


def append_strings(data: bytes, texts: list[str]) -> tuple[bytes, dict[str, int]]:
    """The TLK with the texts that are not there yet appended, and the strref of every text (an
    existing exact one is reused, so running twice adds nothing)."""
    count, base = _header(data)
    existing: dict[str, int] = {}
    for i, text in enumerate(strings(data)):
        existing.setdefault(text, i)
    wanted = list(dict.fromkeys(t for t in texts if t))
    new = [t for t in wanted if t not in existing]
    refs = {t: existing[t] for t in wanted if t in existing}
    if not new:
        return data, refs
    table, blob = bytearray(), bytearray()
    end = len(data) - base                       # new strings after the existing data
    for j, text in enumerate(new):
        raw = text.encode('utf-8')
        table += struct.pack('<H8sIIII', TEXT_FLAG, b'', 0, 0, end + len(blob), len(raw))
        blob += raw
        refs[text] = count + j
    head = bytearray(data[:HEADER_SIZE])
    struct.pack_into('<II', head, 0x0A, count + len(new), base + ENTRY_SIZE * len(new))
    out = bytes(head) + data[HEADER_SIZE:base] + bytes(table) + data[base:] + bytes(blob)
    return out, refs


def replace_string(data: bytes, strref: int, text: str) -> bytes:
    """ADR-0158 D2: the TLK with one entry's text replaced (the map's "Unreachable" and "Hours:").
    The new text goes at the end of the string data and only that entry's offset and length
    change; every other byte stays, and the old text stays where it was, unused."""
    count, base = _header(data)
    if not 0 <= strref < count:
        raise TlkError(f'strref {strref} is not in the TLK')
    raw = text.encode('utf-8')
    pos = HEADER_SIZE + ENTRY_SIZE * strref
    flags, sound, volume, pitch, start, length = struct.unpack_from('<H8sIIII', data, pos)
    if data[base + start:base + start + length] == raw:
        return data
    out = bytearray(data)
    struct.pack_into('<H8sIIII', out, pos, flags | TEXT_FLAG, sound, volume, pitch,
                     len(data) - base, len(raw))
    return bytes(out) + raw


def mirror(male: bytes, female: bytes, check=()) -> bytes:
    """CR-2026-060: the female TLK (`dialogf.tlk`) kept in step with the default one. The game
    reads a female protagonist's lines from `dialogf.tlk` and falls back to nothing past its end,
    so every entry the default TLK has beyond the female's count is copied to the female's end
    (flags, sound and text), as mods do. The entries in `check` (strings we replaced in the default
    TLK, the map's "Inacessível" and "Horas") get the default's text when they differ; every other
    entry stays, since the female text of the game's own lines differs on purpose."""
    count_m, base_m = _header(male)
    count_f, _ = _header(female)
    if count_f > count_m:
        raise TlkError(f'the female TLK has more entries ({count_f}) than the default ({count_m})')
    out = female
    if count_m > count_f:
        table, blob = bytearray(), bytearray()
        base_f = HEADER_SIZE + ENTRY_SIZE * count_f
        end = len(female) - base_f
        for i in range(count_f, count_m):
            flags, sound, volume, pitch, start, length = struct.unpack_from(
                '<H8sIIII', male, HEADER_SIZE + ENTRY_SIZE * i)
            raw = male[base_m + start:base_m + start + length]
            table += struct.pack('<H8sIIII', flags, sound, volume, pitch, end + len(blob), len(raw))
            blob += raw
        head = bytearray(female[:HEADER_SIZE])
        struct.pack_into('<II', head, 0x0A, count_m, base_f + ENTRY_SIZE * (count_m - count_f))
        out = bytes(head) + female[HEADER_SIZE:base_f] + bytes(table) + female[base_f:] + bytes(blob)
    texts = strings(male)
    for strref in sorted(set(check)):
        if not 0 <= strref < count_m:
            raise TlkError(f'strref {strref} is not in the TLK')
        out = replace_string(out, strref, texts[strref])
    return out


def plain_tail(male: bytes, female: bytes) -> list[str] | None:
    """The texts `mirror` appends when they are all plain (text flag, no sound), as the lab's
    in-VM append writes them; None when one is not, so the caller writes the whole file."""
    count_m, base_m = _header(male)
    count_f, _ = _header(female)
    out = []
    for i in range(count_f, count_m):
        flags, sound, volume, pitch, start, length = struct.unpack_from(
            '<H8sIIII', male, HEADER_SIZE + ENTRY_SIZE * i)
        if (flags, sound.rstrip(b'\0'), volume, pitch) != (TEXT_FLAG, b'', 0, 0):
            return None
        try:
            out.append(male[base_m + start:base_m + start + length].decode('utf-8'))
        except UnicodeDecodeError:
            return None
    return out

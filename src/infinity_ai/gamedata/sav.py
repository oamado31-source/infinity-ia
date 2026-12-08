# SPDX-License-Identifier: Apache-2.0
"""ADR-0159: read and rebuild a saved game's `BALDUR.SAV` (SAV V1.0), the archive where a save
keeps its own copies of the areas and of the world map (`WORLDMAP.wmp`).

A SAV V1.0 is the 8-byte signature and then, for each file, the length of its name (with the
closing zero), the name, the uncompressed length, the compressed length and the zlib data. Nothing
here reads or writes a file: the lab tool moves the bytes, and the save never comes into the
repository.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass

SIGNATURE = b'SAV V1.0'
MAX_ENTRIES = 10_000


class SavError(ValueError):
    pass


@dataclass(frozen=True)
class SavEntry:
    name: str
    data: bytes                 # uncompressed
    raw: bytes = b''            # the compressed bytes as read; empty for a replaced entry


def parse_sav(data: bytes) -> tuple[SavEntry, ...]:
    if data[:8] != SIGNATURE:
        raise SavError('not a SAV V1.0')
    out, pos = [], 8
    while pos < len(data):
        if len(out) >= MAX_ENTRIES or pos + 4 > len(data):
            raise SavError('truncated SAV entry')
        n, = struct.unpack_from('<I', data, pos)
        if n < 1 or pos + 4 + n + 8 > len(data):
            raise SavError('bad SAV entry name')
        name_raw = data[pos + 4:pos + 4 + n]
        if name_raw[-1:] != b'\0':
            raise SavError('SAV entry name is not closed')
        name = name_raw[:-1].decode('latin-1')
        size, packed = struct.unpack_from('<II', data, pos + 4 + n)
        start = pos + 4 + n + 8
        if start + packed > len(data):
            raise SavError(f'truncated SAV data for {name}')
        raw = data[start:start + packed]
        try:
            body = zlib.decompress(raw)
        except zlib.error as exc:
            raise SavError(f'bad zlib data for {name}') from exc
        if len(body) != size:
            raise SavError(f'wrong uncompressed size for {name}')
        out.append(SavEntry(name, body, raw))
        pos = start + packed
    return tuple(out)


def build_sav(entries: tuple[SavEntry, ...] | list[SavEntry]) -> bytes:
    """The archive back; an entry read unchanged keeps its compressed bytes, so a round trip is
    byte for byte."""
    out = bytearray(SIGNATURE)
    for e in entries:
        name = e.name.encode('latin-1') + b'\0'
        raw = e.raw if e.raw and zlib.decompress(e.raw) == e.data else zlib.compress(e.data, 9)
        out += struct.pack('<I', len(name)) + name + struct.pack('<II', len(e.data), len(raw)) + raw
    return bytes(out)


def find_entry(entries, name: str) -> int:
    """The index of the entry with this file name (any case), or -1."""
    for i, e in enumerate(entries):
        if e.name.upper() == name.upper():
            return i
    return -1


def replace_entry(entries, name: str, data: bytes) -> tuple[SavEntry, ...]:
    i = find_entry(entries, name)
    if i < 0:
        raise SavError(f'{name} is not in the save')
    out = list(entries)
    out[i] = SavEntry(entries[i].name, data)
    return tuple(out)

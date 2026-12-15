# SPDX-License-Identifier: Apache-2.0
"""ADR-0160 (piece 3): items of ours — a letter, a holy symbol — for a quest.

The quest file's `items` block names each item: our resref (`IA` + up to 6), an item of the game
used only as a mould (`like`: its icons and its type), and our texts. The copy keeps the mould's
header with our names and descriptions, no price, no enchantment, no abilities and no effects:
equipping it does nothing. The one exception is the look: an armour, helmet or shield of ours may
set its own colours (`colors`, opcode 7 while equipped), as the game's do, so the creature's own
colours do not bleed into it (a shield face takes the wearer's major colour otherwise; lab
2026-12-14). Colour is all it sets. Its bytes come from a game file, so they go only to the lab's override
and a local registry (CR-2026-030); the texts go to dialog.tlk as the quest's lines (ADR-0153).
"""
from __future__ import annotations

import re
import struct
from dataclasses import dataclass

from infinity_ai.actions.gateway import ActionError

ITM_SIGNATURE = b'ITM V1  '
HEADER_SIZE = 0x72
OUR_ITEM = re.compile(r'^IA[A-Z0-9]{1,6}$')
GAME_REF = re.compile(r'^[A-Z0-9_#]{1,8}$')
MAX_ITEMS, MAX_NAME, MAX_TEXT = 8, 60, 4000
COLOR_RANGES = ('metal', 'minor', 'major', 'skin', 'leather', 'armor', 'hair')
# opcode 7 (set colour) location per ITM type: armour body 0x00, helmet 0x30, shield 0x20
COLOR_PLACE = {2: 0x00, 7: 0x30, 12: 0x20}
SET_COLOR, SELF, WHILE_EQUIPPED, EFFECT_SIZE = 7, 1, 2, 0x30
# ITM V1 header fields (IESDP)
UNIDENTIFIED_NAME, NAME, REPLACEMENT, FLAGS = 0x08, 0x0C, 0x10, 0x18
PRICE, STACK, LORE = 0x34, 0x38, 0x42
UNIDENTIFIED_DESC, DESC, ENCHANTMENT = 0x50, 0x54, 0x60
ABILITIES, ABILITIES_COUNT, EFFECTS, EQUIP_INDEX, EQUIP_COUNT = 0x64, 0x68, 0x6A, 0x6E, 0x70
TWO_HANDED, MOVABLE, DISPLAYABLE, CURSED, MAGICAL = 0x02, 0x04, 0x08, 0x10, 0x40


@dataclass(frozen=True)
class QuestItem:
    resref: str
    like: str
    name: str
    description: str
    unidentified_name: str
    unidentified_description: str
    lore: int = 0
    colors: tuple[tuple[str, int], ...] = ()


def _text(value: object, limit: int) -> str | None:
    return value.strip() if isinstance(value, str) and 0 < len(value.strip()) <= limit else None


def parse_items(raw: object) -> tuple[QuestItem, ...]:
    """The quest's `items` block (absent: none), or ActionError('BAD_ITEMS')."""
    if raw is None:
        return ()
    if not isinstance(raw, list) or len(raw) > MAX_ITEMS:
        raise ActionError('BAD_ITEMS')
    out: list[QuestItem] = []
    for doc in raw:
        if not isinstance(doc, dict):
            raise ActionError('BAD_ITEMS')
        resref = doc.get('resref').upper() if isinstance(doc.get('resref'), str) else ''
        like = doc.get('like').upper() if isinstance(doc.get('like'), str) else ''
        name, desc = _text(doc.get('name'), MAX_NAME), _text(doc.get('description'), MAX_TEXT)
        uname = _text(doc.get('unidentified_name'), MAX_NAME) \
            if 'unidentified_name' in doc else name
        udesc = _text(doc.get('unidentified_description'), MAX_TEXT) \
            if 'unidentified_description' in doc else desc
        lore = doc.get('lore', 0)
        colors = doc.get('colors', {})
        if not isinstance(colors, dict) or any(
                k not in COLOR_RANGES or isinstance(v, bool) or not isinstance(v, int)
                or not 0 <= v <= 255 for k, v in colors.items()):
            raise ActionError('BAD_ITEMS')
        if not OUR_ITEM.match(resref) or not GAME_REF.match(like) or OUR_ITEM.match(like) \
                or None in (name, desc, uname, udesc) or isinstance(lore, bool) \
                or not isinstance(lore, int) or not 0 <= lore <= 100 \
                or resref in {i.resref for i in out}:
            raise ActionError('BAD_ITEMS')
        out.append(QuestItem(resref, like, name, desc, uname, udesc, lore,
                             tuple(sorted(colors.items(), key=lambda kv: COLOR_RANGES.index(kv[0])))))
    return tuple(out)


def item_texts(items: tuple[QuestItem, ...]) -> list[str]:
    """Every text the items need in dialog.tlk, once each, in order."""
    out = [t for i in items
           for t in (i.name, i.description, i.unidentified_name, i.unidentified_description)]
    return list(dict.fromkeys(out))


def build_item(template: bytes, item: QuestItem, refs: dict[str, int]) -> bytes:
    """Our ITM: the mould's header (icons, type, weight) with our texts and nothing that acts."""
    if template[:8] != ITM_SIGNATURE or len(template) < HEADER_SIZE:
        raise ActionError('BAD_TEMPLATE_ITM')
    try:
        names = (refs[item.unidentified_name], refs[item.name],
                 refs[item.unidentified_description], refs[item.description])
    except KeyError:
        raise ActionError('MISSING_STRREF') from None
    d = bytearray(template[:HEADER_SIZE])
    struct.pack_into('<II', d, UNIDENTIFIED_NAME, names[0], names[1])
    d[REPLACEMENT:REPLACEMENT + 8] = bytes(8)
    flags = struct.unpack_from('<I', d, FLAGS)[0]
    flags = (flags & ~(TWO_HANDED | CURSED | MAGICAL)) | MOVABLE | DISPLAYABLE
    struct.pack_into('<I', d, FLAGS, flags)
    struct.pack_into('<I', d, PRICE, 0)
    struct.pack_into('<H', d, STACK, 1)
    struct.pack_into('<H', d, LORE, item.lore)
    struct.pack_into('<II', d, UNIDENTIFIED_DESC, names[2], names[3])
    struct.pack_into('<I', d, ENCHANTMENT, 0)
    struct.pack_into('<IHIHH', d, ABILITIES, HEADER_SIZE, 0, HEADER_SIZE, 0, len(item.colors))
    if not item.colors:
        return bytes(d)
    place = COLOR_PLACE.get(struct.unpack_from('<H', d, 0x1C)[0])
    if place is None:
        raise ActionError('BAD_ITEM_COLORS')
    for rng, value in item.colors:
        e = bytearray(EFFECT_SIZE)
        struct.pack_into('<HBBII', e, 0, SET_COLOR, SELF, 0, value,
                         place | COLOR_RANGES.index(rng))
        e[0x0C], e[0x12] = WHILE_EQUIPPED, 100
        d += e
    return bytes(d)


__all__ = ['QuestItem', 'parse_items', 'item_texts', 'build_item', 'OUR_ITEM']

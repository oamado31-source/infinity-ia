# SPDX-License-Identifier: Apache-2.0
"""CR-2026-038: a reply that repeats the instructions of its quest fact is asked again."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from infinity_ai.dialogue.context import DialogueContext, Fact, Persona  # noqa: E402
from infinity_ai.dialogue.validate import instruction_echo, retry_hint, validate_reply  # noqa: E402

OFFER = ('Piratas tomaram a Estrela de Waukeen, navio da casa Argrim. Você quer que o grupo traga os '
         'reféns com vida, em segredo. Pergunte se o grupo aceita.')
TOBIN = ('Doran Vell te pagou para levar o resgate. Diga que leva o grupo até lá no seu barco, mas só '
         'depois que escurecer.')


def context(*quest, told=False, plain=('Você é o feitor de uma casa de Athkatla.',)):
    facts = [Fact(f'F{i}', f'self:{i}', t, 0) for i, t in enumerate(plain, 1)]
    facts += [Fact(f'F{len(facts) + i}', f'{"quest-told" if told else "quest"}:npc:x:{i}', t, 0)
              for i, t in enumerate(quest, 1)]
    return DialogueContext(Persona('npc:x', 'Doran', (), frozenset({'Doran'}), '...'), tuple(facts),
                           frozenset({'Doran', 'Estrela', 'Waukeen', 'Argrim'}), (), ())


class InstructionEchoTests(unittest.TestCase):
    def test_the_copied_offer_is_caught(self):
        ctx = context(OFFER)
        copied = ('Piratas tomaram a Estrela de Waukeen, navio da casa Argrim. Você quer que o grupo '
                  'traga os reféns com vida, em segredo. Pergunte se o grupo aceita.')
        self.assertEqual(instruction_echo(copied, ctx), ('GROUP', 'Pergunte'))
        verdict = validate_reply(json.dumps({'speech': copied, 'used_facts': [], 'unknown': False}),
                                 ctx)
        self.assertIn('INSTRUCTION_ECHO:GROUP,Pergunte', verdict.reasons)
        self.assertIn('chamando-os de "vocês"', retry_hint(verdict.reasons))

    def test_an_instruction_verb_opening_a_sentence_is_caught(self):
        ctx = context(TOBIN, told=True)
        self.assertIn('Diga', instruction_echo('Doran me pagou. Diga que levo vocês à noite.', ctx))

    def test_a_natural_reply_passes(self):
        ctx = context(OFFER)
        for speech in ('Piratas tomaram a Estrela de Waukeen. Preciso que vocês tragam os reféns com '
                       'vida, e em segredo. Aceitam?',
                       'Um grupo de piratas tomou o navio da família. Vocês aceitam o trabalho?',
                       'Levo vocês ao navio, mas só depois que escurecer.'):
            with self.subTest(speech=speech):
                self.assertEqual(instruction_echo(speech, ctx), ())

    def test_without_a_quest_fact_nothing_is_checked(self):
        ctx = context()
        self.assertEqual(instruction_echo('Diga ao grupo que a taverna fecha cedo.', ctx), ())

    def test_a_verb_the_fact_does_not_use_passes(self):
        ctx = context(OFFER)
        self.assertEqual(instruction_echo('Avise seus amigos: o navio está ao largo.', ctx), ())


if __name__ == '__main__':
    unittest.main()

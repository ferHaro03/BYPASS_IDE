import unittest
from core.errors import LexicalError
from core.lexer import BUILTIN_MODULES, LexerBYPASS, Token


class TestLexerBYPASS(unittest.TestCase):
    def test_booleans_tokenized_as_t_bool(self):
        lexer = LexerBYPASS("activo = true\napagado = false")
        tokens, errors = lexer.tokenize()
        self.assertEqual(errors, [])
        bool_tokens = [t for t in tokens if t.kind == 'T_BOOL']
        self.assertEqual([t.value for t in bool_tokens], ['true', 'false'])

    def test_valid_physical_units_and_numbers(self):
        code = "a = 440hz\nb = 50ms\nc = 120bpm\nd = 12db\ne = 60%\nf = 0.85"
        lexer = LexerBYPASS(code)
        tokens, errors = lexer.tokenize()
        self.assertEqual(errors, [])
        num_tokens = [t for t in tokens if t.kind == 'T_NUMBER']
        self.assertEqual(
            [t.value for t in num_tokens],
            ['440hz', '50ms', '120bpm', '12db', '60%', '0.85'],
        )

    def test_e101_groups_illegal_characters(self):
        lexer = LexerBYPASS("x = $$$")
        tokens, errors = lexer.tokenize()
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, LexicalError)
        self.assertEqual(err.code, "E101")
        self.assertEqual(err.line, 1)
        self.assertEqual(err.column, 5)
        self.assertEqual(err.length, 3)
        self.assertIn("^^^", str(err))

    def test_e101_catches_non_ascii_identifiers_but_allows_in_strings_and_comments(self):
        code = '# señal comentada\ntexto = "señal"\nseñal = INPUT'
        lexer = LexerBYPASS(code)
        tokens, errors = lexer.tokenize()
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertEqual(err.code, "E101")
        self.assertEqual(err.line, 3)
        self.assertIn("ASCII", err.suggestion)

    def test_e101_suggests_close_builtin_module(self):
        lexer = LexerBYPASS("INPUT -> Ga&in(volume: 0.9) -> OUTPUT")
        tokens, errors = lexer.tokenize()
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertEqual(err.code, "E101")
        self.assertIn("Gain", err.suggestion)

    def test_e102_unclosed_string_emits_error_and_t_error_token(self):
        lexer = LexerBYPASS('caracter = "vintage')
        tokens, errors = lexer.tokenize()
        self.assertEqual(len(errors), 1)
        err = errors[0]
        self.assertIsInstance(err, LexicalError)
        self.assertEqual(err.code, "E102")
        self.assertEqual(err.column, 12)
        self.assertEqual(err.length, len('"vintage'))
        self.assertIn('T_ERROR', [t.kind for t in tokens])

    def test_e103_invalid_and_uppercase_units(self):
        lexer = LexerBYPASS("f1 = 440Hz\nf2 = 50sec")
        tokens, errors = lexer.tokenize()
        self.assertEqual(len(errors), 2)
        self.assertEqual(errors[0].code, "E103")
        self.assertEqual(errors[0].length, len("440Hz"))
        self.assertIn("440hz", errors[0].suggestion)

        self.assertEqual(errors[1].code, "E103")
        self.assertEqual(errors[1].length, len("50sec"))
        self.assertIn("hz", errors[1].suggestion)

        err_tokens = [t for t in tokens if t.kind == 'T_ERROR']
        self.assertEqual([t.value for t in err_tokens], ['440Hz', '50sec'])

    def test_token_patterns_recorded_accurately(self):
        legacy_tok = Token('T_VAR_ID', 'x', 1, 1)
        self.assertEqual(legacy_tok.pattern, "")

        code = 'function MiFx(x) { return x -> Filter(cutoff: 440hz) }\nINPUT -> true'
        lexer = LexerBYPASS(code)
        tokens, errors = lexer.tokenize()
        self.assertEqual(errors, [])

        by_value = {t.value: t for t in tokens if t.kind != 'T_EOF'}
        self.assertEqual(by_value['function'].pattern, 'function')
        self.assertEqual(by_value['MiFx'].pattern, r'[A-Z][a-zA-Z0-9_]*')
        self.assertEqual(by_value['x'].pattern, r'[a-z_][a-zA-Z0-9_]*')
        self.assertEqual(by_value['->'].pattern, r'->')
        self.assertEqual(by_value['Filter'].pattern, "|".join(BUILTIN_MODULES))
        self.assertEqual(by_value['440hz'].pattern, r'\d+(\.\d+)?[a-zA-Z%]*')
        self.assertEqual(by_value['INPUT'].pattern, 'INPUT')
        self.assertEqual(by_value['true'].pattern, 'true')

        err_lexer = LexerBYPASS('f = 440Hz\ns = "sin_cierre')
        err_tokens, _ = err_lexer.tokenize()
        err_only = [t for t in err_tokens if t.kind == 'T_ERROR']
        self.assertEqual(err_only[0].pattern, r'\d+(\.\d+)?[a-zA-Z%]*')
        self.assertEqual(err_only[1].pattern, r'"[^"\n]*')


if __name__ == '__main__':
    unittest.main()

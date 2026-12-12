import difflib
import re
from core.errors import LexicalError

BUILTIN_MODULES = [
    'Gain', 'Fuzz', 'Gate',
    'Filter', 'EQ',
    'Delay', 'Reverb',
    'LFO', 'Chorus',
    'Mixer',
]

VALID_UNITS = {'', 'hz', 'ms', 'bpm', 'db', '%'}


class Token:
    def __init__(self, kind, value, line, column, pattern=""):
        self.kind = kind
        self.value = value
        self.line = line
        self.column = column
        self.pattern = pattern

    def __repr__(self):
        return f"{self.kind:<15} | {self.value}"


class LexerBYPASS:
    def __init__(self, source_code):
        self.source_code = source_code
        self.source_lines = source_code.splitlines()
        self.tokens = []
        self.errors = []
        self.line = 1
        self.line_start = 0

        # Diccionario de Palabras Reservadas
        self.KEYWORDS = {
            'function': 'T_FUNCTION',
            'return': 'T_RETURN',
            'if': 'T_IF',
            'else': 'T_ELSE',
            'for': 'T_FOR',
            'in': 'T_IN',
            'true': 'T_BOOL',
            'false': 'T_BOOL',
            'ui_layout': 'T_LAYOUT',
            'knob': 'T_KNOB',
            'switch': 'T_SWITCH',
            'slider': 'T_SLIDER',
            'label': 'T_LABEL',
            'monitor': 'T_MONITOR',
            'oscilloscope': 'T_OSCILLO',
            'spectrum': 'T_SPECTRUM',
            'INPUT': 'T_INPUT',
            'OUTPUT': 'T_OUTPUT',
        }

        # Módulos nativos
        self.BUILTIN_MODULES = list(BUILTIN_MODULES)

    def _get_source_line(self, line):
        if not self.source_lines:
            return ""
        idx = min(max(1, line), len(self.source_lines)) - 1
        return self.source_lines[idx]

    def _match_misspelled_reserved(self, value):
        keywords_by_lower = {keyword.lower(): keyword for keyword in self.KEYWORDS}
        lowered = value.lower()

        for normalized, keyword in keywords_by_lower.items():
            if lowered == normalized:
                return keyword, self.KEYWORDS[keyword], keyword

        short_keywords = ('if', 'in', 'for')
        if len(value) == 3:
            for keyword in short_keywords:
                if self._matches_short_keyword_typo(keyword, lowered):
                    return keyword, self.KEYWORDS[keyword], keyword

        if '_' not in value or lowered.startswith('ui'):
            long_keywords = [keyword for keyword in keywords_by_lower if len(keyword) >= 4]
            for keyword in long_keywords:
                if self._is_adjacent_transposition(keyword, lowered):
                    expected = keywords_by_lower[keyword]
                    return expected, self.KEYWORDS[expected], expected

            matches = difflib.get_close_matches(lowered, long_keywords, n=1, cutoff=0.78)
            if matches:
                keyword = keywords_by_lower[matches[0]]
                return keyword, self.KEYWORDS[keyword], keyword

        if value[0].isupper() and len(value) >= 4:
            modules_by_lower = {module.lower(): module for module in self.BUILTIN_MODULES}
            matches = difflib.get_close_matches(
                lowered, list(modules_by_lower), n=1, cutoff=0.80
            )
            if matches:
                module = modules_by_lower[matches[0]]
                return module, 'T_BUILTIN_MOD', "|".join(self.BUILTIN_MODULES)

        return None

    @staticmethod
    def _matches_short_keyword_typo(expected, actual):
        if expected == 'for':
            return LexerBYPASS._is_adjacent_transposition(expected, actual)

        return (
            len(actual) == 3
            and any(
                actual[:index] + actual[index + 1:] == expected
                and (
                    (index > 0 and actual[index] == actual[index - 1])
                    or (index + 1 < len(actual) and actual[index] == actual[index + 1])
                )
                for index in range(len(actual))
            )
        )

    @staticmethod
    def _is_adjacent_transposition(expected, actual):
        if len(expected) != len(actual):
            return False
        mismatches = [
            index
            for index, (left, right) in enumerate(zip(expected, actual))
            if left != right
        ]
        return (
            len(mismatches) == 2
            and mismatches[1] == mismatches[0] + 1
            and expected[mismatches[0]] == actual[mismatches[1]]
            and expected[mismatches[1]] == actual[mismatches[0]]
        )

    def _build_mismatch_suggestion(self, value, start_idx, end_idx):
        if any(ord(ch) > 127 for ch in value):
            return (
                "Los identificadores de BYPASS solo aceptan caracteres ASCII sin tilde ni 'ñ' "
                "(usa comillas si es texto)."
            )

        delimiters = set(" \t\r\n(),{}[];:=+-*/!<>\"#.")
        word_start = start_idx
        while word_start > 0 and self.source_code[word_start - 1] not in delimiters:
            word_start -= 1

        word_end = end_idx
        while word_end < len(self.source_code) and self.source_code[word_end] not in delimiters:
            word_end += 1

        context_word = self.source_code[word_start:word_end]
        if len(context_word) > len(value):
            cleaned = re.sub(r'[^a-zA-Z0-9_]', '', context_word)
            candidates = self.BUILTIN_MODULES + list(self.KEYWORDS.keys())
            matches = difflib.get_close_matches(cleaned, candidates, n=1, cutoff=0.75) if cleaned else []
            if matches:
                return f"¿Quisiste escribir '{matches[0]}'?"
            return f"Revisa la cadena completa '{context_word}' y elimina los símbolos no válidos."

        return "Elimina este carácter no reconocido en el lenguaje."

    def tokenize(self):
        rules = [
            ('T_COMMENT', r'#.*'),
            ('T_ARROW', r'->'),
            ('T_NUMBER', r'\d+(\.\d+)?[a-zA-Z%]*'),
            ('T_STRING', r'"[^"\n]*"'),
            ('T_UNCLOSED_STRING', r'"[^"\n]*'),
            ('T_ID', r'[a-zA-Z_][a-zA-Z0-9_]*'),
            ('T_NEWLINE', r'\n'),
            ('T_SKIP', r'[ \t]+'),
            ('T_EE', r'=='),
            ('T_GE', r'>='),
            ('T_LE', r'<='),
            ('T_NE', r'!='),
            ('T_ASSIGN', r'='),
            ('T_GT', r'>'),
            ('T_LT', r'<'),
            ('T_PLUS', r'\+'),
            ('T_MINUS', r'-'),
            ('T_MUL', r'\*'),
            ('T_DIV', r'/'),
            ('T_COLON', r':'),
            ('T_SEMICOLON', r';'),
            ('T_COMMA', r','),
            ('T_DOT', r'\.'),
            ('T_LPAREN', r'\('),
            ('T_RPAREN', r'\)'),
            ('T_LBRACE', r'\{'),
            ('T_RBRACE', r'\}'),
            ('T_LBRACKET', r'\['),
            ('T_RBRACKET', r'\]'),
            ('T_MISMATCH', r'[^a-zA-Z0-9_\s=!<+*/:;,.(){}\[\]"#>-]+'),
        ]

        rule_patterns = dict(rules)
        builtin_pattern = "|".join(self.BUILTIN_MODULES)
        regex = '|'.join('(?P<%s>%s)' % pair for pair in rules)

        for mo in re.finditer(regex, self.source_code):
            kind = mo.lastgroup
            value = mo.group()
            column = mo.start() - self.line_start + 1

            if kind == 'T_NEWLINE':
                self.line_start = mo.end()
                self.line += 1
                continue
            elif kind in ('T_SKIP', 'T_COMMENT'):
                continue
            elif kind == 'T_ID':
                if value in self.KEYWORDS:
                    kind = self.KEYWORDS[value]
                    pattern = value
                elif value in self.BUILTIN_MODULES:
                    kind = 'T_BUILTIN_MOD'
                    pattern = builtin_pattern
                else:
                    misspelled = self._match_misspelled_reserved(value)
                    if misspelled:
                        expected_lexeme, expected_kind, expected_pattern = misspelled
                        self.errors.append(
                            LexicalError(
                                line=self.line,
                                column=column,
                                message=f"Palabra reservada mal escrita: '{value}'.",
                                suggestion=f"¿Quisiste escribir '{expected_lexeme}'?",
                                code="E104",
                                length=len(value),
                                source_line=self._get_source_line(self.line),
                            )
                        )
                        self.tokens.append(
                            Token(
                                expected_kind,
                                expected_lexeme,
                                self.line,
                                column,
                                pattern=expected_pattern,
                            )
                        )
                        continue
                    elif value[0].isupper():
                        kind = 'T_USER_FUN'
                        pattern = r"[A-Z][a-zA-Z0-9_]*"
                    else:
                        kind = 'T_VAR_ID'
                        pattern = r"[a-z_][a-zA-Z0-9_]*"
                self.tokens.append(Token(kind, value, self.line, column, pattern=pattern))

            elif kind == 'T_NUMBER':
                match_num = re.match(r'^(\d+(?:\.\d+)?)([a-zA-Z%]*)$', value)
                num_part = match_num.group(1) if match_num else value
                suffix = match_num.group(2) if match_num else ""
                num_pattern = rule_patterns['T_NUMBER']
                if suffix not in VALID_UNITS:
                    if suffix.lower() in VALID_UNITS:
                        sug = (
                            f"Las unidades deben escribirse en minúsculas. "
                            f"¿Quisiste escribir '{num_part}{suffix.lower()}'?"
                        )
                    else:
                        sug = "Usa una unidad válida ('hz', 'ms', 'bpm', 'db', '%') o un número sin unidad."
                    self.errors.append(
                        LexicalError(
                            line=self.line,
                            column=column,
                            message=f"Unidad física inválida '{suffix}' en '{value}'.",
                            suggestion=sug,
                            code="E103",
                            length=len(value),
                            source_line=self._get_source_line(self.line),
                        )
                    )
                    self.tokens.append(Token('T_ERROR', value, self.line, column, pattern=num_pattern))
                else:
                    self.tokens.append(Token('T_NUMBER', value, self.line, column, pattern=num_pattern))

            elif kind == 'T_UNCLOSED_STRING':
                self.errors.append(
                    LexicalError(
                        line=self.line,
                        column=column,
                        message=f"Cadena de texto sin cerrar: {value}",
                        suggestion="Añade una comilla doble '\"' al final de la cadena antes del salto de línea.",
                        code="E102",
                        length=len(value),
                        source_line=self._get_source_line(self.line),
                    )
                )
                self.tokens.append(
                    Token('T_ERROR', value, self.line, column, pattern=rule_patterns['T_UNCLOSED_STRING'])
                )

            elif kind == 'T_MISMATCH':
                sug = self._build_mismatch_suggestion(value, mo.start(), mo.end())
                self.errors.append(
                    LexicalError(
                        line=self.line,
                        column=column,
                        message=f"Carácter ilegal '{value}'",
                        suggestion=sug,
                        code="E101",
                        length=len(value),
                        source_line=self._get_source_line(self.line),
                    )
                )

            else:
                self.tokens.append(Token(kind, value, self.line, column, pattern=rule_patterns.get(kind, "")))

        self.tokens.append(Token('T_EOF', 'EOF', self.line, 1))
        return self.tokens, self.errors

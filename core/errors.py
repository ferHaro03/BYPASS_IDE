# ==========================================
# 🚨 SISTEMA DE TIPADO DE ERRORES (BYPASS)
# ==========================================

TOKEN_LABELS = {
    'T_COLON': "dos puntos ':'",
    'T_SEMICOLON': "punto y coma ';'",
    'T_COMMA': "coma ','",
    'T_DOT': "punto '.'",
    'T_RPAREN': "paréntesis de cierre ')'",
    'T_LPAREN': "paréntesis de apertura '('",
    'T_RBRACE': "llave de cierre '}'",
    'T_LBRACE': "llave de apertura '{'",
    'T_RBRACKET': "corchete de cierre ']'",
    'T_LBRACKET': "corchete de apertura '['",
    'T_ARROW': "operador de flujo '->'",
    'T_ASSIGN': "operador de asignación '='",
    'T_EE': "operador de igualdad '=='",
    'T_NE': "operador de desigualdad '!='",
    'T_GE': "operador '>='",
    'T_LE': "operador '<='",
    'T_GT': "operador '>'",
    'T_LT': "operador '<'",
    'T_PLUS': "operador '+'",
    'T_MINUS': "operador '-'",
    'T_MUL': "operador '*'",
    'T_DIV': "operador '/'",
    'T_FUNCTION': "palabra clave 'function'",
    'T_RETURN': "palabra clave 'return'",
    'T_IF': "palabra clave 'if'",
    'T_ELSE': "palabra clave 'else'",
    'T_FOR': "palabra clave 'for'",
    'T_IN': "palabra clave 'in'",
    'T_LAYOUT': "palabra clave 'ui_layout'",
    'T_KNOB': "widget 'knob'",
    'T_SWITCH': "widget 'switch'",
    'T_SLIDER': "widget 'slider'",
    'T_LABEL': "propiedad 'label'",
    'T_MONITOR': "herramienta 'monitor'",
    'T_OSCILLO': "herramienta 'oscilloscope'",
    'T_SPECTRUM': "herramienta 'spectrum'",
    'T_INPUT': "puerto 'INPUT'",
    'T_OUTPUT': "puerto 'OUTPUT'",
    'T_BUILTIN_MOD': "módulo nativo",
    'T_USER_FUN': "nombre de función (debe iniciar con Mayúscula)",
    'T_VAR_ID': "identificador de variable (en minúsculas)",
    'T_NUMBER': "número o magnitud física",
    'T_STRING': "cadena de texto",
    'T_BOOL': "valor booleano ('true' o 'false')",
    'T_EOF': "fin de archivo",
    'T_ERROR': "token inválido",
}


def format_token_label(kind):
    """Devuelve una descripción legible en español para un tipo de token."""
    return TOKEN_LABELS.get(kind, kind)


class BypassError(Exception):
    """Clase base estricta para todos los errores de compilación."""

    error_label = "ERROR"
    default_code = "E000"

    def __init__(self, line, column, message, suggestion, code=None, length=1, source_line=""):
        self.line = int(line) if isinstance(line, int) and line >= 1 else 1
        self.column = int(column) if isinstance(column, int) and column >= 1 else 1
        self.message = message
        self.suggestion = suggestion
        self.code = code or self.default_code
        self.length = max(1, int(length) if length is not None else 1)
        self.source_line = source_line or ""
        super().__init__(self.__str__())

    def _format_snippet(self):
        if not self.source_line:
            return ""
        offset = max(0, self.column - 1)
        prefix = "".join("\t" if ch == "\t" else " " for ch in self.source_line[:offset])
        if offset > len(self.source_line):
            prefix += " " * (offset - len(self.source_line))
        pointer = prefix + ("^" * self.length)
        return f"\n   | {self.source_line}\n   | {pointer}"

    def __str__(self):
        snippet = self._format_snippet()
        return (
            f"❌ [{self.error_label} {self.code}] Línea {self.line}, Col {self.column} | "
            f"{self.message}{snippet}\n   💡 Sugerencia: {self.suggestion}"
        )


class LexicalError(BypassError):
    """Errores de vocabulario: caracteres ilegales, cadenas sin cerrar, unidades inválidas."""

    error_label = "ERROR LÉXICO"
    default_code = "E100"


class BypassSyntaxError(BypassError):
    """Errores de estructura: delimitadores desbalanceados, reglas de producción."""

    error_label = "ERROR SINTÁCTICO"
    default_code = "E200"


class SemanticError(BypassError):
    """Errores de contexto: tipos incompatibles, variables no declaradas."""

    error_label = "ERROR SEMÁNTICO"
    default_code = "E300"


def compile_source(code: str, run_parser: bool = True):
    """Ejecuta el análisis léxico y opcionalmente sintáctico, suprimiendo cascadas por línea."""
    if not code or not code.strip():
        return [], None, []

    from core.lexer import LexerBYPASS

    source_lines = code.splitlines()
    lexer = LexerBYPASS(code)
    tokens, lex_errors = lexer.tokenize()

    lexer_error_lines = {err.line for err in lex_errors if isinstance(err, LexicalError)}
    all_errors = list(lex_errors)
    ast_result = None

    if run_parser:
        from core.parser import ParserBYPASS

        parser = ParserBYPASS(tokens, source_lines=source_lines)
        ast_result = parser.parse()
        for err in parser.errors:
            if isinstance(err, BypassSyntaxError) and err.code != "E203" and err.line in lexer_error_lines:
                continue
            all_errors.append(err)

    return tokens, ast_result, all_errors

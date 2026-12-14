import difflib
from core.errors import BypassSyntaxError, format_token_label
from core.lexer import BUILTIN_MODULES

# ==========================================
# 🌳 NODOS DEL ÁRBOL DE SINTAXIS ABSTRACTA
# ==========================================


class ASTNode:
    pass


class NamedArg:
    def __init__(self, name_token, value_token, prop_token=None):
        self.name_token = name_token
        self.value_token = value_token
        self.prop_token = prop_token

    def __repr__(self):
        if self.prop_token is not None:
            val_str = f"{self.value_token.value}.{self.prop_token.value}"
        else:
            val_str = str(self.value_token.value)
        return f"{self.name_token.value}:{val_str}"


class ProgramNode(ASTNode):
    def __init__(self, statements):
        self.statements = statements

    def __repr__(self):
        return "\n".join([str(stmt) for stmt in self.statements])


class AudioRouteNode(ASTNode):
    def __init__(self, left, op_token, right):
        self.left = left
        self.op_token = op_token
        self.right = right

    def __repr__(self):
        return f"({self.left} {self.op_token.value} {self.right})"


class SplitterNode(ASTNode):
    def __init__(self, branches):
        self.branches = branches

    def __repr__(self):
        branches_str = ", ".join([str(b) for b in self.branches])
        return f"Splitter[{branches_str}]"


class ModuleCallNode(ASTNode):
    def __init__(self, token, params):
        self.token = token
        self.params = params

    def __repr__(self):
        params_str = ", ".join(str(p) for p in self.params)
        return f"{self.token.value}({params_str})"


class AtomicNode(ASTNode):
    def __init__(self, token):
        self.token = token
        self.value = token.value

    def __repr__(self):
        return f"{self.token.value}"


class FunctionDeclNode(ASTNode):
    def __init__(self, name_token, param_tokens, body):
        self.name_token = name_token
        self.param_tokens = param_tokens
        self.body = body

    @property
    def params(self):
        return [t.value for t in self.param_tokens]

    def __repr__(self):
        cuerpo_str = "\n  ".join([str(stmt) for stmt in self.body])
        return f"FunctionDef({self.name_token.value}, args={self.params}) {{\n  {cuerpo_str}\n}}"


class AssignmentNode(ASTNode):
    def __init__(self, target_token, value):
        self.target_token = target_token
        self.value = value

    @property
    def target(self):
        return self.target_token.value

    def __repr__(self):
        return f"Assign({self.target} = {self.value})"


class ReturnNode(ASTNode):
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"Return({self.value})"


class UILayoutNode(ASTNode):
    def __init__(self, widgets):
        self.widgets = widgets

    def __repr__(self):
        w_str = "\n  ".join([str(w) for w in self.widgets])
        return f"UILayout {{\n  {w_str}\n}}"


class ConditionNode(ASTNode):
    def __init__(self, left, op_token, right):
        self.left = left
        self.op_token = op_token
        self.right = right

    def __repr__(self):
        return f"{self.left} {self.op_token.value} {self.right}"


class IfNode(ASTNode):
    def __init__(self, condition, true_body, false_body=None):
        self.condition = condition
        self.true_body = true_body
        self.false_body = false_body

    def __repr__(self):
        t_str = "\n  ".join([str(s) for s in self.true_body])
        res = f"If({self.condition}) {{\n  {t_str}\n}}"
        if self.false_body:
            f_str = "\n  ".join([str(s) for s in self.false_body])
            res += f" Else {{\n  {f_str}\n}}"
        return res


# ==========================================
# ⚙️ ANALIZADOR SINTÁCTICO (PARSER)
# ==========================================


class ParserBYPASS:
    VALUE_KINDS = ('T_NUMBER', 'T_STRING', 'T_BOOL', 'T_VAR_ID', 'T_BUILTIN_MOD', 'T_USER_FUN', 'T_INPUT', 'T_OUTPUT', 'T_ERROR')
    GLOBAL_BOUNDARY_TOKENS = {'T_FUNCTION', 'T_LAYOUT', 'T_INPUT', 'T_OUTPUT'}
    TOP_LEVEL_DECL_TOKENS = {'T_FUNCTION', 'T_LAYOUT'}

    class DummyToken:
        def __init__(self, value="ERROR", line=1, column=1):
            self.value = value
            self.kind = "T_ERROR"
            self.line = line
            self.column = column

    def __init__(self, tokens, source_lines=None):
        self.tokens = [t for t in tokens if t.kind not in ('T_SKIP', 'T_COMMENT', 'T_NEWLINE')]
        self.source_lines = source_lines or []
        self.pos = 0
        self.current_token = self.tokens[self.pos] if self.tokens else None
        self.last_line = self.current_token.line if self.current_token else 1
        self.last_column = self.current_token.column if self.current_token else 1
        self.paren_depth = 0
        self.bracket_depth = 0
        self.errors = []
        self._builtin_lower_map = {m.lower(): m for m in BUILTIN_MODULES}

    def _get_source_line(self, line):
        if not self.source_lines:
            return ""
        idx = min(max(1, line), len(self.source_lines)) - 1
        return self.source_lines[idx]

    def _current_coords(self):
        if self.current_token:
            return self.current_token.line, self.current_token.column
        return self.last_line, self.last_column

    def advance(self):
        if self.current_token:
            if self.current_token.kind == 'T_LPAREN':
                self.paren_depth += 1
            elif self.current_token.kind == 'T_RPAREN' and self.paren_depth > 0:
                self.paren_depth -= 1
            elif self.current_token.kind == 'T_LBRACKET':
                self.bracket_depth += 1
            elif self.current_token.kind == 'T_RBRACKET' and self.bracket_depth > 0:
                self.bracket_depth -= 1
            self.last_line = self.current_token.line
            self.last_column = self.current_token.column
        self.pos += 1
        self.current_token = self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def report_error(self, message, suggestion, code="E201", token=None):
        tok = token or self.current_token
        if tok is not None:
            line = tok.line if isinstance(tok.line, int) and tok.line >= 1 else self.last_line
            col = tok.column if isinstance(tok.column, int) and tok.column >= 1 else self.last_column
            length = 1 if tok.kind == 'T_EOF' else max(1, len(str(tok.value)))
        else:
            line = self.last_line
            col = self.last_column
            length = 1

        error_obj = BypassSyntaxError(
            line=line,
            column=col,
            message=message,
            suggestion=suggestion,
            code=code,
            length=length,
            source_line=self._get_source_line(line),
        )
        self.errors.append(error_obj)

    def synchronize(self):
        sync_tokens = {
            'T_FUNCTION', 'T_IF', 'T_ELSE', 'T_LAYOUT', 'T_RETURN',
            'T_RBRACE', 'T_INPUT', 'T_OUTPUT', 'T_BUILTIN_MOD',
            'T_USER_FUN', 'T_VAR_ID',
        }
        if self.current_token and self.current_token.kind in ('T_RBRACE', 'T_EOF'):
            return
        self.advance()
        while self.current_token and self.current_token.kind != 'T_EOF':
            if self.current_token.kind in sync_tokens:
                return
            self.advance()

    def eat(self, token_kind, suggestion="Revisa la sintaxis de BYPASS.", code="E201"):
        if self.current_token and self.current_token.kind == token_kind:
            token = self.current_token
            self.advance()
            return token

        kind_actual = self.current_token.kind if self.current_token else 'T_EOF'
        expected_label = format_token_label(token_kind)
        actual_label = format_token_label(kind_actual)

        if kind_actual == 'T_EOF' and token_kind in ('T_RBRACE', 'T_RBRACKET', 'T_RPAREN'):
            self.report_error(
                f"Bloque sin cerrar. Se esperaba {expected_label} antes del fin de archivo.",
                "Revisa si olvidaste cerrar una llave '}', corchete ']' o paréntesis ')' en el bloque anterior.",
                code="E203",
            )
        else:
            self.report_error(
                f"Se esperaba {expected_label} pero se encontró {actual_label}.",
                suggestion,
                code=code,
            )

        line, col = self._current_coords()
        return self.DummyToken(line=line, column=col)

    def _consume_optional_dot_prop(self, val_tok):
        prop_tok = None
        if self.current_token and self.current_token.kind == 'T_DOT':
            dot_tok = self.current_token
            self.advance()
            if self.current_token and self.current_token.kind == 'T_VAR_ID':
                prop_tok = self.current_token
                self.advance()
            else:
                self.report_error(
                    f"Se esperaba un nombre de propiedad después de '.' en '{val_tok.value}.'.",
                    "Indica una propiedad válida, por ejemplo: Fuzz.gain.",
                    code="E201",
                    token=dot_tok,
                )
        return prop_tok

    # --- MÉTODOS DE LECTURA GRAMATICAL ---
    def parse_module_call(self, module_token):
        missing_lparen = not (
            self.current_token and self.current_token.kind == 'T_LPAREN'
        )
        self.eat('T_LPAREN', "Los módulos deben llevar paréntesis, ej: Filter(cutoff: 500hz)")
        params = []

        while self.current_token and self.current_token.kind not in ('T_RPAREN', 'T_EOF'):
            if self.current_token.kind == 'T_ERROR':
                self.advance()
                if self.current_token and self.current_token.kind == 'T_COMMA':
                    self.advance()
                continue

            if self.current_token.kind not in ('T_VAR_ID', 'T_LABEL'):
                self.report_error(
                    f"Nombre de parámetro inválido cerca de '{self.current_token.value}'.",
                    "BYPASS requiere argumentos nombrados con el formato 'parametro: valor'.",
                    code="E201",
                )
                while self.current_token and self.current_token.kind not in ('T_COMMA', 'T_RPAREN', 'T_EOF'):
                    self.advance()
                if self.current_token and self.current_token.kind == 'T_COMMA':
                    self.advance()
                continue

            param_name_tok = self.current_token
            self.advance()

            if not (self.current_token and self.current_token.kind == 'T_COLON'):
                self.report_error(
                    f"Faltan los dos puntos ':' después de '{param_name_tok.value}'.",
                    "Usa el formato 'parametro: valor', por ejemplo: Filter(cutoff: 500hz).",
                    code="E201",
                )
                if self.current_token and self.current_token.kind == 'T_COMMA':
                    self.advance()
                    next_tok = self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else None
                    if (
                        self.current_token
                        and self.current_token.kind in self.VALUE_KINDS
                        and not (next_tok and next_tok.kind == 'T_COLON')
                    ):
                        self.advance()
                        if self.current_token and self.current_token.kind == 'T_DOT':
                            self.advance()
                            if self.current_token and self.current_token.kind == 'T_VAR_ID':
                                self.advance()
                        if self.current_token and self.current_token.kind == 'T_COMMA':
                            self.advance()
                    continue
                else:
                    while self.current_token and self.current_token.kind not in ('T_COMMA', 'T_RPAREN', 'T_EOF'):
                        self.advance()
                    if self.current_token and self.current_token.kind == 'T_COMMA':
                        self.advance()
                    continue

            self.advance()  # consume ':'

            if self.current_token and self.current_token.kind in self.VALUE_KINDS:
                val_tok = self.current_token
                self.advance()
                prop_tok = self._consume_optional_dot_prop(val_tok)
                params.append(NamedArg(param_name_tok, val_tok, prop_tok))
            else:
                self.report_error(
                    f"Valor inválido asignado a '{param_name_tok.value}'.",
                    "Asigna un número, texto, booleano o variable después de ':'.",
                    code="E201",
                )
                while self.current_token and self.current_token.kind not in ('T_COMMA', 'T_RPAREN', 'T_EOF'):
                    self.advance()

            if self.current_token and self.current_token.kind == 'T_COMMA':
                self.advance()
            elif self.current_token and self.current_token.kind not in ('T_RPAREN', 'T_EOF'):
                self.report_error(
                    "Falta separación entre parámetros.",
                    "Usa una coma ',' entre cada parámetro.",
                    code="E201",
                )
                while self.current_token and self.current_token.kind not in ('T_COMMA', 'T_RPAREN', 'T_EOF'):
                    self.advance()
                if self.current_token and self.current_token.kind == 'T_COMMA':
                    self.advance()

        if not (missing_lparen and self.current_token and self.current_token.kind == 'T_EOF'):
            self.eat('T_RPAREN', "Cierra los parámetros con ')'")
        return ModuleCallNode(module_token, params)

    def parse_atom(self):
        token = self.current_token
        if not token:
            line, col = self._current_coords()
            return AtomicNode(self.DummyToken("None", line=line, column=col))

        if token.kind == 'T_ERROR':
            self.advance()
            return AtomicNode(token)

        if token.kind == 'T_LBRACKET':
            self.eat('T_LBRACKET')
            branches = [self.parse_routing()]
            while self.current_token and self.current_token.kind == 'T_COMMA':
                self.eat('T_COMMA')
                branches.append(self.parse_routing())
            self.eat('T_RBRACKET', "Cierra el arreglo paralelo con ']'")
            return SplitterNode(branches)

        valid_atoms = (
            'T_INPUT', 'T_OUTPUT', 'T_BUILTIN_MOD', 'T_USER_FUN',
            'T_VAR_ID', 'T_MONITOR', 'T_STRING', 'T_NUMBER', 'T_BOOL',
        )

        if token.kind in valid_atoms:
            next_tok = self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else None
            after_next = self.tokens[self.pos + 2] if self.pos + 2 < len(self.tokens) else None
            has_lparen = next_tok is not None and next_tok.kind == 'T_LPAREN'
            looks_like_named_args = (
                next_tok is not None
                and next_tok.line == token.line
                and next_tok.kind in ('T_VAR_ID', 'T_LABEL')
                and after_next is not None
                and after_next.line == token.line
                and after_next.kind == 'T_COLON'
            )
            looks_like_unopened_close = (
                next_tok is not None
                and next_tok.line == token.line
                and next_tok.kind == 'T_RPAREN'
                and self.paren_depth == 0
            )

            if token.kind == 'T_VAR_ID' and (has_lparen or looks_like_named_args):
                lowered = token.value.lower()
                matched_mod = self._builtin_lower_map.get(lowered)
                if not matched_mod:
                    mod_matches = difflib.get_close_matches(
                        lowered, list(self._builtin_lower_map.keys()), n=1, cutoff=0.8
                    )
                    if mod_matches:
                        matched_mod = self._builtin_lower_map[mod_matches[0]]
                if matched_mod:
                    self.report_error(
                        f"El módulo nativo '{token.value}' debe iniciar con Mayúscula.",
                        f"¿Quisiste escribir '{matched_mod}'?",
                        code="E205",
                        token=token,
                    )
                    token.kind = 'T_BUILTIN_MOD'
                    token.value = matched_mod
                else:
                    stripped = token.value.lstrip("_")
                    cap_name = (stripped[0].upper() + stripped[1:]) if stripped else "MiFuncion"
                    self.report_error(
                        f"La función o módulo '{token.value}' debe iniciar con Mayúscula.",
                        f"Renómbralo a '{cap_name}' si es una llamada de función.",
                        code="E205",
                        token=token,
                    )

            self.advance()
            if self.current_token and self.current_token.kind == 'T_LPAREN':
                return self.parse_module_call(token)

            if (
                token.kind in ('T_BUILTIN_MOD', 'T_USER_FUN', 'T_MONITOR', 'T_VAR_ID')
                and (looks_like_named_args or looks_like_unopened_close)
            ):
                return self.parse_module_call(token)

            return AtomicNode(token)

        err_line = token.line
        start_paren_depth = self.paren_depth
        start_bracket_depth = self.bracket_depth
        self.report_error(
            f"Elemento irreconocible '{token.value}'.",
            "Usa INPUT, OUTPUT, módulos nativos, variables o literales válidos.",
            code="E201",
            token=token,
        )
        while (
            self.current_token
            and self.current_token.kind not in ('T_EOF', 'T_RBRACE', 'T_LBRACE', 'T_SEMICOLON')
            and self.current_token.line == err_line
        ):
            if self.current_token.kind == 'T_RPAREN' and start_paren_depth > 0:
                break
            if self.current_token.kind == 'T_RBRACKET' and start_bracket_depth > 0:
                break
            self.advance()
        return AtomicNode(self.DummyToken(token.value, line=token.line, column=token.column))

    def parse_routing(self):
        left = self.parse_atom()
        if self.current_token and self.current_token.kind == 'T_ARROW':
            op = self.current_token
            self.advance()
            if not self.current_token or self.current_token.kind in (
                'T_EOF', 'T_ARROW', 'T_RBRACE', 'T_RBRACKET', 'T_RPAREN'
            ):
                self.report_error(
                    "Falta el módulo o puerto de destino después de '->'.",
                    "Conecta '->' a un módulo, variable o puerto de salida válido (ej. OUTPUT).",
                    code="E202",
                    token=op,
                )
                return AudioRouteNode(
                    left,
                    op,
                    AtomicNode(self.DummyToken("ERROR", line=op.line, column=op.column)),
                )
            right = self.parse_routing()
            return AudioRouteNode(left, op, right)
        return left

    def _close_block_or_report_e203(self, block_label):
        if self.current_token and self.current_token.kind == 'T_RBRACE':
            self.advance()
            return
        if not self.current_token or self.current_token.kind == 'T_EOF':
            self.report_error(
                f"{block_label} sin cerrar. Se esperaba llave de cierre '}}' antes del fin de archivo.",
                "Agrega la llave de cierre '}' correspondiente al bloque.",
                code="E203",
            )
        else:
            self.report_error(
                f"{block_label} sin cerrar. Se esperaba llave de cierre '}}' antes de '{self.current_token.value}'.",
                "Agrega la llave de cierre '}' antes de continuar con el ámbito global.",
                code="E203",
            )

    def parse_function_decl(self):
        func_token = self.eat('T_FUNCTION')
        func_col = func_token.column
        if self.current_token and self.current_token.kind == 'T_VAR_ID':
            bad_tok = self.current_token
            cap_name = bad_tok.value[0].upper() + bad_tok.value[1:] if bad_tok.value else bad_tok.value
            self.report_error(
                f"El nombre de la función '{bad_tok.value}' debe iniciar con Mayúscula.",
                f"Renombra la función a '{cap_name}'.",
                code="E205",
                token=bad_tok,
            )
            name_token = bad_tok
            self.advance()
        else:
            name_token = self.eat('T_USER_FUN', "La función debe iniciar con Mayúscula.", code="E205")

        self.eat('T_LPAREN', "Faltan paréntesis '(' para los parámetros.")

        param_tokens = []
        if self.current_token and self.current_token.kind == 'T_VAR_ID':
            param_tokens.append(self.eat('T_VAR_ID'))
            while self.current_token and self.current_token.kind == 'T_COMMA':
                self.eat('T_COMMA')
                if self.current_token and self.current_token.kind == 'T_VAR_ID':
                    param_tokens.append(self.eat('T_VAR_ID'))
                else:
                    self.report_error(
                        "Se esperaba un nombre de parámetro en minúsculas después de ','.",
                        "Agrega el nombre del parámetro o elimina la coma sobrante.",
                        code="E201",
                    )
                    break

        self.eat('T_RPAREN', "Cierra los parámetros con ')'")
        self.eat('T_LBRACE', "Abre el cuerpo de la función con '{'")

        body_statements = []
        has_return = False
        while self.current_token and self.current_token.kind not in ('T_RBRACE', 'T_EOF'):
            if self.current_token.kind in self.GLOBAL_BOUNDARY_TOKENS:
                break
            if has_return and self.current_token.column <= func_col:
                break
            stmt = self.parse_statement()
            if stmt is not None:
                body_statements.append(stmt)
                if isinstance(stmt, ReturnNode):
                    has_return = True

        self._close_block_or_report_e203(f"Bloque de función '{name_token.value}'")
        return FunctionDeclNode(name_token, param_tokens, body_statements)

    def parse_ui_layout(self):
        self.eat('T_LAYOUT')
        self.eat('T_LBRACE', "Abre el bloque de UI con '{'")
        widgets = []

        ui_tokens = ('T_KNOB', 'T_SWITCH', 'T_SLIDER', 'T_LABEL')
        while self.current_token and self.current_token.kind not in ('T_RBRACE', 'T_EOF'):
            if self.current_token.kind in self.GLOBAL_BOUNDARY_TOKENS:
                break
            if self.current_token.kind in ui_tokens:
                widget_token = self.current_token
                self.advance()
                widgets.append(self.parse_module_call(widget_token))
            else:
                self.report_error(
                    f"Elemento UI inválido '{self.current_token.value}'.",
                    "Usa knob, switch, slider o label.",
                    code="E201",
                )
                self.advance()

        self._close_block_or_report_e203("Bloque 'ui_layout'")
        return UILayoutNode(widgets)

    def parse_if_statement(self):
        self.eat('T_IF')
        has_lparen = False
        if self.current_token and self.current_token.kind == 'T_LPAREN':
            self.advance()
            has_lparen = True
        else:
            self.report_error(
                "La condición del 'if' debe ir entre paréntesis '()'.",
                "Envuelve la condición entre paréntesis, por ejemplo: if (pedal == true) { ... }",
                code="E201",
            )

        left = self.parse_atom()
        op_tokens = ('T_EE', 'T_GE', 'T_LE', 'T_NE', 'T_GT', 'T_LT')
        if self.current_token and self.current_token.kind in op_tokens:
            op = self.current_token
            self.advance()
            right = self.parse_atom()
            condition = ConditionNode(left, op, right)
        else:
            self.report_error(
                "Falta operador lógico en la condición del 'if'.",
                "Usa ==, !=, >=, <=, > o < (ej. if (pedal == true)).",
                code="E201",
            )
            line, col = self._current_coords()
            condition = ConditionNode(
                left,
                self.DummyToken("==", line=line, column=col),
                self.DummyToken("error", line=line, column=col),
            )
            if self.current_token and self.current_token.kind not in ('T_RPAREN', 'T_LBRACE', 'T_EOF'):
                self.advance()

        if has_lparen:
            self.eat('T_RPAREN', "Cierra la condición con ')'")
        elif self.current_token and self.current_token.kind == 'T_RPAREN':
            self.advance()

        self.eat('T_LBRACE', "Abre el bloque If con '{'")

        true_body = []
        while self.current_token and self.current_token.kind not in ('T_RBRACE', 'T_EOF'):
            if self.current_token.kind in self.TOP_LEVEL_DECL_TOKENS:
                break
            stmt = self.parse_statement()
            if stmt is not None:
                true_body.append(stmt)
        self._close_block_or_report_e203("Bloque 'if'")

        false_body = None
        if self.current_token and self.current_token.kind == 'T_ELSE':
            self.eat('T_ELSE')
            self.eat('T_LBRACE', "Abre el bloque Else con '{'")
            false_body = []
            while self.current_token and self.current_token.kind not in ('T_RBRACE', 'T_EOF'):
                if self.current_token.kind in self.TOP_LEVEL_DECL_TOKENS:
                    break
                stmt = self.parse_statement()
                if stmt is not None:
                    false_body.append(stmt)
            self._close_block_or_report_e203("Bloque 'else'")

        return IfNode(condition, true_body, false_body)

    def parse_statement(self):
        token = self.current_token
        if not token:
            return None

        try:
            if token.kind == 'T_ERROR':
                self.advance()
                return None

            if token.kind == 'T_RBRACE':
                self.report_error(
                    "Llave de cierre '}' inesperada sin un bloque de apertura.",
                    "Elimina esta llave '}' sobrante o revisa si falta una apertura '{'.",
                    code="E201",
                    token=token,
                )
                self.advance()
                return None

            if token.kind in ('T_VAR_ID', 'T_USER_FUN'):
                next_token = self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else None
                if next_token and next_token.kind in ('T_VAR_ID', 'T_USER_FUN', 'T_LPAREN', 'T_LBRACE'):
                    keywords = {
                        'return': 'T_RETURN',
                        'function': 'T_FUNCTION',
                        'ui_layout': 'T_LAYOUT',
                        'if': 'T_IF',
                        'else': 'T_ELSE',
                    }
                    matches = difflib.get_close_matches(token.value, keywords.keys(), n=1, cutoff=0.7)
                    if matches:
                        keyword = matches[0]
                        self.report_error(
                            f"Comando irreconocible '{token.value}'.",
                            f"Por la estructura, ¿quisiste escribir '{keyword}'?",
                            code="E201",
                            token=token,
                        )
                        token.kind = keywords[keyword]
                        token.value = keyword

            if token.kind == 'T_FUNCTION':
                return self.parse_function_decl()
            if token.kind == 'T_LAYOUT':
                return self.parse_ui_layout()
            if token.kind == 'T_IF':
                return self.parse_if_statement()
            if token.kind == 'T_RETURN':
                self.eat('T_RETURN')
                return ReturnNode(self.parse_routing())

            next_token = self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else None
            if token.kind == 'T_VAR_ID' and next_token and next_token.kind == 'T_ASSIGN':
                target_token = self.current_token
                self.advance()
                self.advance()
                value = self.parse_routing()
                return AssignmentNode(target_token, value)

            if (
                token.kind in ('T_NUMBER', 'T_STRING', 'T_BOOL', 'T_BUILTIN_MOD', 'T_USER_FUN', 'T_INPUT', 'T_OUTPUT')
                and next_token
                and next_token.kind == 'T_ASSIGN'
            ):
                self.report_error(
                    f"Objetivo de asignación inválido '{token.value}'.",
                    "Solo una variable en minúsculas (ej. mi_filtro = ...) puede recibir una asignación.",
                    code="E204",
                    token=token,
                )
                target_token = token
                self.advance()
                self.advance()
                value = self.parse_routing()
                return AssignmentNode(target_token, value)

            return self.parse_routing()

        except Exception as e:
            self.report_error(str(e), "Verifica la sintaxis de esta sentencia.", code="E201")
            self.synchronize()
            return None

    def parse(self):
        if not self.tokens or (len(self.tokens) == 1 and self.tokens[0].kind == 'T_EOF'):
            return "Código vacío"

        statements = []
        while self.current_token and self.current_token.kind != 'T_EOF':
            stmt = self.parse_statement()
            if stmt is not None:
                statements.append(stmt)

        return ProgramNode(statements)

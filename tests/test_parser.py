import os
import unittest
from core.errors import BypassSyntaxError, LexicalError, compile_source
from core.parser import AssignmentNode, AudioRouteNode, FunctionDeclNode, ModuleCallNode, NamedArg
from core.semantics import SemanticAnalyzer

EXAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "examples")


class TestParserBYPASS(unittest.TestCase):
    def test_e201_missing_colon_no_cascade_and_readable_labels(self):
        _, ast, errors = compile_source("Filter(cutoff, 500hz)")
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], BypassSyntaxError)
        self.assertEqual(errors[0].code, "E201")
        self.assertNotIn("T_COLON", str(errors[0]))

        # Preserva argumentos siguientes válidos en la misma llamada
        _, ast2, errors2 = compile_source("Filter(cutoff, 500hz, q: 1.2)")
        self.assertEqual(len(errors2), 1)
        self.assertEqual(errors2[0].code, "E201")
        call = ast2.statements[0]
        self.assertIsInstance(call, ModuleCallNode)
        self.assertEqual(len(call.params), 1)
        self.assertEqual(call.params[0].name_token.value, "q")

        # Si el siguiente argumento ya trae ':', no lo consume como valor huérfano
        _, ast3, errors3 = compile_source('Filter(cutoff, type: "LP")')
        self.assertEqual(len(errors3), 1)
        self.assertEqual(errors3[0].code, "E201")
        call3 = ast3.statements[0]
        self.assertEqual(len(call3.params), 1)
        self.assertEqual(call3.params[0].name_token.value, "type")

    def test_e201_if_missing_operator_and_missing_parens_no_cascade(self):
        _, _, errors1 = compile_source("if (flag) { INPUT -> OUTPUT }")
        self.assertEqual(len(errors1), 1)
        self.assertEqual(errors1[0].code, "E201")

        _, _, errors2 = compile_source("if flag == true { INPUT -> OUTPUT }")
        self.assertEqual(len(errors2), 1)
        self.assertEqual(errors2[0].code, "E201")

    def test_e201_missing_lparen_and_invalid_symbols_no_cascade(self):
        code = 'filtro_cinta = Filter type: "LP", cutoff: desgaste, q: 0.8)'
        _, ast, errors = compile_source(code)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], BypassSyntaxError)
        self.assertEqual(errors[0].code, "E201")
        self.assertIn("(", str(errors[0]))

        assign = ast.statements[0]
        self.assertIsInstance(assign, AssignmentNode)
        self.assertIsInstance(assign.value, ModuleCallNode)
        self.assertEqual(
            [param.name_token.value for param in assign.value.params],
            ["type", "cutoff", "q"],
        )
        self.assertTrue(all(isinstance(param, NamedArg) for param in assign.value.params))

        _, ast_fuzz, fuzz_errors = compile_source("fuzz gain: 0.5")
        self.assertEqual([error.code for error in fuzz_errors], ["E205", "E201"])
        fuzz_call = ast_fuzz.statements[0]
        self.assertIsInstance(fuzz_call, ModuleCallNode)
        self.assertEqual(fuzz_call.token.value, "Fuzz")
        self.assertEqual(len(fuzz_call.params), 1)

        invalid_code = "a = : , )\nx = 1"
        _, invalid_ast, invalid_errors = compile_source(invalid_code)
        self.assertEqual(len(invalid_errors), 1)
        self.assertEqual(invalid_errors[0].code, "E201")
        self.assertEqual(invalid_errors[0].line, 1)
        self.assertIsInstance(invalid_ast.statements[1], AssignmentNode)
        self.assertEqual(invalid_ast.statements[1].target, "x")

        _, if_ast, if_errors = compile_source("if (: ) { INPUT -> OUTPUT }")
        self.assertEqual([error.code for error in if_errors], ["E201", "E201"])
        self.assertEqual(len(if_ast.statements[0].true_body), 1)
        self.assertIsInstance(if_ast.statements[0].true_body[0], AudioRouteNode)

        _, _, clean_errors = compile_source("INPUT -> ClassicFuzz -> OUTPUT")
        self.assertEqual(clean_errors, [])

    def test_e202_incomplete_routing(self):
        for bad_code in ("INPUT ->", "INPUT -> -> OUTPUT", "[INPUT ->] -> OUTPUT"):
            with self.subTest(code=bad_code):
                _, _, errors = compile_source(bad_code)
                self.assertTrue(any(e.code == "E202" for e in errors), f"Esperaba E202 para: {bad_code}")

    def test_e203_unclosed_block_at_eof(self):
        _, _, errors = compile_source("function Foo() {\n  x = 1\n")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].code, "E203")
        self.assertIn("llave de cierre '}'", str(errors[0]))
        self.assertIn("fin de archivo", str(errors[0]))

    def test_e203_early_stop_on_column_after_return(self):
        code = "function Foo(x) {\n  return x\nz = Delay(time: 200ms)\n"
        _, ast, errors = compile_source(code)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].code, "E203")
        self.assertEqual(errors[0].line, 3)
        self.assertIn("antes de 'z'", str(errors[0]))
        self.assertEqual(len(ast.statements), 2)
        self.assertIsInstance(ast.statements[0], FunctionDeclNode)
        self.assertIsInstance(ast.statements[1], AssignmentNode)

    def test_e203_early_stop_on_next_function_and_ui_layout(self):
        code_fn = "function A(x) {\n  return x\nfunction B(y) {\n  return y\n}"
        _, ast_fn, err_fn = compile_source(code_fn)
        self.assertEqual(len(err_fn), 1)
        self.assertEqual(err_fn[0].code, "E203")
        self.assertEqual(err_fn[0].line, 3)
        self.assertEqual(len(ast_fn.statements), 2)

        code_ui = 'function A(x) {\n  y = 1\nui_layout {\n  knob(target: y, label: "Y")\n}'
        _, ast_ui, err_ui = compile_source(code_ui)
        self.assertEqual(len(err_ui), 1)
        self.assertEqual(err_ui[0].code, "E203")
        self.assertEqual(err_ui[0].line, 3)
        self.assertEqual(len(ast_ui.statements), 2)

        code_ui_open = 'ui_layout {\n  knob(target: x, label: "X")\nfunction B(y) {\n  return y\n}'
        _, ast_ui_open, err_ui_open = compile_source(code_ui_open)
        self.assertEqual(len(err_ui_open), 1)
        self.assertEqual(err_ui_open[0].code, "E203")
        self.assertEqual(err_ui_open[0].line, 3)
        self.assertEqual(len(ast_ui_open.statements), 2)

    def test_valid_single_line_and_unindented_functions_have_no_false_e203(self):
        for code in (
            "function F(x) { return x }",
            "function F(x) {\nreturn x\n}",
        ):
            with self.subTest(code=code):
                _, _, errors = compile_source(code)
                self.assertEqual(errors, [])

    def test_if_else_allows_input_output_inside_block(self):
        code = "if (flag == true) {\n  INPUT -> OUTPUT\n} else {\n  INPUT -> OUTPUT\n}"
        _, ast, errors = compile_source(code)
        self.assertEqual(errors, [])
        self.assertEqual(len(ast.statements), 1)

    def test_orphan_rbrace_at_global_scope_reports_e201(self):
        _, ast, errors = compile_source("INPUT -> OUTPUT\n}")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].code, "E201")
        self.assertIn("Llave de cierre '}' inesperada", str(errors[0]))
        self.assertEqual(len(ast.statements), 1)

    def test_e204_invalid_lvalue(self):
        for bad_code in (
            "500hz = Filter(cutoff: 500hz)",
            "Gain = Fuzz(gain: 0.5)",
            '"texto" = 1',
            "true = 1",
            "INPUT = 1",
            "OUTPUT = 1",
            "Foo = 1",
        ):
            with self.subTest(code=bad_code):
                _, _, errors = compile_source(bad_code)
                self.assertEqual(len(errors), 1)
                self.assertEqual(errors[0].code, "E204")

    def test_e205_lowercase_function_and_builtin_module(self):
        _, ast_fn, err_fn = compile_source("function miEfecto(x) {\nreturn x\n}")
        self.assertEqual(len(err_fn), 1)
        self.assertEqual(err_fn[0].code, "E205")
        fn = ast_fn.statements[0]
        self.assertIsInstance(fn, FunctionDeclNode)
        self.assertEqual(fn.name_token.value, "miEfecto")
        self.assertEqual(fn.params, ["x"])

        _, ast_mod, err_mod = compile_source("INPUT -> fuzz(gain: 0.5) -> OUTPUT")
        self.assertEqual(len(err_mod), 1)
        self.assertEqual(err_mod[0].code, "E205")
        self.assertIn("Fuzz", err_mod[0].suggestion)
        self.assertIn("Fuzz(gain:0.5)", str(ast_mod))

        for code, expected_name in (
            ("miEfecto(x: 1)", "MiEfecto"),
            ("_miEfecto(x: 1)", "MiEfecto"),
        ):
            with self.subTest(code=code):
                _, _, err_fn_call = compile_source(code)
                self.assertEqual(len(err_fn_call), 1)
                self.assertEqual(err_fn_call[0].code, "E205")
                self.assertIn(expected_name, err_fn_call[0].suggestion)

    def test_no_cascade_from_e102_and_e103(self):
        _, _, err_str = compile_source('caracter = "vintage\nINPUT -> OUTPUT')
        self.assertEqual(len(err_str), 1)
        self.assertIsInstance(err_str[0], LexicalError)
        self.assertEqual(err_str[0].code, "E102")

        _, _, err_unit = compile_source("Filter(cutoff: 440Hz)")
        self.assertEqual(len(err_unit), 1)
        self.assertIsInstance(err_unit[0], LexicalError)
        self.assertEqual(err_unit[0].code, "E103")

    def test_e104_recovers_function_ast_without_syntax_cascade(self):
        _, ast, errors = compile_source("funtion Fx(x) {\n  return x\n}")

        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], LexicalError)
        self.assertEqual(errors[0].code, "E104")
        self.assertIsInstance(ast.statements[0], FunctionDeclNode)

    def test_e203_is_preserved_when_same_line_has_e104(self):
        _, _, errors = compile_source("funtion Fx(x) { return x")

        self.assertEqual([error.code for error in errors], ["E104", "E203"])
        self.assertIsInstance(errors[0], LexicalError)
        self.assertIsInstance(errors[1], BypassSyntaxError)

    def test_ast_metadata_and_semantics_compatibility(self):
        code = (
            "function Fx(a, b) {\n"
            "  x = Filter(cutoff: b)\n"
            "  return a -> x\n"
            "}\n"
            "ui_layout {\n"
            "  knob(target: Fuzz.gain, label: \"Drive\")\n"
            "}\n"
        )
        _, ast, errors = compile_source(code)
        self.assertEqual(errors, [])
        fn = ast.statements[0]
        self.assertIsInstance(fn, FunctionDeclNode)
        self.assertEqual(fn.params, ["a", "b"])
        self.assertEqual(fn.param_tokens[0].line, 1)

        assign = fn.body[0]
        self.assertIsInstance(assign, AssignmentNode)
        self.assertEqual(assign.target, "x")
        self.assertEqual(assign.target_token.line, 2)

        ui_node = ast.statements[1]
        knob_call = ui_node.widgets[0]
        self.assertIsInstance(knob_call.params[0], NamedArg)
        self.assertEqual(knob_call.params[0].value_token.value, "Fuzz")
        self.assertEqual(knob_call.params[0].prop_token.value, "gain")

        analyzer = SemanticAnalyzer()
        sym_table, sem_errors = analyzer.analyze(ast)
        self.assertEqual(sem_errors, [])
        self.assertTrue(any(s.name == "Fx" for s in sym_table))
        self.assertTrue(any(s.name == "x" and s.scope == "Fx" for s in sym_table))

    def test_examples_echo_compiles_cleanly(self):
        with open(os.path.join(EXAMPLES_DIR, "echo.bps"), "r", encoding="utf-8") as f:
            code = f.read()
        _, ast, errors = compile_source(code)
        self.assertEqual(errors, [])
        sym_table, sem_errors = SemanticAnalyzer().analyze(ast)
        self.assertEqual(sem_errors, [])
        self.assertTrue(any(s.name == "ModuloLoFi" for s in sym_table))

    def test_examples_shimmer_reverb_compiles_cleanly(self):
        with open(os.path.join(EXAMPLES_DIR, "shimmerReverb.bps"), "r", encoding="utf-8") as f:
            code = f.read()
        _, ast, errors = compile_source(code)
        self.assertEqual(errors, [])
        sym_table, sem_errors = SemanticAnalyzer().analyze(ast)
        self.assertEqual(sem_errors, [])
        self.assertTrue(any(s.name == "ShimmerReverb" for s in sym_table))

    def test_examples_classic_fuzz_reports_exact_e101_and_e203(self):
        with open(os.path.join(EXAMPLES_DIR, "classicFuzz.bps"), "r", encoding="utf-8") as f:
            code = f.read()
        _, ast, errors = compile_source(code)
        self.assertEqual(len(errors), 2)

        by_code = {err.code: err for err in errors}
        self.assertIn("E101", by_code)
        self.assertIn("E203", by_code)

        self.assertIsInstance(by_code["E101"], LexicalError)
        self.assertIn("Gain", by_code["E101"].suggestion)

        e203 = by_code["E203"]
        self.assertIsInstance(e203, BypassSyntaxError)
        self.assertEqual(e203.line, 15)
        self.assertEqual(e203.column, 1)
        self.assertEqual(e203.length, len("INPUT"))
        self.assertIn("ClassicFuzz", e203.message)
        self.assertIn("INPUT", e203.message)

        self.assertIsInstance(ast.statements[0], FunctionDeclNode)
        self.assertEqual(ast.statements[0].name_token.value, "ClassicFuzz")
        self.assertEqual(len(ast.statements[0].body), 4)
        self.assertIsInstance(ast.statements[1], AudioRouteNode)


if __name__ == '__main__':
    unittest.main()

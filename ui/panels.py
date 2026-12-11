from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from core.parser import (
    ASTNode,
    AssignmentNode,
    AtomicNode,
    AudioRouteNode,
    FunctionDeclNode,
    IfNode,
    ModuleCallNode,
    ProgramNode,
    ReturnNode,
    SplitterNode,
    UILayoutNode,
)

# Paleta de colores alineada con BypassHighlighter
TOKEN_STYLES = {
    'T_BUILTIN_MOD': ('#66D9EF', True),
    'T_INPUT': ('#FD971F', True),
    'T_OUTPUT': ('#FD971F', True),
    'T_USER_FUN': ('#A6E22E', False),
    'T_MONITOR': ('#98AFC7', True),
    'T_OSCILLO': ('#98AFC7', True),
    'T_SPECTRUM': ('#98AFC7', True),
    'T_KNOB': ('#FFB86C', False),
    'T_SWITCH': ('#FFB86C', False),
    'T_SLIDER': ('#FFB86C', False),
    'T_LABEL': ('#FFB86C', False),
    'T_FUNCTION': ('#E6DB74', True),
    'T_RETURN': ('#E6DB74', True),
    'T_IF': ('#E6DB74', True),
    'T_ELSE': ('#E6DB74', True),
    'T_FOR': ('#E6DB74', True),
    'T_IN': ('#E6DB74', True),
    'T_LAYOUT': ('#E6DB74', True),
    'T_BOOL': ('#E6DB74', True),
    'T_NUMBER': ('#AE81FF', False),
    'T_STRING': ('#AE81FF', False),
    'T_ARROW': ('#F92672', True),
    'T_ASSIGN': ('#F92672', True),
    'T_EE': ('#F92672', True),
    'T_GE': ('#F92672', True),
    'T_LE': ('#F92672', True),
    'T_NE': ('#F92672', True),
    'T_GT': ('#F92672', True),
    'T_LT': ('#F92672', True),
    'T_PLUS': ('#F92672', True),
    'T_MINUS': ('#F92672', True),
    'T_MUL': ('#F92672', True),
    'T_DIV': ('#F92672', True),
    'T_ERROR': ('#FF5555', True),
}


class CompilerOutputPanel(QWidget):
    """Panel derecho especializado para Tokens (Lexer), AST (Parser) y Semantics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mono_font = QFont("Consolas", 10)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        header = QLabel("COMPILER OUTPUT")
        header.setObjectName("panelHeaderLabel")
        layout.addWidget(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # --- Pestaña 1: Tokens (Lexer) ---
        tokens_page = QWidget()
        tokens_layout = QVBoxLayout(tokens_page)
        tokens_layout.setContentsMargins(4, 6, 4, 4)
        tokens_layout.setSpacing(6)

        self.token_summary_label = QLabel("Tabla de Tokens · 0 tokens")
        self.token_summary_label.setObjectName("tokenSummaryLabel")
        tokens_layout.addWidget(self.token_summary_label)

        self.token_table = QTableWidget(0, 5)
        self.token_table.setHorizontalHeaderLabels(["#", "Token", "Lexema", "Patrón", "Posición"])
        self.token_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.token_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.token_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.token_table.setShowGrid(False)
        self.token_table.setAlternatingRowColors(True)
        self.token_table.verticalHeader().setVisible(False)
        self.token_table.setFont(self._mono_font)

        t_header = self.token_table.horizontalHeader()
        t_header.setMinimumSectionSize(32)
        t_header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        t_header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        t_header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        t_header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        t_header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.token_table.setColumnWidth(2, 120)
        t_header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        tokens_layout.addWidget(self.token_table)
        self.tabs.addTab(tokens_page, "Tokens (Lexer)")

        # --- Pestaña 2: AST (Parser) ---
        self.ast_stack = QStackedWidget()

        self.ast_empty_label = QLabel("Sin AST generado — Escribe código o activa el Parser")
        self.ast_empty_label.setObjectName("emptyStateLabel")
        self.ast_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ast_empty_label.setWordWrap(True)
        self.ast_stack.addWidget(self.ast_empty_label)

        self.ast_tree = QTreeWidget()
        self.ast_tree.setColumnCount(2)
        self.ast_tree.setHeaderLabels(["Nodo AST", "Detalle / Argumentos"])
        self.ast_tree.setAlternatingRowColors(True)
        self.ast_tree.setFont(self._mono_font)
        self.ast_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        ast_header = self.ast_tree.header()
        ast_header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        ast_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.ast_stack.addWidget(self.ast_tree)
        self.ast_stack.setCurrentWidget(self.ast_empty_label)
        self.tabs.addTab(self.ast_stack, "AST (Parser)")

        # --- Pestaña 3: Semantics ---
        semantics_page = QWidget()
        semantics_layout = QVBoxLayout(semantics_page)
        semantics_layout.setContentsMargins(16, 16, 16, 16)

        self.semantics_empty_label = QLabel(
            "Analizador Semántico pendiente\n\n"
            "Aquí se visualizará la Tabla de Símbolos,\n"
            "validación de unidades DSP y detección de ciclos."
        )
        self.semantics_empty_label.setObjectName("emptyStateLabel")
        self.semantics_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.semantics_empty_label.setWordWrap(True)
        semantics_layout.addWidget(self.semantics_empty_label)

        self.tabs.addTab(semantics_page, "Semantics")

        self._apply_panel_styles()

    def _apply_panel_styles(self):
        self.setStyleSheet("""
            QLabel#tokenSummaryLabel {
                color: #8F908A;
                font-family: 'Consolas';
                font-size: 11px;
                font-weight: normal;
                padding: 2px 4px;
            }
            QLabel#emptyStateLabel {
                color: #75715E;
                background-color: #1e1e1e;
                font-family: 'Segoe UI', 'Consolas', sans-serif;
                font-size: 12px;
                font-weight: normal;
                padding: 20px;
            }
            QTableWidget, QTreeWidget {
                background-color: #1e1e1e;
                alternate-background-color: #232323;
                color: #F8F8F2;
                border: 1px solid #333333;
                selection-background-color: #2c323c;
                selection-color: #FFFFFF;
                outline: 0;
            }
            QTableWidget::item, QTreeWidget::item {
                padding: 3px 6px;
                border: none;
            }
            QHeaderView::section {
                background-color: #252525;
                color: #E6DB74;
                font-weight: bold;
                font-size: 11px;
                padding: 5px 8px;
                border: none;
                border-bottom: 1px solid #333333;
                border-right: 1px solid #2d2d2d;
            }
            QTableCornerButton::section {
                background-color: #252525;
                border: none;
                border-bottom: 1px solid #333333;
            }
        """)

    def clear_all(self):
        self.token_table.setRowCount(0)
        self.token_summary_label.setText("Tabla de Tokens · 0 tokens")
        self.ast_tree.clear()
        self.ast_empty_label.setText("Sin AST generado — Escribe código o activa el Parser")
        self.ast_stack.setCurrentWidget(self.ast_empty_label)

    def update_tokens(self, tokens):
        visible_tokens = [t for t in (tokens or []) if t.kind != 'T_EOF']
        self.token_table.setRowCount(len(visible_tokens))
        count = len(visible_tokens)
        noun = "token" if count == 1 else "tokens"
        self.token_summary_label.setText(f"Tabla de Tokens · {count} {noun}")

        self.token_table.setUpdatesEnabled(False)
        try:
            for row, tok in enumerate(visible_tokens):
                idx_item = QTableWidgetItem(str(row + 1))
                idx_item.setForeground(QColor("#75715E"))

                kind_item = QTableWidgetItem(tok.kind)
                color_hex, is_bold = TOKEN_STYLES.get(tok.kind, ('#F8F8F2', False))
                kind_item.setForeground(QColor(color_hex))
                if is_bold:
                    font = QFont(self._mono_font)
                    font.setBold(True)
                    kind_item.setFont(font)

                lex_text = str(tok.value)
                lex_item = QTableWidgetItem(lex_text)
                lex_item.setForeground(QColor('#FF5555' if tok.kind == 'T_ERROR' else '#F8F8F2'))
                lex_item.setToolTip(lex_text)

                pat_text = getattr(tok, "pattern", "")
                pat_item = QTableWidgetItem(pat_text)
                pat_item.setForeground(QColor("#8BE9FD"))
                pat_item.setToolTip(pat_text)

                pos_item = QTableWidgetItem(f"Lín {tok.line}, Col {tok.column}")
                pos_item.setForeground(QColor("#8F908A"))

                self.token_table.setItem(row, 0, idx_item)
                self.token_table.setItem(row, 1, kind_item)
                self.token_table.setItem(row, 2, lex_item)
                self.token_table.setItem(row, 3, pat_item)
                self.token_table.setItem(row, 4, pos_item)
        finally:
            self.token_table.setUpdatesEnabled(True)

    def update_ast(self, ast_root, parser_enabled=True):
        self.ast_tree.clear()
        if not parser_enabled:
            self.ast_empty_label.setText("Parser desactivado en la barra de herramientas")
            self.ast_stack.setCurrentWidget(self.ast_empty_label)
            return

        if ast_root is None or not isinstance(ast_root, ASTNode):
            self.ast_empty_label.setText("Sin AST generado — Escribe código o activa el Parser")
            self.ast_stack.setCurrentWidget(self.ast_empty_label)
            return

        self.populate_ast(ast_root)
        self.ast_tree.expandAll()
        self.ast_stack.setCurrentWidget(self.ast_tree)

    def populate_ast(self, ast_root):
        root_item = self._build_ast_item(ast_root)
        self.ast_tree.addTopLevelItem(root_item)

    def _make_tree_item(self, label, detail="", color="#F8F8F2", bold=False):
        item = QTreeWidgetItem([label, detail])
        item.setForeground(0, QColor(color))
        if bold:
            font = QFont(self._mono_font)
            font.setBold(True)
            item.setFont(0, font)
        item.setForeground(1, QColor("#E6DB74" if detail else "#75715E"))
        return item

    def _build_ast_item(self, node):
        if isinstance(node, ProgramNode):
            count = len(node.statements)
            noun = "sentencia" if count == 1 else "sentencias"
            item = self._make_tree_item("Program", f"{count} {noun}", color="#66D9EF", bold=True)
            for stmt in node.statements:
                item.addChild(self._build_ast_item(stmt))
            return item

        if isinstance(node, FunctionDeclNode):
            sig = f"{node.name_token.value}({', '.join(node.params)})"
            item = self._make_tree_item("FunctionDecl", sig, color="#A6E22E", bold=True)
            for stmt in node.body:
                item.addChild(self._build_ast_item(stmt))
            return item

        if isinstance(node, AssignmentNode):
            item = self._make_tree_item("Assignment", node.target, color="#E6DB74", bold=True)
            item.addChild(self._build_ast_item(node.value))
            return item

        if isinstance(node, AudioRouteNode):
            item = self._make_tree_item("AudioRoute (->)", "flujo de señal", color="#F92672", bold=True)
            item.addChild(self._build_ast_item(node.left))
            item.addChild(self._build_ast_item(node.right))
            return item

        if isinstance(node, SplitterNode):
            item = self._make_tree_item("Splitter [ ]", f"{len(node.branches)} ramas", color="#FD971F", bold=True)
            for branch in node.branches:
                item.addChild(self._build_ast_item(branch))
            return item

        if isinstance(node, ModuleCallNode):
            item = self._make_tree_item("ModuleCall", node.token.value, color="#66D9EF", bold=True)
            for arg in node.params:
                if arg.prop_token is not None:
                    val_str = f"{arg.value_token.value}.{arg.prop_token.value}"
                else:
                    val_str = str(arg.value_token.value)
                arg_item = self._make_tree_item(
                    "Arg",
                    f"{arg.name_token.value}: {val_str}",
                    color="#AE81FF",
                )
                item.addChild(arg_item)
            return item

        if isinstance(node, AtomicNode):
            is_err = node.token.kind == 'T_ERROR'
            return self._make_tree_item(
                "Atom",
                f"{node.token.value} ({node.token.kind})",
                color="#FF5555" if is_err else "#F8F8F2",
                bold=is_err,
            )

        if isinstance(node, ReturnNode):
            item = self._make_tree_item("Return", "", color="#E6DB74", bold=True)
            item.addChild(self._build_ast_item(node.value))
            return item

        if isinstance(node, IfNode):
            item = self._make_tree_item("If", str(node.condition), color="#E6DB74", bold=True)
            then_item = self._make_tree_item("Then", f"{len(node.true_body)} sentencias", color="#A6E22E")
            for stmt in node.true_body:
                then_item.addChild(self._build_ast_item(stmt))
            item.addChild(then_item)

            if node.false_body is not None:
                else_item = self._make_tree_item("Else", f"{len(node.false_body)} sentencias", color="#FD971F")
                for stmt in node.false_body:
                    else_item.addChild(self._build_ast_item(stmt))
                item.addChild(else_item)
            return item

        if isinstance(node, UILayoutNode):
            item = self._make_tree_item("UILayout", f"{len(node.widgets)} controles", color="#FFB86C", bold=True)
            for widget in node.widgets:
                item.addChild(self._build_ast_item(widget))
            return item

        return self._make_tree_item(type(node).__name__, str(node), color="#8F908A")

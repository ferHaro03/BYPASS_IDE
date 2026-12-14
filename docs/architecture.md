# Arquitectura del Sistema: BYPASS IDE

## 1. Visión General

**BYPASS IDE** sigue una arquitectura modular en capas que desacopla completamente el motor del compilador (`core/`) de la interfaz gráfica (`ui/`). Este diseño permite:
1. Analizar código en tiempo real dentro del IDE sin bloquear la interfaz.
2. Ejecutar pruebas unitarias y de integración sobre el compilador sin depender de `PyQt6`.
3. Evolucionar cada fase de traducción (Léxico $\rightarrow$ Sintáctico $\rightarrow$ Semántico $\rightarrow$ Generación de Código) de forma independiente.

```text
+-----------------------------------------------------------------------+
|                        INTERFAZ GRÁFICA (ui/)                         |
|                                                                       |
|  [CodeEditor] --(400ms QTimer)--> MainWindow.run_compiler_pipeline()  |
|       ^                                       |                       |
|       | (ExtraSelections / Cursor)            v                       |
|  [Error Console] <------------------- compile_source()                |
|  [CompilerOutputPanel: Tokens Table | AST Tree | Semantics View]      |
+---------------------------------------|-------------------------------+
                                        |
                                        v
+-----------------------------------------------------------------------+
|                      NÚCLEO DEL COMPILADOR (core/)                    |
|                                                                       |
|  Código Fuente (.bps)                                                 |
|         │                                                             |
|         ▼                                                             |
|  1. LexerBYPASS (core/lexer.py)                                       |
|     ├── Emite Token(kind, value, line, column, pattern)               |
|     └── Emite LexicalError (E101–E104) + T_ERROR / Token recuperado   |
|         │                                                             |
|         ▼                                                             |
|  2. ParserBYPASS (core/parser.py)                                     |
|     ├── Construye Árbol de Sintaxis Abstracta (ProgramNode, etc.)     |
|     └── Emite BypassSyntaxError (E201–E205) con recuperación temprana  |
|         │                                                             |
|         ▼                                                             |
|  3. Filtrado de Cascadas (core/errors.py)                             |
|     └── Suprime errores sintácticos secundarios en líneas con E1xx    |
|         │                                                             |
|         ▼                                                             |
|  4. SemanticAnalyzer (core/semantics.py) [En desarrollo]              |
|     └── Recorre el AST y construye SymbolTable                        |
+-----------------------------------------------------------------------+
```

---

## 2. Flujo del Pipeline de Compilación (`compile_source`)

El punto de entrada unificado para compilar un script `.bps` es la función `compile_source(code: str, run_parser: bool = True)` en `core/errors.py`:

1. **Fase 1 — Análisis Léxico (`LexerBYPASS.tokenize`):**
   - Recorre el texto mediante 30 expresiones regulares evaluadas en orden de prioridad y registra en cada `Token` la expresión regular exacta (`pattern`) con la que coincidió.
   - Clasifica identificadores mediante consulta en `KEYWORDS` y `BUILTIN_MODULES`, detecta palabras reservadas o módulos mal escritos (`E104` con recuperación de token) y distingue roles por capitalización (`Mayúscula` $\rightarrow$ `T_USER_FUN`, `minúscula` $\rightarrow$ `T_VAR_ID`).
   - Valida unidades numéricas (`hz`, `ms`, `bpm`, `db`, `%`) y cadenas cerradas. Ante errores (`E102`, `E103`), registra el `LexicalError` e inserta un token marcador `T_ERROR` para preservar la estructura de la sentencia en el Parser.
2. **Fase 2 — Análisis Sintáctico (`ParserBYPASS.parse`):**
   - Filtra comentarios, espacios y saltos de línea, conservando las coordenadas originales (`line`, `column`) de cada token.
   - Aplica descenso recursivo (11 producciones EBNF) para construir nodos enriquecidos del AST (`ProgramNode`, `FunctionDeclNode`, `AudioRouteNode`, `SplitterNode`, `ModuleCallNode` con `NamedArg`, `AssignmentNode`, `IfNode`, `UILayoutNode`).
   - Implementa **fronteras de ámbito global** (`GLOBAL_BOUNDARY_TOKENS = {'T_FUNCTION', 'T_LAYOUT', 'T_INPUT', 'T_OUTPUT'}`) y una heurística de indentación tras `return` para detectar llaves `}` faltantes (`E203`) exactamente donde inicia la siguiente sentencia global, evitando que un bloque abierto absorba el resto del archivo.
3. **Fase 3 — Supresión de Errores en Cascada:**
   - `compile_source()` cruza las líneas con `LexicalError` contra los `BypassSyntaxError` reportados. Si una línea ya tiene un error léxico (por ejemplo, `Ga&in` que parte un identificador), oculta los errores sintácticos derivados en esa misma línea, conservando siempre `E203` (bloque sin cerrar).

---

## 3. Componentes Principales

### Núcleo (`core/`)
- **`core/errors.py`:** Define la jerarquía `BypassError` $\rightarrow$ `LexicalError`, `BypassSyntaxError`, `SemanticError`. Cada excepción almacena `code`, `line`, `column`, `length`, `source_line`, `message` y `suggestion`, y renderiza automáticamente el fragmento de línea con puntero `^`. Incluye `TOKEN_LABELS` para traducir tipos de token internos a descripciones legibles en español.
- **`core/lexer.py`:** Implementa `Token` (con atributo `pattern`) y `LexerBYPASS`, además de utilidades de diagnóstico con `difflib` y detección de transposiciones para `E101` y `E104`.
- **`core/parser.py`:** Define todas las clases de nodos del AST y `ParserBYPASS` con recuperación en modo pánico (`synchronize`) y detección de convenciones (`E205`), L-Values inválidos (`E204`) y ruteos incompletos (`E202`).
- **`core/semantics.py`:** Implementa `SemanticAnalyzer` con patrón *Visitor* para poblar `Symbol` (`Puerto`, `Función`, `Parámetro`, `Variable`, `Módulo Nativo`). Actualmente permanece desactivado en la barra de herramientas mientras se desarrollan las reglas de validación DSP.

### Interfaz Gráfica (`ui/`)
- **`ui/main_window.py`:**
  - `CodeEditor` + `LineNumberArea`: Editor monoespaciado (`Consolas`) con margen dinámico de líneas y método `set_error_underlines()` basado en `QTextEdit.ExtraSelection` (`WaveUnderline` rojo para errores léxicos y naranja para sintácticos).
  - `MainWindow`: Coordina el `QTimer` de *debounce* (`400 ms`) al editar texto, la barra de herramientas (`Nuevo`, `Carpeta`, `Guardar`, interruptores de fase `Parser`/`Semantics`, `BUILD`), el explorador `QTreeView` y la consola `ERRORS & DIAGNOSTICS` con salto automático al cursor (`navigate_to_error`).
- **`ui/panels.py`:** Define `CompilerOutputPanel` con tres pestañas especializadas:
  1. `Tokens (Lexer)`: `QTableWidget` de 5 columnas (`#`, `Token`, `Lexema`, `Patrón`, `Posición`) coloreada por categoría léxica.
  2. `AST (Parser)`: `QTreeWidget` jerárquico construido recursivamente desde los nodos del AST.
  3. `Semantics`: Vista informativa de estado pendiente.
- **`ui/highlighter.py`:** `BypassHighlighter` aplica reglas `QSyntaxHighlighter` en tiempo real sincronizadas con las categorías léxicas del lenguaje.
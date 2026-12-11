# BYPASS IDE 🎸🔊
**Entorno de Desarrollo Integrado y Lenguaje de Dominio Específico (DSL) para el diseño de efectos de audio.**

**BYPASS** permite a músicos, ingenieros y desarrolladores programar cadenas y algoritmos de procesamiento de señales digitales (DSP) mediante una sintaxis declarativa orientada al flujo de audio (`->`), combinada con un IDE de escritorio en **PyQt6** que ofrece análisis léxico y sintáctico en tiempo real.

---

## ✨ Características Principales

- **Analizador Léxico (`LexerBYPASS`):** Tokenización basada en expresiones regulares con soporte para magnitudes físicas del dominio de audio (`hz`, `ms`, `bpm`, `db`, `%`), literales booleanos (`true`, `false`), cadenas y validación estricta de caracteres ASCII.
- **Analizador Sintáctico (`ParserBYPASS`):** Parser de descenso recursivo que construye un **Árbol de Sintaxis Abstracta (AST)** con soporte para ruteo en serie (`->`), procesamiento en paralelo (`[ ]`), funciones personalizadas, estructuras condicionales (`if / else`) y bloques de interfaz (`ui_layout`).
- **Sistema de Diagnóstico y Recuperación de Errores:**
  - Clasificación estructurada por fase y código (`E101`–`E103` Léxicos, `E201`–`E205` Sintácticos).
  - Recuperación temprana en fronteras de ámbito (evita que una llave `}` sin cerrar secuestre el resto del archivo) y supresión de errores en cascada.
  - Mensajes en español con línea, columna, fragmento de código con puntero visual (`^`) y sugerencias inteligentes mediante similitud de texto (`difflib`).
- **Interfaz Especializada en PyQt6:**
  - **Editor de Código:** Numeración de líneas, resaltado de sintaxis estilo Monokai, subrayado ondulado sobre errores y navegación por clic desde la consola.
  - **Compiler Output:** Tabla estructurada de **Tokens (Lexer)** con colores por categoría y visor jerárquico expandible del **AST (Parser)**.
  - **Explorador de Archivos:** Gestión integrada de scripts `.bps`.

---

## 🗂️ Estructura del Proyecto

```text
BYPASS_PROJECT/
├── main.py                     # Punto de entrada de la aplicación PyQt6
├── README.md                   # Documentación general del proyecto
├── core/                       # Núcleo del compilador
│   ├── errors.py               # Taxonomía de errores (E1xx/E2xx), formato visual y compile_source()
│   ├── lexer.py                # Analizador léxico (LexerBYPASS) y definición de tokens
│   ├── parser.py               # Analizador sintáctico (ParserBYPASS) y nodos del AST
│   ├── semantics.py            # Analizador semántico (estructura base / tabla de símbolos)
│   └── codegen.py              # Generador de código DSP (reservado para etapa futura)
├── ui/                         # Interfaz gráfica de usuario (PyQt6)
│   ├── main_window.py          # Ventana principal, editor, barra de herramientas y consola
│   ├── panels.py               # Panel CompilerOutputPanel (Tabla de Tokens y Árbol AST)
│   └── highlighter.py          # Resaltador de sintaxis en tiempo real (BypassHighlighter)
├── examples/                   # Scripts de ejemplo en lenguaje BYPASS (.bps)
│   ├── echo.bps                # Lo-Fi Tape Echo con procesamiento en paralelo y UI
│   ├── shimmerReverb.bps       # Reverb espacial con función parametrizada
│   └── classicFuzz.bps         # Caso de prueba con errores léxicos/sintácticos intencionales
├── tests/                      # Suite de pruebas automatizadas (unittest)
│   ├── test_lexer.py           # Pruebas unitarias del analizador léxico (E101–E103)
│   └── test_parser.py          # Pruebas unitarias del parser, recuperación y ejemplos (E201–E205)
└── docs/                       # Documentación técnica y manual de usuario
    ├── user_manual.md          # Manual de uso del IDE y referencia del lenguaje BYPASS
    ├── architecture.md         # Arquitectura interna y flujo de datos del sistema
    ├── lexical_analysis.md     # Especificación formal de tokens y expresiones regulares
    ├── parser_and_ast.md       # Gramática, nodos AST y manejo de errores sintácticos
    └── teoría.md               # Fundamentos de teoría de lenguajes y autómatas
```

---

## 🛠️ Requisitos e Instalación

- **Python 3.10** o superior
- **PyQt6**

1. **Clona el repositorio:**
   ```bash
   git clone [https://github.com/ferHaro03/BYPASS_IDE.git](https://github.com/ferHaro03/BYPASS_IDE.git)
   cd BYPASS_IDE
   ```

2. **Instala las dependencias:**
   ```bash
   pip install PyQt6
   ```

3. **Ejecuta el IDE:**
   ```bash
   python main.py
   ```
   *(En Windows también puedes usar `py main.py`).*

---

## 🧪 Ejecución de Pruebas

El núcleo del compilador está desacoplado de la interfaz gráfica y cuenta con una suite de pruebas en `unittest`:

```bash
python -m unittest discover -s tests -v
```

---

## 📌 Estado de Desarrollo

| Fase / Módulo | Estado | Descripción |
| :--- | :--- | :--- |
| **Análisis Léxico (`core/lexer.py`)** | ✅ Completo | Tokenización completa, unidades físicas, booleanos y detección `E101`–`E103`. |
| **Análisis Sintáctico (`core/parser.py`)** | ✅ Completo | Construcción de AST completo, recuperación temprana y errores `E201`–`E205`. |
| **Interfaz de Compilación (`ui/`)** | ✅ Funcional | Editor con subrayado de errores, tabla de tokens, árbol AST y consola interactiva. |
| **Análisis Semántico (`core/semantics.py`)** | 🚧 En desarrollo | Tabla de símbolos base implementada; validación de unidades DSP y ciclos pendiente. |
| **Vistas `Design`, `Debug & Test` y `codegen.py`** | 🚧 En desarrollo | Paneles estructurales listos en UI; motor de audio en tiempo real pendiente. |

---

## 📚 Documentación Adicional

- [Manual de Usuario (IDE y Sintaxis del Lenguaje)](./docs/user_manual.md)
- [Arquitectura Interna del Sistema](./docs/architecture.md)
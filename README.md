# BYPASS IDE 🎸🔊
**Entorno de Desarrollo Integrado y Lenguaje de Dominio Específico (DSL) para el diseño de efectos de audio.**

**BYPASS** permite a músicos, ingenieros y desarrolladores programar cadenas y algoritmos de procesamiento de señales digitales (DSP) mediante una sintaxis declarativa orientada al flujo de audio (`->`), combinada con un IDE de escritorio en **PyQt6** que ofrece análisis léxico y sintáctico en tiempo real[cite: 4].

---

## ✨ Características Principales

- **Analizador Léxico (`LexerBYPASS`):** Tokenización basada en 30 expresiones regulares con soporte para magnitudes físicas del dominio de audio (`hz`, `ms`, `bpm`, `db`, `%`), literales booleanos (`true`, `false`), cadenas, registro del patrón coincidente y validación estricta de caracteres ASCII[cite: 4].
- **Analizador Sintáctico (`ParserBYPASS`):** Parser de descenso recursivo (11 producciones EBNF) que construye un **Árbol de Sintaxis Abstracta (AST)** con soporte para ruteo en serie (`->`), procesamiento en paralelo (`[ ]`), funciones personalizadas, estructuras condicionales (`if / else`) y bloques de interfaz (`ui_layout`)[cite: 4].
- **Sistema de Diagnóstico y Recuperación de Errores:**
  - Clasificación estructurada por fase y código (`E101`–`E104` Léxicos, `E201`–`E205` Sintácticos)[cite: 4].
  - Recuperación temprana en fronteras de ámbito (evita que una llave `}` sin cerrar secuestre el resto del archivo) y supresión de errores en cascada[cite: 4].
  - Mensajes en español con línea, columna, fragmento de código con puntero visual (`^`) y sugerencias inteligentes mediante similitud de texto (`difflib`)[cite: 4].
- **Interfaz Especializada en PyQt6:**
  - **Editor de Código:** Numeración de líneas, resaltado de sintaxis estilo Monokai, subrayado ondulado sobre errores y navegación por clic desde la consola[cite: 4].
  - **Compiler Output:** Tabla estructurada de **Tokens (Lexer)** con 5 columnas (`#`, `Token`, `Lexema`, `Patrón`, `Posición`) y visor jerárquico expandible del **AST (Parser)**[cite: 4].
  - **Explorador de Archivos:** Gestión integrada de scripts `.bps`[cite: 4].

---

## 🗂️ Estructura del Proyecto

```text
BYPASS_PROJECT/
├── main.py                         # Punto de entrada de la aplicación PyQt6
├── README.md                       # Documentación general del proyecto
├── core/                           # Núcleo del compilador
│   ├── errors.py                   # Taxonomía de errores (E1xx/E2xx), formato visual y compile_source()
│   ├── lexer.py                    # Analizador léxico (LexerBYPASS), patrones y definición de tokens
│   ├── parser.py                   # Analizador sintáctico (ParserBYPASS) y nodos del AST
│   ├── semantics.py                # Analizador semántico (estructura base / tabla de símbolos)
│   └── codegen.py                  # Generador de código DSP (reservado para etapa futura)
├── ui/                             # Interfaz gráfica de usuario (PyQt6)
│   ├── main_window.py              # Ventana principal, editor, barra de herramientas y consola
│   ├── panels.py                   # Panel CompilerOutputPanel (Tabla de Tokens y Árbol AST)
│   └── highlighter.py              # Resaltador de sintaxis en tiempo real (BypassHighlighter)
├── examples/                       # Scripts de ejemplo en lenguaje BYPASS (.bps)
│   ├── echo.bps                    # Lo-Fi Tape Echo con procesamiento en paralelo y UI
│   ├── shimmerReverb.bps           # Reverb espacial con función parametrizada
│   └── classicFuzz.bps             # Caso de prueba con errores léxicos/sintácticos intencionales
├── tests/                          # Suite de pruebas automatizadas (unittest)
│   ├── test_lexer.py               # Pruebas unitarias del analizador léxico (E101–E104)
│   └── test_parser.py              # Pruebas unitarias del parser, recuperación y ejemplos (E201–E205)
└── docs/                           # Documentación técnica y manual de usuario
    ├── user_manual.md              # Manual de uso del IDE y referencia del lenguaje BYPASS
    ├── architecture.md             # Arquitectura interna y flujo de datos del sistema
    └── compiler_specification.md   # Especificación formal: tokens, gramáticas, teoría y errores
```

---

## 🛠️ Requisitos e Instalación

- **Python 3.10** o superior[cite: 4]
- **PyQt6**[cite: 4]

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
   *(En Windows también puedes usar `py main.py`).*[cite: 4]

---

## 🧪 Ejecución de Pruebas

El núcleo del compilador está desacoplado de la interfaz gráfica y cuenta con una suite de pruebas en `unittest`[cite: 4]:

```bash
python -m unittest discover -s tests -v
```

---

## 📌 Estado de Desarrollo

| Fase / Módulo | Estado | Descripción |
| :--- | :--- | :--- |
| **Análisis Léxico (`core/lexer.py`)** | ✅ Completo | 46 tokens emitidos, unidades físicas, patrones visibles en UI y detección `E101`–`E104`[cite: 4]. |
| **Análisis Sintáctico (`core/parser.py`)** | ✅ Completo | Construcción de AST completo (11 producciones EBNF), recuperación temprana y errores `E201`–`E205`[cite: 4]. |
| **Interfaz de Compilación (`ui/`)** | ✅ Funcional | Editor con subrayado de errores, tabla de tokens de 5 columnas, árbol AST y consola interactiva[cite: 4]. |
| **Análisis Semántico (`core/semantics.py`)** | 🚧 En desarrollo | Tabla de símbolos base implementada; validación de unidades DSP y ciclos pendiente[cite: 4]. |
| **Vistas `Design`, `Debug & Test` y `codegen.py`** | 🚧 En desarrollo | Paneles estructurales listos en UI; motor de audio en tiempo real pendiente[cite: 4]. |

---

## 📚 Documentación Adicional

- [Manual de Usuario (IDE y Sintaxis del Lenguaje)](./docs/user_manual.md)
- [Arquitectura Interna del Sistema](./docs/architecture.md)
- [Especificación Formal del Compilador (Tokens, Gramáticas y Errores)](./docs/compiler_specification.md)
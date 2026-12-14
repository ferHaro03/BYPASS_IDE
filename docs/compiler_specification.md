# Especificación Formal del Compilador BYPASS

## 1. Fundamento Teórico y Jerarquía de Chomsky

El compilador de **BYPASS** implementa un modelo clásico de traducción dirigida por sintaxis en fases desacopladas, alineado con los niveles de la **Jerarquía de Chomsky**:

| Nivel | Clase de Lenguaje | Autómata Equivalente | Módulo en BYPASS | Responsabilidad en el Pipeline |
| :--- | :--- | :--- | :--- | :--- |
| **Tipo 3** | Lenguajes Regulares | Autómata Finito Determinista (AFD) | `LexerBYPASS` (`core/lexer.py`) | Reconocimiento de lexemas atómicos mediante 30 expresiones regulares, filtrado de espacios/comentarios y validación de alfabeto ASCII. |
| **Tipo 2** | Lenguajes Libres de Contexto (GLC) | Autómata de Pila Determinista (APD) | `ParserBYPASS` (`core/parser.py`) | Análisis sintáctico de descenso recursivo con 11 producciones EBNF, balanceo de delimitadores (`{ }`, `[ ]`, `( )`) y construcción del AST. |
| **Tipo 1** | Lenguajes Sensibles al Contexto | Autómata Linealmente Acotado | `SemanticAnalyzer` (`core/semantics.py`) | Recorrido del AST mediante patrón *Visitor*, construcción de la Tabla de Símbolos por ámbito (`Global` / función) y futuras validaciones DSP. |

---

## 2. Catálogo Completo de Tokens (46 Tokens Emitidos)

El analizador léxico define **46 categorías de tokens emitidos** hacia el parser, respaldadas por **30 reglas de expresiones regulares** evaluadas en orden de prioridad.

### 2.1 Palabras Reservadas y Puertos del Sistema (17 tokens)
| Token | Lexema(s) | Patrón Léxico | Rol en el Lenguaje |
| :--- | :--- | :--- | :--- |
| `T_FUNCTION` | `function` | `function` | Declaración de función DSP personalizada |
| `T_RETURN` | `return` | `return` | Retorno de flujo de audio dentro de una función |
| `T_IF` | `if` | `if` | Inicio de bifurcación condicional |
| `T_ELSE` | `else` | `else` | Rama alternativa de un condicional |
| `T_FOR` | `for` | `for` | Palabra reservada para iteración |
| `T_IN` | `in` | `in` | Palabra reservada para pertenencia / iteración |
| `T_BOOL` | `true`, `false` | `true` \| `false` | Literales booleanos de control |
| `T_LAYOUT` | `ui_layout` | `ui_layout` | Bloque de diseño del panel frontal del pedal |
| `T_KNOB` | `knob` | `knob` | Control rotatorio de interfaz gráfica |
| `T_SWITCH` | `switch` | `switch` | Interruptor de encendido / True Bypass |
| `T_SLIDER` | `slider` | `slider` | Control deslizante de interfaz gráfica |
| `T_LABEL` | `label` | `label` | Etiqueta visual o propiedad de widget |
| `T_MONITOR` | `monitor` | `monitor` | Herramienta de inspección de señal |
| `T_OSCILLO` | `oscilloscope` | `oscilloscope` | Modo osciloscopio en `monitor` |
| `T_SPECTRUM` | `spectrum` | `spectrum` | Modo analizador de espectro en `monitor` |
| `T_INPUT` | `INPUT` | `INPUT` | Puerto global de entrada de audio |
| `T_OUTPUT` | `OUTPUT` | `OUTPUT` | Puerto global de salida de audio |

### 2.2 Identificadores, Módulos Nativos y Literales (5 tokens)
| Token | Ejemplos | Patrón Léxico | Rol en el Lenguaje |
| :--- | :--- | :--- | :--- |
| `T_BUILTIN_MOD` | `Gain`, `Fuzz`, `Filter`, `Delay`, `Mixer` | `Gain\|Fuzz\|Gate\|Filter\|EQ\|Delay\|Reverb\|LFO\|Chorus\|Mixer` | Módulos DSP nativos del sistema (10 módulos) |
| `T_USER_FUN` | `ClassicFuzz`, `ModuloLoFi` | `[A-Z][a-zA-Z0-9_]*` | Funciones definidas por el usuario (inicial en mayúscula) |
| `T_VAR_ID` | `senal`, `corte_frecuencia` | `[a-z_][a-zA-Z0-9_]*` | Variables, parámetros y nombres de argumentos nombrados |
| `T_NUMBER` | `0.85`, `440hz`, `400ms`, `120bpm`, `6db`, `60%` | `\d+(\.\d+)?[a-zA-Z%]*` | Escalares y magnitudes físicas válidas (`hz`, `ms`, `bpm`, `db`, `%`) |
| `T_STRING` | `"LP"`, `"vintage"`, `"stereo"` | `"[^"\n]*"` | Cadenas de texto en una sola línea |

### 2.3 Operadores (12 tokens)
| Token | Lexema | Patrón Léxico | Rol en el Lenguaje |
| :--- | :--- | :--- | :--- |
| `T_ARROW` | `->` | `->` | Operador de ruteo de señal en serie |
| `T_ASSIGN` | `=` | `=` | Asignación de variable |
| `T_EE` | `==` | `==` | Operador relacional de igualdad |
| `T_NE` | `!=` | `!=` | Operador relacional de desigualdad |
| `T_GE` | `>=` | `>=` | Operador relacional mayor o igual que |
| `T_LE` | `<=` | `<=` | Operador relacional menor o igual que |
| `T_GT` | `>` | `>` | Operador relacional mayor que |
| `T_LT` | `<` | `<` | Operador relacional menor que |
| `T_PLUS` | `+` | `\+` | Operador aritmético de suma |
| `T_MINUS` | `-` | `-` | Operador aritmético de resta |
| `T_MUL` | `*` | `\*` | Operador aritmético de multiplicación |
| `T_DIV` | `/` | `/` | Operador aritmético de división |

### 2.4 Delimitadores y Puntuación (10 tokens)
| Token | Lexema | Patrón Léxico | Rol en el Lenguaje |
| :--- | :--- | :--- | :--- |
| `T_LPAREN` | `(` | `\(` | Apertura de parámetros o condición |
| `T_RPAREN` | `)` | `\)` | Cierre de parámetros o condición |
| `T_LBRACE` | `{` | `\{` | Apertura de bloque (`function`, `if`, `else`, `ui_layout`) |
| `T_RBRACE` | `}` | `\}` | Cierre de bloque |
| `T_LBRACKET` | `[` | `\[` | Apertura de arreglo en paralelo (*Splitter*) |
| `T_RBRACKET` | `]` | `\]` | Cierre de arreglo en paralelo (*Splitter*) |
| `T_COLON` | `:` | `:` | Separador clave-valor en argumentos nombrados |
| `T_SEMICOLON` | `;` | `;` | Separador opcional de sentencia |
| `T_COMMA` | `,` | `,` | Separador de parámetros, argumentos o ramas paralelas |
| `T_DOT` | `.` | `\.` | Acceso a propiedad (ej. `Fuzz.gain`) |

### 2.5 Tokens de Control y Reglas Internas del Escáner
* **Tokens de control emitidos (2):**
  * `T_ERROR`: Token centinela emitido ante cadenas sin cerrar (`E102`) o unidades físicas inválidas (`E103`) para conservar la estructura de la expresión durante el análisis sintáctico.
  * `T_EOF`: Marcador explícito de fin de archivo.
* **Reglas internas del escáner que no se emiten como categoría independiente (6):**
  * `T_COMMENT` (`#.*`), `T_NEWLINE` (`\n`) y `T_SKIP` (`[ \t]+`): consumidos y descartados por el escáner.
  * `T_ID` (`[a-zA-Z_][a-zA-Z0-9_]*`): regla intermedia reclasificada dinámicamente en palabra reservada, `T_BUILTIN_MOD`, `T_USER_FUN` o `T_VAR_ID`.
  * `T_UNCLOSED_STRING` (`"[^"\n]*`): emite `LexicalError (E102)` e inserta `T_ERROR`.
  * `T_MISMATCH` (`[^a-zA-Z0-9_\s=!<+*/:;,.(){}\[\]"#>-]+`): emite `LexicalError (E101)` y se descarta del flujo.

---

## 3. Gramática Libre de Contexto (11 Producciones EBNF)

El analizador sintáctico `ParserBYPASS` implementa una gramática determinista LL(1) de descenso recursivo compuesta por **11 reglas de producción**:

```ebnf
Program      ::= Statement* T_EOF

Statement    ::= FunctionDecl
               | UILayout
               | IfStmt
               | ReturnStmt
               | Assignment
               | Routing

FunctionDecl ::= 'function' T_USER_FUN '(' (T_VAR_ID (',' T_VAR_ID)*)? ')' '{' Statement* '}'

UILayout     ::= 'ui_layout' '{' WidgetCall* '}'
WidgetCall   ::= ('knob' | 'switch' | 'slider' | 'label') '(' ArgList? ')'

IfStmt       ::= 'if' '(' Condition ')' '{' Statement* '}' ('else' '{' Statement* '}')?
Condition    ::= Atom ('==' | '!=' | '>=' | '<=' | '>' | '<') Atom

ReturnStmt   ::= 'return' Routing

Assignment   ::= T_VAR_ID '=' Routing

Routing      ::= Atom ('->' Routing)?

Atom         ::= '[' Routing (',' Routing)* ']'
               | ModuleCall
               | ('INPUT' | 'OUTPUT' | T_BUILTIN_MOD | T_USER_FUN | T_VAR_ID | 'monitor' | T_STRING | T_NUMBER | T_BOOL | T_ERROR)

ModuleCall   ::= Callable '(' (NamedArg (',' NamedArg)*)? ')'
NamedArg     ::= (T_VAR_ID | 'label') ':' ArgValue ('.' T_VAR_ID)?
```

---

## 4. Comunicación entre el Analizador Léxico y el Sintáctico

La cooperación entre `LexerBYPASS` (`core/lexer.py`), `ParserBYPASS` (`core/parser.py`) y el coordinador `compile_source()` (`core/errors.py`) se sustenta en cuatro mecanismos formales:

1. **Interfaz Desacoplada mediante Flujo de Tokens Tipados:**
   Cada unidad léxica se encapsula en un objeto `Token(kind, value, line, column, pattern)`. El parser nunca inspecciona el texto fuente crudo para decidir reglas gramaticales; únicamente consulta `token.kind` y conserva las coordenadas originales (`line`, `column`) para reportar diagnósticos exactos.
2. **Desambiguación Léxica de Roles Gramaticales:**
   Al separar en el nivel léxico los identificadores que inician con minúscula (`T_VAR_ID`), los que inician con mayúscula (`T_USER_FUN`), los módulos nativos (`T_BUILTIN_MOD`) y los puertos (`T_INPUT`, `T_OUTPUT`), la Gramática Libre de Contexto distingue sin retroceso (*backtracking*) entre una asignación (`T_VAR_ID '=' ...`), una declaración de función (`'function' T_USER_FUN ...`) y una invocación de módulo (`T_BUILTIN_MOD '(' ... ')'`).
3. **Recuperación de Errores Sincronizada entre Fases:**
   * **Tokens centinela (`T_ERROR`):** Cuando ocurre un error `E102` o `E103`, el lexer inserta `T_ERROR` en la cinta para mantener intacta la aridad de llamadas y asignaciones, permitiendo que el parser construya el AST del resto del archivo.
   * **Reparación léxica de palabras reservadas (`E104`):** Ante una palabra reservada o puerto mal escrito (como `funtion`, `retrun`, `INPTU` o `OUTPT`), el lexer registra el `LexicalError (E104)` y emite el token reservado corregido (`T_FUNCTION`, `T_RETURN`, `T_INPUT` o `T_OUTPUT`), evitando errores sintácticos falsos en cascada. Los nombres de funciones o módulos no declarados no se consideran errores `E104`; se dejan para la fase semántica (`E3xx`).
   * **Fronteras de ámbito y modo pánico:** En el parser, los tokens `GLOBAL_BOUNDARY_TOKENS` (`T_FUNCTION`, `T_LAYOUT`, `T_INPUT`, `T_OUTPUT`) y la heurística de indentación tras `return` detienen el consumo de un bloque sin cerrar (`E203`) antes de que secuestre declaraciones posteriores.
4. **Supresión de Errores en Cascada (`compile_source`):**
   El coordinador cruza las líneas que contienen errores léxicos (`E1xx`) contra los errores sintácticos (`E2xx`). Si una línea ya presenta un fallo léxico (por ejemplo, `Ga&in` que parte un identificador en dos tokens), los errores sintácticos derivados en esa misma línea se ocultan, **excepto `E203`**, que se preserva siempre por representar un desbalance estructural de bloques.

---

## 5. Taxonomía Teórica de Errores

| Código | Fase | Nivel Formal (Chomsky) | Condición de Disparo | Estrategia de Recuperación |
| :--- | :--- | :--- | :--- | :--- |
| **`E101`** | Léxica | Tipo 3 (Regular) | Carácter o secuencia fuera del alfabeto $\Sigma$ del lenguaje (`&`, `$`, `ñ`, tildes fuera de cadenas). | Agrupa caracteres inválidos contiguos, sugiere correcciones con `difflib` y omite el fragmento ilegal. |
| **`E102`** | Léxica | Tipo 3 (Regular) | Cadena de texto iniciada con `"` que alcanza `\n` o `EOF` sin comilla de cierre. | Reporta el error léxico e inyecta un token `T_ERROR` para preservar la sentencia en el parser. |
| **`E103`** | Léxica | Tipo 3 (Regular) | Literal numérico seguido de un sufijo no perteneciente a `{'hz', 'ms', 'bpm', 'db', '%'}` o escrito en mayúsculas (`440Hz`). | Reporta el error léxico, sugiere el sufijo en minúsculas si aplica e inyecta `T_ERROR`. |
| **`E104`** | Léxica | Tipo 3 (Vocabulario fijo) | Palabra reservada o puerto mal escrito por capitalización, transposición o similitud (`funtion`, `retrun`, `INPTU`, `OUTPT`). | Reporta `LexicalError` con sugerencia e inserta el token reservado corregido en el flujo hacia el parser. Los nombres de funciones/módulos no declarados quedan para la fase semántica (`E3xx`). |
| **`E201`** | Sintáctica | Tipo 2 (Libre de Contexto) | Token inesperado en una producción de la GLC (falta `:`, `,`, `()`, operador relacional en `if`, o llave `}` huérfana). | Salta hasta el siguiente delimitador de parámetro o punto de sincronización (`synchronize`). |
| **`E202`** | Sintáctica | Tipo 2 (Libre de Contexto) | Operador de flujo `->` sin operando derecho válido (`INPUT ->`). | Construye un nodo `AudioRouteNode` con destino `AtomicNode("ERROR")` y continúa. |
| **`E203`** | Sintáctica | Tipo 2 (Autómata de Pila) | Delimitador de apertura (`{`, `[`, `(`) sin su cierre correspondiente antes de `EOF` o de una nueva frontera global. | Cierra virtualmente el bloque al detectar frontera global o `EOF` y conserva los nodos ya analizados. |
| **`E204`** | Sintáctica | Tipo 2 (Libre de Contexto) | Operador de asignación `=` precedido por un literal o módulo nativo en lugar de `T_VAR_ID`. | Reporta objetivo de asignación inválido y consume el lado derecho para mantener el AST. |
| **`E205`** | Sintáctica | Tipo 2 (Libre de Contexto) | Violación de convención de mayúsculas/minúsculas en funciones/módulos (`function miFx`, `fuzz(...)`) o nombre de puerto sospechoso. | Reporta la convención esperada y promueve el token para completar el nodo del AST. |
| **`E300`** | Semántica | Tipo 1 (Sensible al Contexto) | Clase base `SemanticError` reservada para validación de símbolos no declarados, tipos y unidades DSP. | Implementada como jerarquía base en `core/errors.py` (reglas en desarrollo en `core/semantics.py`). |
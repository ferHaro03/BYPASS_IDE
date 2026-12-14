# 🎸 Manual de Usuario: BYPASS IDE y Lenguaje DSL

Bienvenido a **BYPASS**, un entorno de desarrollo integrado (IDE) y lenguaje de dominio específico (DSL) diseñado para construir, estructurar y depurar cadenas de procesamiento de señal digital (DSP) mediante flujo de audio.

---

## 📑 Contenido
1. [Interfaz del IDE](#1-interfaz-del-ide)
2. [Reglas Básicas del Lenguaje](#2-reglas-básicas-del-lenguaje)
3. [Tipos de Datos y Magnitudes de Audio](#3-tipos-de-datos-y-magnitudes-de-audio)
4. [Módulos Nativos Disponibles](#4-módulos-nativos-disponibles)
5. [Ruteo de Señal en Serie y Paralelo](#5-ruteo-de-señal-en-serie-y-paralelo)
6. [Funciones Personalizadas](#6-funciones-personalizadas)
7. [Control de Flujo (`if / else`)](#7-control-de-flujo-if--else)
8. [Diseño de Panel Frontal (`ui_layout`) y Diagnóstico](#8-diseño-de-panel-frontal-ui_layout-y-diagnóstico)
9. [Ejemplos Completos](#9-ejemplos-completos)
10. [Guía de Errores y Diagnósticos (`E101`–`E205`)](#10-guía-de-errores-y-diagnósticos-e101e205)

---

## 1. Interfaz del IDE

Al ejecutar `python main.py`, la ventana principal se organiza en cuatro áreas de trabajo:

### Barra de Herramientas Superior
- **Archivo (`Nuevo`, `Carpeta`, `Guardar`):** Crea scripts `.bps`, abre directorios de proyecto en el explorador o guarda cambios.
- **Fases del Compilador (`Parser`, `Semantics`):** Permite activar o desactivar el analizador sintáctico en tiempo real *(Semantics se encuentra en desarrollo)*.
- **Transporte y Compilación (`Audio`, `Play`, `Stop`, `BUILD`):** Controles de prueba y ejecución manual del pipeline de compilación.

### Paneles de Trabajo
1. **EXPLORER (Izquierda):** Árbol de archivos del directorio actual. Haz **doble clic** sobre cualquier archivo `.bps` para abrirlo en el editor.
2. **WORKSPACE (Centro):**
   - **Source:** Editor principal con numeración de líneas, resaltado de sintaxis y subrayado ondulado sobre errores.
   - **Design:** Vista previa del panel frontal del efecto *(en desarrollo)*.
   - **Debug & Test:** Área de osciloscopio y analizador de espectro *(en desarrollo)*.
3. **COMPILER OUTPUT (Derecha):**
   - **Tokens (Lexer):** Tabla ordenada con índice, tipo de token, lexema y posición (`Lín, Col`) de cada componente léxico reconocido.
   - **AST (Parser):** Árbol jerárquico expandible que muestra la estructura gramatical generada por el analizador sintáctico.
   - **Semantics:** Espacio reservado para la futura tabla de símbolos y validación semántica.
4. **ERRORS & DIAGNOSTICS (Inferior):** Consola interactiva de errores. Al hacer **clic sobre cualquier error**, el editor mueve el cursor automáticamente a la línea y columna exactas del problema.

---

## 2. Reglas Básicas del Lenguaje

### Comentarios
Todo texto después del símbolo `#` hasta el final de la línea se ignora:
```bypass
# Este es un comentario en BYPASS
```

### Convención de Nombres (Identificadores)
BYPASS utiliza la letra inicial para distinguir qué rol cumple cada identificador en el grafo de audio. Todos los identificadores deben escribirse usando **caracteres ASCII estándar** (letras `a-z`, `A-Z`, dígitos `0-9` y guion bajo `_`, sin tildes ni `ñ`):

| Tipo de Identificador | Regla de Escritura | Ejemplos Válidos |
| :--- | :--- | :--- |
| **Módulos Nativos** | Inicial en **Mayúscula** (reservados) | `Gain`, `Filter`, `Delay`, `Fuzz` |
| **Funciones de Usuario** | Inicial en **Mayúscula** | `ClassicFuzz`, `ModuloLoFi`, `ShimmerReverb` |
| **Variables y Parámetros** | Inicial en **minúscula** | `senal`, `corte_frecuencia`, `nivel_mezcla` |
| **Puertos del Sistema** | Todo en **MAYÚSCULAS** | `INPUT`, `OUTPUT` |

> **Nota:** Para textos con tildes o caracteres especiales (como etiquetas de interfaz), usa comillas dobles: `"Edad de la Cinta"`, `"Señal Limpia"`.

---

## 3. Tipos de Datos y Magnitudes de Audio

- **Números escalares:** Enteros o decimales (`0.85`, `1.2`, `10`).
- **Magnitudes físicas con unidad (en minúsculas):**
  - **Frecuencia:** `440hz`, `2500hz`, `12000hz`
  - **Tiempo:** `50ms`, `400ms`
  - **Tempo:** `120bpm`
  - **Ganancia / Nivel:** `-12db`, `6db`
  - **Porcentaje / Proporción:** `50%`, `60%`
- **Cadenas de texto (`String`):** Entre comillas dobles en una sola línea (`"stereo"`, `"LP"`, `"vintage"`).
- **Booleanos (`Bool`):** `true` o `false`.

---

## 4. Módulos Nativos Disponibles

Todos los módulos nativos reciben **argumentos nombrados** con la sintaxis `parametro: valor` separados por comas:

| Categoría | Módulo | Ejemplo de Uso |
| :--- | :--- | :--- |
| **Dinámica** | `Gain` | `Gain(volume: 0.9)` o `Gain(volumen: 0.75)` |
| **Dinámica** | `Fuzz` | `Fuzz(gain: 0.85, style: "vintage")` |
| **Dinámica** | `Gate` | `Gate(threshold: -40db, attack: 5ms)` |
| **Espectro** | `Filter` | `Filter(type: "LP", cutoff: 2500hz, q: 0.8)` |
| **Espectro** | `EQ` | `EQ(freq: 1000hz, gain: 3db, q: 1.0)` |
| **Espacio** | `Delay` | `Delay(time: 400ms, feedback: 0.6)` |
| **Espacio** | `Reverb` | `Reverb(room: 0.8, damp: 0.4)` |
| **Modulación** | `LFO` | `LFO(rate: 2hz, depth: 50%)` |
| **Modulación** | `Chorus` | `Chorus(rate: 1.5hz, depth: 15ms, mix: 40%)` |
| **Utilidad** | `Mixer` | `Mixer(wet: 60%)` o `Mixer(out: "stereo")` |

---

## 5. Ruteo de Señal en Serie y Paralelo

### Flujo en Serie (`->`)
El operador `->` conecta la salida de un nodo con la entrada del siguiente, desde `INPUT` hasta `OUTPUT`:
```bypass
INPUT -> Fuzz(gain: 0.8, style: "warm") -> Filter(type: "LP", cutoff: 3200hz) -> OUTPUT
```

### Procesamiento en Paralelo (`[ ]`)
Usa corchetes `[rama1, rama2, ...]` para dividir o combinar múltiples rutas de señal hacia un `Mixer`:
```bypass
senal_limpia = INPUT
ruta_delay = INPUT -> Delay(time: 350ms, feedback: 0.5)

[senal_limpia, ruta_delay] -> Mixer(wet: 45%) -> OUTPUT
```

---

## 6. Funciones Personalizadas

Encapsula cadenas de procesamiento reutilizables mediante `function NombreFuncion(param1, param2) { ... }` y devuelve el flujo resultante con `return`:

```bypass
function ShimmerReverb(entrada, brillo) {
    difusion = Filter(type: "LP", cutoff: 12000hz)
    reflexion = Delay(time: 80ms, feedback: 0.6)
    
    return entrada -> difusion -> reflexion -> Gain(volumen: brillo)
}
```

Al conectar una función dentro de una cadena con `->`, la señal entrante se pasa automáticamente como su primer parámetro:
```bypass
INPUT -> ShimmerReverb(brillo: 0.75) -> OUTPUT
```

---

## 7. Control de Flujo (`if / else`)

Permite conmutar rutas de audio (por ejemplo, un interruptor *True Bypass*) usando condiciones entre paréntesis `()` con operadores `==`, `!=`, `>`, `<`, `>=`, `<=`:

```bypass
pedal_encendido = true

if (pedal_encendido == true) {
    INPUT -> Fuzz(gain: 0.8) -> OUTPUT
} else {
    INPUT -> OUTPUT
}
```

---

## 8. Diseño de Panel Frontal (`ui_layout`) y Diagnóstico

### Controles Visuales (`ui_layout`)
Declara perillas, interruptores, deslizadores y etiquetas vinculadas a variables de control mediante `target` y `label`:
```bypass
ui_layout {
    switch(target: pedal_encendido, label: "Bypass / Activo")
    knob(target: corte_frecuencia, label: "Edad de la Cinta")
    slider(target: nivel_mezcla, label: "Mezcla Dry/Wet")
    label(target: corte_frecuencia, label: "Frecuencia Hz")
}
```

### Herramientas de Diagnóstico (`monitor`)
Conecta salidas o nodos a herramientas de inspección del IDE:
```bypass
OUTPUT -> monitor(type: "oscilloscope")
```

---

## 9. Ejemplos Completos

### Lo-Fi Tape Echo (`examples/echo.bps`)
```bypass
function ModuloLoFi(senal, desgaste) {
    saturacion = Fuzz(gain: 0.4, style: "warm")
    filtro_cinta = Filter(type: "LP", cutoff: desgaste, q: 0.8)
    
    return senal -> saturacion -> filtro_cinta
}

pedal_encendido = true
corte_frecuencia = 2500hz
nivel_mezcla = 60%

if (pedal_encendido == true) {
    cabeza_reproduccion = Delay(time: 400ms, feedback: 0.6)
    ruta_eco = INPUT -> ModuloLoFi(desgaste: corte_frecuencia) -> cabeza_reproduccion
    
    [INPUT, ruta_eco] -> Mixer(wet: nivel_mezcla) -> OUTPUT
} else {
    INPUT -> OUTPUT
}

ui_layout {
    switch(target: pedal_encendido, label: "Bypass / Activo")
    knob(target: corte_frecuencia, label: "Edad de la Cinta")
    slider(target: nivel_mezcla, label: "Mezcla Dry/Wet")
}

OUTPUT -> monitor(type: "oscilloscope")
```

---

## 10. Guía de Errores y Diagnósticos (`E101`–`E205`)

Cuando ocurre un error, el IDE lo subraya en el editor y muestra su código, ubicación, puntero visual (`^`) y sugerencia en la consola inferior:

### Errores Léxicos (`E1xx`)
| Código | Causa | Ejemplo Erróneo | Solución |
| :--- | :--- | :--- | :--- |
| **`E101`** | Carácter ilegal o no ASCII (`ñ`, tildes, `@`, `\$`, `&`) fuera de comillas o comentarios. | `Ga&in(volume: 0.9)` o `señal = INPUT` | Elimina el símbolo inválido (`Gain`) o usa caracteres ASCII (`senal`). |
| **`E102`** | Cadena de texto sin cerrar antes del salto de línea. | `estilo = "vintage` | Cierra la cadena con comilla doble: `"vintage"`. |
| **`E103`** | Unidad física inválida o escrita en mayúsculas. | `Filter(cutoff: 440Hz)` o `Delay(time: 50sec)` | Usa unidades válidas en minúsculas: `hz`, `ms`, `bpm`, `db`, `%`. |
| **`E104`** | Palabra reservada o puerto del lenguaje mal escrito. | `funtion Fx(x)` o `INPTU -> OUTPUT` | Corrige la palabra según la sugerencia, por ejemplo `function` o `INPUT`. Los nombres de funciones o módulos no declarados se dejan para la fase semántica (`E3xx`). |

### Errores Sintácticos (`E2xx`)
| Código | Causa | Ejemplo Erróneo | Solución |
| :--- | :--- | :--- | :--- |
| **`E201`** | Token inesperado, falta de dos puntos `:` en argumentos, paréntesis faltantes en `if`, o llave `}` suelta. | `Filter(cutoff, 500hz)` | Usa argumentos nombrados con `:`: `Filter(cutoff: 500hz)`. |
| **`E202`** | Operador de flujo `->` sin módulo o puerto de destino. | `INPUT -> Fuzz(gain: 0.8) ->` | Conecta el destino final, por ejemplo `-> OUTPUT`. |
| **`E203`** | Bloque (`{ }`, `[ ]`, `( )`) sin cerrar antes del fin de archivo o antes de otra declaración global. | `function FuzzFX(x) { return x` | Agrega la llave `}`, corchete `]` o paréntesis `)` de cierre. |
| **`E204`** | Asignación (`=`) sobre un elemento que no es una variable en minúsculas. | `500hz = Filter(cutoff: 500hz)` | Asigna siempre a una variable en minúsculas: `filtro = ...`. |
| **`E205`** | Convención de mayúsculas/minúsculas violada o nombre de puerto mal escrito. | `function miEfecto(x)` o `fuzz(gain: 0.5)` | Inicia funciones y módulos nativos con Mayúscula (`MiEfecto`, `Fuzz`). |
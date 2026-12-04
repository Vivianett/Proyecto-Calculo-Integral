# Calculadora de Integrales (Math Solver)

Calculadora de integrales con interfaz web. El backend en FastAPI resuelve integrales analíticas (indefinidas, definidas, por partes y por sustitución) y numéricas (Riemann, Trapecio, Simpson 1/3 y 3/8, Gauss-Legendre). Devuelve pasos didácticos en LaTeX y datos de gráfica.

## Instalación y arranque

Desde esta carpeta (`math-solver-project/`):

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

`python run.py` inicia el servidor y abre la calculadora en el navegador, en http://127.0.0.1:8000. Para detenerlo, pulsa Ctrl+C.

La documentación interactiva de la API queda en http://127.0.0.1:8000/docs. Para arrancar sin abrir el navegador, usa `uvicorn app.main:app --reload`.

### Tests

```bash
pip install -r requirements-dev.txt   # añade httpx para los tests de la API
pytest
```

## Interfaz web

La interfaz está en `frontend/` y la sirve la misma API, así que no necesita Node ni un servidor aparte.

- **Formulario**: escribe la función (por ejemplo `x**2`, o `x^2`), elige el método y completa los límites o el número de subintervalos. Los campos que no aplican al método se ocultan. Simpson ajusta `n` automáticamente a un valor válido.
- **Ejemplos**: los botones de la izquierda llenan el formulario y calculan el resultado.
- **Resultado**: se muestra con formato matemático (KaTeX).
- **Gráfica**: la curva de f(x), la antiderivada si aplica y las áreas de aproximación (Plotly). Puedes hacer zoom y desplazarte.
- **Pasos**: la resolución paso a paso, con sus fórmulas.
- **Vista previa**: mientras escribes, la función se muestra con formato matemático, tal como la interpreta el parser.
- **Teclado matemático** (botón ⌨): inserta √, π, ln, |x|, ², ∫ y otros símbolos en la posición del cursor. Las teclas insertan la sintaxis que entiende el parser (por ejemplo `sqrt(` para √ o `pi` para π).

La interfaz tiene cinco páginas, enlazadas desde la barra superior:

| Página | Archivo | Contenido |
|---|---|---|
| Inicio | `index.html` | Tabla de contenido |
| Historia | `historia.html` | Línea de tiempo del cálculo y legado por áreas, con imágenes y videos |
| Matemáticos | `matematicos.html` | Biografías con retrato y aporte principal |
| Calculadora | `calculadora.html` | Calculadora de integrales (la de los apartados anteriores) |
| Notas | `notas.html` | Calculadora de notas del semestre |

La calculadora de notas funciona en el navegador y no guarda datos. La escala es de 0 a 100 y se aprueba con 60 o más. Los cortes pesan 30 %, 30 % y 40 %, y la nota del semestre es corte 1 × 0.30 + corte 2 × 0.30 + corte 3 × 0.40. Cada corte puede ingresarse como nota definitiva o calcularse con sus evaluaciones (parcial, talleres, quizzes…), cuyos porcentajes deben sumar 100 %.

Plotly y KaTeX se cargan desde CDN, así que la primera vez necesitas conexión a internet. Las imágenes de `frontend/img/` son de Wikimedia Commons; cada página indica su autor y licencia.

## API

### `GET /methods`

Lista los métodos disponibles. La interfaz usa esta lista para construir el selector, así que agregar un método en el backend basta para que aparezca en la web.

### `POST /solve`

| Campo | Tipo | Descripción |
|---|---|---|
| `expression` | string | Función de una variable, máximo 300 caracteres. Por ejemplo `x**2`, `x^2`, `sin(x)`, `exp(x)` |
| `variable` | string | Variable de integración (por defecto `x`). Letra seguida de letras, dígitos o `_` |
| `method` | string | Clave de un método de `GET /methods` (por defecto `auto`) |
| `lower_limit` / `upper_limit` | float | Límites de integración. Deben ser finitos |
| `intervals` | int | Subintervalos, entre 1 y 10 000 |

Métodos disponibles:

| `method` | Tipo | Requisitos |
|---|---|---|
| `auto` | Elige `definida` si hay límites, si no `indefinida` | — |
| `indefinida` | Analítico | Sin límites |
| `definida` | Analítico (TFC) | Ambos límites |
| `by_parts` | Analítico (LIATE) | Sin límites |
| `substitution` | Analítico (cambio de variable) | Sin límites |
| `riemann_left`, `riemann_right`, `riemann_mid` | Numérico | Límites e `intervals` |
| `trapecio` | Numérico | Límites e `intervals` |
| `simpson_13` | Numérico | Límites e `intervals` par |
| `simpson_38` | Numérico | Límites e `intervals` múltiplo de 3 |
| `gauss_legendre` | Numérico (compuesta, 3 nodos por panel) | Límites e `intervals` |

`by_parts` y `substitution` calculan primitivas: si se envían límites responden 400 y se debe usar `definida`.

#### Respuesta

```json
{
  "method_used": "definida",
  "result": "1/3",
  "result_latex": "\\frac{1}{3}",
  "steps": [{ "title": "...", "description": "...", "latex_expression": "..." }],
  "graph_data": {
    "curve": { "x": [...], "y": [...] },
    "antiderivative": { "x": [...], "y": [...] },
    "shapes": { "x": [...], "y": [...] }
  }
}
```

- `shapes` es un único par de arreglos. Los polígonos de la aproximación van separados por `null`. Está vacío en Gauss-Legendre.
- Los valores no definidos (por ejemplo `log(x)` con `x < 0`) se envían como `null`.

#### Códigos de error

| Código | Cuándo | Ejemplo |
|---|---|---|
| 400 | Problema matemático o de la expresión | `1/x²` divergente, `1/0`, función no permitida |
| 422 | Formato inválido (tipo, rango o longitud) | `intervals: 0`, límite `NaN`, expresión de 301 caracteres |
| 504 | El cálculo superó el tiempo límite | `sin(x)**7*cos(x)**5/(1+x**2)` |
| 500 | Fallo interno; el detalle se registra en el log del servidor | — |

### `POST /preview`

Devuelve la función en LaTeX, tal como la interpreta el parser, sin calcular la integral. La interfaz lo usa para la vista previa.

```bash
curl -X POST http://127.0.0.1:8000/preview -H "Content-Type: application/json" \
  -d '{"expression": "∫ sqrt(x) dx"}'
# {"latex":"\\sqrt{x}"}
```

Acepta `expression` y `variable`, con las mismas reglas que `/solve`. Responde 400 si la expresión no es válida.

### Reglas de la expresión

El texto no se evalúa como código Python. Un analizador propio acepta solo:

- Números (`2`, `0.5`, `1e-3`), que se convierten a racionales exactos.
- Los operadores `+`, `-`, `*`, `/` y `**` o `^`.
- La variable indicada y las constantes `pi` y `E`.
- Funciones de la lista blanca: trigonométricas e hiperbólicas (y sus inversas), `exp`, `log` (también `ln`), `sqrt`, `Abs`, `sign`, `erf`, `erfc`, `erfi`, `Si`, `Ci` y `Ei`.

Cualquier otra construcción (atributos como `x.real`, llamadas como `__import__`, nombres desconocidos como `y` o `oo`) se rechaza con 400.

También se acepta la notación de integral `∫ f(x) dx`: el signo `∫` y el diferencial final (`dx`, o el de la variable que uses) se quitan antes de analizar la función.

### Variables de entorno

| Variable | Por defecto | Descripción |
|---|---|---|
| `SOLVER_TIMEOUT` | `10` | Segundos máximos por cálculo |
| `SOLVER_WORKERS` | `2` | Procesos de cálculo en paralelo |

Cada cálculo se ejecuta en un proceso aparte. Si supera el tiempo límite, el proceso se detiene y se reemplaza, sin bloquear al resto de las peticiones.

## Ejemplos con curl

Indefinida:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "indefinida"}'
```

Definida (TFC):

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "definida", "lower_limit": 0, "upper_limit": 1}'
```

Integración por partes:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x*exp(x)", "method": "by_parts"}'
```

Sustitución:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "2*x*cos(x**2)", "method": "substitution"}'
```

Riemann por la izquierda, derecha y punto medio:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "riemann_left", "lower_limit": 0, "upper_limit": 1, "intervals": 100}'
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "riemann_right", "lower_limit": 0, "upper_limit": 1, "intervals": 100}'
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "riemann_mid", "lower_limit": 0, "upper_limit": 1, "intervals": 100}'
```

Trapecio:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "trapecio", "lower_limit": 0, "upper_limit": 1, "intervals": 100}'
```

Simpson 1/3 (intervals debe ser par):

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "simpson_13", "lower_limit": 0, "upper_limit": 1, "intervals": 10}'
```

Simpson 3/8 (intervals debe ser múltiplo de 3):

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**3", "method": "simpson_38", "lower_limit": 0, "upper_limit": 1, "intervals": 6}'
```

Gauss-Legendre:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "exp(x)", "method": "gauss_legendre", "lower_limit": 0, "upper_limit": 1, "intervals": 10}'
```

## Estructura

```
math-solver-project/
├── run.py                            # Arranca el servidor y abre la interfaz
├── frontend/                         # Interfaz web sin framework
│   ├── index.html                    # Tabla de contenido
│   ├── calculadora.html              # Calculadora de integrales
│   ├── historia.html                 # Línea de tiempo y legado
│   ├── matematicos.html              # Biografías
│   ├── notas.html                    # Calculadora de notas
│   ├── css/styles.css
│   ├── img/                          # Imágenes de Wikimedia Commons (con autor y licencia en cada página)
│   └── js/
│       ├── main.js                   # Punto de entrada de la calculadora: formulario, API, vista previa y render
│       ├── api.js                    # Llamadas a /methods, /solve y /preview, traducción de errores
│       ├── form.js                   # Selector de método, campos visibles, lectura de la petición
│       ├── render.js                 # Resultado (KaTeX), gráfica (Plotly) y pasos
│       ├── teclado.js                # Teclado matemático que inserta la sintaxis del parser
│       ├── examples.js               # Ejemplos de la barra lateral
│       ├── notas.js                  # Interfaz de la calculadora de notas
│       └── notas-calculo.js          # Cálculo de cortes y del semestre (funciones puras)
├── app/
│   ├── main.py                       # Aplicación FastAPI, lifespan y ruta de la interfaz
│   ├── config.py                     # Límites de entrada y parámetros del pool
│   ├── logging_setup.py              # Configuración de logging compartida
│   ├── api/
│   │   ├── endpoints.py              # GET /methods, POST /preview y POST /solve
│   │   ├── schemas.py                # Esquemas de entrada, salida y método (con validaciones)
│   │   └── errors.py                 # Errores de validación serializables a JSON
│   ├── services/
│   │   ├── methods.py                # Catálogo de métodos: fuente única
│   │   ├── parser.py                 # Parser seguro de expresiones (sin eval)
│   │   ├── solver_context.py         # Orquestador: método -> estrategia
│   │   ├── worker_pool.py            # Procesos de cálculo con tiempo límite
│   │   └── strategies/
│   │       ├── base.py               # BaseStrategy: parseo y construcción de respuestas
│   │       ├── analytical/           # indefinida, definida, by_parts, substitution
│   │       └── numerical/            # riemann, trapezoid, simpson, simpson38, gauss_legendre
│   └── utils/
│       ├── calculus.py               # Primitivas memoizadas, singularidades, verificación
│       ├── latex.py                  # Formato de números para LaTeX
│       └── plotter.py                # Datos de gráfica (curve, antiderivative, shapes)
├── tests/
│   ├── test_parser.py                # Expresiones válidas y ataques rechazados
│   ├── test_analytical.py
│   ├── test_numerical.py
│   ├── test_plotter.py
│   ├── test_pool.py                  # Procesos de cálculo
│   └── test_api.py                   # Contrato HTTP (requiere httpx)
├── pytest.ini
├── requirements.txt
└── requirements-dev.txt
```

### Agregar un método

1. Crea una estrategia que herede de `BaseStrategy` (o de `NumericalStrategy`) en `app/services/strategies/`.
2. Agrégala a `METHODS` en `app/services/methods.py` con su etiqueta, grupo y requisitos.

La interfaz y la documentación de `/methods` se actualizan solas. Las estrategias existentes no se modifican.

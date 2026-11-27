# Calculadora de Integrales (Math Solver)

Backend en FastAPI que resuelve integrales analíticas (indefinidas, definidas, por partes y por sustitución) y numéricas (Riemann, Trapecio, Simpson 1/3 y 3/8, Gauss-Legendre). Devuelve pasos didácticos en LaTeX y datos de gráfica para Plotly.js o Chart.js.

## Instalación y arranque

Desde esta carpeta (`math-solver-project/`):

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

`python run.py` inicia el servidor y abre la calculadora en el navegador, en http://127.0.0.1:8000. Para detenerlo, pulsa Ctrl+C en la terminal.

La documentación interactiva de la API queda en http://127.0.0.1:8000/docs. Para arrancar sin abrir el navegador, usa `uvicorn app.main:app --reload`.

Tests:

```bash
pytest
```

## Interfaz web

La interfaz está en `frontend/` y la sirve la misma API, así que no necesita Node ni un servidor aparte.

- **Formulario**: escribe la función (por ejemplo `x**2`; también acepta `x^2`), elige el método y completa los límites o el número de subintervalos. Los campos que no aplican al método se ocultan. Simpson ajusta `n` automáticamente a un valor válido.
- **Ejemplos**: los botones de la izquierda llenan el formulario y calculan el resultado.
- **Resultado**: se muestra con formato matemático (KaTeX).
- **Gráfica**: la curva de f(x), la antiderivada si aplica y las áreas de aproximación (Plotly). Puedes hacer zoom y desplazarte.
- **Pasos**: la resolución paso a paso, con sus fórmulas.

Plotly y KaTeX se cargan desde CDN, así que la primera vez necesitas conexión a internet.

## Endpoint

`POST /solve` recibe:

| Campo | Tipo | Descripción |
|---|---|---|
| `expression` | string | Función de una variable, por ejemplo `x**2`, `sin(x)` o `exp(x)` |
| `variable` | string | Variable de integración (por defecto `x`) |
| `method` | string | Ver tabla de métodos abajo (por defecto `auto`) |
| `lower_limit` / `upper_limit` | float | Límites de integración (obligatorios en métodos definidos y numéricos) |
| `intervals` | int | Número de subintervalos, mayor que 0 y como máximo 10 000 |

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

`by_parts` y `substitution` calculan primitivas: si se envían límites responden 400 y se debe usar `definida`. Si el método no encuentra una forma cerrada, también responden 400.

Los errores de validación o de método no soportado responden `400` con un `detail` descriptivo.

## Ejemplos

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

Riemann por la izquierda:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "riemann_left", "lower_limit": 0, "upper_limit": 1, "intervals": 100}'
```

Riemann por la derecha:

```bash
curl -X POST http://127.0.0.1:8000/solve -H "Content-Type: application/json" \
  -d '{"expression": "x**2", "method": "riemann_right", "lower_limit": 0, "upper_limit": 1, "intervals": 100}'
```

Riemann en el punto medio:

```bash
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
├── frontend/                         # Interfaz web (HTML, CSS y JavaScript)
│   ├── index.html
│   ├── css/styles.css
│   └── js/app.js
├── app/
│   ├── main.py                       # Instancia de FastAPI y ruta de la interfaz
│   ├── api/
│   │   ├── endpoints.py              # POST /solve
│   │   └── schemas.py                # IntegralRequest, Step, IntegralResponse
│   ├── services/
│   │   ├── solver_context.py         # Orquestador: method -> estrategia (STRATEGY_REGISTRY)
│   │   └── strategies/
│   │       ├── base.py               # BaseStrategy (interfaz común)
│   │       ├── analytical/           # indefinida, definida, by_parts, substitution
│   │       └── numerical/            # riemann, trapezoid, simpson, simpson38, gauss_legendre
│   └── utils/
│       └── plotter.py                # Datos de gráfica (curve, antiderivative, shapes)
├── tests/
│   └── test_strategies.py
├── pytest.ini
└── requirements.txt
```

Para agregar un método nuevo, crea una estrategia que herede de `BaseStrategy` (o de `NumericalStrategy`) y regístrala en `STRATEGY_REGISTRY` dentro de `app/services/solver_context.py`. Las estrategias existentes no se modifican.

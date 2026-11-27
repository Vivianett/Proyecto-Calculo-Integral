"""Datos de gráfica: curvas y polígonos de aproximación listos para Plotly.js."""

import math
from functools import lru_cache, partial
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import sympy as sp

CURVE_SAMPLES = 200
ARC_POINTS = 7
DEFAULT_X_RANGE: Tuple[float, float] = (-5.0, 5.0)
# Posición de la muestra dentro de cada subintervalo (0 = izquierda, 1 = derecha)
RIEMANN_OFFSETS: Dict[str, float] = {"riemann_left": 0.0, "riemann_right": 1.0, "riemann_mid": 0.5}

Polygon = Tuple[List[float], List[float]]
ShapeBuilder = Callable[[sp.Expr, sp.Symbol, float, float, int], List[Polygon]]


@lru_cache(maxsize=128)
def _compile(expr: sp.Expr, var: sp.Symbol) -> Callable[[np.ndarray], np.ndarray]:
    """Compila la expresión una sola vez; usa mpmath si NumPy no conoce alguna función especial."""
    numeric = sp.lambdify(var, expr, modules=["numpy"])

    def evaluate_numpy(xs: np.ndarray) -> np.ndarray:
        with np.errstate(all="ignore"):
            return np.asarray(numeric(xs), dtype=complex)

    try:
        evaluate_numpy(np.array([0.5]))
        return evaluate_numpy
    except (NameError, TypeError):
        # TypeError: SymPy traduce algunas funciones (p. ej. erf) a math, que no admite arrays
        return partial(_evaluate_with_mpmath, sp.lambdify(var, expr, modules=["mpmath"]))


def _evaluate_with_mpmath(func: Callable[[float], Any], xs: np.ndarray) -> np.ndarray:
    values = []
    for x in np.ravel(xs):
        try:
            values.append(complex(func(float(x))))
        except (ZeroDivisionError, ValueError, OverflowError):
            values.append(complex(np.nan, 0.0))
    return np.array(values, dtype=complex).reshape(np.shape(xs))


def evaluate_expression(expr: sp.Expr, var: sp.Symbol, xs: np.ndarray) -> np.ndarray:
    """Evalúa la expresión sobre `xs`; los valores no reales o indefinidos quedan como NaN."""
    values = _compile(expr, var)(xs)
    real = np.where(np.isclose(values.imag, 0.0), values.real, np.nan)
    return np.broadcast_to(real, np.shape(xs)).astype(float)


def _round(value: float) -> Optional[float]:
    # Seis cifras bastan para graficar y reducen mucho el tamaño del JSON; NaN e infinitos van como null
    return float(f"{value:.6g}") if math.isfinite(value) else None


def _to_list(values: np.ndarray) -> List[Optional[float]]:
    return [_round(float(v)) for v in values]


def _rectangles(
    expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int, offset: float
) -> List[Polygon]:
    dx = (b - a) / n
    lefts = (a + np.arange(n) * dx).tolist()
    rights = (a + (np.arange(n) + 1) * dx).tolist()
    heights = evaluate_expression(expr, var, a + (np.arange(n) + offset) * dx).tolist()
    return [([xl, xl, xr, xr], [0.0, h, h, 0.0]) for xl, xr, h in zip(lefts, rights, heights)]


def _trapezoids(expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int) -> List[Polygon]:
    nodes = np.linspace(a, b, n + 1)
    xs = nodes.tolist()
    ys = evaluate_expression(expr, var, nodes).tolist()
    return [([xs[i], xs[i], xs[i + 1], xs[i + 1]], [0.0, ys[i], ys[i + 1], 0.0]) for i in range(n)]


def _arcs(expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int, panel: int) -> List[Polygon]:
    # Cada grupo de `panel` subintervalos se aproxima por el polinomio que pasa por sus nodos
    nodes = np.linspace(a, b, n + 1)
    node_ys = evaluate_expression(expr, var, nodes)
    polygons: List[Polygon] = []
    for k in range(0, n, panel):
        x0, x1 = float(nodes[k]), float(nodes[k + panel])
        coeffs = np.polyfit(nodes[k:k + panel + 1], node_ys[k:k + panel + 1], panel)
        arc_x = np.linspace(x0, x1, ARC_POINTS)
        arc_y = np.polyval(coeffs, arc_x)
        polygons.append((arc_x.tolist() + [x1, x0], arc_y.tolist() + [0.0, 0.0]))
    return polygons


def _no_shapes(expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int) -> List[Polygon]:
    # Gauss-Legendre no tiene una descomposición geométrica; solo se dibuja la curva
    return []


def _flatten(polygons: List[Polygon]) -> Dict[str, List[Optional[float]]]:
    # Un solo par de arreglos con null entre polígonos: Plotly rellena cada uno por separado
    xs: List[Optional[float]] = []
    ys: List[Optional[float]] = []
    for index, (px, py) in enumerate(polygons):
        if index:
            xs.append(None)
            ys.append(None)
        xs.extend(_round(v) for v in px)
        ys.extend(_round(v) for v in py)
    return {"x": xs, "y": ys}


_SHAPE_BUILDERS: Dict[str, ShapeBuilder] = {
    "riemann_left": partial(_rectangles, offset=RIEMANN_OFFSETS["riemann_left"]),
    "riemann_right": partial(_rectangles, offset=RIEMANN_OFFSETS["riemann_right"]),
    "riemann_mid": partial(_rectangles, offset=RIEMANN_OFFSETS["riemann_mid"]),
    "trapecio": _trapezoids,
    "simpson_13": partial(_arcs, panel=2),
    "simpson_38": partial(_arcs, panel=3),
    "gauss_legendre": _no_shapes,
}


class Plotter:
    """Construye los datos de gráfica que consume el frontend."""

    @staticmethod
    def plot_analytical(
        expr: sp.Expr,
        antiderivada: sp.Expr,
        var: sp.Symbol,
        x_range: Tuple[float, float] = DEFAULT_X_RANGE,
    ) -> Dict[str, Any]:
        """Curva de f(x) y de su antiderivada (C = 0) en el rango indicado."""
        xs = np.linspace(x_range[0], x_range[1], CURVE_SAMPLES)
        return {
            "curve": {"x": _to_list(xs), "y": _to_list(evaluate_expression(expr, var, xs))},
            "antiderivative": {"x": _to_list(xs), "y": _to_list(evaluate_expression(antiderivada, var, xs))},
        }

    @staticmethod
    def plot_riemann(
        expr: sp.Expr,
        var: sp.Symbol,
        a: float,
        b: float,
        n: int,
        method: str,
    ) -> Dict[str, Any]:
        """Curva de f(x) y el polígono de la aproximación según el método."""
        builder = _SHAPE_BUILDERS.get(method)
        if builder is None:
            raise ValueError(f"Método no soportado para graficar: '{method}'")
        xs = np.linspace(a, b, CURVE_SAMPLES)
        return {
            "curve": {"x": _to_list(xs), "y": _to_list(evaluate_expression(expr, var, xs))},
            "shapes": _flatten(builder(expr, var, a, b, n)),
        }

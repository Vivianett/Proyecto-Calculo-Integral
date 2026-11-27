"""Datos de gráfica (curvas y polígonos de aproximación) para Plotly.js o Chart.js."""

from functools import partial
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import sympy as sp

CURVE_SAMPLES = 200
ARC_POINTS = 11
DEFAULT_X_RANGE: Tuple[float, float] = (-5.0, 5.0)
# Posición de la muestra dentro de cada subintervalo (0 = izquierda, 1 = derecha)
RIEMANN_OFFSETS: Dict[str, float] = {"riemann_left": 0.0, "riemann_right": 1.0, "riemann_mid": 0.5}


def evaluate_expression(expr: sp.Expr, var: sp.Symbol, xs: np.ndarray) -> np.ndarray:
    """Evalúa la expresión sobre `xs`; los valores no reales o indefinidos quedan como NaN.

    Usa NumPy y, si la expresión contiene funciones especiales que NumPy no conoce
    (como erfi), recurre a mpmath, que viene con SymPy.
    """
    try:
        func = sp.lambdify(var, expr, modules=["numpy"])
        with np.errstate(all="ignore"):
            values = np.asarray(func(xs), dtype=complex)
    except (NameError, TypeError):
        # TypeError: SymPy traduce algunas funciones (p. ej. erf) a math, que no admite arrays
        values = _evaluate_with_mpmath(expr, var, xs)
    real = np.where(np.isclose(values.imag, 0.0), values.real, np.nan)
    return np.broadcast_to(real, xs.shape).astype(float)


def _evaluate_with_mpmath(expr: sp.Expr, var: sp.Symbol, xs: np.ndarray) -> np.ndarray:
    func = sp.lambdify(var, expr, modules=["mpmath"])
    values = []
    for x in xs.ravel():
        try:
            values.append(complex(func(float(x))))
        except (ZeroDivisionError, ValueError, OverflowError):
            values.append(complex(np.nan, 0.0))
    return np.array(values, dtype=complex).reshape(xs.shape)


def _to_list(values: np.ndarray) -> List[Optional[float]]:
    # NaN e infinitos se envían como null para que el JSON sea válido
    return [float(v) if np.isfinite(v) else None for v in values]


def _rectangle_shapes(
    expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int, offset: float
) -> List[Dict[str, List[Optional[float]]]]:
    dx = (b - a) / n
    lefts = (a + np.arange(n) * dx).tolist()
    rights = (a + (np.arange(n) + 1) * dx).tolist()
    heights = evaluate_expression(expr, var, a + (np.arange(n) + offset) * dx).tolist()
    return [
        {"x": [xl, xl, xr, xr, xl], "y": [0.0, h, h, 0.0, 0.0]}
        for xl, xr, h in zip(lefts, rights, heights)
    ]


def _trapezoid_shapes(
    expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int
) -> List[Dict[str, List[Optional[float]]]]:
    nodes = np.linspace(a, b, n + 1)
    xs = nodes.tolist()
    ys = evaluate_expression(expr, var, nodes).tolist()
    return [
        {"x": [xs[i], xs[i], xs[i + 1], xs[i + 1], xs[i]], "y": [0.0, ys[i], ys[i + 1], 0.0, 0.0]}
        for i in range(n)
    ]


def _polynomial_arc_shapes(
    expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int, panel: int
) -> List[Dict[str, List[Optional[float]]]]:
    # Cada grupo de `panel` subintervalos se aproxima por el polinomio que pasa por sus nodos
    nodes = np.linspace(a, b, n + 1)
    node_ys = evaluate_expression(expr, var, nodes)
    shapes = []
    for k in range(0, n, panel):
        x0, x1 = nodes[k], nodes[k + panel]
        coeffs = np.polyfit(nodes[k:k + panel + 1], node_ys[k:k + panel + 1], panel)
        arc_x = np.linspace(x0, x1, ARC_POINTS)
        arc_y = np.polyval(coeffs, arc_x)
        shapes.append({
            "x": arc_x.tolist() + [float(x1), float(x0), float(x0)],
            "y": arc_y.tolist() + [0.0, 0.0, float(arc_y[0])],
        })
    return shapes


def _no_shapes(expr: sp.Expr, var: sp.Symbol, a: float, b: float, n: int) -> List[Dict[str, List[Optional[float]]]]:
    # Gauss-Legendre no tiene una descomposición geométrica; solo se dibuja la curva
    return []


_SHAPE_BUILDERS: Dict[str, Callable[[sp.Expr, sp.Symbol, float, float, int], List[Dict[str, List[Optional[float]]]]]] = {
    "riemann_left": partial(_rectangle_shapes, offset=RIEMANN_OFFSETS["riemann_left"]),
    "riemann_right": partial(_rectangle_shapes, offset=RIEMANN_OFFSETS["riemann_right"]),
    "riemann_mid": partial(_rectangle_shapes, offset=RIEMANN_OFFSETS["riemann_mid"]),
    "trapecio": _trapezoid_shapes,
    "simpson_13": partial(_polynomial_arc_shapes, panel=2),
    "simpson_38": partial(_polynomial_arc_shapes, panel=3),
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
        """Curva de f(x) y polígonos de la aproximación según el método."""
        builder = _SHAPE_BUILDERS.get(method)
        if builder is None:
            raise ValueError(f"Método no soportado para graficar: '{method}'")
        xs = np.linspace(a, b, CURVE_SAMPLES)
        return {
            "curve": {"x": _to_list(xs), "y": _to_list(evaluate_expression(expr, var, xs))},
            "shapes": builder(expr, var, a, b, n),
        }

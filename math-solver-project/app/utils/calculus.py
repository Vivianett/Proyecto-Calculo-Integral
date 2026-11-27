"""Herramientas de cálculo con SymPy: primitivas memoizadas, singularidades y verificación."""

from functools import lru_cache
from typing import Tuple

import numpy as np
import sympy as sp
from sympy.calculus.util import singularities

from app.utils.plotter import evaluate_expression

# Puntos de muestra en tres regiones: así se verifica también con funciones de dominio limitado
_VERIFICATION_POINTS = (
    np.linspace(0.3, 0.9, 7),
    np.linspace(1.2, 2.5, 7),
    np.linspace(-0.9, -0.3, 7),
)


def to_rational(value: float) -> sp.Rational:
    """Convierte un límite float en racional exacto para usarlo en SymPy."""
    return sp.Rational(repr(float(value)))


@lru_cache(maxsize=256)
def integrate_cached(expr: sp.Expr, var: sp.Symbol) -> sp.Expr:
    """Primitiva de SymPy memoizada: by_parts y substitution repiten subproblemas."""
    return sp.integrate(expr, var)


@lru_cache(maxsize=256)
def singular_points_inside(expr: sp.Expr, var: sp.Symbol, lower: sp.Expr, upper: sp.Expr) -> Tuple[sp.Expr, ...]:
    """Singularidades del integrando dentro de (lower, upper), excluyendo las removibles."""
    try:
        points = singularities(expr, var)
    except NotImplementedError:
        return ()
    inside = sp.Interval.open(lower, upper).intersection(points)
    if inside == sp.EmptySet:
        return ()
    if not inside.is_FiniteSet:
        # Conjunto no reducible: se trata como singular por precaución
        return (inside,)
    return tuple(point for point in inside if not _is_removable(expr, var, point))


def _is_removable(expr: sp.Expr, var: sp.Symbol, point: sp.Expr) -> bool:
    # Una singularidad es removible si el límite existe, como en sin(x)/x en 0
    try:
        limit = sp.limit(expr, var, point)
    except (NotImplementedError, ValueError, TypeError):
        return False
    return limit.is_finite is True


def is_antiderivative(candidate: sp.Expr, expr: sp.Expr, var: sp.Symbol) -> bool:
    """Comprueba que la derivada de `candidate` coincide con `expr`.

    Primero intenta la igualdad simbólica tras expandir; si no basta, evalúa la diferencia
    en puntos de muestra. Es más barato que simplify, que dominaba el tiempo de by_parts.
    """
    if candidate.has(sp.Integral):
        return False
    difference = sp.expand(sp.diff(candidate, var) - expr)
    if difference == 0:
        return True
    return any(_vanishes_at(difference, var, points) for points in _VERIFICATION_POINTS)


def _vanishes_at(difference: sp.Expr, var: sp.Symbol, points: np.ndarray) -> bool:
    values = evaluate_expression(difference, var, points)
    return bool(np.all(np.isfinite(values)) and np.all(np.abs(values) < 1e-8))

"""Cuadratura de Gauss-Legendre compuesta: `intervals` paneles con 3 nodos cada uno."""

from typing import List, Tuple

import numpy as np
import sympy as sp
from numpy.polynomial.legendre import leggauss

from app.api.schemas import Step
from app.services.strategies.numerical.base import NumericalStrategy
from app.utils.plotter import evaluate_expression

NODES_PER_PANEL = 3


class GaussLegendreStrategy(NumericalStrategy):
    """Evalúa f en nodos de Gauss-Legendre dentro de cada panel y pondera con sus pesos."""

    method_name = "gauss_legendre"

    def solve(
        self,
        expression: sp.Expr,
        var: sp.Symbol,
        a: float,
        b: float,
        n: int
    ) -> Tuple[float, List[Step]]:
        """Suma los nodos ponderados de cada panel, escalados al ancho del panel."""
        h = (b - a) / n
        ref_nodes, ref_weights = leggauss(NODES_PER_PANEL)
        midpoints = a + (np.arange(n) + 0.5) * h
        xs = (midpoints[:, None] + (h / 2) * ref_nodes[None, :]).ravel()
        ys = evaluate_expression(expression, var, xs)
        area = float(h / 2 * np.dot(np.tile(ref_weights, n), ys))
        steps = self._build_steps(
            a, b, n, h, xs, ys, area,
            rule_description=f"Cada panel usa {NODES_PER_PANEL} nodos de Gauss-Legendre con sus pesos.",
            formula_latex=r"\frac{\Delta x}{2}\sum_{j=1}^{n}\sum_{k=1}^{3} w_k\, f(x_{jk})",
        )
        return area, steps

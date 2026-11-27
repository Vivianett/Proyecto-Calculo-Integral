"""Regla del trapecio compuesta."""

from typing import List, Tuple

import numpy as np
import sympy as sp

from app.api.schemas import Step
from app.services.strategies.numerical.base import NumericalStrategy
from app.utils.plotter import evaluate_expression


class TrapezoidStrategy(NumericalStrategy):
    """Aproxima la integral uniendo los nodos con segmentos (trapecios)."""

    method_name = "trapecio"

    def solve(
        self,
        expression: sp.Expr,
        var: sp.Symbol,
        a: float,
        b: float,
        n: int
    ) -> Tuple[float, List[Step]]:
        """Suma los trapecios de la partición uniforme."""
        dx = (b - a) / n
        xs = np.linspace(a, b, n + 1)
        ys = evaluate_expression(expression, var, xs)
        area = float(dx * (np.sum(ys) - (ys[0] + ys[-1]) / 2))
        steps = self._build_steps(
            a, b, n, dx, xs, ys, area,
            rule_description="Se suman los trapecios; los extremos pesan la mitad.",
            formula_latex=r"\frac{\Delta x}{2}\left[f(x_0) + 2\sum_{i=1}^{n-1} f(x_i) + f(x_n)\right]",
        )
        return area, steps

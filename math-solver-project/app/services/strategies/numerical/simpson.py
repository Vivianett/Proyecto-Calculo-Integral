"""Regla de Simpson 1/3 compuesta (requiere un número par de intervalos)."""

from typing import List, Tuple

import numpy as np
import sympy as sp

from app.api.schemas import Step
from app.services.strategies.numerical.base import NumericalStrategy
from app.utils.plotter import evaluate_expression


class SimpsonStrategy(NumericalStrategy):
    """Aproxima la integral con parábolas que pasan por cada tres nodos consecutivos."""

    method_name = "simpson_13"

    def solve(
        self,
        expression: sp.Expr,
        var: sp.Symbol,
        a: float,
        b: float,
        n: int
    ) -> Tuple[float, List[Step]]:
        """Combina los nodos con pesos 1, 4, 2, 4, ..., 4, 1 de la regla de Simpson 1/3."""
        if n % 2 != 0:
            raise ValueError(f"Simpson 1/3 requiere un número par de intervalos; se recibió {n}")
        dx = (b - a) / n
        xs = np.linspace(a, b, n + 1)
        ys = evaluate_expression(expression, var, xs)

        weights = np.ones(n + 1)
        weights[1:-1:2] = 4
        weights[2:-1:2] = 2
        area = float(dx / 3 * np.dot(weights, ys))
        steps = self._build_steps(
            a, b, n, dx, xs, ys, area,
            rule_description="Se combinan los nodos con pesos 1, 4, 2, 4, ..., 4, 1.",
            formula_latex=r"\frac{\Delta x}{3}\left[f(x_0) + 4\sum_{\text{impar}} f(x_i) "
                          r"+ 2\sum_{\text{par}} f(x_i) + f(x_n)\right]",
        )
        return area, steps

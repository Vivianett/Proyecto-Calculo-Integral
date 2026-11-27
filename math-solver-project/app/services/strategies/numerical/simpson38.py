"""Regla de Simpson 3/8 compuesta (requiere un número de intervalos múltiplo de 3)."""

from typing import List, Tuple

import numpy as np
import sympy as sp

from app.api.schemas import Step
from app.services.strategies.numerical.base import NumericalStrategy
from app.utils.plotter import evaluate_expression


class Simpson38Strategy(NumericalStrategy):
    """Aproxima la integral con cúbicas que pasan por cada cuatro nodos consecutivos."""

    method_name = "simpson_38"

    def solve(
        self,
        expression: sp.Expr,
        var: sp.Symbol,
        a: float,
        b: float,
        n: int
    ) -> Tuple[float, List[Step]]:
        """Combina los nodos con pesos 1, 3, 3, 2, 3, 3, 2, ..., 3, 3, 1 de la regla de Simpson 3/8."""
        if n % 3 != 0:
            raise ValueError(f"Simpson 3/8 requiere un número de intervalos múltiplo de 3; se recibió {n}")
        dx = (b - a) / n
        xs = np.linspace(a, b, n + 1)
        ys = evaluate_expression(expression, var, xs)

        weights = np.full(n + 1, 3.0)
        weights[0] = weights[-1] = 1
        weights[3:-1:3] = 2
        area = float(3 * dx / 8 * np.dot(weights, ys))
        steps = self._build_steps(
            a, b, n, dx, xs, ys, area,
            rule_description="Se combinan los nodos con pesos 1, 3, 3, 2, 3, 3, 2, ..., 3, 3, 1.",
            formula_latex=r"\frac{3\Delta x}{8}\left[f(x_0) + 3\sum_{\text{no múltiplo de 3}} f(x_i) "
                          r"+ 2\sum_{\text{múltiplo de 3}} f(x_i) + f(x_n)\right]",
        )
        return area, steps

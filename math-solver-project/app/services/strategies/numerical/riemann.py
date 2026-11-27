"""Sumas de Riemann por la izquierda, por la derecha y en el punto medio."""

from typing import List, Tuple

import numpy as np
import sympy as sp

from app.api.schemas import IntegralRequest, Step
from app.services.strategies.numerical.base import NumericalStrategy
from app.utils.plotter import RIEMANN_OFFSETS, evaluate_expression

_RULE_DESCRIPTIONS = {
    "riemann_left": "Se suman los rectángulos con altura f en el extremo izquierdo de cada subintervalo.",
    "riemann_right": "Se suman los rectángulos con altura f en el extremo derecho de cada subintervalo.",
    "riemann_mid": "Se suman los rectángulos con altura f en el punto medio de cada subintervalo.",
}


class RiemannStrategy(NumericalStrategy):
    """Aproxima la integral con rectángulos; la regla se elige con `method`."""

    def __init__(self, request: IntegralRequest) -> None:
        super().__init__(request)
        if request.method not in RIEMANN_OFFSETS:
            raise ValueError(f"Regla de Riemann no soportada: '{request.method}'")
        self.method_name = request.method

    def solve(
        self,
        expression: sp.Expr,
        var: sp.Symbol,
        a: float,
        b: float,
        n: int
    ) -> Tuple[float, List[Step]]:
        """Suma las alturas en las muestras de la regla elegida y multiplica por Δx."""
        dx = (b - a) / n
        offset = RIEMANN_OFFSETS[self.method_name]
        xs = a + (np.arange(n) + offset) * dx
        ys = evaluate_expression(expression, var, xs)
        area = float(np.sum(ys) * dx)
        steps = self._build_steps(
            a, b, n, dx, xs, ys, area,
            rule_description=_RULE_DESCRIPTIONS[self.method_name],
            formula_latex=r"\Delta x \sum_{i=0}^{n-1} f(x_i^*)",
        )
        return area, steps

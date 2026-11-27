"""Base para integración numérica: valida la partición y arma los pasos didácticos."""

from abc import ABC, abstractmethod
from typing import List, Tuple

import numpy as np
import sympy as sp

from app.api.schemas import IntegralResponse, Step
from app.services.strategies.base import BaseStrategy
from app.utils.plotter import Plotter

MAX_SAMPLES_SHOWN = 5
# Tope para no enviar polígonos de gráfica de varios MB al frontend
MAX_INTERVALS = 10_000


def _latex_number(value: float, digits: int) -> str:
    """Formatea un número para LaTeX; la notación científica se escribe como potencia de 10."""
    text = f"{value:.{digits}g}"
    if "e" not in text:
        return text
    mantissa, exponent = text.split("e")
    return rf"{mantissa} \cdot 10^{{{int(exponent)}}}"


class NumericalStrategy(BaseStrategy, ABC):
    """Plantilla para métodos numéricos: valida, resuelve y arma la respuesta."""

    method_name: str = ""

    def execute(self) -> IntegralResponse:
        """Valida la partición, resuelve la aproximación y arma la respuesta."""
        a, b, n = self._validate_partition()
        value, steps = self.solve(self.expr, self.var, a, b, n)
        if not np.isfinite(value):
            raise ValueError("La aproximación no es finita: la función presenta una singularidad en el intervalo")
        graph = Plotter.plot_riemann(self.expr, self.var, a, b, n, self.method_name)
        return IntegralResponse(
            method_used=self.method_name,
            result=f"{value:.10g}",
            steps=steps,
            graph_data=graph,
        )

    @abstractmethod
    def solve(
        self,
        expression: sp.Expr,
        var: sp.Symbol,
        a: float,
        b: float,
        n: int
    ) -> Tuple[float, List[Step]]:
        """Calcula la aproximación y sus pasos didácticos."""

    def _validate_partition(self) -> Tuple[float, float, int]:
        """Comprueba límites e intervalos y devuelve (a, b, n)."""
        lower, upper = self.request.lower_limit, self.request.upper_limit
        if lower is None or upper is None:
            raise ValueError("Se requieren lower_limit y upper_limit para la integración numérica")
        n = self.request.intervals
        if n is None or n <= 0:
            raise ValueError("intervals debe ser un entero mayor que 0")
        if n > MAX_INTERVALS:
            raise ValueError(f"intervals no puede superar {MAX_INTERVALS}; se recibió {n}")
        return float(lower), float(upper), n

    def _build_steps(
        self,
        a: float,
        b: float,
        n: int,
        dx: float,
        xs: np.ndarray,
        ys: np.ndarray,
        area: float,
        rule_description: str,
        formula_latex: str,
    ) -> List[Step]:
        shown = min(len(xs), MAX_SAMPLES_SHOWN)
        samples = [
            rf"f({_latex_number(x, 4)}) = {_latex_number(y, 4)}" for x, y in zip(xs[:shown], ys[:shown])
        ]
        samples_latex = r",\; ".join(samples)
        if len(xs) > shown:
            samples_latex += r",\; \ldots"

        return [
            Step(
                title="Tamaño de paso",
                description=f"Se divide [{a:g}, {b:g}] en {n} subintervalos de igual ancho.",
                latex_expression=rf"\Delta x = \frac{{{b:g} - {a:g}}}{{{n}}} = {_latex_number(dx, 6)}",
            ),
            Step(
                title="Muestras",
                description=f"Alturas evaluadas en la partición (se muestran hasta {MAX_SAMPLES_SHOWN}).",
                latex_expression=samples_latex,
            ),
            Step(
                title="Área total",
                description=rule_description,
                latex_expression=rf"A \approx {formula_latex} = {_latex_number(area, 8)}",
            ),
        ]

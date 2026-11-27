"""Base para integración numérica: valida la partición y arma los pasos didácticos."""

import math
from abc import ABC, abstractmethod
from typing import List, Tuple

import numpy as np
import sympy as sp

from app.api.schemas import IntegralResponse, Step
from app.config import MAX_INTERVALS, MAX_SAMPLES_SHOWN
from app.services.strategies.base import BaseStrategy
from app.utils.calculus import singular_points_inside, to_rational
from app.utils.latex import latex_number
from app.utils.plotter import Plotter


class NumericalStrategy(BaseStrategy, ABC):
    """Plantilla para métodos numéricos: valida, resuelve y arma la respuesta."""

    method_name: str = ""

    def execute(self) -> IntegralResponse:
        """Valida la partición, resuelve la aproximación y arma la respuesta."""
        a, b, n = self._validate_partition()
        self._reject_singularities(a, b)
        # Los casos de borde (p. ej. f(x) = ∞ en un nodo) se reportan como error, no como warning de NumPy
        with np.errstate(all="ignore"):
            value, steps = self.solve(self.expr, self.var, a, b, n)
        if not math.isfinite(value):
            raise ValueError("La aproximación no es finita: la función no está definida en algún punto de la partición")
        graph = Plotter.plot_riemann(self.expr, self.var, a, b, n, self.method_name)
        return self.numeric_response(self.method_name, value, steps, graph)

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
        a, b = self.require_limits()
        n = self.request.intervals
        if n is None or n <= 0:
            raise ValueError("intervals debe ser un entero mayor que 0")
        if n > MAX_INTERVALS:
            raise ValueError(f"intervals no puede superar {MAX_INTERVALS}; se recibió {n}")
        return a, b, n

    def _reject_singularities(self, a: float, b: float) -> None:
        """Rechaza integrandos singulares en el intervalo: la suma de Riemann daría un número sin sentido."""
        singular = singular_points_inside(self.expr, self.var, to_rational(min(a, b)), to_rational(max(a, b)))
        if singular:
            raise ValueError(
                f"La función es singular en x = {singular[0]} dentro de [{a:g}, {b:g}]; "
                "la integral es impropia y la aproximación numérica no es confiable"
            )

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
            rf"f({latex_number(x, 4)}) = {latex_number(y, 4)}" for x, y in zip(xs[:shown], ys[:shown])
        ]
        samples_latex = r",\; ".join(samples)
        if len(xs) > shown:
            samples_latex += r",\; \ldots"

        return [
            Step(
                title="Tamaño de paso",
                description=f"Se divide [{a:g}, {b:g}] en {n} subintervalos de igual ancho.",
                latex_expression=rf"\Delta x = \frac{{{b:g} - {a:g}}}{{{n}}} = {latex_number(dx, 6)}",
            ),
            Step(
                title="Muestras",
                description=f"Alturas evaluadas en la partición (se muestran hasta {MAX_SAMPLES_SHOWN}).",
                latex_expression=samples_latex,
            ),
            Step(
                title="Área total",
                description=rule_description,
                latex_expression=rf"A \approx {formula_latex} = {latex_number(area, 8)}",
            ),
        ]

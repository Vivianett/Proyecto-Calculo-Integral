"""Integral definida resuelta con el Teorema Fundamental del Cálculo (regla de Barrow)."""

from typing import Tuple

import sympy as sp
from sympy.calculus.util import singularities

from app.api.schemas import IntegralResponse, Step
from app.services.strategies.analytical.base import AnalyticalStrategy
from app.utils.plotter import Plotter


class DefinidaStrategy(AnalyticalStrategy):
    """Calcula F(b) - F(a), con F una antiderivada de f."""

    def execute(self) -> IntegralResponse:
        """Evalúa la antiderivada en los límites y devuelve los pasos del TFC."""
        a, b = self._validate_limits()
        lo, hi = min(a, b), max(a, b)
        a_sym, b_sym = sp.nsimplify(a, rational=True), sp.nsimplify(b, rational=True)

        if self._has_singularity_inside(lo, hi):
            raise ValueError(f"La integral es impropia y divergente: el integrando es singular dentro de ({lo:g}, {hi:g})")

        antiderivative = self._antiderivative()
        F_a = antiderivative.subs(self.var, a_sym)
        F_b = antiderivative.subs(self.var, b_sym)
        value = sp.simplify(F_b - F_a)

        if value.has(sp.nan, sp.zoo, sp.oo, -sp.oo, sp.I):
            raise ValueError("La integral es impropia o divergente en el intervalo dado")

        f_latex = sp.latex(self.expr)
        F_latex = sp.latex(antiderivative)
        bounds_latex = rf"\left[{F_latex}\right]_{{{sp.latex(a_sym)}}}^{{{sp.latex(b_sym)}}}"

        steps = [
            Step(
                title="Planteamiento",
                description=f"Se calcula la integral definida de f(x) en [{a:g}, {b:g}].",
                latex_expression=rf"\int_{{{sp.latex(a_sym)}}}^{{{sp.latex(b_sym)}}} {f_latex}\, d{self.var}",
            ),
            Step(
                title="Antiderivada",
                description="Se encuentra una antiderivada F(x) de f(x), sin constante C.",
                latex_expression=rf"F({self.var}) = {F_latex}",
            ),
            Step(
                title="Teorema fundamental del cálculo",
                description="Se evalúa la antiderivada en los límites y se restan: F(b) - F(a).",
                latex_expression=rf"{bounds_latex} = \left({sp.latex(F_b)}\right) - \left({sp.latex(F_a)}\right) "
                                 rf"= {sp.latex(value)}",
            ),
            Step(
                title="Resultado",
                description=f"Valor aproximado: {float(value):.8g}.",
                latex_expression=rf"\int_{{{sp.latex(a_sym)}}}^{{{sp.latex(b_sym)}}} {f_latex}\, d{self.var} "
                                 rf"= {sp.latex(value)} \approx {float(value):.6g}",
            ),
        ]

        pad = max(1.0, 0.5 * (hi - lo))
        return IntegralResponse(
            method_used="definida",
            result=str(value),
            steps=steps,
            graph_data=Plotter.plot_analytical(self.expr, antiderivative, self.var, x_range=(lo - pad, hi + pad)),
        )

    def _validate_limits(self) -> Tuple[float, float]:
        """Verifica que existan ambos límites y los devuelve como float."""
        lower, upper = self.request.lower_limit, self.request.upper_limit
        if lower is None or upper is None:
            raise ValueError("Se requieren lower_limit y upper_limit para la integral definida")
        return float(lower), float(upper)

    def _has_singularity_inside(self, lo: float, hi: float) -> bool:
        """Indica si el integrando tiene una singularidad real estrictamente dentro de (lo, hi)."""
        try:
            points = singularities(self.expr, self.var)
        except NotImplementedError:
            return False
        return sp.Interval.open(lo, hi).intersection(points) != sp.EmptySet

"""Integral definida resuelta con el Teorema Fundamental del Cálculo (regla de Barrow)."""

import sympy as sp

from app.api.schemas import IntegralResponse, Step
from app.services.strategies.analytical.base import AnalyticalStrategy
from app.utils.calculus import singular_points_inside, to_rational
from app.utils.plotter import Plotter


class DefinidaStrategy(AnalyticalStrategy):
    """Calcula F(b) - F(a), con F una antiderivada de f."""

    def execute(self) -> IntegralResponse:
        """Evalúa la antiderivada en los límites y devuelve los pasos del TFC."""
        a, b = self.require_limits()
        lo, hi = min(a, b), max(a, b)
        a_sym, b_sym = to_rational(a), to_rational(b)

        singular = singular_points_inside(self.expr, self.var, to_rational(lo), to_rational(hi))
        if singular:
            raise ValueError(
                f"La integral es impropia y divergente: el integrando es singular en x = {singular[0]} "
                f"dentro de ({lo:g}, {hi:g})"
            )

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
        return self.symbolic_response(
            "definida",
            value,
            steps,
            Plotter.plot_analytical(self.expr, antiderivative, self.var, x_range=(lo - pad, hi + pad)),
        )

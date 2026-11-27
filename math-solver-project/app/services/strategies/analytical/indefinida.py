"""Integral indefinida resuelta de forma analítica."""

import sympy as sp

from app.api.schemas import IntegralResponse, Step
from app.services.strategies.analytical.base import AnalyticalStrategy
from app.utils.plotter import Plotter


class IndefinidaStrategy(AnalyticalStrategy):
    """Calcula una antiderivada F(x) de f(x) y añade la constante C."""

    def execute(self) -> IntegralResponse:
        """Devuelve la antiderivada con C, los pasos y la gráfica de f y F."""
        antiderivative = self._antiderivative()
        f_latex = sp.latex(self.expr)
        F_latex = sp.latex(antiderivative)

        steps = [
            Step(
                title="Planteamiento",
                description="Se busca la antiderivada de la función respecto a la variable de integración.",
                latex_expression=rf"\int {f_latex}\, d{self.var}",
            ),
            Step(
                title="Reglas de integración",
                description="Se aplican linealidad y reglas de potencias, exponenciales, trigonométricas, "
                            "o técnicas como sustitución y partes. Derivar el resultado debe recuperar f(x).",
                latex_expression=rf"\frac{{d}}{{d{self.var}}}\left({F_latex}\right) = {f_latex}",
            ),
            Step(
                title="Resultado",
                description="Se añade la constante de integración C.",
                latex_expression=rf"\int {f_latex}\, d{self.var} = {F_latex} + C",
            ),
        ]

        return IntegralResponse(
            method_used="indefinida",
            result=f"{antiderivative} + C",
            steps=steps,
            graph_data=Plotter.plot_analytical(self.expr, antiderivative, self.var),
        )

"""Integración por sustitución: ∫g(u(x))·u'(x) dx = ∫g(u) du."""

from typing import List

import sympy as sp

from app.api.schemas import IntegralResponse, Step
from app.services.strategies.analytical.base import AnalyticalStrategy
from app.utils.calculus import integrate_cached
from app.utils.plotter import Plotter


class SubstitutionStrategy(AnalyticalStrategy):
    """Busca u(x) cuya derivada aparezca en el integrando, reescribe la integral en u y vuelve a x."""

    def execute(self) -> IntegralResponse:
        """Prueba las subexpresiones candidatas como u hasta obtener una primitiva cerrada."""
        self._reject_limits("substitution")
        t = sp.Dummy("t")
        for u_expr in self._candidate_substitutions():
            du = sp.diff(u_expr, self.var)
            if du == 0:
                continue
            g_t = sp.cancel(self.expr / du).subs(u_expr, t)
            if g_t.has(self.var):
                continue
            primitive_t = integrate_cached(g_t, t)
            if primitive_t.has(sp.Integral):
                continue
            result = primitive_t.subs(t, u_expr)
            if self._is_antiderivative(result):
                return self._build_response(u_expr, du, g_t, primitive_t, result, t)
        raise ValueError("No se encontró una sustitución que simplifique la integral")

    def _candidate_substitutions(self) -> List[sp.Expr]:
        """Subexpresiones que dependen de la variable, de la más simple a la más compleja."""
        candidates: List[sp.Expr] = []
        for node in sp.preorder_traversal(self.expr):
            if node == self.expr or node == self.var or node.is_Number or not node.has(self.var):
                continue
            if node not in candidates:
                candidates.append(node)
        return sorted(candidates, key=sp.count_ops)

    def _build_response(
        self,
        u_expr: sp.Expr,
        du: sp.Expr,
        g_t: sp.Expr,
        primitive_t: sp.Expr,
        result: sp.Expr,
        t: sp.Dummy,
    ) -> IntegralResponse:
        """Arma los pasos didácticos de la sustitución encontrada."""
        # Nombre visible para u; si la variable ya se llama u, se usa w para no confundirlas
        u_name = "w" if str(self.var) == "u" else "u"
        u_symbol = sp.Symbol(u_name)
        f_latex = sp.latex(self.expr)
        g_latex = sp.latex(g_t.subs(t, u_symbol))
        primitive_latex = sp.latex(primitive_t.subs(t, u_symbol))
        steps = [
            Step(
                title="Elección de u",
                description="Se elige como u una subexpresión del integrando cuya derivada también aparezca.",
                latex_expression=rf"{u_name} = {sp.latex(u_expr)}",
            ),
            Step(
                title="Diferencial",
                description="Se deriva u respecto a la variable de integración.",
                latex_expression=rf"d{u_name} = {sp.latex(du)}\, d{self.var}",
            ),
            Step(
                title="Reescritura en u",
                description="El integrando se expresa solo en términos de u.",
                latex_expression=rf"\int {f_latex}\, d{self.var} = \int {g_latex}\, d{u_name}",
            ),
            Step(
                title="Resultado",
                description=f"Se integra en {u_name}, se vuelve a {self.var} y se añade C.",
                latex_expression=rf"\int {g_latex}\, d{u_name} = {primitive_latex} + C "
                                 rf"\Rightarrow {sp.latex(result)} + C",
            ),
        ]
        return self.symbolic_response(
            "substitution",
            result,
            steps,
            Plotter.plot_analytical(self.expr, result, self.var),
            constant=True,
        )

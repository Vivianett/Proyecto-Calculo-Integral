"""Integración por partes: ∫u dv = uv - ∫v du, con u elegido por la regla LIATE."""

from typing import List, Tuple

import sympy as sp

from app.api.schemas import IntegralResponse, Step
from app.services.strategies.analytical.base import AnalyticalStrategy
from app.utils.calculus import integrate_cached
from app.utils.plotter import Plotter

_INVERSE_TRIG = (sp.asin, sp.acos, sp.atan, sp.acot, sp.asec, sp.acsc)
_TRIG = (sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc)


def _liate_rank(factor: sp.Expr, var: sp.Symbol) -> int:
    """Prioridad LIATE del factor: un valor menor significa que conviene elegirlo como u."""
    if factor.func is sp.log:
        return 0
    if factor.func in _INVERSE_TRIG:
        return 1
    if factor.is_algebraic_expr(var) is True:
        return 2
    if factor.func in _TRIG:
        return 3
    if factor.func is sp.exp or (isinstance(factor, sp.Pow) and factor.exp.has(var)):
        return 4
    return 5


class ByPartsStrategy(AnalyticalStrategy):
    """Resuelve la primitiva eligiendo u y dv por LIATE y verifica el resultado derivándolo."""

    def execute(self) -> IntegralResponse:
        """Prueba las particiones (u, dv) en orden LIATE hasta obtener una primitiva cerrada."""
        self._reject_limits("by_parts")
        for u, dv in self._candidate_splits():
            du = sp.diff(u, self.var)
            v = integrate_cached(dv, self.var)
            if v.has(sp.Integral):
                continue
            remaining = integrate_cached(v * du, self.var)
            if remaining.has(sp.Integral):
                continue
            result = u * v - remaining
            if self._is_antiderivative(result):
                return self._build_response(u, dv, du, v, remaining, result)
        raise ValueError("No se encontró una partición por partes que dé una forma cerrada")

    def _candidate_splits(self) -> List[Tuple[sp.Expr, sp.Expr]]:
        """Pares (u, dv) ordenados por LIATE; las constantes multiplicativas se incluyen en dv."""
        factors = sp.Mul.make_args(self.expr)
        var_factors = sorted(
            (f for f in factors if f.has(self.var)),
            key=lambda f: _liate_rank(f, self.var),
        )
        constant = sp.Mul(*(f for f in factors if not f.has(self.var)))
        splits = []
        for i, u in enumerate(var_factors):
            others = sp.Mul(*var_factors[:i], *var_factors[i + 1:])
            splits.append((u, constant * others))
        return splits

    def _build_response(
        self,
        u: sp.Expr,
        dv: sp.Expr,
        du: sp.Expr,
        v: sp.Expr,
        remaining: sp.Expr,
        result: sp.Expr,
    ) -> IntegralResponse:
        """Arma los pasos didácticos de la partición encontrada."""
        f_latex = sp.latex(self.expr)
        result_latex = sp.latex(result)
        uv_latex = sp.latex(u * v)
        steps = [
            Step(
                title="Elección de u y dv",
                description="Se elige u según la prioridad LIATE: logarítmica, trigonométrica inversa, "
                            "algebraica, trigonométrica y exponencial.",
                latex_expression=rf"u = {sp.latex(u)}, \quad dv = {sp.latex(dv)}\, d{self.var}",
            ),
            Step(
                title="Diferenciales",
                description="Se deriva u para obtener du y se integra dv para obtener v.",
                latex_expression=rf"du = {sp.latex(du)}\, d{self.var}, \quad v = {sp.latex(v)}",
            ),
            Step(
                title="Fórmula de integración por partes",
                description="Se aplica ∫u dv = uv − ∫v du.",
                latex_expression=rf"\int {f_latex}\, d{self.var} = {uv_latex} - \left({sp.latex(remaining)}\right)",
            ),
            Step(
                title="Resultado",
                description="Se añade la constante de integración C.",
                latex_expression=rf"\int {f_latex}\, d{self.var} = {result_latex} + C",
            ),
        ]
        return self.symbolic_response(
            "by_parts",
            result,
            steps,
            Plotter.plot_analytical(self.expr, result, self.var),
            constant=True,
        )

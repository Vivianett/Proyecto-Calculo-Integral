"""Base para estrategias analíticas (resolución simbólica con SymPy)."""

from abc import ABC

import sympy as sp

from app.services.strategies.base import BaseStrategy
from app.utils.calculus import integrate_cached, is_antiderivative


class AnalyticalStrategy(BaseStrategy, ABC):
    """Estrategia que resuelve la integral de forma simbólica."""

    def _antiderivative(self) -> sp.Expr:
        """Devuelve una antiderivada de la expresión o lanza ValueError si no tiene forma cerrada."""
        result = integrate_cached(self.expr, self.var)
        if result.has(sp.Integral):
            raise ValueError(f"No se encontró una forma cerrada para la integral de {self.expr}")
        return result

    def _reject_limits(self, method_name: str) -> None:
        """Lanza ValueError si se pasan límites, porque el método solo calcula primitivas."""
        if self.request.lower_limit is not None or self.request.upper_limit is not None:
            raise ValueError(f"'{method_name}' calcula primitivas; para integrales definidas use 'definida'")

    def _is_antiderivative(self, candidate: sp.Expr) -> bool:
        """Comprueba que la derivada de `candidate` coincide con el integrando."""
        return is_antiderivative(candidate, self.expr, self.var)

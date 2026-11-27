"""Orquestador: elige la estrategia según `method` y ejecuta la integral."""

from typing import Dict, Type

from app.api.schemas import IntegralRequest, IntegralResponse
from app.services.strategies.analytical.by_parts import ByPartsStrategy
from app.services.strategies.analytical.definida import DefinidaStrategy
from app.services.strategies.analytical.indefinida import IndefinidaStrategy
from app.services.strategies.analytical.substitution import SubstitutionStrategy
from app.services.strategies.base import BaseStrategy
from app.services.strategies.numerical.gauss_legendre import GaussLegendreStrategy
from app.services.strategies.numerical.riemann import RiemannStrategy
from app.services.strategies.numerical.simpson import SimpsonStrategy
from app.services.strategies.numerical.simpson38 import Simpson38Strategy
from app.services.strategies.numerical.trapezoid import TrapezoidStrategy

# Nuevos métodos se registran aquí sin tocar las estrategias existentes
STRATEGY_REGISTRY: Dict[str, Type[BaseStrategy]] = {
    "indefinida": IndefinidaStrategy,
    "definida": DefinidaStrategy,
    "by_parts": ByPartsStrategy,
    "substitution": SubstitutionStrategy,
    "riemann_left": RiemannStrategy,
    "riemann_right": RiemannStrategy,
    "riemann_mid": RiemannStrategy,
    "trapecio": TrapezoidStrategy,
    "simpson_13": SimpsonStrategy,
    "simpson_38": Simpson38Strategy,
    "gauss_legendre": GaussLegendreStrategy,
}


class SolverContext:
    """Orquestador principal: resuelve el método pedido delegando en su estrategia."""

    def __init__(self, request: IntegralRequest) -> None:
        self.request = request

    def resolve_method(self) -> str:
        """Traduce `auto` a `definida` (si hay límites) o `indefinida` (si no los hay)."""
        method = self.request.method.strip().lower()
        if method != "auto":
            return method
        has_limits = self.request.lower_limit is not None or self.request.upper_limit is not None
        return "definida" if has_limits else "indefinida"

    def build_strategy(self) -> BaseStrategy:
        """Instancia la estrategia asociada al método o lanza ValueError si no existe."""
        method = self.resolve_method()
        strategy_cls = STRATEGY_REGISTRY.get(method)
        if strategy_cls is None:
            options = ", ".join(sorted(STRATEGY_REGISTRY))
            raise ValueError(f"Método no soportado: '{method}'. Opciones: {options}")
        return strategy_cls(self.request.model_copy(update={"method": method}))

    def solve(self) -> IntegralResponse:
        """Ejecuta la estrategia seleccionada."""
        return self.build_strategy().execute()

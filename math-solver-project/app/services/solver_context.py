"""Orquestador: elige la estrategia según el método y ejecuta la integral."""

import logging
import time

from app.api.schemas import IntegralRequest, IntegralResponse
from app.services.methods import MethodSpec, find_method
from app.services.strategies.base import BaseStrategy

logger = logging.getLogger(__name__)


class SolverContext:
    """Orquestador principal: resuelve el método pedido delegando en su estrategia."""

    def __init__(self, request: IntegralRequest) -> None:
        self.request = request

    def resolve_method(self) -> MethodSpec:
        """Devuelve el método pedido; `auto` se traduce según haya límites."""
        has_limits = self.request.lower_limit is not None or self.request.upper_limit is not None
        return find_method(self.request.method, has_limits)

    def build_strategy(self) -> BaseStrategy:
        """Instancia la estrategia del método con la clave ya resuelta."""
        spec = self.resolve_method()
        return spec.strategy(self.request.model_copy(update={"method": spec.key}))

    def solve(self) -> IntegralResponse:
        """Ejecuta la estrategia seleccionada y registra el tiempo de cálculo."""
        started = time.perf_counter()
        response = self.build_strategy().execute()
        logger.info("método=%s tiempo=%.3fs", response.method_used, time.perf_counter() - started)
        return response


def solve_request(request: IntegralRequest) -> IntegralResponse:
    """Punto de entrada para los procesos de cálculo."""
    return SolverContext(request).solve()

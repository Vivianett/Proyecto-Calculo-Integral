"""Interfaz común de las estrategias: parsea la expresión y construye las respuestas."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Tuple

import sympy as sp

from app.api.schemas import IntegralRequest, IntegralResponse, Step
from app.services.parser import parse_expression
from app.utils.latex import latex_number


class BaseStrategy(ABC):
    """Interfaz común: parsea la expresión y expone `execute`."""

    def __init__(self, request: IntegralRequest) -> None:
        self.request = request
        self.var = sp.Symbol(request.variable)
        self.expr = parse_expression(request.expression, request.variable)

    @abstractmethod
    def execute(self) -> IntegralResponse:
        """Resuelve la integral y devuelve resultado, pasos y datos de gráfica."""

    def require_limits(self) -> Tuple[float, float]:
        """Devuelve (lower, upper) como float o lanza ValueError si falta alguno."""
        lower, upper = self.request.lower_limit, self.request.upper_limit
        if lower is None or upper is None:
            raise ValueError(f"Se requieren lower_limit y upper_limit para el método '{self.request.method}'")
        return float(lower), float(upper)

    @staticmethod
    def symbolic_response(
        method_used: str,
        value: sp.Expr,
        steps: List[Step],
        graph: Dict[str, Any],
        constant: bool = False,
    ) -> IntegralResponse:
        """Respuesta exacta de SymPy; `constant` añade " + C" a la primitiva."""
        suffix = " + C" if constant else ""
        return IntegralResponse(
            method_used=method_used,
            result=f"{value}{suffix}",
            result_latex=f"{sp.latex(value)}{suffix}",
            steps=steps,
            graph_data=graph,
        )

    @staticmethod
    def numeric_response(
        method_used: str,
        value: float,
        steps: List[Step],
        graph: Dict[str, Any],
    ) -> IntegralResponse:
        """Respuesta de una aproximación con 10 cifras significativas."""
        return IntegralResponse(
            method_used=method_used,
            result=f"{value:.10g}",
            result_latex=latex_number(value, 10),
            steps=steps,
            graph_data=graph,
        )

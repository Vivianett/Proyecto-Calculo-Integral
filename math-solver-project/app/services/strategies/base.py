from abc import ABC, abstractmethod

import sympy as sp

from app.api.schemas import IntegralRequest, IntegralResponse


class BaseStrategy(ABC):
    """Interfaz común: parsea la expresión y expone `execute`."""

    def __init__(self, request: IntegralRequest) -> None:
        self.request = request
        self.var = sp.Symbol(request.variable)
        self.expr = self._parse_expression(request.expression, request.variable)

    @staticmethod
    def _parse_expression(expression: str, variable: str) -> sp.Expr:
        # Convierte el texto del usuario en una expresión SymPy de una sola variable
        var = sp.Symbol(variable)
        try:
            expr = sp.sympify(expression, locals={variable: var})
        except (sp.SympifyError, SyntaxError, TypeError) as exc:
            raise ValueError(f"Expresión no válida: '{expression}'") from exc

        extra = expr.free_symbols - {var}
        if extra:
            names = ", ".join(sorted(str(s) for s in extra))
            raise ValueError(f"La expresión solo puede depender de '{variable}'; símbolos no válidos: {names}")
        return expr

    @abstractmethod
    def execute(self) -> IntegralResponse:
        """Resuelve la integral y devuelve resultado, pasos y datos de gráfica."""

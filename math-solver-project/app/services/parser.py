"""Parser seguro: convierte el texto del usuario en una expresión SymPy sin usar eval ni sympify.

Se analiza el árbol sintáctico de Python y solo se aceptan números, operadores aritméticos,
la variable, constantes y funciones de una lista blanca. Cualquier otra construcción se rechaza.
"""

import ast
import math
import operator
import re
from typing import Callable, Dict

import sympy as sp

from app.config import MAX_EXPRESSION_LENGTH, MAX_POWER_EXPONENT

MAX_NODES = 300
MAX_MAGNITUDE_DIGITS = 1000

_FUNCTIONS: Dict[str, Callable[[sp.Expr], sp.Expr]] = {
    name: getattr(sp, name)
    for name in (
        "sin", "cos", "tan", "cot", "sec", "csc",
        "asin", "acos", "atan", "acot", "asec", "acsc",
        "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
        "exp", "log", "sqrt", "Abs", "sign",
        "erf", "erfc", "erfi", "Si", "Ci", "Ei",
    )
}
_FUNCTIONS.update({"ln": sp.log, "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan})
_CONSTANTS: Dict[str, sp.Expr] = {"pi": sp.pi, "E": sp.E}
_RESERVED = set(_FUNCTIONS) | set(_CONSTANTS)
_BINARY: Dict[type, Callable[[sp.Expr, sp.Expr], sp.Expr]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


class _Converter:
    """Recorre el árbol validando cada nodo y construye la expresión SymPy."""

    def __init__(self, variable: str) -> None:
        self.variable = variable
        self.symbol = sp.Symbol(variable)
        self._nodes = 0

    def convert(self, node: ast.expr) -> sp.Expr:
        self._nodes += 1
        if self._nodes > MAX_NODES:
            raise ValueError("La expresión es demasiado larga o compleja")
        if isinstance(node, ast.Constant):
            return self._number(node.value)
        if isinstance(node, ast.Name):
            return self._name(node.id)
        if isinstance(node, ast.BinOp):
            return self._binary(node)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            operand = self.convert(node.operand)
            return -operand if isinstance(node.op, ast.USub) else operand
        if isinstance(node, ast.Call):
            return self._call(node)
        raise ValueError("Operación no permitida en la expresión")

    def _binary(self, node: ast.BinOp) -> sp.Expr:
        left, right = self.convert(node.left), self.convert(node.right)
        if isinstance(node.op, ast.Pow):
            return self._power(left, right)
        operation = _BINARY.get(type(node.op))
        if operation is None:
            raise ValueError("Operación no permitida en la expresión")
        return operation(left, right)

    @staticmethod
    def _number(value: object) -> sp.Expr:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Solo se permiten números en la expresión")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("Número fuera de rango")
        # repr conserva los decimales como racionales exactos: 0.1 -> 1/10
        return sp.Rational(repr(value))

    def _name(self, identifier: str) -> sp.Expr:
        if identifier == self.variable:
            return self.symbol
        if identifier in _CONSTANTS:
            return _CONSTANTS[identifier]
        raise ValueError(f"Símbolo no permitido: '{identifier}'. La variable es '{self.variable}'.")

    @staticmethod
    def _power(base: sp.Expr, exponent: sp.Expr) -> sp.Expr:
        if exponent.is_Number and abs(exponent) > MAX_POWER_EXPONENT:
            raise ValueError(f"Exponente fuera de rango (máximo {MAX_POWER_EXPONENT} en valor absoluto)")
        if base.is_Rational and exponent.is_Rational and base not in (0, 1, -1):
            # Evita calcular potencias numéricas con millones de cifras
            digits = float(exponent * sp.log(abs(base), 10))
            if digits > MAX_MAGNITUDE_DIGITS:
                raise ValueError("El valor numérico de la potencia es demasiado grande")
        return sp.Pow(base, exponent)

    def _call(self, node: ast.Call) -> sp.Expr:
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise ValueError(f"Función no permitida: '{ast.unparse(node.func)}'")
        if node.keywords or len(node.args) != 1:
            raise ValueError(f"'{node.func.id}' acepta exactamente un argumento")
        argument = self.convert(node.args[0])
        try:
            return _FUNCTIONS[node.func.id](argument)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"No se puede aplicar '{node.func.id}' a la expresión") from exc


def _strip_integral_notation(text: str, variable: str) -> str:
    """Quita el signo ∫ y el diferencial final (dx, dt…) para aceptar la notación ∫ f(x) dx."""
    text = text.replace("∫", " ")
    return re.sub(rf"\bd{re.escape(variable)}\s*$", "", text.strip())


def parse_expression(text: str, variable: str) -> sp.Expr:
    """Convierte `text` en una expresión SymPy de `variable`. Lanza ValueError si no es válida."""
    if len(text) > MAX_EXPRESSION_LENGTH:
        raise ValueError(f"La expresión supera {MAX_EXPRESSION_LENGTH} caracteres")
    if variable in _RESERVED:
        raise ValueError(f"'{variable}' es un nombre reservado; elige otra variable")

    # En matemáticas ^ significa potencia, no XOR
    source = _strip_integral_notation(text, variable).replace("^", "**")
    try:
        tree = ast.parse(source, mode="eval")
        expr = _Converter(variable).convert(tree.body)
    except (SyntaxError, RecursionError) as exc:
        raise ValueError(f"Expresión no válida: '{text}'") from exc

    if expr.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
        raise ValueError("La expresión contiene una división por cero o una indeterminación")
    return expr

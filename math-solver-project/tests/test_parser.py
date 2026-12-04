import pytest
import sympy as sp

from app.services.parser import parse_expression

X = sp.Symbol("x")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("x**2", X**2),
        ("x^2 + 1", X**2 + 1),
        ("2*x*cos(x**2)", 2 * X * sp.cos(X**2)),
        ("sqrt(x)", sp.sqrt(X)),
        ("ln(x)", sp.log(X)),
        ("0.1*x", X / 10),
        ("pi*x", sp.pi * X),
        ("-x", -X),
        ("∫ x**2 dx", X**2),
        ("∫ 2*x*cos(x**2) dx", 2 * X * sp.cos(X**2)),
        ("∫x*exp(x)dx", X * sp.exp(X)),
        ("sin(x)dx", sp.sin(X)),
    ],
)
def test_expresiones_validas_se_convierten_exactamente(text: str, expected: sp.Expr) -> None:
    assert sp.simplify(parse_expression(text, "x") - expected) == 0


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("__import__('os').system('ls')", "no permitida"),
        ("x.real", "no permitida"),
        ("lambda: 1", "no permitida"),
        ("'abc'", "Solo se permiten números"),
        ("True*x", "Solo se permiten números"),
        ("sin(x, x)", "exactamente un argumento"),
        ("oo", "no permitido"),
        ("y**2", "no permitido"),
        ("1/0", "división por cero"),
        ("x y", "no válida"),
        ("sin(x", "no válida"),
        ("", "no válida"),
        ("9**9**9", "Exponente fuera de rango"),
        ("(10**100)**100", "demasiado grande"),
        ("10**(10**10)*x", "Exponente fuera de rango"),
        ("x" * 301, "supera"),
    ],
)
def test_expresiones_peligrosas_o_invalidas_se_rechazan(text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_expression(text, "x")


def test_nombre_de_variable_reservado_se_rechaza() -> None:
    with pytest.raises(ValueError, match="reservado"):
        parse_expression("x", "sin")


def test_variable_distinta_de_x() -> None:
    assert parse_expression("t**2", "t") == sp.Symbol("t") ** 2


def test_integral_con_variable_distinta_de_x() -> None:
    assert parse_expression("∫ t**2 dt", "t") == sp.Symbol("t") ** 2

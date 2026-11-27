import pytest
import sympy as sp

from app.utils.plotter import CURVE_SAMPLES, Plotter

X = sp.Symbol("x")


def test_curva_tiene_200_muestras() -> None:
    graph = Plotter.plot_analytical(X**2, X**3 / 3, X)

    assert len(graph["curve"]["x"]) == CURVE_SAMPLES
    assert graph["curve"]["y"][-1] == 25.0


def test_valores_no_definidos_se_envian_como_null() -> None:
    graph = Plotter.plot_analytical(sp.log(X), X, X, x_range=(-1.0, 1.0))

    assert None in graph["curve"]["y"]
    assert all(v is None or isinstance(v, float) for v in graph["curve"]["y"])


def test_rectangulos_van_como_un_solo_trazo_con_separadores() -> None:
    graph = Plotter.plot_riemann(X**2, X, 0.0, 1.0, 4, "riemann_left")

    shapes = graph["shapes"]
    assert len(shapes["x"]) == len(shapes["y"])
    assert shapes["x"].count(None) == 3  # n - 1 separadores entre 4 rectángulos
    assert shapes["y"][1] == 0.0 and shapes["y"][2] == 0.0  # altura de f(0) = 0 en el primer rectángulo


def test_trapecios_y_arcos_usan_el_mismo_formato() -> None:
    trap = Plotter.plot_riemann(X**2, X, 0.0, 1.0, 4, "trapecio")["shapes"]
    arcs = Plotter.plot_riemann(X**2, X, 0.0, 1.0, 4, "simpson_13")["shapes"]

    assert trap["x"].count(None) == 3
    assert arcs["x"].count(None) == 1  # 4 subintervalos en 2 arcos


def test_simpson_38_agrupa_de_a_tres_subintervalos() -> None:
    shapes = Plotter.plot_riemann(X**2, X, 0.0, 1.0, 6, "simpson_38")["shapes"]

    assert shapes["x"].count(None) == 1


def test_gauss_legendre_solo_dibuja_la_curva() -> None:
    shapes = Plotter.plot_riemann(X**2, X, 0.0, 1.0, 5, "gauss_legendre")["shapes"]

    assert shapes == {"x": [], "y": []}


def test_funcion_especial_se_evalua_con_mpmath_si_numpy_no_la_conoce() -> None:
    graph = Plotter.plot_analytical(sp.erfi(X), sp.erfi(X), X, x_range=(-1.0, 1.0))

    assert None not in graph["curve"]["y"]


def test_metodo_desconocido_lanza_value_error() -> None:
    with pytest.raises(ValueError, match="no_existe"):
        Plotter.plot_riemann(X, X, 0.0, 1.0, 3, "no_existe")

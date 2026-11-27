import pytest

from app.api.schemas import IntegralRequest
from app.services.solver_context import STRATEGY_REGISTRY, SolverContext
from app.services.strategies.analytical.by_parts import ByPartsStrategy
from app.services.strategies.analytical.definida import DefinidaStrategy
from app.services.strategies.analytical.indefinida import IndefinidaStrategy
from app.services.strategies.analytical.substitution import SubstitutionStrategy
from app.services.strategies.numerical.gauss_legendre import GaussLegendreStrategy
from app.services.strategies.numerical.riemann import RiemannStrategy
from app.services.strategies.numerical.simpson import SimpsonStrategy
from app.services.strategies.numerical.simpson38 import Simpson38Strategy
from app.services.strategies.numerical.trapezoid import TrapezoidStrategy


def test_indefinida_x2_devuelve_x3_sobre_3_mas_c() -> None:
    request = IntegralRequest(expression="x**2", method="indefinida")

    response = IndefinidaStrategy(request).execute()

    assert response.result == "x**3/3 + C"
    assert len(response.steps) == 3
    assert "antiderivative" in response.graph_data


def test_definida_x2_en_0_1_vale_un_tercio() -> None:
    request = IntegralRequest(expression="x**2", method="definida", lower_limit=0, upper_limit=1)

    response = DefinidaStrategy(request).execute()

    assert response.result == "1/3"


def test_definida_impropia_convergente_se_resuelve() -> None:
    request = IntegralRequest(expression="1/sqrt(x)", method="definida", lower_limit=0, upper_limit=1)

    response = DefinidaStrategy(request).execute()

    assert response.result == "2"


def test_definida_con_singularidad_interior_lanza_value_error() -> None:
    request = IntegralRequest(expression="1/x**2", method="definida", lower_limit=-1, upper_limit=1)

    with pytest.raises(ValueError, match="divergente"):
        DefinidaStrategy(request).execute()


def test_by_parts_x_exp_x() -> None:
    request = IntegralRequest(expression="x*exp(x)", method="by_parts")

    response = ByPartsStrategy(request).execute()

    assert response.result == "x*exp(x) - exp(x) + C"
    assert response.method_used == "by_parts"
    assert len(response.steps) == 4


def test_by_parts_log_x_usa_u_logaritmo() -> None:
    request = IntegralRequest(expression="log(x)", method="by_parts")

    response = ByPartsStrategy(request).execute()

    assert response.result == "x*log(x) - x + C"


def test_by_parts_con_limites_lanza_value_error() -> None:
    request = IntegralRequest(expression="x*exp(x)", method="by_parts", lower_limit=0, upper_limit=1)

    with pytest.raises(ValueError, match="definida"):
        ByPartsStrategy(request).execute()


def test_by_parts_sin_forma_cerrada_lanza_value_error() -> None:
    request = IntegralRequest(expression="x**x", method="by_parts")

    with pytest.raises(ValueError, match="partición"):
        ByPartsStrategy(request).execute()


def test_funcion_especial_en_primitiva_se_grafica() -> None:
    request = IntegralRequest(expression="exp(x**2)", method="indefinida")

    response = IndefinidaStrategy(request).execute()

    assert "erfi" in response.result
    assert None not in response.graph_data["curve"]["y"]


def test_definida_con_erf_se_grafica_y_evalua() -> None:
    request = IntegralRequest(
        expression="exp(-x**2)", method="gauss_legendre", lower_limit=0, upper_limit=1, intervals=10
    )

    response = GaussLegendreStrategy(request).execute()

    assert float(response.result) == pytest.approx(0.7468241328, abs=1e-8)


def test_substitution_2x_cos_x2() -> None:
    request = IntegralRequest(expression="2*x*cos(x**2)", method="substitution")

    response = SubstitutionStrategy(request).execute()

    assert response.result == "sin(x**2) + C"
    assert response.steps[0].latex_expression == r"u = x^{2}"


def test_substitution_sin_por_cos() -> None:
    request = IntegralRequest(expression="sin(x)*cos(x)", method="substitution")

    response = SubstitutionStrategy(request).execute()

    assert response.result == "-cos(x)**2/2 + C"


def test_substitution_sin_forma_adecuada_lanza_value_error() -> None:
    request = IntegralRequest(expression="x**2", method="substitution")

    with pytest.raises(ValueError, match="sustitución"):
        SubstitutionStrategy(request).execute()


@pytest.mark.parametrize("method", ["riemann_left", "riemann_right"])
def test_riemann_x2_se_aproxima_a_un_tercio(method: str) -> None:
    request = IntegralRequest(expression="x**2", method=method, lower_limit=0, upper_limit=1, intervals=100)

    response = RiemannStrategy(request).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-2)
    assert len(response.graph_data["shapes"]) == 100


def test_riemann_mid_x2_n100_se_aproxima_a_un_tercio() -> None:
    request = IntegralRequest(expression="x**2", method="riemann_mid", lower_limit=0, upper_limit=1, intervals=100)

    response = RiemannStrategy(request).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-4)


def test_trapecio_x2_se_aproxima_a_un_tercio() -> None:
    request = IntegralRequest(expression="x**2", method="trapecio", lower_limit=0, upper_limit=1, intervals=100)

    response = TrapezoidStrategy(request).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-4)


def test_simpson_13_es_exacto_para_polinomios_cubicos() -> None:
    request = IntegralRequest(expression="x**2", method="simpson_13", lower_limit=0, upper_limit=1, intervals=10)

    response = SimpsonStrategy(request).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-9)


def test_simpson_38_es_exacto_para_cubicas() -> None:
    request = IntegralRequest(expression="x**3", method="simpson_38", lower_limit=0, upper_limit=1, intervals=3)

    response = Simpson38Strategy(request).execute()

    assert float(response.result) == pytest.approx(1 / 4, abs=1e-12)


def test_simpson_38_con_intervalos_no_multiplos_de_tres_lanza_value_error() -> None:
    request = IntegralRequest(expression="x**2", method="simpson_38", lower_limit=0, upper_limit=1, intervals=4)

    with pytest.raises(ValueError, match="múltiplo de 3"):
        Simpson38Strategy(request).execute()


def test_gauss_legendre_es_exacto_hasta_grado_cinco() -> None:
    request = IntegralRequest(expression="x**5", method="gauss_legendre", lower_limit=0, upper_limit=1, intervals=1)

    response = GaussLegendreStrategy(request).execute()

    assert float(response.result) == pytest.approx(1 / 6, abs=1e-9)


def test_gauss_legendre_compuesta_aproxima_exponencial() -> None:
    request = IntegralRequest(expression="exp(x)", method="gauss_legendre", lower_limit=0, upper_limit=1, intervals=10)

    response = GaussLegendreStrategy(request).execute()

    assert float(response.result) == pytest.approx(2.718281828 - 1, abs=1e-8)
    assert response.graph_data["shapes"] == []


def test_notacion_cientifica_se_escribe_como_potencia_de_diez() -> None:
    request = IntegralRequest(expression="x**2", method="riemann_mid", lower_limit=0, upper_limit=1, intervals=100)

    response = RiemannStrategy(request).execute()

    assert "e-" not in response.steps[1].latex_expression
    assert r"\cdot 10^{-5}" in response.steps[1].latex_expression


def test_muestras_del_paso_se_limitan_a_cinco() -> None:
    request = IntegralRequest(expression="x**2", method="riemann_mid", lower_limit=0, upper_limit=1, intervals=100)

    response = RiemannStrategy(request).execute()

    assert response.steps[1].latex_expression.endswith(r"\ldots")


def test_auto_con_limites_usa_definida() -> None:
    request = IntegralRequest(expression="x**2", lower_limit=0, upper_limit=1)

    response = SolverContext(request).solve()

    assert response.method_used == "definida"
    assert response.result == "1/3"


def test_auto_sin_limites_usa_indefinida() -> None:
    request = IntegralRequest(expression="2*x")

    response = SolverContext(request).solve()

    assert response.method_used == "indefinida"
    assert response.result == "x**2 + C"


def test_registro_incluye_todos_los_metodos() -> None:
    expected = {
        "indefinida", "definida", "by_parts", "substitution", "riemann_left", "riemann_right",
        "riemann_mid", "trapecio", "simpson_13", "simpson_38", "gauss_legendre",
    }

    assert set(STRATEGY_REGISTRY) == expected


def test_riemann_sin_limites_lanza_value_error() -> None:
    request = IntegralRequest(expression="x**2", method="riemann_left", intervals=10)

    with pytest.raises(ValueError, match="lower_limit"):
        RiemannStrategy(request).execute()


@pytest.mark.parametrize("intervals", [0, -3])
def test_intervals_no_positivos_lanzan_value_error(intervals: int) -> None:
    request = IntegralRequest(
        expression="x**2", method="riemann_left", lower_limit=0, upper_limit=1, intervals=intervals
    )

    with pytest.raises(ValueError, match="intervals"):
        RiemannStrategy(request).execute()


def test_intervals_por_encima_del_tope_lanza_value_error() -> None:
    request = IntegralRequest(
        expression="x**2", method="riemann_left", lower_limit=0, upper_limit=1, intervals=10_001
    )

    with pytest.raises(ValueError, match="no puede superar"):
        RiemannStrategy(request).execute()


def test_simpson_con_intervalos_impares_lanza_value_error() -> None:
    request = IntegralRequest(expression="x**2", method="simpson_13", lower_limit=0, upper_limit=1, intervals=5)

    with pytest.raises(ValueError, match="par"):
        SimpsonStrategy(request).execute()


def test_result_latex_para_resultado_simbolico_y_numerico() -> None:
    simbolico = SolverContext(IntegralRequest(expression="x**2", method="indefinida")).solve()
    numerico = SolverContext(
        IntegralRequest(expression="x**2", method="riemann_mid", lower_limit=0, upper_limit=1, intervals=100)
    ).solve()

    assert simbolico.result_latex == r"\frac{x^{3}}{3} + C"
    assert numerico.result_latex == numerico.result


def test_metodo_no_soportado_lanza_value_error() -> None:
    request = IntegralRequest(expression="x**2", method="monte_carlo", lower_limit=0, upper_limit=1)

    with pytest.raises(ValueError, match="no soportado"):
        SolverContext(request).solve()


def test_expresion_con_otra_variable_lanza_value_error() -> None:
    request = IntegralRequest(expression="a*x**2", method="indefinida")

    with pytest.raises(ValueError, match="símbolos no válidos"):
        IndefinidaStrategy(request).execute()

import pytest
from pydantic import ValidationError

from app.api.schemas import IntegralRequest
from app.services.strategies.numerical.gauss_legendre import GaussLegendreStrategy
from app.services.strategies.numerical.riemann import RiemannStrategy
from app.services.strategies.numerical.simpson import SimpsonStrategy
from app.services.strategies.numerical.simpson38 import Simpson38Strategy
from app.services.strategies.numerical.trapezoid import TrapezoidStrategy


def _request(method: str, expression: str = "x**2", intervals: int = 100, lower: float = 0, upper: float = 1):
    return IntegralRequest(
        expression=expression, method=method, lower_limit=lower, upper_limit=upper, intervals=intervals
    )


@pytest.mark.parametrize("method", ["riemann_left", "riemann_right"])
def test_riemann_x2_se_aproxima_a_un_tercio(method: str) -> None:
    response = RiemannStrategy(_request(method)).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-2)
    assert len(response.graph_data["shapes"]["x"]) > 0


def test_riemann_mid_x2_n100_se_aproxima_a_un_tercio() -> None:
    response = RiemannStrategy(_request("riemann_mid")).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-4)


def test_trapecio_x2_se_aproxima_a_un_tercio() -> None:
    response = TrapezoidStrategy(_request("trapecio")).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-4)


def test_simpson_13_es_exacto_para_polinomios_cubicos() -> None:
    response = SimpsonStrategy(_request("simpson_13", intervals=10)).execute()

    assert float(response.result) == pytest.approx(1 / 3, abs=1e-9)


def test_simpson_38_es_exacto_para_cubicas() -> None:
    response = Simpson38Strategy(_request("simpson_38", expression="x**3", intervals=3)).execute()

    assert float(response.result) == pytest.approx(1 / 4, abs=1e-12)


def test_simpson_38_con_intervalos_no_multiplos_de_tres_lanza_value_error() -> None:
    with pytest.raises(ValueError, match="múltiplo de 3"):
        Simpson38Strategy(_request("simpson_38", intervals=4)).execute()


def test_simpson_con_intervalos_impares_lanza_value_error() -> None:
    with pytest.raises(ValueError, match="par"):
        SimpsonStrategy(_request("simpson_13", intervals=5)).execute()


def test_gauss_legendre_es_exacto_hasta_grado_cinco() -> None:
    response = GaussLegendreStrategy(_request("gauss_legendre", expression="x**5", intervals=1)).execute()

    assert float(response.result) == pytest.approx(1 / 6, abs=1e-9)


def test_gauss_legendre_compuesta_aproxima_exponencial() -> None:
    response = GaussLegendreStrategy(_request("gauss_legendre", expression="exp(x)", intervals=10)).execute()

    assert float(response.result) == pytest.approx(2.718281828 - 1, abs=1e-8)
    assert response.graph_data["shapes"] == {"x": [], "y": []}


def test_gauss_legendre_con_funcion_especial_se_evalua() -> None:
    response = GaussLegendreStrategy(_request("gauss_legendre", expression="exp(-x**2)", intervals=10)).execute()

    assert float(response.result) == pytest.approx(0.7468241328, abs=1e-8)


def test_muestras_del_paso_se_limitan_a_cinco() -> None:
    response = RiemannStrategy(_request("riemann_mid")).execute()

    assert response.steps[1].latex_expression.endswith(r"\ldots")


def test_notacion_cientifica_se_escribe_como_potencia_de_diez() -> None:
    response = RiemannStrategy(_request("riemann_mid")).execute()

    assert "e-" not in response.steps[1].latex_expression
    assert r"\cdot 10^{-5}" in response.steps[1].latex_expression


def test_result_latex_numerico_coincide_con_el_texto() -> None:
    response = RiemannStrategy(_request("riemann_mid")).execute()

    assert response.result_latex == response.result


def test_sin_limites_lanza_value_error() -> None:
    request = IntegralRequest(expression="x**2", method="riemann_left", intervals=10)

    with pytest.raises(ValueError, match="lower_limit"):
        RiemannStrategy(request).execute()


@pytest.mark.parametrize("intervals", [0, -3])
def test_intervals_no_positivos_lanzan_value_error(intervals: int) -> None:
    with pytest.raises(ValueError, match="intervals"):
        RiemannStrategy(_request("riemann_left", intervals=intervals)).execute()


def test_intervals_por_encima_del_tope_se_rechaza_en_el_esquema() -> None:
    with pytest.raises(ValidationError):
        _request("riemann_left", intervals=10_001)


def test_la_estrategia_tambien_valida_el_tope_si_se_usa_sin_esquema() -> None:
    request = IntegralRequest.model_construct(
        expression="x**2", method="riemann_left", lower_limit=0.0, upper_limit=1.0, intervals=10_001,
        variable="x",
    )

    with pytest.raises(ValueError, match="no puede superar"):
        RiemannStrategy(request).execute()


def test_integrando_singular_en_el_intervalo_se_rechaza() -> None:
    # Sin esta comprobación, la suma de punto medio da ≈ 0: un resultado incorrecto sin aviso
    with pytest.raises(ValueError, match="singular"):
        RiemannStrategy(_request("riemann_mid", expression="1/x", lower=-1, upper=1, intervals=10)).execute()


def test_singularidad_en_el_borde_produce_error_de_no_finito() -> None:
    with pytest.raises(ValueError, match="no es finita"):
        RiemannStrategy(_request("riemann_left", expression="1/sqrt(x)", intervals=10)).execute()

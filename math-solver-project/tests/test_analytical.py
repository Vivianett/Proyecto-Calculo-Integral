import pytest

from app.api.schemas import IntegralRequest
from app.services.solver_context import SolverContext
from app.services.strategies.analytical.by_parts import ByPartsStrategy
from app.services.strategies.analytical.definida import DefinidaStrategy
from app.services.strategies.analytical.indefinida import IndefinidaStrategy
from app.services.strategies.analytical.substitution import SubstitutionStrategy


def test_indefinida_x2_devuelve_x3_sobre_3_mas_c() -> None:
    response = IndefinidaStrategy(IntegralRequest(expression="x**2", method="indefinida")).execute()

    assert response.result == "x**3/3 + C"
    assert response.result_latex == r"\frac{x^{3}}{3} + C"
    assert len(response.steps) == 3
    assert "antiderivative" in response.graph_data


def test_definida_x2_en_0_1_vale_un_tercio() -> None:
    request = IntegralRequest(expression="x**2", method="definida", lower_limit=0, upper_limit=1)

    response = DefinidaStrategy(request).execute()

    assert response.result == "1/3"
    assert response.result_latex == r"\frac{1}{3}"


def test_definida_impropia_convergente_se_resuelve() -> None:
    request = IntegralRequest(expression="1/sqrt(x)", method="definida", lower_limit=0, upper_limit=1)

    assert DefinidaStrategy(request).execute().result == "2"


def test_definida_con_singularidad_interior_lanza_value_error() -> None:
    request = IntegralRequest(expression="1/x**2", method="definida", lower_limit=-1, upper_limit=1)

    with pytest.raises(ValueError, match="divergente"):
        DefinidaStrategy(request).execute()


def test_definida_con_singularidad_removible_se_resuelve() -> None:
    # sin(x)/x no es singular en 0: su límite existe, así que la integral es finita (2·Si(1))
    request = IntegralRequest(expression="sin(x)/x", method="definida", lower_limit=-1, upper_limit=1)

    response = DefinidaStrategy(request).execute()

    assert response.result == "2*Si(1)"


def test_by_parts_x_exp_x() -> None:
    response = ByPartsStrategy(IntegralRequest(expression="x*exp(x)", method="by_parts")).execute()

    assert response.result == "x*exp(x) - exp(x) + C"
    assert response.method_used == "by_parts"
    assert len(response.steps) == 4


def test_by_parts_log_x_usa_u_logaritmo() -> None:
    response = ByPartsStrategy(IntegralRequest(expression="log(x)", method="by_parts")).execute()

    assert response.result == "x*log(x) - x + C"


def test_by_parts_con_limites_lanza_value_error() -> None:
    request = IntegralRequest(expression="x*exp(x)", method="by_parts", lower_limit=0, upper_limit=1)

    with pytest.raises(ValueError, match="definida"):
        ByPartsStrategy(request).execute()


def test_by_parts_sin_forma_cerrada_lanza_value_error() -> None:
    with pytest.raises(ValueError, match="partición"):
        ByPartsStrategy(IntegralRequest(expression="x**x", method="by_parts")).execute()


def test_funcion_especial_en_primitiva_se_grafica() -> None:
    response = IndefinidaStrategy(IntegralRequest(expression="exp(x**2)", method="indefinida")).execute()

    assert "erfi" in response.result
    assert None not in response.graph_data["curve"]["y"]


def test_substitution_2x_cos_x2() -> None:
    response = SubstitutionStrategy(IntegralRequest(expression="2*x*cos(x**2)", method="substitution")).execute()

    assert response.result == "sin(x**2) + C"
    assert response.steps[0].latex_expression == r"u = x^{2}"


def test_substitution_sin_por_cos() -> None:
    response = SubstitutionStrategy(IntegralRequest(expression="sin(x)*cos(x)", method="substitution")).execute()

    assert response.result == "-cos(x)**2/2 + C"


def test_substitution_sin_forma_adecuada_lanza_value_error() -> None:
    with pytest.raises(ValueError, match="sustitución"):
        SubstitutionStrategy(IntegralRequest(expression="x**2", method="substitution")).execute()


def test_auto_con_limites_usa_definida() -> None:
    response = SolverContext(IntegralRequest(expression="x**2", lower_limit=0, upper_limit=1)).solve()

    assert response.method_used == "definida"
    assert response.result == "1/3"


def test_auto_sin_limites_usa_indefinida() -> None:
    response = SolverContext(IntegralRequest(expression="2*x")).solve()

    assert response.method_used == "indefinida"
    assert response.result == "x**2 + C"


def test_metodo_no_soportado_lanza_value_error() -> None:
    with pytest.raises(ValueError, match="no soportado"):
        SolverContext(IntegralRequest(expression="x**2", method="monte_carlo", lower_limit=0, upper_limit=1)).solve()


@pytest.mark.parametrize("method", ["indefinida", "by_parts", "substitution"])
def test_expresion_con_otra_variable_lanza_value_error(method: str) -> None:
    with pytest.raises(ValueError, match="no permitido"):
        SolverContext(IntegralRequest(expression="a*x**2", method=method)).solve()

import pytest

from app.api.schemas import IntegralRequest
from app.services.worker_pool import SolverPool


@pytest.fixture(scope="module")
def pool() -> SolverPool:
    solver_pool = SolverPool(size=1, timeout=30)
    solver_pool.start()
    yield solver_pool
    solver_pool.close()


def test_pool_resuelve_en_un_proceso_aparte(pool: SolverPool) -> None:
    response = pool.solve(IntegralRequest(expression="x**2", method="definida", lower_limit=0, upper_limit=1))

    assert response.result == "1/3"


def test_pool_propaga_errores_de_dominio_como_value_error(pool: SolverPool) -> None:
    with pytest.raises(ValueError, match="singular"):
        pool.solve(IntegralRequest(expression="1/x", method="riemann_mid", lower_limit=-1, upper_limit=1, intervals=10))


def test_pool_sigue_disponible_tras_un_error(pool: SolverPool) -> None:
    with pytest.raises(ValueError):
        pool.solve(IntegralRequest(expression="x**2", method="monte_carlo"))

    assert pool.solve(IntegralRequest(expression="x", method="indefinida")).result == "x**2/2 + C"

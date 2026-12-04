from typing import Iterator

import pytest

pytest.importorskip("httpx", reason="los tests de API necesitan httpx (requirements-dev.txt)")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.services.worker_pool import SolverPool  # noqa: E402


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def test_metodos_expone_el_catalogo_completo(client: TestClient) -> None:
    response = client.get("/methods")

    assert response.status_code == 200
    keys = {item["key"] for item in response.json()}
    assert keys == {
        "auto", "indefinida", "definida", "by_parts", "substitution", "riemann_left", "riemann_right",
        "riemann_mid", "trapecio", "simpson_13", "simpson_38", "gauss_legendre",
    }
    assert all("strategy" not in item for item in response.json())


def test_solve_indefinida(client: TestClient) -> None:
    response = client.post("/solve", json={"expression": "x**2", "method": "indefinida"})

    assert response.status_code == 200
    body = response.json()
    assert body["result"] == "x**3/3 + C"
    assert body["result_latex"] == r"\frac{x^{3}}{3} + C"
    assert "antiderivative" in body["graph_data"]


def test_solve_definida_con_limites(client: TestClient) -> None:
    response = client.post(
        "/solve", json={"expression": "x**2", "method": "definida", "lower_limit": 0, "upper_limit": 1}
    )

    assert response.status_code == 200
    assert response.json()["result"] == "1/3"


def test_solve_numerico_devuelve_poligonos_compactos(client: TestClient) -> None:
    response = client.post(
        "/solve",
        json={"expression": "x**2", "method": "riemann_mid", "lower_limit": 0, "upper_limit": 1, "intervals": 100},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["graph_data"]["shapes"]["x"].count(None) == 99


@pytest.mark.parametrize(
    "payload",
    [
        {"expression": "x**2", "method": "riemann_left", "lower_limit": 0, "upper_limit": 1, "intervals": 0},
        {"expression": "x**2", "method": "riemann_left", "lower_limit": 0, "upper_limit": 1, "intervals": 10_001},
        {"expression": "x" * 301, "method": "indefinida"},
        {"expression": "x**2", "variable": "1x", "method": "indefinida"},
    ],
)
def test_entradas_con_formato_invalido_responden_422(client: TestClient, payload: dict) -> None:
    assert client.post("/solve", json=payload).status_code == 422


def test_limite_nan_responde_422(client: TestClient) -> None:
    response = client.post(
        "/solve",
        content='{"expression": "x**2", "method": "definida", "lower_limit": NaN, "upper_limit": 1}',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("payload", "fragment"),
    [
        ({"expression": "__import__('os').getcwd()", "method": "indefinida"}, "no permitida"),
        ({"expression": "1/0", "method": "indefinida"}, "división por cero"),
        ({"expression": "x**2", "method": "nope"}, "no soportado"),
        ({"expression": "x**2", "method": "definida"}, "lower_limit"),
    ],
)
def test_errores_de_dominio_responden_400_con_mensaje(client: TestClient, payload: dict, fragment: str) -> None:
    response = client.post("/solve", json=payload)

    assert response.status_code == 400
    assert fragment in response.json()["detail"]


def test_el_servidor_sigue_respondiendo_tras_una_entrada_maliciosa(client: TestClient) -> None:
    client.post("/solve", json={"expression": "__import__('os').system('echo hola')", "method": "indefinida"})

    response = client.post("/solve", json={"expression": "x", "method": "indefinida"})

    assert response.status_code == 200


def test_tiempo_agotado_responde_504(client: TestClient) -> None:
    original = app.state.solver_pool
    slow_pool = SolverPool(size=1, timeout=2)
    slow_pool.start()
    app.state.solver_pool = slow_pool
    try:
        response = client.post(
            "/solve",
            json={"expression": "sin(x)**7*cos(x)**5/(1+x**2)", "method": "indefinida"},
        )
    finally:
        app.state.solver_pool = original
        slow_pool.close()

    assert response.status_code == 504
    assert "tiempo límite" in response.json()["detail"]


def test_la_raiz_sirve_la_tabla_de_contenido(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert 'href="/calculadora.html"' in response.text
    assert 'href="/notas.html"' in response.text


def test_la_calculadora_sigue_disponible(client: TestClient) -> None:
    response = client.get("/calculadora.html")

    assert response.status_code == 200
    assert "Calculadora de Integrales" in response.text


def test_preview_devuelve_latex_de_la_funcion(client: TestClient) -> None:
    response = client.post("/preview", json={"expression": "∫ x**2 dx"})

    assert response.status_code == 200
    assert response.json() == {"latex": r"x^{2}"}


@pytest.mark.parametrize(("payload", "fragment"), [({"expression": "y**2"}, "no permitido"), ({"expression": "1/0"}, "división por cero")])
def test_preview_rechaza_expresiones_no_validas(client: TestClient, payload: dict, fragment: str) -> None:
    response = client.post("/preview", json=payload)

    assert response.status_code == 400
    assert fragment in response.json()["detail"]

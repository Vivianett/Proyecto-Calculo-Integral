"""Punto de entrada de la API y de la interfaz web de la calculadora de integrales."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.endpoints import router
from app.api.errors import register_error_handlers
from app.config import SOLVER_TIMEOUT_SECONDS, SOLVER_WORKERS
from app.logging_setup import configure_logging
from app.services.worker_pool import SolverPool

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Arranca el pool de cálculo al iniciar la aplicación y lo cierra al terminar."""
    pool = SolverPool(size=SOLVER_WORKERS, timeout=SOLVER_TIMEOUT_SECONDS)
    pool.start()
    app.state.solver_pool = pool
    try:
        yield
    finally:
        pool.close()


app = FastAPI(title="Math Solver API", version="0.2.0", lifespan=lifespan)
app.include_router(router)
register_error_handlers(app)
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

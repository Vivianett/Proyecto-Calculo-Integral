"""Endpoints HTTP de la API."""

from fastapi import APIRouter, HTTPException

from app.api.schemas import IntegralRequest, IntegralResponse
from app.services.solver_context import SolverContext

router = APIRouter()


@router.post("/solve", response_model=IntegralResponse)
def solve_integral(request: IntegralRequest) -> IntegralResponse:
    """Resuelve una integral con el método indicado."""
    try:
        return SolverContext(request).solve()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

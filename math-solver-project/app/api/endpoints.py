"""Endpoints HTTP de la API."""

from typing import List

import sympy as sp
from fastapi import APIRouter, HTTPException, Request

from app.api.schemas import IntegralRequest, IntegralResponse, MethodInfo, PreviewRequest, PreviewResponse
from app.services.methods import public_catalog
from app.services.parser import parse_expression
from app.services.worker_pool import SolverPool, SolverTimeout

router = APIRouter()


@router.get("/methods", response_model=List[MethodInfo])
def list_methods() -> List[MethodInfo]:
    """Métodos disponibles y sus requisitos de límites e intervalos."""
    return [
        MethodInfo(
            key=spec.key,
            label=spec.label,
            group=spec.group,
            description=spec.description,
            limits=spec.limits,
            intervals=spec.intervals,
            interval_hint=spec.interval_hint,
        )
        for spec in public_catalog()
    ]


@router.post("/preview", response_model=PreviewResponse)
def preview_expression(request: PreviewRequest) -> PreviewResponse:
    """Muestra en LaTeX la función tal como la interpreta el parser, sin calcular la integral."""
    try:
        expr = parse_expression(request.expression, request.variable)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PreviewResponse(latex=sp.latex(expr))


@router.post("/solve", response_model=IntegralResponse)
def solve_integral(request: IntegralRequest, http_request: Request) -> IntegralResponse:
    """Resuelve una integral con el método indicado, en un proceso con tiempo límite."""
    pool: SolverPool = http_request.app.state.solver_pool
    try:
        return pool.solve(request)
    except SolverTimeout as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail="Error interno al resolver la integral.") from exc

"""Punto de entrada de la API de la calculadora de integrales."""

from fastapi import FastAPI

from app.api.endpoints import router

app = FastAPI(title="Math Solver API", version="0.1.0")
app.include_router(router)

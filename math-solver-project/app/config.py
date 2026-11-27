"""Configuración central: límites de entrada y parámetros del pool de cálculo."""

import os

MAX_INTERVALS = 10_000
MAX_EXPRESSION_LENGTH = 300
MAX_POWER_EXPONENT = 100
MAX_SAMPLES_SHOWN = 5

SOLVER_TIMEOUT_SECONDS = float(os.environ.get("SOLVER_TIMEOUT", "10"))
SOLVER_WORKERS = int(os.environ.get("SOLVER_WORKERS", "2"))
# Un proceso se reemplaza tras este número de cálculos para liberar memoria de SymPy
WORKER_MAX_REQUESTS = 200

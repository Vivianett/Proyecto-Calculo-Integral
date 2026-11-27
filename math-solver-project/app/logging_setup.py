"""Configuración de logging compartida por el servidor y por los procesos de cálculo."""

import logging

_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging() -> None:
    """Configura el logging raíz una sola vez; es seguro llamarla varias veces."""
    logging.basicConfig(level=logging.INFO, format=_FORMAT)

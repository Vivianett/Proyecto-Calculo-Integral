"""Pool de procesos con tiempo límite: cada cálculo corre aparte y se detiene si tarda demasiado.

Los hilos de Python no se pueden cancelar, así que un cálculo lento de SymPy bloquearía un hilo
del servidor. Aquí el proceso entero se termina y se sustituye por uno nuevo.
"""

import logging
import multiprocessing as mp
import queue
import threading
from multiprocessing.connection import Connection
from typing import Any, List, Optional

from app.api.schemas import IntegralRequest, IntegralResponse
from app.config import WORKER_MAX_REQUESTS

logger = logging.getLogger(__name__)

# "spawn" funciona igual en Windows, macOS y Linux; cada proceso importa SymPy una sola vez
_CONTEXT = mp.get_context("spawn")
_READY_TIMEOUT_SECONDS = 60.0


class SolverTimeout(Exception):
    """El cálculo superó el tiempo límite."""


def _worker_main(conn: Connection) -> None:
    """Bucle del proceso hijo: recibe peticiones y devuelve resultados o errores."""
    from app.logging_setup import configure_logging
    from app.services.solver_context import solve_request

    configure_logging()
    conn.send(("ready", None))
    while True:
        try:
            message = conn.recv()
        except EOFError:
            break
        try:
            response = solve_request(IntegralRequest(**message))
            conn.send(("ok", response.model_dump()))
        except ValueError as exc:
            conn.send(("error", str(exc)))
        except Exception as exc:  # noqa: BLE001 - cualquier fallo interno debe volver al padre
            logger.exception("Fallo interno al resolver la integral")
            conn.send(("internal", f"{type(exc).__name__}: {exc}"))


class _Worker:
    """Proceso hijo con su canal de comunicación."""

    def __init__(self) -> None:
        self.conn, child_conn = _CONTEXT.Pipe()
        self.process = _CONTEXT.Process(target=_worker_main, args=(child_conn,), daemon=True)
        self.process.start()
        child_conn.close()
        self.served = 0

    def wait_ready(self) -> None:
        if not self.conn.poll(_READY_TIMEOUT_SECONDS):
            raise RuntimeError("El proceso de cálculo no se inició a tiempo")
        self.conn.recv()

    def stop(self) -> None:
        self.process.terminate()
        self.process.join(timeout=2)
        self.conn.close()


class SolverPool:
    """Reparte los cálculos entre procesos y aplica el tiempo límite."""

    def __init__(self, size: int, timeout: float) -> None:
        self._size = size
        self._timeout = timeout
        self._idle: "queue.Queue[_Worker]" = queue.Queue()
        self._workers: List[_Worker] = []

    def start(self) -> None:
        """Lanza los procesos y espera a que estén listos."""
        for _ in range(self._size):
            worker = self._new_worker()
            self._workers.append(worker)
            self._idle.put(worker)

    def close(self) -> None:
        for worker in self._workers:
            worker.stop()
        self._workers.clear()

    def solve(self, request: IntegralRequest) -> IntegralResponse:
        """Resuelve la petición en un proceso libre; lanza ValueError, SolverTimeout o RuntimeError."""
        worker = self._idle.get()
        replace = False
        status: Optional[str] = None
        payload: Any = None
        try:
            worker.conn.send(request.model_dump())
            if not worker.conn.poll(self._timeout):
                replace = True
                logger.warning("Cálculo cancelado tras %.1f s: %s", self._timeout, request.expression)
                raise SolverTimeout(
                    f"El cálculo superó el tiempo límite de {self._timeout:g} s. "
                    "Prueba con una función más simple o con menos intervalos."
                )
            status, payload = worker.conn.recv()
            worker.served += 1
            replace = worker.served >= WORKER_MAX_REQUESTS
        except (EOFError, OSError) as exc:
            replace = True
            raise RuntimeError("El proceso de cálculo se cerró inesperadamente") from exc
        finally:
            if replace:
                worker.stop()
                # El reemplazo tarda ~1 s en importar SymPy; se hace en segundo plano para no retrasar la respuesta
                threading.Thread(target=self._replace_idle, daemon=True).start()
            else:
                self._idle.put(worker)

        if status == "ok":
            return IntegralResponse(**payload)
        if status == "error":
            raise ValueError(payload)
        raise RuntimeError(payload)

    def _new_worker(self) -> _Worker:
        worker = _Worker()
        worker.wait_ready()
        return worker

    def _replace_idle(self) -> None:
        self._idle.put(self._new_worker())

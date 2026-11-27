"""Arranca la calculadora de integrales y abre la interfaz en el navegador."""

import threading
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT = 8000


def main() -> None:
    """Abre el navegador con un pequeño retraso y luego inicia el servidor."""
    threading.Timer(1.5, webbrowser.open, args=[f"http://{HOST}:{PORT}"]).start()
    uvicorn.run("app.main:app", host=HOST, port=PORT)


if __name__ == "__main__":
    main()

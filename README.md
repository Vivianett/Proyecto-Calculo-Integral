# Proyecto Cálculo Integral

Calculadora de integrales tipo Photomath: backend en FastAPI que resuelve integrales analíticas y numéricas, con pasos didácticos en LaTeX y datos de gráfica.

El código está en [`math-solver-project/`](math-solver-project/). Su README explica la instalación, los métodos disponibles y ejemplos de `POST /solve`.

```bash
cd math-solver-project
pip install -r requirements.txt
pytest
uvicorn app.main:app --reload
```

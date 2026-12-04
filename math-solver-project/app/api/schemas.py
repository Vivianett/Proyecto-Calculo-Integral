from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.config import MAX_EXPRESSION_LENGTH, MAX_INTERVALS


class IntegralRequest(BaseModel):
    """Petición para resolver una integral."""

    expression: str = Field(min_length=1, max_length=MAX_EXPRESSION_LENGTH)
    variable: str = Field(default="x", pattern=r"^[A-Za-z][A-Za-z0-9_]{0,9}$")
    method: str = Field(default="auto", max_length=32)
    lower_limit: Optional[float] = Field(default=None, allow_inf_nan=False)
    upper_limit: Optional[float] = Field(default=None, allow_inf_nan=False)
    intervals: Optional[int] = Field(default=10, ge=1, le=MAX_INTERVALS)


class PreviewRequest(BaseModel):
    """Petición para mostrar en LaTeX cómo se interpreta la función escrita."""

    expression: str = Field(min_length=1, max_length=MAX_EXPRESSION_LENGTH)
    variable: str = Field(default="x", pattern=r"^[A-Za-z][A-Za-z0-9_]{0,9}$")


class PreviewResponse(BaseModel):
    """Función interpretada en formato LaTeX."""

    latex: str


class Step(BaseModel):
    """Paso didáctico de la resolución."""

    title: str
    description: str
    latex_expression: str = ""


class IntegralResponse(BaseModel):
    """Resultado de la integral con pasos y datos de gráfica."""

    method_used: str
    result: str
    result_latex: str = ""
    steps: List[Step]
    graph_data: Dict[str, Any]


class MethodInfo(BaseModel):
    """Descripción de un método para construir la interfaz."""

    key: str
    label: str
    group: str
    description: str
    limits: str
    intervals: bool
    interval_hint: str = ""

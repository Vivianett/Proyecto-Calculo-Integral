from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class IntegralRequest(BaseModel):
    """Petición para resolver una integral."""

    expression: str
    variable: str = "x"
    method: str = "auto"
    # "indefinida" | "definida" | "riemann_left" | "riemann_right" |
    # "riemann_mid" | "trapecio" | "simpson_13" | "by_parts" | "auto"
    lower_limit: Optional[float] = None
    upper_limit: Optional[float] = None
    intervals: Optional[int] = 10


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

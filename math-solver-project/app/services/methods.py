"""Catálogo de métodos: fuente única para el orquestador, la API (/methods) y la interfaz."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Type

from app.services.strategies.analytical.by_parts import ByPartsStrategy
from app.services.strategies.analytical.definida import DefinidaStrategy
from app.services.strategies.analytical.indefinida import IndefinidaStrategy
from app.services.strategies.analytical.substitution import SubstitutionStrategy
from app.services.strategies.base import BaseStrategy
from app.services.strategies.numerical.gauss_legendre import GaussLegendreStrategy
from app.services.strategies.numerical.riemann import RiemannStrategy
from app.services.strategies.numerical.simpson import SimpsonStrategy
from app.services.strategies.numerical.simpson38 import Simpson38Strategy
from app.services.strategies.numerical.trapezoid import TrapezoidStrategy


@dataclass(frozen=True)
class MethodSpec:
    """Descripción de un método y la estrategia que lo implementa."""

    key: str
    label: str
    group: str
    description: str
    # "none": no usa límites; "optional": los acepta; "required": los exige
    limits: str
    intervals: bool
    interval_hint: str = ""
    strategy: Optional[Type[BaseStrategy]] = None


# Nuevos métodos se añaden aquí sin tocar las estrategias existentes
METHODS: Dict[str, MethodSpec] = {
    spec.key: spec
    for spec in (
        MethodSpec("auto", "Automático", "General",
                   "Usa la definida si hay límites y la indefinida si no los hay.", "optional", False),
        MethodSpec("indefinida", "Indefinida", "Analítico",
                   "Antiderivada F(x) + C calculada con SymPy.", "none", False, strategy=IndefinidaStrategy),
        MethodSpec("definida", "Definida (TFC)", "Analítico",
                   "Regla de Barrow: F(b) − F(a).", "required", False, strategy=DefinidaStrategy),
        MethodSpec("by_parts", "Por partes", "Analítico",
                   "∫u dv = uv − ∫v du, con u elegido por la regla LIATE.", "none", False,
                   strategy=ByPartsStrategy),
        MethodSpec("substitution", "Sustitución", "Analítico",
                   "Cambio de variable u(x) detectado dentro del integrando.", "none", False,
                   strategy=SubstitutionStrategy),
        MethodSpec("riemann_left", "Riemann izquierda", "Numérico", "Suma de rectángulos.", "required", True,
                   "Rectángulos con altura en el extremo izquierdo de cada subintervalo.",
                   strategy=RiemannStrategy),
        MethodSpec("riemann_right", "Riemann derecha", "Numérico", "Suma de rectángulos.", "required", True,
                   "Rectángulos con altura en el extremo derecho de cada subintervalo.",
                   strategy=RiemannStrategy),
        MethodSpec("riemann_mid", "Riemann punto medio", "Numérico", "Suma de rectángulos.", "required", True,
                   "Rectángulos con altura en el punto medio de cada subintervalo.", strategy=RiemannStrategy),
        MethodSpec("trapecio", "Trapecio", "Numérico", "Regla del trapecio compuesta.", "required", True,
                   "Trapecios que unen los puntos de la partición.", strategy=TrapezoidStrategy),
        MethodSpec("simpson_13", "Simpson 1/3", "Numérico", "Regla de Simpson 1/3 compuesta.", "required", True,
                   "n debe ser par.", strategy=SimpsonStrategy),
        MethodSpec("simpson_38", "Simpson 3/8", "Numérico", "Regla de Simpson 3/8 compuesta.", "required", True,
                   "n debe ser múltiplo de 3.", strategy=Simpson38Strategy),
        MethodSpec("gauss_legendre", "Gauss-Legendre", "Numérico",
                   "Cuadratura de Gauss-Legendre compuesta con 3 nodos por panel.", "required", True,
                   "Paneles de 3 nodos de Gauss-Legendre; n es el número de paneles.",
                   strategy=GaussLegendreStrategy),
    )
}


def find_method(key: str, has_limits: bool) -> MethodSpec:
    """Devuelve el método pedido; `auto` se resuelve según haya límites o no."""
    normalized = key.strip().lower()
    if normalized == "auto":
        normalized = "definida" if has_limits else "indefinida"
    spec = METHODS.get(normalized)
    if spec is None or spec.strategy is None:
        options = ", ".join(sorted(k for k, s in METHODS.items() if s.strategy is not None))
        raise ValueError(f"Método no soportado: '{key}'. Opciones: {options}")
    return spec


def public_catalog() -> List[MethodSpec]:
    """Métodos visibles para la interfaz, sin la clase de estrategia."""
    return list(METHODS.values())

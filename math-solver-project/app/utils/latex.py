"""Formato de números para LaTeX."""


def latex_number(value: float, digits: int) -> str:
    """Formatea un número con `digits` cifras significativas; la notación científica usa potencias de 10."""
    text = f"{value:.{digits}g}"
    if "e" not in text:
        return text
    mantissa, exponent = text.split("e")
    return rf"{mantissa} \cdot 10^{{{int(exponent)}}}"

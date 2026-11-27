// Ejemplos de la barra lateral. Son contenido de la interfaz, no datos del backend.

export const EXAMPLES = [
  { label: "∫ x² dx", expression: "x**2", method: "indefinida" },
  { label: "∫ x·eˣ dx", expression: "x*exp(x)", method: "by_parts" },
  { label: "∫ 2x·cos(x²) dx", expression: "2*x*cos(x**2)", method: "substitution" },
  { label: "∫₀¹ x² dx", expression: "x**2", method: "definida", lower: 0, upper: 1 },
  { label: "∫₀¹ 1/√x dx", expression: "1/sqrt(x)", method: "definida", lower: 0, upper: 1 },
  { label: "Riemann medio, n = 100", expression: "x**2", method: "riemann_mid", lower: 0, upper: 1, intervals: 100 },
  { label: "Simpson 1/3, n = 10", expression: "x**2", method: "simpson_13", lower: 0, upper: 1, intervals: 10 },
  { label: "Simpson 3/8, n = 6", expression: "x**3", method: "simpson_38", lower: 0, upper: 1, intervals: 6 },
  { label: "Gauss-Legendre eˣ", expression: "exp(x)", method: "gauss_legendre", lower: 0, upper: 1, intervals: 10 },
  { label: "Trapecio sin(x) en [0, π]", expression: "sin(x)", method: "trapecio", lower: 0, upper: 3.141592653589793, intervals: 20 },
];

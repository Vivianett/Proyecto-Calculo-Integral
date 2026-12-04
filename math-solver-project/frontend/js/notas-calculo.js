// Cálculo de la nota del semestre: escala de 0 a 100, se aprueba con 60 y los cortes pesan 30 %, 30 % y 40 %.
// Funciones puras: no tocan el DOM, así se pueden probar por separado.

export const NOTA_MINIMA = 60;
export const PESOS_CORTES = [30, 30, 40];

export function redondear(valor) {
  return Math.round(valor * 100) / 100;
}

export function esNota(valor) {
  return typeof valor === "number" && Number.isFinite(valor) && valor >= 0 && valor <= 100;
}

// Corte con la nota definitiva ya conocida
export function corteDirecto(nota) {
  if (nota === null) return { ok: false, error: "Ingresa la nota definitiva del corte." };
  if (!esNota(nota)) return { ok: false, error: "La nota debe estar entre 0 y 100." };
  return { ok: true, nota: redondear(nota) };
}

// Corte calculado con sus evaluaciones: [{ nombre, nota, porcentaje }]. Los porcentajes deben sumar 100.
export function corteDetallado(evaluaciones) {
  if (evaluaciones.length === 0) return { ok: false, error: "Agrega al menos una evaluación." };
  if (!evaluaciones.every((e) => esNota(e.nota))) {
    return { ok: false, error: "Ingresa la nota de cada evaluación (entre 0 y 100)." };
  }
  if (!evaluaciones.every((e) => e.porcentaje >= 0 && e.porcentaje <= 100)) {
    return { ok: false, error: "Cada porcentaje debe estar entre 0 y 100." };
  }

  const suma = sumaPorcentajes(evaluaciones);
  if (!sumaCompleta(suma)) {
    return { ok: false, error: `Los porcentajes suman ${redondear(suma)} %; deben sumar 100 %.` };
  }

  const nota = evaluaciones.reduce((total, e) => total + e.nota * e.porcentaje, 0) / 100;
  return { ok: true, nota: redondear(nota) };
}

export function sumaPorcentajes(evaluaciones) {
  return evaluaciones.reduce((total, e) => total + e.porcentaje, 0);
}

// Compara en centésimas para evitar errores de coma flotante (33.3 + 33.3 + 33.4 = 100)
export function sumaCompleta(suma) {
  return Math.round(suma * 100) === 10000;
}

// Nota del semestre a partir de las tres notas de corte (cada una de 0 a 100)
export function notaSemestre(notasCortes) {
  const total = notasCortes.reduce((suma, nota, index) => suma + nota * PESOS_CORTES[index], 0) / 100;
  return redondear(total);
}

export function estadoAprobacion(nota) {
  return nota >= NOTA_MINIMA ? "Aprobado" : "Reprobado";
}

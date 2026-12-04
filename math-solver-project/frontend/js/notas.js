// Interfaz de la calculadora de notas: cada corte puede ser una nota definitiva o un cálculo por evaluaciones.

import {
  NOTA_MINIMA,
  corteDetallado,
  corteDirecto,
  estadoAprobacion,
  notaSemestre,
  sumaCompleta,
  sumaPorcentajes,
  redondear,
} from "./notas-calculo.js";

const PLANTILLA = [
  { nombre: "Parcial", porcentaje: 40 },
  { nombre: "Talleres", porcentaje: 30 },
  { nombre: "Quizzes", porcentaje: 30 },
];

const cortes = [0, 1, 2].map(() => ({
  modo: "directo",
  nota: null,
  evaluaciones: PLANTILLA.map((evaluacion) => ({ ...evaluacion, nota: null })),
}));

const $ = (id) => document.getElementById(id);

const dom = {
  cortes: [...document.querySelectorAll(".corte")],
  semestrePendiente: $("semestre-pendiente"),
  semestreResultado: $("semestre-resultado"),
  semestreNota: $("semestre-nota"),
  semestreEstado: $("semestre-estado"),
  lista: $("nota-lista"),
};

function leerNumero(input) {
  return input.value.trim() === "" ? null : Number(input.value);
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function numberInput(label, placeholder, value, onChange) {
  const input = element("input");
  input.type = "number";
  input.min = "0";
  input.max = "100";
  input.step = "0.01";
  input.placeholder = placeholder;
  input.setAttribute("aria-label", label);
  input.value = value ?? "";
  input.addEventListener("input", () => onChange(leerNumero(input), input));
  return input;
}

function resultadoCorte(corte) {
  return corte.modo === "directo" ? corteDirecto(corte.nota) : corteDetallado(corte.evaluaciones);
}

function corteVacio(corte) {
  return corte.modo === "directo" ? corte.nota === null : corte.evaluaciones.every((e) => e.nota === null);
}

function renderEvaluaciones(index, focusNew = false) {
  const corte = cortes[index];
  const lista = dom.cortes[index].querySelector(".eval-list");
  lista.replaceChildren(
    ...corte.evaluaciones.map((evaluacion, posicion) => {
      const row = element("div", "eval-row");

      const nombre = element("input");
      nombre.type = "text";
      nombre.value = evaluacion.nombre;
      nombre.placeholder = "Evaluación";
      nombre.setAttribute("aria-label", "Nombre de la evaluación");
      nombre.addEventListener("input", () => {
        evaluacion.nombre = nombre.value;
      });

      const nota = numberInput("Nota de la evaluación", "Nota", evaluacion.nota, (valor) => {
        evaluacion.nota = valor;
        actualizar();
      });

      const porcentaje = numberInput("Porcentaje de la evaluación", "%", evaluacion.porcentaje, (valor) => {
        evaluacion.porcentaje = valor ?? 0;
        actualizar();
      });

      const quitar = element("button", "icon-btn", "×");
      quitar.type = "button";
      quitar.title = "Quitar evaluación";
      quitar.setAttribute("aria-label", "Quitar evaluación");
      quitar.addEventListener("click", () => {
        corte.evaluaciones.splice(posicion, 1);
        renderEvaluaciones(index);
        actualizar();
      });

      row.append(nombre, nota, porcentaje, quitar);
      return row;
    })
  );

  if (focusNew) {
    lista.lastElementChild?.querySelector("input[type='number']")?.focus();
  }
}

function actualizarCorte(index) {
  const corte = cortes[index];
  const card = dom.cortes[index];
  const resultado = card.querySelector(".corte-resultado");
  const resultadoCorteActual = resultadoCorte(corte);

  if (corte.modo === "detallado") {
    const suma = sumaPorcentajes(corte.evaluaciones);
    const sumaElemento = card.querySelector(".suma");
    const completa = sumaCompleta(suma);
    sumaElemento.className = `suma ${completa ? "ok" : "bad"}`;
    sumaElemento.querySelector("strong").textContent = `${redondear(suma)} %`;
  }

  resultado.classList.remove("error");
  if (corteVacio(corte)) {
    resultado.textContent = "Pendiente: ingresa la nota para calcular este corte.";
  } else if (resultadoCorteActual.ok) {
    resultado.replaceChildren("Nota del corte: ", element("strong", "", resultadoCorteActual.nota.toFixed(2)));
  } else {
    resultado.classList.add("error");
    resultado.textContent = resultadoCorteActual.error;
  }

  return resultadoCorteActual;
}

function actualizarSemestre(resultados) {
  const completo = resultados.every((r) => r.ok);
  dom.lista.replaceChildren(
    ...resultados.map((r, index) => {
      const item = element("li");
      item.append(
        element("span", "", `Corte ${index + 1}`),
        element("span", "", r.ok ? r.nota.toFixed(2) : "Pendiente")
      );
      return item;
    })
  );

  dom.semestrePendiente.classList.toggle("hidden", completo);
  dom.semestreResultado.classList.toggle("hidden", !completo);
  if (!completo) {
    dom.semestrePendiente.textContent = "Completa los tres cortes para calcular la nota del semestre.";
    return;
  }

  const nota = notaSemestre(resultados.map((r) => r.nota));
  const estado = estadoAprobacion(nota);
  dom.semestreNota.textContent = nota.toFixed(2);
  dom.semestreEstado.textContent = `${estado} · mínimo ${NOTA_MINIMA}`;
  dom.semestreEstado.classList.toggle("bad", estado === "Reprobado");
}

function actualizar() {
  const resultados = cortes.map((_, index) => actualizarCorte(index));
  actualizarSemestre(resultados);
}

function bindCorte(card, index) {
  const corte = cortes[index];
  const modoInputs = card.querySelectorAll(`input[name="modo-${index}"]`);
  const directo = card.querySelector(".corte-directo");
  const detallado = card.querySelector(".corte-detallado");

  modoInputs.forEach((input) => {
    input.addEventListener("change", () => {
      corte.modo = input.value;
      directo.classList.toggle("hidden", corte.modo !== "directo");
      detallado.classList.toggle("hidden", corte.modo !== "detallado");
      actualizar();
    });
  });

  const notaDirecta = card.querySelector(".nota-directa");
  notaDirecta.addEventListener("input", () => {
    corte.nota = leerNumero(notaDirecta);
    actualizar();
  });

  card.querySelector(".add-eval").addEventListener("click", () => {
    corte.evaluaciones.push({ nombre: `Evaluación ${corte.evaluaciones.length + 1}`, nota: null, porcentaje: 0 });
    renderEvaluaciones(index, true);
    actualizar();
  });
}

function init() {
  dom.cortes.forEach((card, index) => {
    bindCorte(card, index);
    renderEvaluaciones(index);
  });
  actualizar();
}

init();

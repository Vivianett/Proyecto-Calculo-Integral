// Punto de entrada de la interfaz: conecta el formulario, la API y el render.

import { fetchMethods, solveIntegral } from "./api.js";
import { EXAMPLES } from "./examples.js";
import { createForm } from "./form.js";
import { renderResult, showError } from "./render.js";

const $ = (id) => document.getElementById(id);

const dom = {
  form: $("solve-form"),
  expression: $("expression"),
  variable: $("variable"),
  method: $("method"),
  methodDescription: $("method-description"),
  limitsRow: $("limits-row"),
  lower: $("lower"),
  upper: $("upper"),
  intervalsRow: $("intervals-row"),
  intervals: $("intervals"),
  intervalsHint: $("intervals-hint"),
  submit: $("submit"),
  examples: $("examples"),
  error: $("error"),
  empty: $("empty"),
  results: $("results"),
  methodBadge: $("method-badge"),
  resultValue: $("result-value"),
  steps: $("steps"),
  plot: $("plot"),
};

let form;

function setLoading(isLoading) {
  dom.submit.disabled = isLoading;
  dom.submit.classList.toggle("loading", isLoading);
  dom.submit.querySelector(".label").textContent = isLoading ? "Calculando" : "Resolver";
}

async function solve() {
  const { payload, error } = form.read();
  if (error) {
    showError(dom, error);
    return;
  }

  setLoading(true);
  let body;
  try {
    body = await solveIntegral(payload);
  } catch (err) {
    showError(dom, err.message);
    return;
  } finally {
    setLoading(false);
  }
  renderResult(dom, body, form.label);
}

function renderExamples() {
  for (const example of EXAMPLES) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = example.label;
    chip.addEventListener("click", () => {
      form.fill(example);
      solve();
    });
    dom.examples.append(chip);
  }
}

function bindEvents() {
  dom.method.addEventListener("change", () => {
    form.adjustIntervals();
    form.describe();
  });
  dom.form.addEventListener("submit", (event) => {
    event.preventDefault();
    solve();
  });
}

async function init() {
  try {
    form = createForm(dom, await fetchMethods());
  } catch (err) {
    showError(dom, err.message);
    dom.submit.disabled = true;
    return;
  }
  form.populate();
  form.describe();
  renderExamples();
  bindEvents();
}

init();

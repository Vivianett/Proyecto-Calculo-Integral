// Punto de entrada de la interfaz: conecta el formulario, la API y el render.

import { fetchMethods, fetchPreview, solveIntegral } from "./api.js";
import { EXAMPLES } from "./examples.js";
import { createForm } from "./form.js";
import { createTeclado } from "./teclado.js";
import { renderMath, renderResult, showError } from "./render.js";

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
  preview: $("preview"),
  tecladoToggle: $("teclado-toggle"),
  teclado: $("teclado"),
  tecladoTabs: $("teclado-tabs"),
  tecladoKeys: $("teclado-keys"),
  tecladoControles: $("teclado-controles"),
  error: $("error"),
  empty: $("empty"),
  results: $("results"),
  methodBadge: $("method-badge"),
  resultValue: $("result-value"),
  steps: $("steps"),
  plot: $("plot"),
};

let form;
let previewTimer;
let previewVersion = 0;

function setLoading(isLoading) {
  dom.submit.disabled = isLoading;
  dom.submit.classList.toggle("loading", isLoading);
  dom.submit.querySelector(".label").textContent = isLoading ? "Calculando" : "Resolver";
}

function variableName() {
  return dom.variable.value.trim() || "x";
}

// Muestra la función tal como la interpreta el backend, mientras el usuario escribe
function updatePreview() {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(async () => {
    const version = ++previewVersion;
    const expression = dom.expression.value.trim();
    if (!expression) {
      dom.preview.classList.add("hidden");
      dom.preview.replaceChildren();
      return;
    }
    try {
      const { latex } = await fetchPreview(expression, variableName());
      if (version !== previewVersion) return;
      dom.preview.classList.remove("hidden", "preview-error");
      renderMath(dom.preview, latex);
    } catch (err) {
      if (version !== previewVersion) return;
      dom.preview.classList.remove("hidden");
      dom.preview.classList.add("preview-error");
      dom.preview.textContent = `Vista previa: ${err.message}`;
    }
  }, 300);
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
      updatePreview();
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
  dom.expression.addEventListener("input", updatePreview);
  dom.variable.addEventListener("input", updatePreview);
  dom.form.addEventListener("submit", (event) => {
    event.preventDefault();
    solve();
  });
}

async function init() {
  createTeclado({
    toggle: dom.tecladoToggle,
    panel: dom.teclado,
    tabsEl: dom.tecladoTabs,
    keysEl: dom.tecladoKeys,
    controlsEl: dom.tecladoControles,
    input: dom.expression,
    getVariable: variableName,
  });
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

(() => {
  "use strict";

  // limits: "none" (no se envían), "optional" o "required"
  const METHODS = {
    auto: {
      label: "Automático",
      group: "General",
      limits: "optional",
      intervals: false,
      description: "Usa la definida si hay límites y la indefinida si no los hay.",
    },
    indefinida: {
      label: "Indefinida",
      group: "Analítico",
      limits: "none",
      intervals: false,
      description: "Antiderivada F(x) + C calculada con SymPy.",
    },
    definida: {
      label: "Definida (TFC)",
      group: "Analítico",
      limits: "required",
      intervals: false,
      description: "Regla de Barrow: F(b) − F(a).",
    },
    by_parts: {
      label: "Por partes",
      group: "Analítico",
      limits: "none",
      intervals: false,
      description: "∫u dv = uv − ∫v du, con u elegido por la regla LIATE.",
    },
    substitution: {
      label: "Sustitución",
      group: "Analítico",
      limits: "none",
      intervals: false,
      description: "Cambio de variable u(x) detectado dentro del integrando.",
    },
    riemann_left: {
      label: "Riemann izquierda",
      group: "Numérico",
      limits: "required",
      intervals: true,
      intervalsHint: "Rectángulos con altura en el extremo izquierdo de cada subintervalo.",
    },
    riemann_right: {
      label: "Riemann derecha",
      group: "Numérico",
      limits: "required",
      intervals: true,
      intervalsHint: "Rectángulos con altura en el extremo derecho de cada subintervalo.",
    },
    riemann_mid: {
      label: "Riemann punto medio",
      group: "Numérico",
      limits: "required",
      intervals: true,
      intervalsHint: "Rectángulos con altura en el punto medio de cada subintervalo.",
    },
    trapecio: {
      label: "Trapecio",
      group: "Numérico",
      limits: "required",
      intervals: true,
      intervalsHint: "Trapecios que unen los puntos de la partición.",
    },
    simpson_13: {
      label: "Simpson 1/3",
      group: "Numérico",
      limits: "required",
      intervals: true,
      intervalsHint: "n debe ser par.",
    },
    simpson_38: {
      label: "Simpson 3/8",
      group: "Numérico",
      limits: "required",
      intervals: true,
      intervalsHint: "n debe ser múltiplo de 3.",
    },
    gauss_legendre: {
      label: "Gauss-Legendre",
      group: "Numérico",
      limits: "required",
      intervals: true,
      intervalsHint: "Paneles de 3 nodos de Gauss-Legendre; n es el número de paneles.",
    },
  };

  const EXAMPLES = [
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

  const COLORS = {
    text: "#e6e8f5",
    grid: "rgba(255, 255, 255, 0.07)",
    zero: "rgba(255, 255, 255, 0.25)",
    curve: "#8ea2ff",
    antiderivative: "#f5b971",
    approx: "#3ddc97",
    approxFill: "rgba(61, 220, 151, 0.22)",
    card: "#171c30",
    border: "rgba(255, 255, 255, 0.1)",
  };

  const $ = (id) => document.getElementById(id);
  const form = $("solve-form");
  const expressionInput = $("expression");
  const variableInput = $("variable");
  const methodSelect = $("method");
  const methodDescription = $("method-description");
  const limitsRow = $("limits-row");
  const lowerInput = $("lower");
  const upperInput = $("upper");
  const intervalsRow = $("intervals-row");
  const intervalsInput = $("intervals");
  const intervalsHint = $("intervals-hint");
  const submitButton = $("submit");
  const errorBox = $("error");
  const emptyState = $("empty");
  const results = $("results");
  const methodBadge = $("method-badge");
  const resultValue = $("result-value");
  const plotDiv = $("plot");
  const stepsList = $("steps");
  const examplesBox = $("examples");

  function populateMethods() {
    const groups = new Map();
    for (const [key, meta] of Object.entries(METHODS)) {
      if (!groups.has(meta.group)) {
        const group = document.createElement("optgroup");
        group.label = meta.group;
        groups.set(meta.group, group);
        methodSelect.append(group);
      }
      groups.get(meta.group).append(new Option(meta.label, key));
    }
  }

  function populateExamples() {
    for (const example of EXAMPLES) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "chip";
      chip.textContent = example.label;
      chip.addEventListener("click", () => applyExample(example));
      examplesBox.append(chip);
    }
  }

  function updateMethodUI() {
    const meta = METHODS[methodSelect.value];
    methodDescription.textContent = meta.description || "";
    limitsRow.classList.toggle("hidden", meta.limits === "none");
    intervalsRow.classList.toggle("hidden", !meta.intervals);
    intervalsHint.textContent = meta.intervalsHint || "";
  }

  // Ajusta n al valor válido más cercano para Simpson, así el usuario no recibe un error por defecto
  function adjustIntervalsFor(method) {
    const n = parseInt(intervalsInput.value, 10);
    if (!Number.isFinite(n) || n < 1) return;
    if (method === "simpson_13" && n % 2 !== 0) intervalsInput.value = n + 1;
    if (method === "simpson_38" && n % 3 !== 0) intervalsInput.value = Math.max(3, Math.round(n / 3) * 3);
  }

  function parseNumber(raw) {
    const text = String(raw ?? "").trim();
    if (text === "") return null;
    const value = Number(text);
    return Number.isFinite(value) ? value : null;
  }

  function readPayload() {
    const expression = expressionInput.value.trim();
    if (!expression) return { error: "Escribe la función a integrar." };

    const method = methodSelect.value;
    const meta = METHODS[method];
    const payload = {
      expression,
      variable: variableInput.value.trim() || "x",
      method,
    };

    if (meta.limits !== "none") {
      const lower = parseNumber(lowerInput.value);
      const upper = parseNumber(upperInput.value);
      if (meta.limits === "required" && (lower === null || upper === null)) {
        return { error: "Este método necesita los límites a y b." };
      }
      if (lower !== null) payload.lower_limit = lower;
      if (upper !== null) payload.upper_limit = upper;
    }

    if (meta.intervals) {
      const n = parseInt(intervalsInput.value, 10);
      if (!Number.isFinite(n)) return { error: "Indica el número de subintervalos n." };
      payload.intervals = n;
    }

    return { payload };
  }

  function errorMessage(body, status) {
    if (body && typeof body.detail === "string") return body.detail;
    if (body && Array.isArray(body.detail)) {
      return body.detail
        .map((item) => `${(item.loc || []).slice(1).join(".")}: ${item.msg}`)
        .join("\n");
    }
    return `El servidor respondió con un error (${status}).`;
  }

  async function postSolve(payload) {
    let response;
    try {
      response = await fetch("/solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } catch (_) {
      throw new Error("No se pudo conectar con el servidor. Revisa que run.py esté en ejecución.");
    }
    const body = await response.json().catch(() => null);
    if (!response.ok) throw new Error(errorMessage(body, response.status));
    return body;
  }

  function setLoading(isLoading) {
    submitButton.disabled = isLoading;
    submitButton.classList.toggle("loading", isLoading);
    submitButton.querySelector(".label").textContent = isLoading ? "Calculando" : "Resolver";
  }

  function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
    results.classList.add("hidden");
    emptyState.classList.add("hidden");
  }

  function renderMath(element, latex, displayMode) {
    if (typeof katex === "undefined") {
      element.textContent = latex;
      return;
    }
    katex.render(latex, element, { displayMode, throwOnError: false });
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function renderSteps(steps) {
    stepsList.replaceChildren(
      ...steps.map((step, index) => {
        const item = element("li", "step");
        const body = element("div", "step-body");
        body.append(element("h3", "", step.title), element("p", "", step.description));
        if (step.latex_expression) {
          const math = element("div", "math");
          renderMath(math, step.latex_expression, true);
          body.append(math);
        }
        item.append(element("span", "step-num", String(index + 1)), body);
        return item;
      })
    );
  }

  function renderPlot(graph) {
    if (typeof Plotly === "undefined") {
      plotDiv.textContent = "No se cargó Plotly. Revisa tu conexión a internet.";
      return;
    }

    const traces = [];
    if (graph.shapes && graph.shapes.length) {
      // Un solo trazo con huecos (null) entre polígonos: más ligero que un trazo por rectángulo
      const xs = [];
      const ys = [];
      graph.shapes.forEach((shape, index) => {
        if (index > 0) {
          xs.push(null);
          ys.push(null);
        }
        xs.push(...shape.x);
        ys.push(...shape.y);
      });
      traces.push({
        x: xs,
        y: ys,
        type: "scatter",
        mode: "lines",
        fill: "toself",
        fillcolor: COLORS.approxFill,
        line: { color: COLORS.approx, width: 1 },
        name: "Aproximación",
        hoverinfo: "skip",
      });
    }

    traces.push({
      x: graph.curve.x,
      y: graph.curve.y,
      type: "scatter",
      mode: "lines",
      name: "f(x)",
      line: { color: COLORS.curve, width: 3 },
      connectgaps: false,
    });

    if (graph.antiderivative) {
      traces.push({
        x: graph.antiderivative.x,
        y: graph.antiderivative.y,
        type: "scatter",
        mode: "lines",
        name: "F(x), C = 0",
        line: { color: COLORS.antiderivative, width: 2, dash: "dot" },
        connectgaps: false,
      });
    }

    const axis = {
      gridcolor: COLORS.grid,
      zerolinecolor: COLORS.zero,
      linecolor: COLORS.border,
      tickfont: { color: COLORS.text },
    };
    const layout = {
      margin: { l: 52, r: 20, t: 12, b: 44 },
      paper_bgcolor: "rgba(0, 0, 0, 0)",
      plot_bgcolor: "rgba(0, 0, 0, 0)",
      font: { family: "Inter, system-ui, sans-serif", color: COLORS.text, size: 13 },
      xaxis: { ...axis, title: { text: variableInput.value.trim() || "x" } },
      yaxis: { ...axis, title: { text: "y" } },
      legend: { orientation: "h", x: 0, y: -0.22 },
      hovermode: "x unified",
      hoverlabel: { bgcolor: COLORS.card, bordercolor: COLORS.border },
    };
    Plotly.react(plotDiv, traces, layout, { responsive: true, displaylogo: false });
  }

  function render(data) {
    errorBox.classList.add("hidden");
    emptyState.classList.add("hidden");
    results.classList.remove("hidden");
    results.classList.remove("fade-in");
    void results.offsetWidth;
    results.classList.add("fade-in");

    methodBadge.textContent = METHODS[data.method_used]?.label ?? data.method_used;
    resultValue.replaceChildren();
    renderMath(resultValue, data.result_latex || data.result, true);
    renderPlot(data.graph_data);
    renderSteps(data.steps);
  }

  async function solve() {
    const { payload, error } = readPayload();
    if (error) {
      showError(error);
      return;
    }

    setLoading(true);
    let body;
    try {
      body = await postSolve(payload);
    } catch (err) {
      showError(err.message);
      return;
    } finally {
      setLoading(false);
    }
    render(body);
  }

  function applyExample(example) {
    expressionInput.value = example.expression;
    variableInput.value = "x";
    methodSelect.value = example.method;
    lowerInput.value = example.lower ?? "";
    upperInput.value = example.upper ?? "";
    if (example.intervals) intervalsInput.value = example.intervals;
    updateMethodUI();
    solve();
  }

  methodSelect.addEventListener("change", () => {
    adjustIntervalsFor(methodSelect.value);
    updateMethodUI();
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    solve();
  });

  populateMethods();
  populateExamples();
  methodSelect.value = "auto";
  updateMethodUI();
})();

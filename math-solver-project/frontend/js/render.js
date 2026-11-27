// Render de la interfaz: resultado con KaTeX, gráfica con Plotly y pasos.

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

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

export function renderMath(target, latex, displayMode = true) {
  // Si el CDN de KaTeX no cargó, se muestra el LaTeX crudo en vez de una pantalla vacía
  if (typeof katex === "undefined") {
    target.textContent = latex;
    return;
  }
  katex.render(latex, target, { displayMode, throwOnError: false });
}

export function showError(dom, message) {
  dom.error.textContent = message;
  dom.error.classList.remove("hidden");
  dom.results.classList.add("hidden");
  dom.empty.classList.add("hidden");
}

export function renderResult(dom, data, methodLabel) {
  dom.error.classList.add("hidden");
  dom.empty.classList.add("hidden");
  dom.results.classList.remove("hidden");
  // Reinicia la animación de entrada aunque el resultado anterior sea idéntico
  dom.results.classList.remove("fade-in");
  void dom.results.offsetWidth;
  dom.results.classList.add("fade-in");

  dom.methodBadge.textContent = methodLabel(data.method_used);
  dom.resultValue.replaceChildren();
  renderMath(dom.resultValue, data.result_latex || data.result);
  renderSteps(dom.steps, data.steps);
  renderPlot(dom.plot, data.graph_data, dom.variable.value.trim() || "x");
}

function renderSteps(list, steps) {
  list.replaceChildren(
    ...steps.map((step, index) => {
      const item = element("li", "step");
      const body = element("div", "step-body");
      body.append(element("h3", "", step.title), element("p", "", step.description));
      if (step.latex_expression) {
        const math = element("div", "math");
        renderMath(math, step.latex_expression);
        body.append(math);
      }
      item.append(element("span", "step-num", String(index + 1)), body);
      return item;
    })
  );
}

function renderPlot(plotDiv, graph, variable) {
  if (typeof Plotly === "undefined") {
    plotDiv.textContent = "No se cargó Plotly. Revisa tu conexión a internet.";
    return;
  }

  const traces = [];
  // Los polígonos vienen en un solo par de arreglos con null entre ellos: Plotly rellena cada uno aparte
  if (graph.shapes && graph.shapes.x.length) {
    traces.push({
      x: graph.shapes.x,
      y: graph.shapes.y,
      type: "scatter",
      mode: "lines",
      fill: "toself",
      fillcolor: COLORS.approxFill,
      line: { color: COLORS.approx, width: 1 },
      name: "Aproximación",
      hoverinfo: "skip",
      connectgaps: false,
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
    xaxis: { ...axis, title: { text: variable } },
    yaxis: { ...axis, title: { text: "y" } },
    legend: { orientation: "h", x: 0, y: -0.22 },
    hovermode: "x unified",
    hoverlabel: { bgcolor: COLORS.card, bordercolor: COLORS.border },
  };
  Plotly.react(plotDiv, traces, layout, { responsive: true, displaylogo: false });
}

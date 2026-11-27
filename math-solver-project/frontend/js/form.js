// Formulario: opciones de método, campos visibles según el método y lectura de la petición.

export function createForm(dom, methods) {
  const byKey = new Map(methods.map((method) => [method.key, method]));

  function current() {
    return byKey.get(dom.method.value);
  }

  function parseNumber(raw) {
    const text = String(raw ?? "").trim();
    if (text === "") return null;
    const value = Number(text);
    return Number.isFinite(value) ? value : null;
  }

  function populate() {
    const groups = new Map();
    for (const method of methods) {
      if (!groups.has(method.group)) {
        const group = document.createElement("optgroup");
        group.label = method.group;
        groups.set(method.group, group);
        dom.method.append(group);
      }
      groups.get(method.group).append(new Option(method.label, method.key));
    }
    dom.method.value = "auto";
  }

  // Muestra solo los campos que el método usa y actualiza su descripción
  function describe() {
    const method = current();
    dom.methodDescription.textContent = method.description;
    dom.limitsRow.classList.toggle("hidden", method.limits === "none");
    dom.intervalsRow.classList.toggle("hidden", !method.intervals);
    dom.intervalsHint.textContent = method.interval_hint || "";
  }

  // Simpson exige paridad o múltiplo de 3: ajusta n al valor válido más cercano
  function adjustIntervals() {
    const n = parseInt(dom.intervals.value, 10);
    if (!Number.isFinite(n) || n < 1) return;
    if (dom.method.value === "simpson_13" && n % 2 !== 0) dom.intervals.value = n + 1;
    if (dom.method.value === "simpson_38" && n % 3 !== 0) dom.intervals.value = Math.max(3, Math.round(n / 3) * 3);
  }

  function read() {
    const expression = dom.expression.value.trim();
    if (!expression) return { error: "Escribe la función a integrar." };

    const method = current();
    const payload = {
      expression,
      variable: dom.variable.value.trim() || "x",
      method: method.key,
    };

    if (method.limits !== "none") {
      const lower = parseNumber(dom.lower.value);
      const upper = parseNumber(dom.upper.value);
      if (method.limits === "required" && (lower === null || upper === null)) {
        return { error: "Este método necesita los límites a y b." };
      }
      if (lower !== null) payload.lower_limit = lower;
      if (upper !== null) payload.upper_limit = upper;
    }

    if (method.intervals) {
      const n = parseInt(dom.intervals.value, 10);
      if (!Number.isFinite(n)) return { error: "Indica el número de subintervalos n." };
      payload.intervals = n;
    }

    return { payload };
  }

  function fill(example) {
    dom.expression.value = example.expression;
    dom.variable.value = "x";
    dom.method.value = example.method;
    dom.lower.value = example.lower ?? "";
    dom.upper.value = example.upper ?? "";
    if (example.intervals) dom.intervals.value = example.intervals;
    describe();
  }

  function label(key) {
    return byKey.get(key)?.label ?? key;
  }

  return { populate, describe, adjustIntervals, read, fill, label };
}

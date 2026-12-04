// Teclado matemático: inserta en la función la sintaxis que entiende el parser (texto ASCII),
// por ejemplo "sqrt(" para √ o "pi" para π, en la posición del cursor.

const TABS = [
  {
    label: "Números",
    keys: [
      { label: "7" }, { label: "8" }, { label: "9" }, { label: "÷", insert: "/" }, { label: "(" },
      { label: "4" }, { label: "5" }, { label: "6" }, { label: "×", insert: "*" }, { label: ")" },
      { label: "1" }, { label: "2" }, { label: "3" }, { label: "−", insert: "-" }, { label: "^" },
      { label: "0" }, { label: "." }, { label: "x" }, { label: "+" }, { label: "²", insert: "**2" },
    ],
  },
  {
    label: "Funciones",
    keys: [
      { label: "√", insert: "sqrt()", caret: 5, title: "Raíz cuadrada" },
      { label: "|x|", insert: "Abs()", caret: 4, title: "Valor absoluto" },
      { label: "eˣ", insert: "exp()", caret: 4, title: "Exponencial" },
      { label: "ln", insert: "ln()", caret: 3, title: "Logaritmo natural" },
      { label: "³", insert: "**3" },
      { label: "sen", insert: "sin()", caret: 4 },
      { label: "cos", insert: "cos()", caret: 4 },
      { label: "tan", insert: "tan()", caret: 4 },
      { label: "senh", insert: "sinh()", caret: 5 },
      { label: "cosh", insert: "cosh()", caret: 5 },
      { label: "arcsen", insert: "arcsin()", caret: 7 },
      { label: "arccos", insert: "arccos()", caret: 7 },
      { label: "arctan", insert: "arctan()", caret: 7 },
      { label: "tanh", insert: "tanh()", caret: 5 },
      { label: "xⁿ", insert: "**()", caret: 3, title: "Potencia con exponente n" },
    ],
  },
  {
    label: "Constantes",
    keys: [
      { label: "π", insert: "pi", title: "Pi" },
      { label: "e", insert: "E", title: "Número e de Euler" },
      { label: "2π", insert: "2*pi" },
      { label: "π/2", insert: "pi/2" },
      { label: "π/4", insert: "pi/4" },
    ],
  },
  {
    label: "Cálculo",
    keys: [
      { label: "∫", insert: "∫ ", title: "Signo de integral (se ignora al calcular)" },
      { label: "dx", insert: (variable) => `d${variable}`, title: "Diferencial de la variable" },
      { label: "∫ … dx", insert: "∫  dx", caret: 2, title: "Plantilla de integral indefinida" },
    ],
  },
];

export function createTeclado({ toggle, panel, tabsEl, keysEl, controlsEl, input, getVariable }) {
  let activeTab = 0;

  function insertText(text, caret = text.length) {
    const start = input.selectionStart ?? input.value.length;
    const end = input.selectionEnd ?? start;
    input.value = input.value.slice(0, start) + text + input.value.slice(end);
    notify(start + caret);
  }

  function moveCursor(delta) {
    const pos = Math.min(input.value.length, Math.max(0, (input.selectionEnd ?? 0) + delta));
    input.focus();
    input.setSelectionRange(pos, pos);
  }

  function deleteBefore() {
    const start = input.selectionStart ?? 0;
    const end = input.selectionEnd ?? start;
    if (start === end && start === 0) return;
    const from = start === end ? start - 1 : start;
    input.value = input.value.slice(0, from) + input.value.slice(end);
    notify(from);
  }

  function clearAll() {
    input.value = "";
    notify(0);
  }

  // Avisa a la página de que el texto cambió (vista previa) y devuelve el foco con el cursor en su sitio
  function notify(caret) {
    input.focus();
    input.setSelectionRange(caret, caret);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function keyButton(spec, className = "teclado-key") {
    const button = document.createElement("button");
    button.type = "button";
    button.className = className;
    button.textContent = spec.label;
    if (spec.title) button.title = spec.title;
    if (spec.wide) button.classList.add("wide");
    // Evita que el clic quite el foco del campo de la función
    button.addEventListener("mousedown", (event) => event.preventDefault());
    button.addEventListener("click", () => spec.action?.());
    return button;
  }

  function insertKey(spec) {
    return {
      ...spec,
      action: () => {
        const insert = typeof spec.insert === "function" ? spec.insert(getVariable()) : spec.insert ?? spec.label;
        insertText(insert, spec.caret ?? insert.length);
      },
    };
  }

  const controls = [
    { label: "←", title: "Mover el cursor a la izquierda", action: () => moveCursor(-1) },
    { label: "→", title: "Mover el cursor a la derecha", action: () => moveCursor(1) },
    { label: "⌫", title: "Borrar el carácter anterior", action: deleteBefore },
    { label: "Limpiar", title: "Borrar toda la función", wide: true, action: clearAll },
  ];

  function render() {
    tabsEl.replaceChildren(
      ...TABS.map((tab, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "teclado-tab";
        button.textContent = tab.label;
        button.setAttribute("role", "tab");
        button.setAttribute("aria-selected", String(index === activeTab));
        button.addEventListener("mousedown", (event) => event.preventDefault());
        button.addEventListener("click", () => {
          activeTab = index;
          render();
        });
        return button;
      })
    );
    keysEl.replaceChildren(...TABS[activeTab].keys.map((spec) => keyButton(insertKey(spec))));
    controlsEl.replaceChildren(...controls.map((spec) => keyButton(spec, "teclado-key control")));
  }

  function setOpen(open) {
    panel.classList.toggle("hidden", !open);
    toggle.setAttribute("aria-expanded", String(open));
    if (open) input.focus();
  }

  toggle.addEventListener("click", () => setOpen(panel.classList.contains("hidden")));
  render();
}

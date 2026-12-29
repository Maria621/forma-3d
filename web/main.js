import { request } from "./api.js";
import { list, overview, money } from "./views.js";

const $ = selector => document.querySelector(selector);
const form = $("form");
const editor = $("#editor");
const identity = $("#identity");
const confirmBox = $("#confirm");
const search = $("#search");
let snapshot = { jobs: [], now: 0 };
let historyMode = false;
let pending;
let revision = 0;

function render() {
  const { jobs, now } = snapshot;
  const active = jobs.find(job => job.state === "printing");
  const queue = jobs.filter(job => job.state === "queued");
  const closed = jobs.filter(job => job.closed).sort((a, b) => b.closed - a.closed);
  const matches = (historyMode ? closed : queue).filter(job =>
    job.name.toLowerCase().includes(search.value.trim().toLowerCase()));
  $("#overview").hidden = historyMode;
  $("#overview").innerHTML = historyMode ? "" : overview(active, queue, now);
  $("#listTitle").textContent = (historyMode ? "Encerradas" : "Fila de impressão") + " (" + matches.length + ")";
  $("#rows").innerHTML = list(matches, historyMode, Boolean(active));
  $("h1").textContent = historyMode ? "Histórico" : "Painel de produção";
  $("#production").setAttribute("aria-pressed", !historyMode);
  $("#history").setAttribute("aria-pressed", historyMode);
}

async function refresh(message = "") {
  const current = ++revision;
  try {
    const data = await request("jobs");
    if (current !== revision) return;
    snapshot = data;
    render();
    $("#notice").textContent = message;
  } catch {
    $("#notice").textContent = "Falha ao atualizar. Recarregue a página para tentar novamente.";
  }
}

function switchView(history) {
  historyMode = history;
  search.value = "";
  render();
  refresh();
}

$("#history").onclick = () => switchView(true);
$("#production").onclick = () => switchView(false);
search.oninput = render;
document.querySelectorAll(".close").forEach(button => {
  button.onclick = () => button.closest("dialog").close();
});

function estimate() {
  const values = {};
  for (const input of form.querySelectorAll("input[type=number]")) {
    if (!input.validity.valid) return null;
    values[input.name] = Math.round(input.valueAsNumber * (input.name.endsWith("_cents") ? 100 : 1));
  }
  return values;
}

let quoteId = 0;
async function updateQuote() {
  const current = ++quoteId;
  const payload = estimate();
  const output = $("#quote");
  output.textContent = payload ? "Calculando…" : "Revise os valores.";
  if (!payload) return;
  try {
    const q = await request("quote", "POST", payload);
    if (current !== quoteId) return;
    output.innerHTML = `Filamento ${money(q.material)} · Máquina ${money(q.machine)}
      <div class="line"><span>Custo ${money(q.cost)}</span><b>Preço sugerido ${money(q.price)}</b></div>`;
  } catch {
    if (current === quoteId) output.textContent = "Não foi possível calcular.";
  }
}

function configure(calculator) {
  identity.disabled = identity.hidden = calculator;
  $("#formTitle").textContent = calculator ? "Calculadora de custos" : "Nova impressão";
  $("#save").textContent = calculator ? "Usar em nova impressão" : "Adicionar à fila";
  $("form p").textContent = "";
  updateQuote();
}

function openEditor(calculator) {
  form.reset();
  configure(calculator);
  editor.showModal();
}

$("#calculator").onclick = () => openEditor(true);
$("#new").onclick = () => openEditor(false);
form.oninput = event => {
  if (event.target.type === "number") updateQuote();
};
form.onsubmit = async event => {
  event.preventDefault();
  if (identity.disabled) {
    configure(false);
    form.elements.name.focus();
    return;
  }
  const { name, filament, model } = form.elements;
  if (name.value.trim().length < 2) {
    $("form p").textContent = "Informe pelo menos dois caracteres no nome.";
    return;
  }
  $("#save").disabled = true;
  try {
    await request("jobs", "POST", {
      ...estimate(), name: name.value.trim(), filament: filament.value, model: Number(model.value),
    });
    historyMode = false;
    search.value = "";
    await refresh("Peça adicionada à fila.");
    editor.close();
  } catch (error) {
    $("form p").textContent = error.message;
  } finally {
    $("#save").disabled = false;
  }
};

$("main").onclick = event => {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  pending = button.dataset;
  $("#question").textContent = button.textContent + "?";
  $("#description").textContent = snapshot.jobs.find(job => job.id === Number(pending.id)).name;
  confirmBox.showModal();
};

$("#accept").onclick = async () => {
  $("#accept").disabled = true;
  try {
    await request("jobs/" + pending.id, "PATCH", { action: pending.action });
    await refresh("Produção atualizada.");
  } catch (error) {
    await refresh(error.message);
  } finally {
    confirmBox.close();
    $("#accept").disabled = false;
  }
};

refresh();
setInterval(() => {
  if (!document.hidden && !document.querySelector("dialog[open], main button:focus")) refresh();
}, 30000);

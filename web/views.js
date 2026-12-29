const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
export const money = cents => currency.format(cents / 100);
const duration = n => [Math.floor(n / 60) + "h", n % 60 + "min"].join(" ");
const picture = job => `<img src="assets/${job.model}.webp" alt="">`;
const safe = text => text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const action = (job, key, label) =>
  `<button data-id="${job.id}" data-action="${key}">${label}</button>`;

function activeCard(job, now) {
  if (!job) return '<article class="panel idle"><h2>Impressora disponível</h2>Inicie uma peça da fila para acompanhar a produção.</article>';
  const left = Math.max(0, job.minutes - Math.floor((now - job.started) / 60));
  const progress = Math.max(0, Math.floor(100 * (1 - left / job.minutes)));
  return `<article class="panel active">
    <div class="stage">${picture(job)}</div>
    <div class="info">
      <span class="badge">${left ? "Imprimindo" : "Aguardando confirmação"}</span>
      <h2>${safe(job.name)}</h2>
      <div>${job.filament} · ${job.grams} g · ${duration(job.minutes)}</div>
      <div class="line timing"><span>${left ? duration(left) + " restantes" : "Tempo estimado atingido"}</span><b>${progress}%</b></div>
      <progress aria-label="Progresso estimado" value="${progress}" max="100"></progress>
      ${action(job, "finish", "Concluir impressão")}
    </div></article>`;
}

export function overview(active, queue, now) {
  const sum = fn => queue.reduce((total, job) => total + fn(job), 0);
  const stats = [
    ["M12 3a9 9 0 1 0 .01 0M12 7v5l3 2", "Tempo estimado", duration(sum(j => j.minutes))],
    ["M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10", "Filamento", sum(j => j.grams) + " g"],
    ["M3 5h18v14H3zM3 10h18M7 15h3", "Custo estimado", money(sum(j => j.quote.cost))],
  ];
  return activeCard(active, now) + `<aside class="panel"><h2>Resumo da fila</h2>${stats.map(
    ([path, label, value]) => `<div class="stat">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="${path}"/></svg>
      ${label}<b>${value}</b></div>`
  ).join("")}</aside>`;
}

export function list(jobs, history, busy) {
  if (!jobs.length) return '<p class="empty">Nenhuma peça encontrada.</p>';
  return `<div class="row headings"><span>Peça</span><span>Material</span><span>Duração</span><span>Custo</span><span>Preço sugerido</span><span>${history ? "Situação" : "Ações"}</span></div>` +
    jobs.map(job => {
      const controls = history
        ? (job.state === "done" ? "Concluída" : "Cancelada")
        : (busy ? "" : action(job, "start", "Iniciar")) + action(job, "cancel", "Cancelar");
      return `<div class="row">
        <strong>${picture(job)}${safe(job.name)}</strong>
        <span>${job.filament} · ${job.grams} g</span><span>${duration(job.minutes)}</span>
        <span class="cost">${money(job.quote.cost)}</span><b class="price">${money(job.quote.price)}</b>
        <div>${controls}</div></div>`;
    }).join("");
}

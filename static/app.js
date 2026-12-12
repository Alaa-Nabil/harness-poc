"use strict";
/* MyTelco Self-care page. All rules run on the server (/api/*); this file keeps the data in the browser
   (localStorage), calls the API and draws the pages. Plain JavaScript, no libraries. */

const KEY = "mytelco.v1";
const DEFAULTS = { account: null, as_of: "2026-11-20", currency: "€", theme: "system", line: null };
const state = Object.assign({}, DEFAULTS);
const ui = { usage: { line: null, cycle: null, type: "", zone: "", q: "", sort: "timestamp", dir: "asc", page: 1, data: null },
             billCycle: null, bills: null, imp: null };
let catalog = null;

const $ = (sel, root = document) => root.querySelector(sel);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/* ---------------------------------------------------------------- storage and theme */
function loadState() {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) Object.assign(state, JSON.parse(raw));
  } catch (e) { /* ignore broken storage */ }
}
function saveState() {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
    localStorage.getItem(KEY);
  } catch (e) { toast("Could not save in this browser (storage is full or blocked).", "error"); }
}
function applyTheme() {
  if (state.theme === "light" || state.theme === "dark") document.documentElement.setAttribute("data-theme", state.theme);
  else document.documentElement.removeAttribute("data-theme");
}

/* ---------------------------------------------------------------- formatting */
const cur = (s) => (String(s).startsWith("-") ? "−" + state.currency + String(s).slice(1) : state.currency + s);
const toCents = (s) => {
  const neg = String(s).startsWith("-");
  const [a, b = "0"] = String(s).replace("-", "").split(".");
  const v = parseInt(a, 10) * 100 + parseInt((b + "00").slice(0, 2), 10);
  return neg ? -v : v;
};
const fromCents = (c) => (c < 0 ? "-" : "") + Math.floor(Math.abs(c) / 100) + "." + String(Math.abs(c) % 100).padStart(2, "0");
const fmtDate = (d) => `${parseInt(d.slice(8, 10), 10)} ${MONTHS[parseInt(d.slice(5, 7), 10) - 1]} ${d.slice(0, 4)}`;
const cycleLabel = (c) => `${MONTHS[parseInt(c.slice(5, 7), 10) - 1]} ${c.slice(0, 4)}`;
const fmtData = (mb) => (mb >= 1024 ? (mb / 1024).toFixed(2) + " GB" : mb + " MB");
const fmtVoice = (sec) => Math.floor(sec / 60) + ":" + String(sec % 60).padStart(2, "0");
const fmtQty = (type, q) => (type === "data" ? fmtData(q) : type === "voice" ? fmtVoice(q) + " min" : q + (q === 1 ? " message" : " messages"));
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const addMonth = (cycle, n) => { const i = parseInt(cycle.slice(0, 4), 10) * 12 + parseInt(cycle.slice(5, 7), 10) - 1 + n; return `${Math.floor(i / 12)}-${String((i % 12) + 1).padStart(2, "0")}`; };
const nextCycleFirst = () => addMonth(state.as_of.slice(0, 7), 1) + "-01";
const curLine = () => (state.account && (state.account.lines.find((l) => l.msisdn === state.line) || state.account.lines[0])) || null;

/* ---------------------------------------------------------------- API, toast, dialog */
async function api(path, body) {
  let res;
  try {
    res = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch (e) { throw new Error("Cannot reach the server. Check your connection and try again."); }
  let data = null;
  try { data = await res.json(); } catch (e) { /* no body */ }
  if (!res.ok) throw new Error(data && data.errors ? data.errors.map((x) => x.message).join("; ") : `Request failed (${res.status})`);
  return data;
}
async function getCatalog() {
  if (!catalog) { const res = await fetch("/api/catalog"); catalog = await res.json(); }
  return catalog;
}
function toast(message, kind = "ok") {
  const el = document.createElement("div");
  el.className = "toast " + kind;
  el.textContent = message;
  $("#toasts").appendChild(el);
  setTimeout(() => el.remove(), kind === "error" ? 7000 : 4000);
}
const dlg = $("#dlg");
function openDialog(title, html, buttons, onOpen) {
  dlg.innerHTML = `<h2 id="dlg-title">${esc(title)}</h2><div>${html}</div><div class="dialog-actions">` +
    buttons.map((b, i) => `<button type="button" class="btn ${b.primary ? "btn-primary" : "btn-secondary"}" data-btn="${i}">${esc(b.label)}</button>`).join("") + "</div>";
  dlg._buttons = buttons;
  if (!dlg.open) dlg.showModal();
  if (onOpen) onOpen();
}
dlg.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-btn]");
  if (!b) { if (e.target === dlg) dlg.close(); return; }
  const spec = dlg._buttons[Number(b.dataset.btn)];
  if (spec.fn) {
    b.disabled = true;
    try { if ((await spec.fn()) === false) { b.disabled = false; return; } } catch (err) { toast(err.message, "error"); b.disabled = false; return; }
  }
  dlg.close();
});
dlg.addEventListener("close", () => { dlg.onchange = null; dlg.oninput = null; });
const confirmDialog = (title, html, label, fn) => openDialog(title, html, [{ label: "Cancel" }, { label, primary: true, fn }]);

/* ---------------------------------------------------------------- shared pieces */
const skeleton = () => `<div class="grid auto" aria-busy="true" aria-label="Loading"><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div></div>`;
const emptyState = () => `<div class="card empty"><h1>Welcome to MyTelco</h1><p>There is no data in this browser yet. Load the sample account to see usage, bills and plan advice.</p><button class="btn btn-primary" type="button" data-act="load-sample">Load sample data</button></div>`;
const typeIcon = (t) => ({
  data: '<path d="M12 3v11m0 0l-4-4m4 4l4-4M5 20h14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
  voice: '<path fill="currentColor" d="M6.6 10.8a15 15 0 006.6 6.6l2.2-2.2a1 1 0 011-.25 11 11 0 003.4.55 1 1 0 011 1V20a1 1 0 01-1 1A17 17 0 013 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.2.2 2.3.55 3.4a1 1 0 01-.25 1z"/>',
  sms: '<path fill="currentColor" d="M4 4h16a2 2 0 012 2v9a2 2 0 01-2 2H8l-5 4V6a2 2 0 012-2z"/>' }[t]);
const iconSvg = (t) => `<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">${typeIcon(t)}</svg>`;
const chip = (zone) => `<span class="chip chip-${zone}">${zone}</span>`;

function ring(label, usedTxt, allowTxt, pct) {
  const C = 2 * Math.PI * 50, unl = pct === null;
  const p = unl ? 100 : Math.min(parseFloat(pct), 100);
  const cls = unl ? "arc-unl" : p >= 100 ? "arc-full" : p >= 80 ? "arc-warn" : "arc-ok";
  const dash = ((p / 100) * C).toFixed(1);
  const alt = unl ? `${label}: ${usedTxt} used, unlimited allowance` : `${label}: ${usedTxt} of ${allowTxt} used, ${pct} percent`;
  const arc = (c, w) => `<circle class="${c}" cx="60" cy="60" r="50" fill="none" stroke-width="${w}" stroke-dasharray="${dash} ${C.toFixed(1)}" transform="rotate(-90 60 60)"/>`;
  return `<div class="card ring-card"><h2>${label}</h2><svg class="ring" viewBox="0 0 120 120" role="img" aria-label="${esc(alt)}">` +
    `<circle class="track" cx="60" cy="60" r="50" fill="none" stroke-width="10"/>${cls === "arc-warn" ? arc("arc-edge", 13) : ""}${arc(cls, 10)}` +
    `<text x="60" y="67" text-anchor="middle" font-size="${unl ? 30 : 21}">${unl ? "∞" : pct + "%"}</text></svg>` +
    `<p><strong>${esc(usedTxt)}</strong> ${unl ? "· Unlimited" : "of " + esc(allowTxt)}</p></div>`;
}

function barChart(daily, cycle) {
  const W = 640, H = 210, L = 46, B = 26, T = 10, max = Math.max(1, ...daily.map((d) => d.mb));
  const bw = (W - L) / daily.length;
  const total = daily.reduce((s, d) => s + d.mb, 0), peak = daily.reduce((a, d) => (d.mb > a.mb ? d : a), daily[0]);
  const alt = `Data used per day in ${cycleLabel(cycle)}: ${fmtData(total)} in total; busiest day ${fmtDate(peak.date)} with ${fmtData(peak.mb)}.`;
  const bars = daily.map((d, i) => {
    const h = ((H - B - T) * d.mb) / max;
    return `<rect class="bar" x="${(L + i * bw + 1).toFixed(1)}" y="${(H - B - h).toFixed(1)}" width="${(bw - 2).toFixed(1)}" height="${h.toFixed(1)}"><title>${fmtDate(d.date)}: ${fmtData(d.mb)}</title></rect>` +
      (i % 5 === 0 ? `<text x="${(L + i * bw + bw / 2).toFixed(1)}" y="${H - 8}" text-anchor="middle">${i + 1}</text>` : "");
  }).join("");
  const table = `<table class="sr-only"><caption>Data used per day, ${cycleLabel(cycle)}</caption><thead><tr><th>Date</th><th>Data (MB)</th></tr></thead><tbody>` +
    daily.map((d) => `<tr><td>${d.date}</td><td>${d.mb}</td></tr>`).join("") + "</tbody></table>";
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(alt)}"><line x1="${L}" y1="${H - B}" x2="${W}" y2="${H - B}"/>` +
    `<text x="${L - 6}" y="${H - B}" text-anchor="end">0</text><text x="${L - 6}" y="${T + 8}" text-anchor="end">${fmtData(max)}</text>${bars}</svg>${table}`;
}

/* ---------------------------------------------------------------- pages */
async function pageOverview() {
  if (!state.account) return emptyState();
  const L = curLine();
  const all = await Promise.all(state.account.lines.map((l) => api("/api/overview", { account: state.account, line: l.msisdn, as_of: state.as_of })));
  const o = all.find((x) => x.line.msisdn === L.msisdn), c = o.cycle, f = o.forecast, e = o.estimate;
  const allow = o.allowances;
  const rings = ring("Data", o.used.data_gb + " GB", allow.data_gb + " GB", o.percent.data) +
    ring("Minutes", o.used.minutes + " min", allow.minutes + " min", o.percent.minutes) +
    ring("SMS", o.used.sms + " SMS", allow.sms + " SMS", o.percent.sms);
  const row = (name, used, proj, over, charge) => `<tr><th scope="row">${name}</th><td class="num">${used}</td><td class="num">${proj}</td><td class="num">${over}</td><td class="num">${charge}</td></tr>`;
  const unl = (v, t) => (v === null ? "Unlimited" : t);
  const forecast = `<div class="card"><h2>Forecast for the cycle</h2><div class="table-wrap"><table><thead><tr><th></th><th class="num">Used</th><th class="num">Projected</th><th class="num">Over</th><th class="num">Extra charge</th></tr></thead><tbody>` +
    row("Data", o.used.data_gb + " GB", fmtData(f.projected_use.data_mb), allow.data_mb === null ? "–" : f.projected_over.data_gb + " GB", cur(f.projected_charges.data)) +
    row("Minutes", o.used.minutes, f.projected_use.minutes, allow.minutes === null ? "–" : f.projected_over.minutes, cur(f.projected_charges.minutes)) +
    row("SMS", o.used.sms, f.projected_use.sms, unl(allow.sms, f.projected_over.sms), cur(f.projected_charges.sms)) +
    `</tbody></table></div><p class="hint">Projection = use so far × days in cycle ÷ days elapsed, rounded up.</p>` +
    (o.zone2.charge !== "0.00" ? `<p>Roaming outside partner countries so far: <strong>${cur(o.zone2.charge)}</strong></p>` : "") +
    (o.suggestions.length ? `<h3>Suggestions</h3>` + o.suggestions.map((s) => `<div class="suggestion"><span>${esc(s.text)}</span><button class="btn btn-secondary btn-small" type="button" data-act="buy" data-addon="${s.addon}">Add to this cycle</button></div>`).join("") : "") + `</div>`;
  const est = `<div class="card"><h2>Estimated bill</h2><p class="big-figure">${cur(e.total)}</p><dl class="kv"><dt>Plan fee</dt><dd>${cur(e.plan_fees)}</dd><dt>Add-ons</dt><dd>${cur(e.addons)}</dd>` +
    `<dt>Projected extra usage</dt><dd>${cur(e.projected_overage)}</dd><dt>Roaming so far</dt><dd>${cur(e.zone2)}</dd><dt>Loyalty discount</dt><dd>${cur("-" + e.discount)}</dd>` +
    `<dt>Subtotal</dt><dd>${cur(e.subtotal)}</dd><dt>VAT (${esc(state.account.vat_rate)}%)</dt><dd>${cur(e.vat)}</dd></dl>` +
    (all.length > 1 ? `<p class="hint">All ${all.length} lines together: <strong>${cur(fromCents(all.reduce((s, x) => s + toCents(x.estimate.total), 0)))}</strong></p>` : "") + `</div>`;
  const cycleCard = `<div class="card"><h2>Billing cycle</h2><p>${fmtDate(c.start)} – ${fmtDate(c.end)}</p><p class="big-figure">${plural(c.days_left, "day")} left</p>` +
    `<progress value="${c.days_elapsed}" max="${c.days_in_cycle}" aria-label="Cycle progress">${c.progress_percent}%</progress><p class="hint">Day ${c.days_elapsed} of ${c.days_in_cycle} · ${esc(o.line.plan_name)}</p></div>`;
  const alerts = `<div class="card"><h2>Alerts</h2>` + (o.alerts.length ? `<ul class="alerts">${o.alerts.map((a) => `<li class="alert alert-${a.severity}"><strong>${a.severity === "info" ? "Info" : a.severity === "danger" ? "Limit" : "Warning"}:</strong> <span>${esc(a.text)}</span></li>`).join("")}</ul>` : `<p>No alerts. You are on track.</p>`) + `</div>`;
  const chart = `<div class="card"><h2>Daily data use</h2>${barChart(o.daily_data, c.id)}</div>`;
  return `<div class="page-head"><h1>${esc(L.name)} · ${esc(L.msisdn)}</h1></div><div class="stack"><div class="grid cols-3">${rings}</div>` +
    `<div class="grid cols-2">${cycleCard}${est}</div>${forecast}${alerts}${chart}</div>`;
}

async function pageUsage() {
  if (!state.account) return emptyState();
  const L = curLine(), u = ui.usage;
  if (u.line !== L.msisdn) Object.assign(u, { line: L.msisdn, cycle: state.as_of.slice(0, 7), type: "", zone: "", q: "", page: 1 });
  u.data = await api("/api/usage", { account: state.account, line: L.msisdn, cycle: u.cycle, as_of: state.as_of });
  const opt = (v, t, sel) => `<option value="${v}"${sel === v ? " selected" : ""}>${t}</option>`;
  return `<div class="page-head"><h1>Usage · ${esc(L.name)}</h1></div><div class="stack"><div class="card"><div class="filters">` +
    `<div class="field"><label for="u-cycle">Cycle</label><select id="u-cycle" data-usage="cycle">${u.data.cycles.map((c) => opt(c, cycleLabel(c), u.cycle)).join("")}</select></div>` +
    `<div class="field"><label for="u-type">Type</label><select id="u-type" data-usage="type">${opt("", "All", u.type)}${opt("data", "Data", u.type)}${opt("voice", "Voice", u.type)}${opt("sms", "SMS", u.type)}</select></div>` +
    `<div class="field"><label for="u-zone">Zone</label><select id="u-zone" data-usage="zone">${opt("", "All", u.zone)}${opt("home", "home", u.zone)}${opt("zone1", "zone1", u.zone)}${opt("zone2", "zone2", u.zone)}</select></div>` +
    `<div class="field"><label for="u-q">Search by date</label><input id="u-q" data-usage="q" type="search" placeholder="2026-11-03" value="${esc(u.q)}"></div></div>` +
    `<div id="usage-results"></div><p class="hint">${esc(u.data.note)}</p></div>` +
    `<div class="card"><h2>Import usage from CSV</h2><p>Header row <code>timestamp,line,type,zone,quantity</code>, UTF-8, up to 1 MB and 10,000 rows. Duplicates are skipped.</p>` +
    `<div class="field"><label for="csv-file">CSV file</label><input id="csv-file" type="file" accept=".csv,text/csv"></div><div id="import-preview" aria-live="polite"></div></div></div>`;
}

function drawUsage() {
  const u = ui.usage, box = $("#usage-results");
  if (!box || !u.data) return;
  let rows = u.data.records.filter((r) => (!u.type || r.type === u.type) && (!u.zone || r.zone === u.zone) && (!u.q || r.timestamp.includes(u.q)));
  const key = { timestamp: (r) => r.timestamp, type: (r) => r.type, zone: (r) => r.zone, quantity: (r) => r.quantity, charge: (r) => (r.charge ? toCents(r.charge) : 0) }[u.sort];
  rows = rows.slice().sort((a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0) * (u.dir === "asc" ? 1 : -1));
  if (!rows.length) { box.innerHTML = `<div class="empty"><p>No usage records match.</p><button class="btn btn-secondary" type="button" data-act="clear-filters">Clear filters</button></div>`; return; }
  const pages = Math.ceil(rows.length / 25);
  u.page = Math.min(Math.max(1, u.page), pages);
  const tot = { data: 0, voice: 0, sms: 0, charge: 0 };
  rows.forEach((r) => { tot[r.type] += r.quantity; tot.charge += r.charge ? toCents(r.charge) : 0; });
  const th = (k, label, cls = "") => `<th class="${cls}" scope="col" aria-sort="${u.sort === k ? (u.dir === "asc" ? "ascending" : "descending") : "none"}"><button type="button" data-act="sort" data-sort="${k}">${label}${u.sort === k ? (u.dir === "asc" ? " ▲" : " ▼") : ""}</button></th>`;
  const body = rows.slice((u.page - 1) * 25, u.page * 25).map((r) =>
    `<tr><td>${r.timestamp.replace("T", " ")}</td><td>${iconSvg(r.type)} <span>${r.type}</span></td><td>${chip(r.zone)}</td><td class="num">${fmtQty(r.type, r.quantity)}</td><td class="num">${r.charge ? cur(r.charge) : "–"}</td></tr>`).join("");
  box.innerHTML = `<div class="table-wrap"><table><caption class="sr-only">Usage records of ${cycleLabel(u.cycle)}</caption><thead><tr>${th("timestamp", "Time")}${th("type", "Type")}${th("zone", "Zone")}${th("quantity", "Quantity", "num")}${th("charge", "Charge", "num")}</tr></thead>` +
    `<tbody>${body}</tbody><tfoot><tr><td colspan="3">Totals for ${plural(rows.length, "record")}</td><td class="num">${[tot.data ? fmtData(tot.data) : "", tot.voice ? fmtVoice(tot.voice) + " min" : "", tot.sms ? tot.sms + " msg" : ""].filter(Boolean).join(" · ")}</td><td class="num">${tot.charge ? cur(fromCents(tot.charge)) : "–"}</td></tr></tfoot></table></div>` +
    `<div class="row"><button class="btn btn-secondary btn-small" type="button" data-act="page" data-dir="-1"${u.page <= 1 ? " disabled" : ""}>Previous</button><span>Page ${u.page} of ${pages}</span><button class="btn btn-secondary btn-small" type="button" data-act="page" data-dir="1"${u.page >= pages ? " disabled" : ""}>Next</button></div>`;
}

function closedCycles() {
  const first = state.account.lines.map((l) => l.start_date.slice(0, 7)).sort()[0];
  const out = [];
  for (let c = addMonth(state.as_of.slice(0, 7), -1); c >= first && out.length < 24; c = addMonth(c, -1)) out.push(c);
  return out;
}

async function pageBills() {
  if (!state.account) return emptyState();
  const cycles = closedCycles();
  if (!cycles.length) return `<div class="card empty"><h1>No closed cycles yet</h1><p>Bills appear when a billing cycle has ended.</p></div>`;
  const bills = await Promise.all(cycles.map((c) => api("/api/bill", { account: state.account, cycle: c, as_of: state.as_of })));
  ui.bills = bills;
  if (!ui.billCycle || !cycles.includes(ui.billCycle)) ui.billCycle = cycles[0];
  const list = bills.map((b) => `<tr${b.cycle === ui.billCycle ? ' aria-current="true"' : ""}><td><button class="btn btn-secondary btn-small" type="button" data-act="open-bill" data-cycle="${b.cycle}">${cycleLabel(b.cycle)}</button></td><td class="num">${cur(b.total)}</td></tr>`).join("");
  const sel = bills.find((b) => b.cycle === ui.billCycle);
  const recTable = (ln) => `<table><thead><tr><th>Time</th><th>Type</th><th>Zone</th><th class="num">Quantity</th></tr></thead><tbody>${ln.records.map((r) => `<tr><td>${r.timestamp.replace("T", " ")}</td><td>${r.type}</td><td>${chip(r.zone)}</td><td class="num">${fmtQty(r.type, r.quantity)}</td></tr>`).join("")}</tbody></table>` +
    (ln.records_total > ln.records.length ? `<p class="hint">Showing ${ln.records.length} of ${ln.records_total} records.</p>` : "");
  const lineBill = (b) => `<h3>${esc(b.name)} · ${esc(b.line)}</h3><div class="table-wrap"><table><thead><tr><th>Charge</th><th class="num">Quantity × rate</th><th class="num">Amount</th></tr></thead><tbody>` +
    b.lines.map((ln) => `<tr><td>${ln.records_total ? `<details><summary>${esc(ln.label)}</summary><p class="hint">${esc(ln.detail)}</p>${recTable(ln)}</details>` : `${esc(ln.label)}<div class="hint">${esc(ln.detail)}</div>`}</td>` +
      `<td class="num">${ln.rate ? `${ln.quantity} ${esc(ln.unit)} × ${cur(ln.rate)}` : ln.quantity ? `${ln.quantity} ${esc(ln.unit)}` : ""}</td><td class="num">${cur(ln.amount)}</td></tr>`).join("") +
    `<tr><td>Subtotal</td><td></td><td class="num">${cur(b.subtotal)}</td></tr><tr><td>VAT (${esc(b.vat_rate)}%)</td><td></td><td class="num">${cur(b.vat)}</td></tr><tr class="total"><td>Total ${esc(b.name)}</td><td></td><td class="num">${cur(b.total)}</td></tr></tbody></table></div>`;
  return `<div class="page-head"><h1>Bills</h1></div><div class="grid bills-grid">` +
    `<div class="card no-print"><h2>Closed cycles</h2><table><thead><tr><th>Cycle</th><th class="num">Account total</th></tr></thead><tbody>${list}</tbody></table></div>` +
    `<div class="card" id="bill-detail"><div class="page-head"><h2>${cycleLabel(sel.cycle)}</h2><div class="row no-print"><button class="btn btn-secondary btn-small" type="button" data-act="download-csv">Download CSV</button><button class="btn btn-secondary btn-small" type="button" data-act="print">Print</button></div></div>` +
    `${sel.lines.map(lineBill).join("")}<h3>Account total ${cycleLabel(sel.cycle)}: <span class="key">${cur(sel.total)}</span></h3><p class="hint">Subtotal ${cur(sel.subtotal)} + VAT ${cur(sel.vat)}</p></div></div>`;
}

function billCsv(b) {
  const cell = (v) => { v = v === null || v === undefined ? "" : String(v); if (/^[=+\-@]/.test(v) && !/^-?\d+(\.\d+)?$/.test(v)) v = "'" + v; return `"${v.replace(/"/g, '""')}"`; };
  const rows = [["cycle", "line", "number", "description", "detail", "quantity", "unit", "rate", "amount"]];
  b.lines.forEach((l) => {
    l.lines.forEach((x) => rows.push([b.cycle, l.name, l.line, x.label, x.detail, x.quantity, x.unit, x.rate, x.amount]));
    rows.push([b.cycle, l.name, l.line, "Subtotal", "", "", "", "", l.subtotal], [b.cycle, l.name, l.line, `VAT ${l.vat_rate}%`, "", "", "", "", l.vat], [b.cycle, l.name, l.line, "Total", "", "", "", "", l.total]);
  });
  rows.push([b.cycle, "Account", "", "Account total", "", "", "", "", b.total]);
  return rows.map((r) => r.map(cell).join(",")).join("\r\n");
}

async function pageAddons() {
  if (!state.account) return emptyState();
  const cat = await getCatalog(), L = curLine(), cycle = state.as_of.slice(0, 7);
  const count = (id) => (L.addons || []).filter((a) => a.addon === id && a.cycle === cycle).length;
  const cards = cat.addons.map((a) => `<div class="card"><h2>${esc(a.name)}</h2><p class="big-figure">${cur(a.price)}</p><p>${esc(a.gives)}</p><p class="hint">One cycle · bought ${count(a.id)} of ${cat.max_per_cycle} times this cycle</p>` +
    `<button class="btn btn-primary" type="button" data-act="buy" data-addon="${a.id}"${count(a.id) >= cat.max_per_cycle ? " disabled" : ""}>Add to this cycle</button></div>`).join("");
  const mine = (L.addons || []).slice().sort((a, b) => (a.cycle < b.cycle ? 1 : -1));
  const name = (id) => cat.addons.find((a) => a.id === id);
  const list = mine.length ? `<div class="table-wrap"><table><thead><tr><th>Cycle</th><th>Add-on</th><th class="num">Price</th><th></th></tr></thead><tbody>` +
    mine.map((a) => `<tr><td>${cycleLabel(a.cycle)}</td><td>${esc(name(a.addon).name)}</td><td class="num">${cur(name(a.addon).price)}</td><td class="num">${a.cycle === cycle ? `<button class="btn btn-secondary btn-small" type="button" data-act="remove-addon" data-addon="${a.addon}" data-cycle="${a.cycle}">Remove</button>` : `<span class="hint">Closed cycle</span>`}</td></tr>`).join("") + `</tbody></table></div>`
    : `<p>No add-ons bought yet. Pick one above.</p>`;
  return `<div class="page-head"><h1>Add-ons · ${esc(L.name)}</h1></div><div class="stack"><div class="grid auto">${cards}</div><div class="card"><h2>Bought add-ons</h2>${list}<p class="hint">An add-on can be removed only in the cycle it was bought. Sample app: no payment is taken.</p></div></div>`;
}

async function pagePlans() {
  if (!state.account) return emptyState();
  const cat = await getCatalog(), L = curLine();
  const adv = await api("/api/advisor", { account: state.account, line: L.msisdn, as_of: state.as_of });
  ui.advice = adv;
  const lim = (v, unit) => (v === null ? "Unlimited" : v.toLocaleString("en-GB") + unit);
  const cards = cat.plans.map((p) => `<div class="card plan-card${p.id === adv.current_plan ? " current" : ""}"><h2>${esc(p.name)} ${p.id === adv.current_plan ? '<span class="chip chip-current">Current plan</span>' : ""}</h2>` +
    `<p class="big-figure">${cur(p.monthly_fee)}<span class="hint"> / month</span></p><ul><li>Data: ${p.data_mb === null ? "Unlimited (fair use 200 GB)" : fmtData(p.data_mb)}</li><li>Minutes: ${lim(p.minutes, "")}</li><li>SMS: ${lim(p.sms, "")}</li></ul></div>`).join("");
  const head = adv.cycles.map((c) => `<th class="num" scope="col">${cycleLabel(c)}</th>`).join("");
  const rows = adv.plans.map((p) => `<tr><th scope="row">${esc(p.name)} ${p.plan === adv.recommended ? '<span class="chip">Best</span>' : ""}</th>${p.costs.map((c) => `<td class="num">${cur(c)}</td>`).join("")}<td class="num"><strong>${p.average ? cur(p.average) : "–"}</strong></td></tr>`).join("");
  const advisor = `<div class="card"><h2>Plan advisor for ${esc(L.name)}</h2><div class="table-wrap"><table><caption class="sr-only">Cost of each plan in the last closed cycles</caption><thead><tr><th scope="col">Plan</th>${head}<th class="num" scope="col">Monthly average</th></tr></thead><tbody>${rows}</tbody></table></div>` +
    `<p class="hint">Costs use your home and zone 1 usage, no add-ons, no roaming, no discount, before VAT.</p><p><strong>${esc(adv.message)}</strong>${adv.recommended && adv.recommended !== adv.current_plan && adv.saving !== "0.00" ? ` (${cur(adv.saving)} a month)` : ""}</p>` +
    `<button class="btn btn-primary" type="button" data-act="change-plan">Change plan</button></div>`;
  return `<div class="page-head"><h1>Plans</h1></div><div class="stack"><div class="grid cols-3">${cards}</div>${advisor}</div>`;
}

function pageSettings() {
  const hasAcc = !!state.account;
  return `<div class="page-head"><h1>Settings</h1></div><div class="grid cols-2"><div class="card"><h2>Display and billing</h2>` +
    `<div class="field"><label for="s-asof">As-of date (the app's "today")</label><input id="s-asof" type="date" data-setting="as_of" value="${esc(state.as_of)}"></div>` +
    `<div class="field"><label for="s-cur">Currency symbol</label><input id="s-cur" type="text" maxlength="3" data-setting="currency" value="${esc(state.currency)}"></div>` +
    `<div class="field"><label for="s-vat">VAT rate (%)</label><input id="s-vat" type="number" min="0" max="100" step="0.01" data-setting="vat" value="${hasAcc ? esc(state.account.vat_rate) : 20}"${hasAcc ? "" : " disabled"}>${hasAcc ? "" : '<span class="hint">Load sample data first.</span>'}</div>` +
    `<div class="field"><label for="s-theme">Theme</label><select id="s-theme" data-setting="theme"><option value="system"${state.theme === "system" ? " selected" : ""}>System</option><option value="light"${state.theme === "light" ? " selected" : ""}>Light</option><option value="dark"${state.theme === "dark" ? " selected" : ""}>Dark</option></select></div></div>` +
    `<div class="card"><h2>Data</h2><p>Everything is stored in this browser only. The server keeps nothing.</p><div class="row"><button class="btn btn-primary" type="button" data-act="load-sample">Load sample data</button><button class="btn btn-secondary" type="button" data-act="reset"${hasAcc ? "" : " disabled"}>Reset all data</button></div></div></div>`;
}

const PAGES = { overview: pageOverview, usage: pageUsage, bills: pageBills, addons: pageAddons, plans: pagePlans, settings: async () => pageSettings() };

/* ---------------------------------------------------------------- router and header */
function renderHeader() {
  const sel = $("#line-select");
  if (state.account) {
    sel.disabled = false;
    sel.innerHTML = state.account.lines.map((l) => `<option value="${esc(l.msisdn)}"${l.msisdn === (curLine() || {}).msisdn ? " selected" : ""}>${esc(l.name)} · ${esc(l.msisdn)}</option>`).join("");
  } else { sel.disabled = true; sel.innerHTML = "<option>No account loaded</option>"; }
  $("#asof").textContent = "As of " + fmtDate(state.as_of);
}
const pageName = () => { const n = location.hash.replace(/^#\//, ""); return PAGES[n] ? n : "overview"; };
let routeToken = 0;
async function route(focus) {
  const name = pageName(), token = ++routeToken, main = $("#main");
  document.querySelectorAll("#tabs a").forEach((a) => (a.dataset.page === name ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  renderHeader();
  main.innerHTML = skeleton();
  try {
    const html = await PAGES[name]();
    if (token !== routeToken) return;
    main.innerHTML = html;
    if (name === "usage") drawUsage();
  } catch (e) {
    if (token === routeToken) main.innerHTML = `<div class="card empty"><h1>Something went wrong</h1><p>${esc(e.message)}</p><button class="btn btn-primary" type="button" data-act="retry">Try again</button></div>`;
  }
  if (focus) $("#main").focus({ preventScroll: true });
}

/* ---------------------------------------------------------------- actions */
async function loadSample() {
  const res = await fetch("/api/sample");
  if (!res.ok) throw new Error("Could not load the sample data.");
  const s = await res.json();
  state.account = s.account; state.as_of = s.as_of; state.line = s.selected_line; state.currency = s.currency;
  Object.assign(ui.usage, { line: null }); ui.billCycle = null;
  saveState();
  toast("Sample data loaded. Line Sam is selected.");
  await route();
}

function buyDialog(addonId) {
  const a = catalog.addons.find((x) => x.id === addonId), L = curLine(), cycle = state.as_of.slice(0, 7);
  confirmDialog("Add to this cycle", `<p>Add <strong>${esc(a.name)}</strong> for <strong>${cur(a.price)}</strong> (before VAT) to <strong>${esc(L.name)}</strong> for ${cycleLabel(cycle)}?</p><p>${esc(a.gives)}</p><p class="hint">Sample app: no payment is taken.</p>`, "Add", async () => {
    const res = await api("/api/addon/add", { account: state.account, line: L.msisdn, addon: addonId, cycle });
    state.account = res.account; saveState(); toast(`${a.name} added to ${cycleLabel(cycle)}.`); route();
  });
}

async function changePlanDialog() {
  const cat = await getCatalog(), L = curLine(), adv = ui.advice, next = nextCycleFirst();
  const others = cat.plans.filter((p) => p.id !== adv.current_plan);
  let preview = null;
  const body = `<div class="field"><label for="cp-plan">New plan</label><select id="cp-plan">${others.map((p) => `<option value="${p.id}"${p.id === adv.recommended ? " selected" : ""}>${esc(p.name)} (${cur(p.monthly_fee)})</option>`).join("")}</select></div>` +
    `<fieldset class="field"><legend>Effective date</legend><label><input type="radio" name="cp-date" value="${state.as_of}" checked> Today, ${fmtDate(state.as_of)}</label><label><input type="radio" name="cp-date" value="${next}"> First day of next cycle, ${fmtDate(next)}</label></fieldset><div id="cp-preview" aria-live="polite"></div>`;
  const refresh = async () => {
    const box = $("#cp-preview");
    try {
      preview = await api("/api/plan/change", { account: state.account, line: L.msisdn, plan: $("#cp-plan").value, effective_date: dlg.querySelector('input[name="cp-date"]:checked').value, as_of: state.as_of });
      const al = preview.new.allowances;
      box.innerHTML = `<table><tbody><tr><th scope="row">${esc(preview.old.name)} (current), ${plural(preview.old.days, "day")}</th><td class="num">${cur(preview.old.fee_prorated)}</td></tr><tr><th scope="row">${esc(preview.new.name)} (new), ${plural(preview.new.days, "day")}</th><td class="num">${cur(preview.new.fee_prorated)}</td></tr></tbody></table>` +
        `<p class="hint">Pro-rated fees for ${cycleLabel(preview.cycle)}, before VAT, by days.</p><p><strong>New allowances:</strong> data ${al.data_mb === null ? "Unlimited" : fmtData(al.data_mb)}, minutes ${al.minutes === null ? "Unlimited" : al.minutes}, SMS ${al.sms === null ? "Unlimited" : al.sms}.</p>`;
    } catch (e) { preview = null; box.innerHTML = `<p class="alert alert-danger">${esc(e.message)}</p>`; }
  };
  openDialog("Change plan", body, [{ label: "Cancel" }, { label: "Confirm change", primary: true, fn: async () => {
    if (!preview) { toast("Choose a valid plan and date first.", "error"); return false; }
    state.account = preview.account; saveState(); toast(`Plan change to ${preview.new.name} saved, effective ${fmtDate(preview.effective_date)}.`); route();
  } }], () => { dlg.onchange = refresh; refresh(); });
}

async function previewImport(file) {
  const box = $("#import-preview");
  if (file.size > 1024 * 1024) { box.innerHTML = `<p class="alert alert-danger">The file is larger than 1 MB.</p>`; return; }
  const csv = await file.text();
  try {
    const p = await api("/api/usage/import/preview", { account: state.account, csv });
    ui.imp = csv;
    box.innerHTML = `<p><strong>${plural(p.valid, "valid row")}</strong>, ${plural(p.duplicates, "duplicate")} (skipped), ${plural(p.errors.length, "error")}.</p>` +
      (p.errors.length ? `<ul class="alerts">${p.errors.slice(0, 50).map((e) => `<li class="alert alert-danger">Row ${e.row}: ${esc(e.message)}</li>`).join("")}</ul>${p.errors.length > 50 ? `<p class="hint">First 50 errors shown.</p>` : ""}` : "") +
      (p.valid ? `<button class="btn btn-primary" type="button" data-act="do-import">Import ${plural(p.valid, "row")}</button>` : `<p>Nothing to import.</p>`);
  } catch (e) { box.innerHTML = `<p class="alert alert-danger">${esc(e.message)}</p>`; }
}

const actions = {
  "load-sample": () => {
    if (!state.account) return loadSample().catch((e) => toast(e.message, "error"));
    confirmDialog("Load sample data", "<p>This replaces the data in this browser with the sample account.</p>", "Load sample data", () => loadSample());
  },
  retry: () => route(),
  buy: async (el) => { await getCatalog(); buyDialog(el.dataset.addon); },
  "remove-addon": async (el) => {
    const cat = await getCatalog(), a = cat.addons.find((x) => x.id === el.dataset.addon), L = curLine();
    confirmDialog("Remove add-on", `<p>Remove <strong>${esc(a.name)}</strong> from ${esc(L.name)} for ${cycleLabel(el.dataset.cycle)}?</p>`, "Remove", async () => {
      const res = await api("/api/addon/remove", { account: state.account, line: L.msisdn, addon: a.id, cycle: el.dataset.cycle, as_of: state.as_of });
      state.account = res.account; saveState(); toast(`${a.name} removed.`); route();
    });
  },
  "change-plan": () => changePlanDialog(),
  "open-bill": (el) => { ui.billCycle = el.dataset.cycle; route(); },
  "download-csv": () => {
    const b = ui.bills.find((x) => x.cycle === ui.billCycle);
    const url = URL.createObjectURL(new Blob(["﻿" + billCsv(b)], { type: "text/csv;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url; a.download = `mytelco-bill-${b.cycle}.csv`; document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
    toast("Bill CSV downloaded.");
  },
  print: () => window.print(),
  sort: (el) => { const u = ui.usage; u.dir = u.sort === el.dataset.sort && u.dir === "asc" ? "desc" : "asc"; u.sort = el.dataset.sort; drawUsage(); },
  page: (el) => { ui.usage.page += Number(el.dataset.dir); drawUsage(); },
  "clear-filters": () => { Object.assign(ui.usage, { type: "", zone: "", q: "", page: 1 }); route(); },
  "do-import": async () => {
    try {
      const res = await api("/api/usage/import", { account: state.account, csv: ui.imp });
      state.account = res.account; saveState();
      toast(`Imported ${plural(res.imported, "row")}, skipped ${plural(res.duplicates, "duplicate")}.`);
      route();
    } catch (e) { toast(e.message, "error"); }
  },
  reset: () => openDialog("Reset all data", `<p>This removes the account, add-ons and settings from this browser.</p><div class="field"><label for="reset-text">Type RESET to confirm</label><input id="reset-text" type="text" autocomplete="off"></div>`,
    [{ label: "Cancel" }, { label: "Reset all data", primary: true, fn: () => {
      if ($("#reset-text").value !== "RESET") { toast("Type RESET to confirm.", "error"); return false; }
      Object.assign(state, DEFAULTS, { theme: state.theme }); ui.usage.line = null; ui.billCycle = null; saveState(); applyTheme(); toast("All data was reset."); route();
    } }]),
};

$("#main").addEventListener("click", (e) => {
  const el = e.target.closest("[data-act]");
  if (el && actions[el.dataset.act]) Promise.resolve(actions[el.dataset.act](el)).catch((err) => toast(err.message, "error"));
});
$("#main").addEventListener("change", (e) => {
  const t = e.target;
  if (t.dataset.usage) {
    const u = ui.usage; u[t.dataset.usage] = t.value; u.page = 1;
    if (t.dataset.usage === "cycle") route(); else drawUsage();
  } else if (t.dataset.setting) applySetting(t);
  else if (t.id === "csv-file" && t.files[0]) previewImport(t.files[0]);
});
$("#main").addEventListener("input", (e) => {
  if (e.target.dataset.usage === "q") { ui.usage.q = e.target.value.trim(); ui.usage.page = 1; drawUsage(); }
});

function applySetting(t) {
  const k = t.dataset.setting, v = t.value.trim();
  if (k === "as_of") {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(v) || isNaN(Date.parse(v))) { toast("Enter a real date.", "error"); t.value = state.as_of; return; }
    state.as_of = v; ui.usage.line = null; ui.billCycle = null;
  } else if (k === "currency") {
    if (!v || v.length > 3) { toast("The currency symbol has 1 to 3 characters.", "error"); t.value = state.currency; return; }
    state.currency = v;
  } else if (k === "vat") {
    const n = Number(v);
    if (v === "" || !(n >= 0 && n <= 100)) { toast("VAT must be a number from 0 to 100.", "error"); t.value = state.account.vat_rate; return; }
    state.account = Object.assign({}, state.account, { vat_rate: n });
  } else if (k === "theme") { state.theme = v; applyTheme(); }
  saveState(); renderHeader(); toast("Setting saved.");
}

$("#line-select").addEventListener("change", (e) => { state.line = e.target.value; saveState(); route(); });
$("#theme-toggle").addEventListener("click", () => {
  const dark = state.theme === "dark" || (state.theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  state.theme = dark ? "light" : "dark"; applyTheme(); saveState(); toast(`Theme: ${state.theme}.`);
});
window.addEventListener("hashchange", () => route(true));

loadState();
applyTheme();
route();

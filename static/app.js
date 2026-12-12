"use strict";
// SplitFair page. State lives in this page only (nothing is stored). User text is only ever set with textContent.

// EXAMPLE-BEGIN
const EXAMPLE = {"group": ["Ana", "Bo", "Cy", "Dee"], "expenses": [
  {"description": "Cabin", "amount": "400.00", "payer": "Ana", "split": {"type": "equal", "participants": ["Ana", "Bo", "Cy", "Dee"]}},
  {"description": "Groceries", "amount": "90.00", "payer": "Bo", "split": {"type": "equal", "participants": ["Ana", "Bo", "Cy"]}},
  {"description": "Fuel", "amount": "60.00", "payer": "Cy", "split": {"type": "weights", "weights": {"Ana": 1, "Bo": 1, "Cy": 1, "Dee": 3}}},
  {"description": "Dinner", "amount": "120.00", "payer": "Dee", "split": {"type": "exact", "shares": {"Ana": "20.00", "Bo": "30.00", "Cy": "30.00", "Dee": "40.00"}}},
  {"description": "Museum", "amount": "10.00", "payer": "Ana", "split": {"type": "equal", "participants": ["Bo", "Cy", "Dee"]}}
]};
// EXAMPLE-END

const $ = (id) => document.getElementById(id);
let expenses = [];          // expense objects exactly as the API expects them
let expenseErrors = {};     // index -> [messages]

function el(tag, text, attrs) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  for (const k in (attrs || {})) e.setAttribute(k, attrs[k]);
  return e;
}

function groupNames() {
  const lines = $("group-names").value.split("\n").map((s) => s.trim());
  while (lines.length && lines[lines.length - 1] === "") lines.pop();
  return lines;
}

function clearErrors() {
  document.querySelectorAll(".error").forEach((n) => { n.textContent = ""; });
}

async function callApi(group, exps) {
  const res = await fetch("/api/settle", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({group: group, expenses: exps}),
  });
  return {ok: res.ok, body: await res.json()};
}

// ---- participants rows of the form
function renderParticipants() {
  const names = groupNames().filter((n) => n);
  const type = $("split-type").value;
  const keepPayer = $("payer").value;
  const payer = $("payer");
  payer.textContent = "";
  names.forEach((n) => payer.appendChild(el("option", n, {value: n})));
  if (names.includes(keepPayer)) payer.value = keepPayer;
  const box = $("participant-rows");
  box.textContent = "";
  $("participants-legend").textContent = type === "equal" ? "Shared between" :
    type === "weights" ? "Shared between, with a weight from 1 to 100" : "Shared between, with each exact share";
  names.forEach((n, i) => {
    const row = el("div", undefined, {"class": "prow"});
    const cb = el("input", undefined, {type: "checkbox", id: "p-" + i, "data-name": n});
    cb.checked = type === "equal";
    row.appendChild(cb);
    row.appendChild(el("label", n, {"for": "p-" + i, "class": "pname"}));
    if (type !== "equal") {
      row.appendChild(el("label", type === "weights" ? "Weight for " + n : "Share for " + n, {"for": "v-" + i, "class": "sr"}));
      const v = el("input", undefined, {type: "text", id: "v-" + i, inputmode: "decimal", autocomplete: "off"});
      if (type === "weights") v.value = "1";
      row.appendChild(v);
    }
    box.appendChild(row);
  });
}

function readForm() {
  const type = $("split-type").value;
  const exp = {description: $("description").value, amount: $("amount").value.trim(), payer: $("payer").value};
  const rows = Array.from($("participant-rows").querySelectorAll(".prow"));
  const chosen = rows.filter((r) => r.querySelector("input[type=checkbox]").checked);
  const nameOf = (r) => r.querySelector("input[type=checkbox]").getAttribute("data-name");
  if (type === "equal") {
    exp.split = {type: type, participants: chosen.map(nameOf)};
  } else if (type === "weights") {
    const w = {};
    chosen.forEach((r) => {
      const t = r.querySelector("input[type=text]").value.trim();
      w[nameOf(r)] = /^-?\d+$/.test(t) ? parseInt(t, 10) : t;
    });
    exp.split = {type: type, weights: w};
  } else {
    const s = {};
    chosen.forEach((r) => { s[nameOf(r)] = r.querySelector("input[type=text]").value.trim(); });
    exp.split = {type: type, shares: s};
  }
  return exp;
}

// Put API errors next to what they belong to. Returns true if any error was shown.
function showFormErrors(errors, i) {
  const prefix = "expenses[" + i + "]";
  const put = (id, msg) => { const n = $(id); n.textContent = n.textContent ? n.textContent + " " + msg : msg; };
  errors.forEach((e) => {
    if (e.path.startsWith("group")) {
      const m = /^group\[(\d+)\]/.exec(e.path);
      put("err-group", (m ? "Line " + (parseInt(m[1], 10) + 1) + ": " : "") + e.message + ".");
    } else if (e.path.startsWith(prefix + ".description")) put("err-description", e.message + ".");
    else if (e.path.startsWith(prefix + ".amount")) put("err-amount", e.message + ".");
    else if (e.path.startsWith(prefix + ".payer")) put("err-payer", e.message + ".");
    else if (e.path.startsWith(prefix + ".split")) put("err-split", e.message + ".");
    else put("err-result", e.message + ".");
  });
}

async function addExpense(ev) {
  ev.preventDefault();
  clearErrors();
  const exp = readForm();
  const r = await callApi(groupNames(), [exp]);
  if (!r.ok) { showFormErrors(r.body.errors || [], 0); return; }
  expenses.push(exp);
  expenseErrors = {};
  $("description").value = "";
  $("amount").value = "";
  renderExpenses();
  $("description").focus();
}

// ---- expense list
function describeSplit(s) {
  if (s.type === "equal") return "equal: " + s.participants.join(", ");
  if (s.type === "weights") return "weights: " + Object.keys(s.weights).map((k) => k + " " + s.weights[k]).join(", ");
  return "exact: " + Object.keys(s.shares).map((k) => k + " " + s.shares[k]).join(", ");
}

function renderExpenses() {
  const list = $("expense-list");
  list.textContent = "";
  $("no-expenses").hidden = expenses.length > 0;
  expenses.forEach((e, i) => {
    const li = el("li");
    li.appendChild(el("span", e.description + " (" + e.amount + ") paid by " + e.payer + ", " + describeSplit(e.split) + " "));
    const b = el("button", "Remove", {type: "button", "class": "secondary", "aria-label": "Remove expense " + (i + 1) + ": " + e.description});
    b.addEventListener("click", () => {
      expenses.splice(i, 1); expenseErrors = {}; renderExpenses(); $("result-body").textContent = "";
      $("settle").focus();
    });
    li.appendChild(b);
    const errs = el("p", undefined, {"class": "error", role: "alert"});
    errs.textContent = (expenseErrors[i] || []).join(" ");
    li.appendChild(errs);
    list.appendChild(li);
  });
}

// ---- settle
function renderResult(r) {
  const body = $("result-body");
  body.textContent = "";
  body.appendChild(el("p", r.message, {"class": r.payments.length ? "" : "settled"}));
  const t = el("table");
  t.appendChild(el("caption", "Balances (positive: is owed money, negative: owes money)"));
  const head = el("tr");
  ["Person", "Paid", "Share", "Balance"].forEach((h, k) => head.appendChild(el("th", h, {scope: "col", "class": k ? "num" : ""})));
  t.appendChild(head);
  r.balances.forEach((b) => {
    const tr = el("tr");
    tr.appendChild(el("td", b.name));
    tr.appendChild(el("td", b.paid, {"class": "num"}));
    tr.appendChild(el("td", b.share, {"class": "num"}));
    tr.appendChild(el("td", b.balance, {"class": "num " + (b.balance.startsWith("-") ? "neg" : b.balance === "0.00" ? "" : "pos")}));
    t.appendChild(tr);
  });
  body.appendChild(t);
  if (r.payments.length) {
    body.appendChild(el("h3", "Payments"));
    const ul = el("ul", undefined, {id: "payments"});
    r.payments.forEach((p) => ul.appendChild(el("li", p.from + " pays " + p.to + " " + p.amount)));
    body.appendChild(ul);
  }
}

async function settle() {
  clearErrors();
  expenseErrors = {};
  $("result-body").textContent = "";
  const r = await callApi(groupNames(), expenses);
  if (!r.ok) {
    (r.body.errors || []).forEach((e) => {
      const m = /^expenses\[(\d+)\]/.exec(e.path);
      if (m) {
        const i = parseInt(m[1], 10);
        (expenseErrors[i] = expenseErrors[i] || []).push(e.message + ".");
      } else if (e.path.startsWith("group")) {
        showFormErrors([e], -1);
      } else {
        $("err-result").textContent += e.message + ". ";
      }
    });
    renderExpenses();
    return;
  }
  renderExpenses();
  renderResult(r.body);
}

function loadExample() {
  clearErrors();
  $("group-names").value = EXAMPLE.group.join("\n");
  expenses = JSON.parse(JSON.stringify(EXAMPLE.expenses));
  expenseErrors = {};
  renderParticipants();
  renderExpenses();
  $("result-body").textContent = "";
  $("settle").focus();
}

$("group-names").addEventListener("input", renderParticipants);
$("split-type").addEventListener("change", renderParticipants);
$("form").addEventListener("submit", addExpense);
$("settle").addEventListener("click", settle);
$("load-example").addEventListener("click", loadExample);
renderParticipants();
renderExpenses();

/* Spendwise single-page app. Plain JavaScript, no libraries. All numbers come from the server API (/api/*);
   this file stores data in localStorage, draws the pages and the SVG charts. */
(function () {
  'use strict';

  var STORE = 'spendwise.v1';
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DEFAULT_CATS = {
    expense: ['Housing', 'Food', 'Transport', 'Utilities', 'Health', 'Entertainment', 'Shopping', 'Other'],
    income: ['Salary', 'Freelance', 'Other income']
  };
  var PALETTE = ['#4F46E5', '#0284C7', '#0D9488', '#D97706', '#DB2777', '#7C3AED', '#64748B', '#65A30D', '#C2410C', '#0891B2'];
  var ROUTES = ['dashboard', 'transactions', 'budgets', 'goals', 'import', 'settings'];

  // ------------------------------------------------------------------ helpers
  function clone(x) { return JSON.parse(JSON.stringify(x)); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function uid() { return 'x' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7); }
  function currentMonth() { var d = new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1); }
  function today() { var d = new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function monthName(m) { return MONTHS[parseInt(m.slice(5, 7), 10) - 1] + ' ' + m.slice(0, 4); }
  function monthOnly(m) { return MONTHS[parseInt(m.slice(5, 7), 10) - 1]; }
  function addMonths(m, n) {
    var idx = parseInt(m.slice(0, 4), 10) * 12 + parseInt(m.slice(5, 7), 10) - 1 + n;
    return Math.floor(idx / 12) + '-' + pad(idx % 12 + 1);
  }
  function toCents(s) {
    var m = /^(-)?(\d+)(?:\.(\d{1,2}))?$/.exec(String(s).trim());
    if (!m) { return null; }
    var c = parseInt(m[2], 10) * 100 + parseInt(((m[3] || '0') + '00').slice(0, 2), 10);
    return m[1] ? -c : c;
  }
  function fromCents(c) {
    var neg = c < 0; c = Math.abs(c);
    var f = c % 100;
    return (neg ? '-' : '') + Math.floor(c / 100) + '.' + (f < 10 ? '0' : '') + f;
  }
  function money(s) {
    s = String(s);
    var neg = s.charAt(0) === '-';
    if (neg) { s = s.slice(1); }
    var p = s.split('.');
    var whole = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return (neg ? '−' : '') + state.settings.currency + whole + '.' + (p[1] || '00');
  }
  function signed(amount, type) { return (type === 'income' ? '+' : '−') + money(amount); }

  function h(tag, props) {
    var el = document.createElement(tag);
    var deferred = {};
    props = props || {};
    Object.keys(props).forEach(function (k) {
      var v = props[k];
      if (v === null || v === undefined || v === false) { return; }
      if (k === 'class') { el.className = v; }
      else if (k === 'text') { el.textContent = v; }
      else if (k.slice(0, 2) === 'on') { el.addEventListener(k.slice(2), v); }
      else if (k === 'value' || k === 'checked' || k === 'disabled') { deferred[k] = v; }
      else { el.setAttribute(k, v === true ? '' : v); }
    });
    for (var i = 2; i < arguments.length; i++) { append(el, arguments[i]); }
    Object.keys(deferred).forEach(function (k) { el[k] = deferred[k]; });
    return el;
  }
  function append(el, c) {
    if (c === null || c === undefined || c === false) { return; }
    if (Array.isArray(c)) { c.forEach(function (x) { append(el, x); }); }
    else if (c.nodeType) { el.appendChild(c); }
    else { el.appendChild(document.createTextNode(String(c))); }
  }
  var SVGNS = 'http://www.w3.org/2000/svg';
  function svg(tag, attrs) {
    var el = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach(function (k) { el.setAttribute(k, attrs[k]); });
    for (var i = 2; i < arguments.length; i++) { append(el, arguments[i]); }
    return el;
  }
  function clear(el) { while (el.firstChild) { el.removeChild(el.firstChild); } }
  function srTable(caption, head, rows) {
    var html = '<table class="sr-only"><caption>' + esc(caption) + '</caption><thead><tr>' +
      head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) { return '<tr>' + r.map(function (c) { return '<td>' + esc(c) + '</td>'; }).join('') + '</tr>'; }).join('') +
      '</tbody></table>';
    var d = document.createElement('div');
    d.innerHTML = html;
    return d.firstChild;
  }

  // ------------------------------------------------------------------ state
  function defaults() {
    return {
      month: currentMonth(), transactions: [], recurring: [], budgets: {}, goals: [],
      categories: clone(DEFAULT_CATS), settings: { currency: '€', weekStart: 'monday', theme: 'system' }
    };
  }
  function normalizeState(raw) {
    var d = defaults();
    if (!raw || typeof raw !== 'object') { return d; }
    ['transactions', 'recurring', 'goals'].forEach(function (k) { if (Array.isArray(raw[k])) { d[k] = raw[k]; } });
    if (raw.budgets && typeof raw.budgets === 'object' && !Array.isArray(raw.budgets)) { d.budgets = raw.budgets; }
    if (typeof raw.month === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(raw.month)) { d.month = raw.month; }
    if (raw.categories && Array.isArray(raw.categories.expense) && Array.isArray(raw.categories.income)) { d.categories = raw.categories; }
    if (raw.settings && typeof raw.settings === 'object') {
      d.settings.currency = typeof raw.settings.currency === 'string' && raw.settings.currency ? raw.settings.currency.slice(0, 3) : d.settings.currency;
      d.settings.weekStart = raw.settings.weekStart === 'sunday' ? 'sunday' : 'monday';
      d.settings.theme = ['light', 'dark', 'system'].indexOf(raw.settings.theme) >= 0 ? raw.settings.theme : 'system';
    }
    return d;
  }
  function load() {
    try { return normalizeState(JSON.parse(localStorage.getItem(STORE))); } catch (e) { return defaults(); }
  }
  function persist() {
    try { localStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { toast('Could not save in this browser'); }
  }
  var state = load();
  var view = {
    report: null, listing: null, seq: 0, selected: {}, refocus: null, preview: null, previewCsv: '',
    filters: { search: '', type: '', category: '', min: '', max: '', sort: 'date', dir: 'desc', page: 1 }
  };

  function payload(s) {
    s = s || state;
    return { month: s.month, transactions: s.transactions, recurring: s.recurring, budgets: s.budgets, goals: s.goals, categories: s.categories };
  }
  function allCategories() { return state.categories.expense.concat(state.categories.income); }
  function catColor(name) {
    var i = allCategories().indexOf(name);
    return PALETTE[(i < 0 ? 0 : i) % PALETTE.length];
  }
  function chip(name) {
    return h('span', { class: 'chip' }, h('span', { class: 'swatch', style: 'background:' + catColor(name), 'aria-hidden': 'true' }), name);
  }

  // ------------------------------------------------------------------ API
  function api(path, body, asText) {
    var opts = body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
    return fetch(path, opts).then(function (r) {
      return r.text().then(function (text) {
        var data = null;
        if (!asText || !r.ok) { try { data = JSON.parse(text); } catch (e) { data = null; } }
        if (!r.ok) {
          throw { status: r.status, errors: (data && data.errors) || [{ path: '', message: 'The server could not handle the request (' + r.status + ').' }] };
        }
        return asText ? text : data;
      });
    }, function () {
      throw { status: 0, errors: [{ path: '', message: 'Cannot reach the server. Check your connection.' }] };
    });
  }
  function errText(err) { return (err && err.errors && err.errors[0] && err.errors[0].message) || 'Something went wrong.'; }

  // ------------------------------------------------------------------ toasts, theme
  function toast(message, action) {
    var box = document.getElementById('toasts');
    var t = h('div', { class: 'toast' }, h('span', { text: message }));
    if (action) {
      t.appendChild(h('button', { type: 'button', text: action.label, onclick: function () { action.fn(); remove(); } }));
    }
    function remove() { if (t.parentNode) { t.parentNode.removeChild(t); } }
    box.appendChild(t);
    setTimeout(remove, 4000);
  }
  var media = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  function resolvedTheme() {
    var t = state.settings.theme;
    if (t === 'system') { return media && media.matches ? 'dark' : 'light'; }
    return t;
  }
  function applyTheme() {
    var r = resolvedTheme();
    document.documentElement.setAttribute('data-theme', r);
    var btn = document.getElementById('theme-toggle');
    btn.setAttribute('aria-label', r === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
    document.getElementById('theme-icon').textContent = r === 'dark' ? '☀' : '☾';
  }
  if (media && media.addEventListener) { media.addEventListener('change', applyTheme); }

  // ------------------------------------------------------------------ modal
  function focusables(root) {
    return Array.prototype.filter.call(root.querySelectorAll('input, select, textarea, button, a[href], [tabindex]'), function (el) {
      return !el.disabled && el.getAttribute('tabindex') !== '-1' && el.offsetParent !== null;
    });
  }
  /* cfg: {title, message, fields:[{name,label,kind,options,value,hint,placeholder}], submit, onSubmit(values)->errors|null|Promise, onChange(name, values, form)} */
  function openModal(cfg) {
    var opener = document.activeElement;
    var root = document.getElementById('modal-root');
    var general = h('div', { class: 'form-error', role: 'alert' });
    var controls = {};
    var form = h('form', { novalidate: 'novalidate' });
    form.appendChild(general);
    if (cfg.message) { form.appendChild(h('p', { text: cfg.message })); }
    (cfg.fields || []).forEach(function (f) {
      var id = 'f-' + f.name;
      var input;
      if (f.kind === 'select') {
        input = h('select', { id: id, name: f.name }, (f.options || []).map(function (o) {
          var opt = typeof o === 'string' ? { value: o, label: o } : o;
          return h('option', { value: opt.value, text: opt.label });
        }));
      } else if (f.kind === 'textarea') {
        input = h('textarea', { id: id, name: f.name, rows: '3' });
      } else {
        input = h('input', { id: id, name: f.name, type: f.kind || 'text', autocomplete: 'off', placeholder: f.placeholder || null,
          inputmode: f.kind === 'money' ? 'decimal' : null });
        if (f.kind === 'money') { input.type = 'text'; }
      }
      if (f.value !== undefined && f.value !== null) { input.value = f.value; }
      input.setAttribute('aria-describedby', 'err-' + f.name);
      input.addEventListener('change', function () { if (cfg.onChange) { cfg.onChange(f.name, values(), controls); } });
      controls[f.name] = input;
      form.appendChild(h('div', { class: 'field' },
        h('label', { for: id, text: f.label }),
        f.hint ? h('span', { class: 'muted', text: f.hint, style: 'font-size:13px' }) : null,
        input, h('div', { class: 'error', id: 'err-' + f.name })));
    });
    var submitBtn = h('button', { type: 'submit', class: 'btn primary', text: cfg.submit || 'Save' });
    form.appendChild(h('div', { class: 'modal-actions' },
      h('button', { type: 'button', class: 'btn', text: 'Cancel', onclick: close }), submitBtn));

    function values() {
      var v = {};
      Object.keys(controls).forEach(function (k) { v[k] = controls[k].value; });
      return v;
    }
    function showErrors(errs) {
      general.textContent = '';
      Object.keys(controls).forEach(function (k) {
        document.getElementById('err-' + k).textContent = '';
        controls[k].removeAttribute('aria-invalid');
      });
      var firstBad = null;
      (errs || []).forEach(function (e) {
        var slot = e.field && document.getElementById('err-' + e.field);
        if (slot) {
          slot.textContent = e.message;
          controls[e.field].setAttribute('aria-invalid', 'true');
          firstBad = firstBad || controls[e.field];
        } else { general.textContent = e.message; }
      });
      if (firstBad) { firstBad.focus(); }
    }
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      submitBtn.disabled = true;
      Promise.resolve(cfg.onSubmit(values())).then(function (errs) {
        submitBtn.disabled = false;
        if (errs && errs.length) { showErrors(errs); } else { close(); }
      }, function (err) { submitBtn.disabled = false; showErrors([{ message: errText(err) }]); });
    });
    var backdrop = h('div', { class: 'modal-backdrop' },
      h('div', { class: 'modal', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'modal-title' },
        h('h2', { id: 'modal-title', text: cfg.title }), form));
    backdrop.addEventListener('mousedown', function (e) { if (e.target === backdrop) { close(); } });
    backdrop.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); close(); return; }
      if (e.key !== 'Tab') { return; }
      var f = focusables(backdrop);                       // focus trap
      if (!f.length) { return; }
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    function close() {
      if (backdrop.parentNode) { backdrop.parentNode.removeChild(backdrop); }
      if (opener && opener.focus && document.body.contains(opener)) { opener.focus(); }
    }
    root.appendChild(backdrop);
    var firstField = focusables(form)[0];
    if (firstField) { firstField.focus(); }
    return { close: close, controls: controls };
  }
  function confirmDialog(title, message, label, onYes, typed) {
    openModal({
      title: title, message: message, submit: label,
      fields: typed ? [{ name: 'confirm', label: 'Type ' + typed + ' to confirm' }] : [],
      onSubmit: function (v) {
        if (typed && v.confirm !== typed) { return [{ field: 'confirm', message: 'Type ' + typed + ' exactly to continue.' }]; }
        return Promise.resolve(onYes()).then(function () { return null; });
      }
    });
  }

  // ------------------------------------------------------------------ state changes
  function saveAndRefresh(message, action) {
    persist();
    if (message) { toast(message, action); }
    return refresh();
  }
  function mapErrors(errs, fields) {
    return (errs || []).map(function (e) {
      var last = String(e.path || '').split('.').pop();
      return { field: fields.indexOf(last) >= 0 ? last : null, message: e.message };
    });
  }
  /* Validate a candidate state through the report API; resolves to null (ok) or modal errors. */
  function validateCandidate(candidate, fields) {
    return api('/api/report', payload(candidate)).then(function () { return null; }, function (err) { return mapErrors(err.errors, fields); });
  }
  function txOptions(type) { return state.categories[type === 'income' ? 'income' : 'expense']; }

  function txModal(tx, isEdit) {
    var base = tx || { type: 'expense', date: (state.month === currentMonth() ? today() : state.month + '-01'), description: '', category: '', amount: '', note: '' };
    var m = openModal({
      title: isEdit ? 'Edit transaction' : 'Add transaction', submit: isEdit ? 'Save changes' : 'Add transaction',
      fields: [
        { name: 'type', label: 'Type', kind: 'select', options: [{ value: 'expense', label: 'Expense' }, { value: 'income', label: 'Income' }], value: base.type },
        { name: 'date', label: 'Date', kind: 'date', value: base.date },
        { name: 'description', label: 'Description', value: base.description },
        { name: 'category', label: 'Category', kind: 'select', options: txOptions(base.type), value: base.category || txOptions(base.type)[0] },
        { name: 'amount', label: 'Amount', kind: 'money', value: base.amount, placeholder: '0.00' },
        { name: 'note', label: 'Note (optional)', kind: 'textarea', value: base.note || '' }
      ],
      onChange: function (name, v, c) {
        if (name !== 'type') { return; }
        var sel = c.category; clear(sel);
        txOptions(v.type).forEach(function (o) { sel.appendChild(h('option', { value: o, text: o })); });
      },
      onSubmit: function (v) {
        var candidate = { id: (tx && tx.id) || uid(), date: v.date, description: v.description, category: v.category, amount: v.amount.trim(), type: v.type, note: v.note };
        return api('/api/transactions/validate', { transaction: candidate, categories: state.categories }).then(function (res) {
          var clean = res.transaction;
          if (isEdit) {
            state.transactions = state.transactions.map(function (t) { return t.id === clean.id ? clean : t; });
          } else { state.transactions.push(clean); }
          saveAndRefresh(isEdit ? 'Transaction updated' : 'Transaction added');
          return null;
        }, function (err) {
          return mapErrors((err.errors || []).map(function (e) { return { path: e.path.replace(/^transaction\./, ''), message: e.message }; }),
            ['date', 'description', 'category', 'amount', 'type', 'note']);
        });
      }
    });
    return m;
  }

  function deleteTransactions(ids, label) {
    var removed = state.transactions.filter(function (t) { return ids.indexOf(t.id) >= 0; });
    if (!removed.length) { return; }
    var before = state.transactions.slice();
    state.transactions = state.transactions.filter(function (t) { return ids.indexOf(t.id) < 0; });
    view.selected = {};
    saveAndRefresh(label || 'Transaction deleted', {
      label: 'Undo', fn: function () { state.transactions = before; saveAndRefresh('Deletion undone'); }
    });
  }

  var RULE_FIELDS = ['description', 'type', 'category', 'amount', 'day', 'start', 'end'];
  function ruleModal(rule) {
    var isEdit = !!rule;
    var base = rule || { type: 'expense', description: '', category: '', amount: '', day: '1', start: state.month, end: '' };
    openModal({
      title: isEdit ? 'Edit recurring rule' : 'Add recurring rule', submit: 'Save rule',
      message: isEdit ? 'Changes apply from ' + monthName(state.month) + ' on; earlier months keep their values.' : null,
      fields: [
        { name: 'type', label: 'Type', kind: 'select', options: [{ value: 'expense', label: 'Expense' }, { value: 'income', label: 'Income' }], value: base.type },
        { name: 'description', label: 'Description', value: base.description },
        { name: 'category', label: 'Category', kind: 'select', options: txOptions(base.type), value: base.category || txOptions(base.type)[0] },
        { name: 'amount', label: 'Amount', kind: 'money', value: base.amount },
        { name: 'day', label: 'Day of month (1–31)', kind: 'number', value: String(base.day) },
        { name: 'start', label: 'Start month', kind: 'month', value: base.start, hint: 'Written YYYY-MM' },
        { name: 'end', label: 'End month (optional)', kind: 'month', value: base.end || '' }
      ],
      onChange: function (name, v, c) {
        if (name !== 'type') { return; }
        clear(c.category);
        txOptions(v.type).forEach(function (o) { c.category.appendChild(h('option', { value: o, text: o })); });
      },
      onSubmit: function (v) {
        var changes = { description: v.description, category: v.category, amount: v.amount.trim(), type: v.type, day: parseInt(v.day, 10), end: v.end || null };
        if (isEdit) {
          return api('/api/recurring/edit', { recurring: state.recurring, id: rule.id, changes: changes, from_month: state.month, categories: state.categories })
            .then(function (res) { state.recurring = res.recurring; saveAndRefresh('Recurring rule updated'); return null; },
              function (err) { return mapErrors((err.errors || []).map(function (e) { return { path: e.path.replace(/^changes\./, ''), message: e.message }; }), RULE_FIELDS); });
        }
        var rule2 = { id: uid(), description: v.description, category: v.category, amount: v.amount.trim(), type: v.type, day: isNaN(changes.day) ? v.day : changes.day, start: v.start, end: v.end || null };
        var cand = Object.assign({}, state, { recurring: state.recurring.concat([rule2]) });
        return validateCandidate(cand, RULE_FIELDS).then(function (errs) {
          if (errs) { return errs; }
          state.recurring.push(rule2); saveAndRefresh('Recurring rule added'); return null;
        });
      }
    });
  }
  function stopRule(rule) {
    var before = clone(state.recurring);
    if (rule.start >= state.month) { state.recurring = state.recurring.filter(function (r) { return r.id !== rule.id; }); }
    else { rule.end = addMonths(state.month, -1); }
    saveAndRefresh('Rule stopped from ' + monthName(state.month), { label: 'Undo', fn: function () { state.recurring = before; saveAndRefresh('Undone'); } });
  }

  var GOAL_FIELDS = ['name', 'target', 'saved', 'monthly'];
  function goalModal(goal) {
    var base = goal || { name: '', target: '', saved: '0.00', monthly: '0.00' };
    openModal({
      title: goal ? 'Edit goal' : 'Add goal', submit: 'Save goal',
      fields: [
        { name: 'name', label: 'Name', value: base.name },
        { name: 'target', label: 'Target amount', kind: 'money', value: base.target },
        { name: 'saved', label: 'Already saved', kind: 'money', value: base.saved },
        { name: 'monthly', label: 'Monthly contribution', kind: 'money', value: base.monthly }
      ],
      onSubmit: function (v) {
        var g = { id: goal ? goal.id : uid(), name: v.name, target: v.target.trim(), saved: v.saved.trim(), monthly: v.monthly.trim() };
        var list = goal ? state.goals.map(function (x) { return x.id === goal.id ? g : x; }) : state.goals.concat([g]);
        return validateCandidate(Object.assign({}, state, { goals: list }), GOAL_FIELDS).then(function (errs) {
          if (errs) { return errs; }
          state.goals = list; saveAndRefresh(goal ? 'Goal updated' : 'Goal added'); return null;
        });
      }
    });
  }
  function addMoneyModal(goal) {
    openModal({
      title: 'Add money to ' + goal.name, submit: 'Add money',
      fields: [{ name: 'amount', label: 'Amount to add', kind: 'money', placeholder: '0.00' }],
      onSubmit: function (v) {
        var add = toCents(v.amount), cur = toCents(goal.saved);
        if (add === null || add <= 0) { return [{ field: 'amount', message: 'amount must be greater than 0 and have at most 2 decimals' }]; }
        var g = Object.assign({}, goal, { saved: fromCents(cur + add) });
        var list = state.goals.map(function (x) { return x.id === goal.id ? g : x; });
        return validateCandidate(Object.assign({}, state, { goals: list }), ['amount']).then(function (errs) {
          if (errs) { return errs; }
          state.goals = list; saveAndRefresh('Added ' + money(fromCents(add)) + ' to ' + goal.name); return null;
        });
      }
    });
  }

  // ------------------------------------------------------------------ charts
  var tipEl = null;
  function showTip(wrap, text, x, y) {
    if (!tipEl || tipEl.parentNode !== wrap) {
      hideTip(); tipEl = h('div', { class: 'tooltip', role: 'tooltip' }); wrap.appendChild(tipEl);
    }
    tipEl.textContent = text; tipEl.style.left = x + 'px'; tipEl.style.top = y + 'px';
  }
  function hideTip() { if (tipEl && tipEl.parentNode) { tipEl.parentNode.removeChild(tipEl); } tipEl = null; }

  function filterByCategory(cat) {
    view.filters = { search: '', type: 'expense', category: cat, min: '', max: '', sort: 'date', dir: 'desc', page: 1 };
    if (location.hash === '#/transactions') { refresh(); } else { location.hash = '#/transactions'; }
  }

  function donut(report) {
    var data = report.spending, total = report.kpis.expenses;
    var wrap = h('div', { class: 'chart-wrap' });
    if (!data.length) { return h('p', { class: 'empty', text: 'No spending in ' + monthName(report.month) + '.' }); }
    var R = 70, C = 2 * Math.PI * R, sum = 0;
    data.forEach(function (d) { sum += parseFloat(d.amount); });
    var chart = svg('svg', { class: 'donut', viewBox: '0 0 200 200', role: 'group', 'aria-label': 'Spending by category, ' + money(total) + ' in total' });
    chart.appendChild(svg('circle', { cx: 100, cy: 100, r: R, fill: 'none', stroke: 'var(--track)', 'stroke-width': 28 }));
    var cum = 0;
    data.forEach(function (d) {
      var frac = parseFloat(d.amount) / sum, len = frac * C;
      var label = d.category + ': ' + money(d.amount) + ' (' + d.percent + '%)';
      var s = svg('circle', {
        class: 'slice', cx: 100, cy: 100, r: R, stroke: catColor(d.category), 'stroke-width': 28, tabindex: 0, role: 'button',
        'aria-label': label + '. Show transactions.', 'stroke-dasharray': len + ' ' + (C - len), 'stroke-dashoffset': -cum * C, transform: 'rotate(-90 100 100)'
      });
      var mid = (cum + frac / 2) * 2 * Math.PI - Math.PI / 2;
      cum += frac;
      var cx = 100 + R * Math.cos(mid), cy = 100 + R * Math.sin(mid);
      s.addEventListener('mousemove', function (e) {
        var r = wrap.getBoundingClientRect(); showTip(wrap, label, e.clientX - r.left, e.clientY - r.top);
      });
      s.addEventListener('mouseleave', hideTip);
      s.addEventListener('focus', function () { showTip(wrap, label, cx * 1.0 + 0, cy); });
      s.addEventListener('blur', hideTip);
      s.addEventListener('click', function () { filterByCategory(d.category); });
      s.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); filterByCategory(d.category); } });
      chart.appendChild(s);
    });
    chart.appendChild(svg('text', { class: 'donut-total', x: 100, y: 102 }, money(total)));
    chart.appendChild(svg('text', { class: 'donut-caption', x: 100, y: 120 }, 'spent'));
    wrap.appendChild(chart);
    var legend = h('ul', { class: 'legend' }, data.map(function (d) {
      return h('li', null, h('button', { type: 'button', onclick: function () { filterByCategory(d.category); }, 'aria-label': d.category + ' ' + money(d.amount) + ', ' + d.percent + ' percent. Show transactions.' },
        h('span', { class: 'swatch', style: 'background:' + catColor(d.category), 'aria-hidden': 'true' }),
        h('span', { text: d.category }), h('span', { class: 'num', text: money(d.amount) }), h('span', { class: 'num muted', text: d.percent + '%' })));
    }));
    var layout = h('div', { class: 'donut-layout' }, wrap, legend);
    return h('div', null, layout, srTable('Spending by category', ['Category', 'Amount', 'Share'],
      data.map(function (d) { return [d.category, money(d.amount), d.percent + '%']; })));
  }

  function niceMax(v) {
    if (v <= 0) { return 100; }
    var p = Math.pow(10, Math.floor(Math.log(v) / Math.LN10)), f = v / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
  }
  function bars(report) {
    var series = report.series, W = 520, H = 240, L = 56, B = 28, T = 12, Rr = 8;
    var max = 0;
    series.forEach(function (s) { max = Math.max(max, parseFloat(s.income), parseFloat(s.expenses)); });
    var top = niceMax(max), plotH = H - B - T, groupW = (W - L - Rr) / series.length, barW = Math.min(26, groupW / 2 - 4);
    var chart = svg('svg', { class: 'bars', viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'Income and expenses for the last 6 months' });
    for (var i = 0; i <= 4; i++) {
      var y = T + plotH - plotH * i / 4, val = top * i / 4;
      chart.appendChild(svg('line', { class: 'grid-line', x1: L, x2: W - Rr, y1: y, y2: y }));
      chart.appendChild(svg('text', { x: L - 6, y: y + 4, 'text-anchor': 'end' }, state.settings.currency + (val >= 1000 ? (val / 1000) + 'k' : val)));
    }
    series.forEach(function (s, idx) {
      var gx = L + idx * groupW + groupW / 2;
      [['income', 'var(--income)', 'Income'], ['expenses', 'var(--expense)', 'Expenses']].forEach(function (b, j) {
        var v = parseFloat(s[b[0]]), bh = top ? plotH * v / top : 0;
        var x = j === 0 ? gx - barW - 1 : gx + 1;
        var rect = svg('rect', { x: x, y: T + plotH - bh, width: barW, height: Math.max(bh, 0), rx: 3, fill: b[1] });
        rect.appendChild(svg('title', {}, monthName(s.month) + ' – ' + b[2] + ': ' + money(s[b[0]])));
        chart.appendChild(rect);
      });
      chart.appendChild(svg('text', { x: gx, y: H - 8, 'text-anchor': 'middle' }, monthOnly(s.month).slice(0, 3)));
    });
    return h('div', null, chart,
      h('div', { class: 'chart-legend' },
        h('span', null, h('span', { class: 'swatch', style: 'background:var(--income)' }), ' Income'),
        h('span', null, h('span', { class: 'swatch', style: 'background:var(--expense)' }), ' Expenses')),
      srTable('Income and expenses, last 6 months', ['Month', 'Income', 'Expenses'],
        series.map(function (s) { return [monthName(s.month), money(s.income), money(s.expenses)]; })));
  }

  function ring(goal) {
    var r = 28, C = 2 * Math.PI * r, p = parseFloat(goal.progress), color = goal.status === 'Reached' ? 'var(--income)' : 'var(--primary)';
    return svg('svg', { class: 'ring', viewBox: '0 0 72 72', role: 'img', 'aria-label': goal.name + ' ' + goal.progress + ' percent' },
      svg('circle', { cx: 36, cy: 36, r: r, fill: 'none', stroke: 'var(--track)', 'stroke-width': 8 }),
      svg('circle', { cx: 36, cy: 36, r: r, fill: 'none', stroke: color, 'stroke-width': 8, 'stroke-linecap': 'round',
        'stroke-dasharray': (C * p / 100) + ' ' + C, transform: 'rotate(-90 36 36)' }),
      svg('text', { x: 36, y: 37 }, Math.round(p) + '%'));
  }
  function goalText(g) {
    if (g.status === 'Reached') { return 'Reached'; }
    if (g.projected_month) { return 'Projected: ' + monthName(g.projected_month) + ' (' + g.months_remaining + ' month' + (g.months_remaining === 1 ? '' : 's') + ')'; }
    return 'No projection: set a monthly contribution';
  }
  function budgetBar(line) {
    var pctNum = line.percent === null ? 100 : Math.min(100, parseFloat(line.percent));
    var statusText = { under: 'On track', near: 'Near limit', over: 'Over budget' }[line.status];
    return { track: h('div', { class: 'track', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(Math.round(pctNum)),
      'aria-label': line.category + ' budget used', 'aria-valuetext': (line.percent === null ? 'no limit set' : line.percent + ' percent') + ', ' + statusText },
      h('div', { class: 'fill ' + line.status, style: 'width:' + pctNum + '%' })), statusText: statusText };
  }

  // ------------------------------------------------------------------ pages
  function changeLine(c, prevMonth, kind) {
    var text, cls = 'kpi-change';
    var prev = monthOnly(prevMonth);
    if (c === 'new') { text = 'new vs ' + prev; }
    else if (c === '0.0') { text = '▬ 0.0% vs ' + prev; }
    else {
      var down = c.charAt(0) === '-';
      text = (down ? '▼ ' : '▲ ') + (down ? c.slice(1) : c) + '% vs ' + prev;
      var good = kind === 'expenses' ? down : !down;
      cls += good ? ' good' : ' bad';
    }
    return h('div', { class: cls, text: text });
  }
  function kpiCard(label, value, extra, cls) {
    return h('div', { class: 'card' }, h('div', { class: 'kpi-label', text: label }), h('div', { class: 'kpi-value ' + (cls || ''), text: value }), extra);
  }
  function monthIsEmpty(report) {
    return report.kpis.income === '0.00' && report.kpis.expenses === '0.00' && !report.recurring_transactions.length;
  }
  function emptyCta(text) {
    return h('div', { class: 'empty' }, h('p', { text: text }),
      h('button', { type: 'button', class: 'btn primary', text: '+ Add transaction', onclick: function () { txModal(); } }),
      h('button', { type: 'button', class: 'btn', text: 'Load sample data', onclick: loadSample }));
  }

  function pageDashboard(main) {
    var r = view.report, k = r.kpis, prev = k.previous.month;
    main.appendChild(h('div', { class: 'page-head' }, h('h1', { text: 'Dashboard' })));
    if (monthIsEmpty(r) && !(view.listing && view.listing.total)) {
      main.appendChild(h('div', { class: 'banner' }, h('span', { text: 'No transactions in ' + monthOnly(r.month) + ' yet. Add one or load sample data.' }),
        h('span', null, h('button', { type: 'button', class: 'btn primary', text: '+ Add transaction', onclick: function () { txModal(); } }), ' ',
          h('button', { type: 'button', class: 'btn', text: 'Load sample data', onclick: loadSample }))));
    }
    var netCls = k.net.charAt(0) === '-' ? 'bad' : '';
    main.appendChild(h('div', { class: 'grid kpis' },
      kpiCard('Income', money(k.income), changeLine(k.changes.income, prev, 'income'), 'income'),
      kpiCard('Expenses', money(k.expenses), changeLine(k.changes.expenses, prev, 'expenses'), 'expense'),
      kpiCard('Net', money(k.net), changeLine(k.changes.net, prev, 'net'), netCls),
      kpiCard('Savings rate', k.savings_rate_2dp === null ? '—' : k.savings_rate_2dp + '%',
        h('div', { class: 'kpi-change', text: k.previous.savings_rate === null ? 'No income last month' : 'vs ' + k.previous.savings_rate + '% in ' + monthOnly(prev) }))));

    main.appendChild(h('div', { class: 'grid cols-2' },
      h('section', { class: 'card', 'aria-labelledby': 'h-spend' }, h('h2', { id: 'h-spend', text: 'Spending by category' }), donut(r)),
      h('section', { class: 'card', 'aria-labelledby': 'h-bars' }, h('h2', { id: 'h-bars', text: 'Income vs expenses, last 6 months' }), bars(r))));

    var bh = h('div', null);
    if (!r.budgets.lines.length) { bh.appendChild(h('p', { class: 'muted', text: 'No budgets set. Set limits on the Budgets page.' })); }
    r.budgets.lines.forEach(function (ln) {
      var b = budgetBar(ln);
      bh.appendChild(h('div', { class: 'budget-row' }, h('strong', { text: ln.category }), b.track,
        h('span', { class: 'num' }, money(ln.spent) + ' / ' + money(ln.limit) + ' ', h('span', { class: 'status ' + ln.status, text: b.statusText }))));
    });
    var alerts = r.alerts.length ? h('ul', { class: 'alert-list' }, r.alerts.map(function (a) {
      return h('li', { class: / over budget /.test(a) ? 'over' : '' }, '⚠ ' + a);
    })) : h('p', { class: 'alert-ok', text: '✓ No alerts. Everything is on track.' });
    main.appendChild(h('div', { class: 'grid cols-2' },
      h('section', { class: 'card', 'aria-labelledby': 'h-budget' }, h('h2', { id: 'h-budget', text: 'Budget health' }), bh),
      h('section', { class: 'card', 'aria-labelledby': 'h-alerts' }, h('h2', { id: 'h-alerts', text: 'Alerts' }), alerts)));

    var goals = h('div', null);
    if (!r.goals.length) { goals.appendChild(h('p', { class: 'muted', text: 'No goals yet. Add one on the Goals page.' })); }
    r.goals.forEach(function (g) {
      goals.appendChild(h('div', { class: 'goal' }, ring(g), h('div', null, h('strong', { text: g.name }), h('div', { class: 'muted', text: goalText(g) }))));
    });
    goals.appendChild(srTable('Goal progress', ['Goal', 'Progress', 'Status'], r.goals.map(function (g) { return [g.name, g.progress + '%', goalText(g)]; })));
    var recent = h('ul', { class: 'recent' });
    var rows = (view.listing ? view.listing.rows : []).slice(0, 5);
    if (!rows.length) { recent.appendChild(h('li', null, h('span', { class: 'muted', text: 'No transactions in ' + monthOnly(r.month) + '.' }))); }
    rows.forEach(function (t) {
      recent.appendChild(h('li', null, h('span', { class: 'muted', text: t.date }), h('span', null, t.description, ' ', chip(t.category)),
        h('span', { class: 'num ' + t.type, text: signed(t.amount, t.type) })));
    });
    main.appendChild(h('div', { class: 'grid cols-2' },
      h('section', { class: 'card', 'aria-labelledby': 'h-goals' }, h('h2', { id: 'h-goals', text: 'Goals' }), goals),
      h('section', { class: 'card', 'aria-labelledby': 'h-recent' },
        h('h2', { id: 'h-recent' }, 'Recent transactions', h('a', { href: '#/transactions', text: 'View all' })), recent)));
  }

  // ---- transactions
  function queryFromFilters() {
    var f = view.filters;
    return { search: f.search, type: f.type, category: f.category, min: f.min, max: f.max, sort: f.sort, dir: f.dir, page: f.page };
  }
  function setFilter(key, value, focusId) {
    view.filters[key] = value;
    if (key !== 'page') { view.filters.page = 1; }
    view.refocus = focusId || null;
    refresh();
  }
  var searchTimer = null;
  function filterField(id, label, input) { return h('div', { class: 'field', style: 'margin:0' }, h('label', { for: id, text: label }), input); }

  function pageTransactions(main) {
    var f = view.filters, L = view.listing;
    var add = h('button', { type: 'button', class: 'btn primary', text: '+ Add transaction', onclick: function () { txModal(); } });
    main.appendChild(h('div', { class: 'page-head' }, h('h1', { text: 'Transactions' }), add));
    var typeSel = h('select', { id: 'f-type', value: f.type, onchange: function (e) { setFilter('type', e.target.value, 'f-type'); } },
      [h('option', { value: '', text: 'All' }), h('option', { value: 'income', text: 'Income' }), h('option', { value: 'expense', text: 'Expense' })]);
    typeSel.value = f.type;
    var catSel = h('select', { id: 'f-category', onchange: function (e) { setFilter('category', e.target.value, 'f-category'); } },
      [h('option', { value: '', text: 'All categories' })].concat(allCategories().map(function (c) { return h('option', { value: c, text: c }); })));
    catSel.value = f.category;
    main.appendChild(h('div', { class: 'filters', role: 'search' },
      filterField('f-search', 'Search', h('input', { id: 'f-search', type: 'search', value: f.search, placeholder: 'Description or note', oninput: function (e) {
        var v = e.target.value; clearTimeout(searchTimer); searchTimer = setTimeout(function () { setFilter('search', v, 'f-search'); }, 200);
      } })),
      filterField('f-type', 'Type', typeSel), filterField('f-category', 'Category', catSel),
      filterField('f-min', 'Min amount', h('input', { id: 'f-min', class: 'limit-input', inputmode: 'decimal', value: f.min, onchange: function (e) { setFilter('min', e.target.value.trim(), 'f-min'); } })),
      filterField('f-max', 'Max amount', h('input', { id: 'f-max', class: 'limit-input', inputmode: 'decimal', value: f.max, onchange: function (e) { setFilter('max', e.target.value.trim(), 'f-max'); } })),
      h('button', { type: 'button', class: 'btn', text: 'Clear filters', onclick: function () {
        view.filters = { search: '', type: '', category: '', min: '', max: '', sort: 'date', dir: 'desc', page: 1 }; refresh(); } })));

    var card = h('section', { class: 'card', 'aria-label': 'Transactions' });
    main.appendChild(card);
    var hasFilter = f.search || f.type || f.category || f.min || f.max;
    if (!L.total) {
      card.appendChild(hasFilter ? h('div', { class: 'empty', text: 'No transactions match these filters.' })
        : emptyCta('No transactions in ' + monthOnly(state.month) + ' yet. Add one or load sample data.'));
    } else {
      var sel = Object.keys(view.selected).filter(function (id) { return view.selected[id]; });
      if (sel.length) {
        var catChoice = h('select', { id: 'bulk-cat', 'aria-label': 'New category' }, allCategories().map(function (c) { return h('option', { value: c, text: c }); }));
        card.appendChild(h('div', { class: 'bulk' }, h('strong', { text: sel.length + ' selected' }),
          h('button', { type: 'button', class: 'btn small danger', text: 'Delete selected', onclick: function () { deleteTransactions(sel, sel.length + ' transactions deleted'); } }),
          catChoice,
          h('button', { type: 'button', class: 'btn small', text: 'Change category', onclick: function () { bulkCategory(sel, catChoice.value); } })));
      }
      var head = function (key, label, cls) {
        var active = f.sort === key;
        return h('th', { scope: 'col', class: cls || '', 'aria-sort': active ? (f.dir === 'asc' ? 'ascending' : 'descending') : 'none' },
          h('button', { type: 'button', onclick: function () {
            if (active) { view.filters.dir = f.dir === 'asc' ? 'desc' : 'asc'; }
            else { view.filters.dir = (key === 'date' || key === 'amount') ? 'desc' : 'asc'; }
            view.filters.sort = key; view.filters.page = 1; view.refocus = null; refresh();
          } }, label + (active ? (f.dir === 'asc' ? ' ▲' : ' ▼') : '')));
      };
      var allSelected = L.rows.every(function (t) { return t.recurring || view.selected[t.id]; });
      var table = h('table', null,
        h('thead', null, h('tr', null,
          h('th', { scope: 'col' }, h('input', { type: 'checkbox', 'aria-label': 'Select all rows on this page', checked: allSelected, onchange: function (e) {
            L.rows.forEach(function (t) { if (!t.recurring) { view.selected[t.id] = e.target.checked; } }); draw(); } })),
          head('date', 'Date'), head('description', 'Description'), head('category', 'Category'), head('amount', 'Amount', 'num'), head('type', 'Type'),
          h('th', { scope: 'col' }, h('span', { class: 'sr-only', text: 'Actions' })))),
        h('tbody', null, L.rows.map(txRow)),
        h('tfoot', null, h('tr', null, h('td'), h('td', { colspan: '3', text: 'Totals of the filtered rows (' + L.total + ')' }),
          h('td', { class: 'num' }, h('div', { class: 'income', text: '+' + money(L.totals.income) }), h('div', { class: 'expense', text: '−' + money(L.totals.expenses) }),
            h('div', { class: L.totals.net.charAt(0) === '-' ? 'expense' : '', text: 'Net ' + money(L.totals.net) })), h('td'), h('td'))));
      card.appendChild(h('div', { class: 'table-wrap' }, table));
      card.appendChild(h('div', { class: 'pager' }, h('span', { 'aria-live': 'polite', text: L.label }),
        h('span', { class: 'row' },
          h('button', { type: 'button', class: 'btn small', text: '‹ Previous', disabled: L.page <= 1, onclick: function () { setFilter('page', L.page - 1); } }),
          h('span', { class: 'muted', text: 'Page ' + L.page + ' of ' + L.pages }),
          h('button', { type: 'button', class: 'btn small', text: 'Next ›', disabled: L.page >= L.pages, onclick: function () { setFilter('page', L.page + 1); } }))));
    }
    main.appendChild(rulesCard());
  }
  function txRow(t) {
    var actions;
    if (t.recurring) {
      var rule = state.recurring.filter(function (r) { return r.id === t.rule_id; })[0];
      actions = h('div', { class: 'row-actions' },
        h('button', { type: 'button', class: 'btn small', text: 'Edit rule', onclick: function () { if (rule) { ruleModal(rule); } } }),
        h('button', { type: 'button', class: 'btn small', text: 'Duplicate', onclick: function () { duplicate(t); } }));
    } else {
      var orig = state.transactions.filter(function (x) { return x.id === t.id; })[0];
      actions = h('div', { class: 'row-actions' },
        h('button', { type: 'button', class: 'btn small', text: 'Edit', 'aria-label': 'Edit ' + t.description, onclick: function () { if (orig) { txModal(orig, true); } } }),
        h('button', { type: 'button', class: 'btn small', text: 'Duplicate', 'aria-label': 'Duplicate ' + t.description, onclick: function () { duplicate(t); } }),
        h('button', { type: 'button', class: 'btn small danger', text: 'Delete', 'aria-label': 'Delete ' + t.description, onclick: function () { deleteTransactions([t.id]); } }));
    }
    return h('tr', null,
      h('td', null, t.recurring ? null : h('input', { type: 'checkbox', id: 'sel-' + t.id, 'aria-label': 'Select ' + t.description, checked: !!view.selected[t.id], onchange: function (e) { view.selected[t.id] = e.target.checked; view.refocus = 'sel-' + t.id; draw(); } })),
      h('td', { text: t.date }),
      h('td', null, t.description, t.recurring ? h('span', { class: 'pill', title: 'Created by a recurring rule', 'aria-label': 'Recurring', style: 'margin-left:8px' }, '↻') : null),
      h('td', null, chip(t.category)),
      h('td', { class: 'num ' + t.type, text: signed(t.amount, t.type) }),
      h('td', { text: t.type }), h('td', null, actions));
  }
  function duplicate(t) {
    txModal({ id: null, type: t.type, date: t.date, description: t.description, category: t.category, amount: t.amount, note: t.note || '' }, false);
  }
  function bulkCategory(ids, cat) {
    var type = state.categories.income.indexOf(cat) >= 0 ? 'income' : 'expense', n = 0;
    state.transactions.forEach(function (t) { if (ids.indexOf(t.id) >= 0 && t.type === type) { t.category = cat; n++; } });
    view.selected = {};
    saveAndRefresh(n + ' transaction' + (n === 1 ? '' : 's') + ' moved to ' + cat + (n < ids.length ? ' (' + (ids.length - n) + ' skipped: other type)' : ''));
  }
  function rulesCard() {
    var rows = state.recurring.map(function (r) {
      return h('tr', null, h('td', { text: r.description }), h('td', null, chip(r.category)), h('td', { class: 'num ' + r.type, text: signed(r.amount, r.type) }),
        h('td', { text: 'Day ' + r.day }), h('td', { text: r.start + ' → ' + (r.end || 'ongoing') }),
        h('td', null, h('div', { class: 'row-actions' },
          h('button', { type: 'button', class: 'btn small', text: 'Edit', 'aria-label': 'Edit rule ' + r.description, onclick: function () { ruleModal(r); } }),
          h('button', { type: 'button', class: 'btn small danger', text: 'Stop', 'aria-label': 'Stop rule ' + r.description + ' from this month', onclick: function () { stopRule(r); } }))));
    });
    return h('section', { class: 'card', style: 'margin-top:16px', 'aria-labelledby': 'h-rules' },
      h('h2', { id: 'h-rules' }, 'Recurring rules', h('button', { type: 'button', class: 'btn small', text: '+ Add recurring rule', onclick: function () { ruleModal(); } })),
      rows.length ? h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, ['Description', 'Category', 'Amount', 'Day', 'Active'].map(function (x) { return h('th', { scope: 'col', text: x }); }), h('th', { scope: 'col' }, h('span', { class: 'sr-only', text: 'Actions' })))), h('tbody', null, rows)))
        : h('p', { class: 'muted', text: 'No recurring rules. Add rent, subscriptions or salary once and they appear every month.' }));
  }

  // ---- budgets
  function setLimit(cat, raw) {
    var value = raw.trim();
    var limits = clone((view.report.budgets.limits) || {});
    if (value === '') { delete limits[cat]; } else { limits[cat] = value; }
    var candidate = Object.assign({}, state, { budgets: Object.assign({}, state.budgets) });
    candidate.budgets[state.month] = limits;
    return api('/api/report', payload(candidate)).then(function () {
      state.budgets[state.month] = limits; saveAndRefresh('Budget for ' + cat + ' updated');
    }, function (err) { toast(errText(err)); refresh(); });
  }
  function pageBudgets(main) {
    var r = view.report, b = r.budgets, spent = {};
    r.spending.forEach(function (s) { spent[s.category] = s.amount; });
    var lines = {};
    b.lines.forEach(function (ln) { lines[ln.category] = ln; });
    main.appendChild(h('div', { class: 'page-head' }, h('h1', { text: 'Budgets' }),
      h('button', { type: 'button', class: 'btn', text: 'Copy last month’s budgets', onclick: copyBudgets })));
    var note = b.source_month && b.source_month !== r.month ? 'Using the budgets of ' + monthName(b.source_month) + ' until you change a limit.' : null;
    var rows = state.categories.expense.map(function (cat) {
      var ln = lines[cat], bar = ln ? budgetBar(ln) : null;
      return h('tr', null, h('td', null, chip(cat)),
        h('td', { class: 'num' }, h('input', { class: 'limit-input', 'aria-label': 'Monthly limit for ' + cat, inputmode: 'decimal', placeholder: 'No limit', value: ln ? ln.limit : '',
          onchange: function (e) { setLimit(cat, e.target.value); } })),
        h('td', { class: 'num', text: money(spent[cat] || '0.00') }),
        h('td', { class: 'num ' + (ln && ln.status === 'over' ? 'expense' : ''), text: ln ? money(ln.remaining) : '—' }),
        h('td', { style: 'min-width:140px' }, bar ? bar.track : h('span', { class: 'muted', text: '—' })),
        h('td', null, ln ? h('span', { class: 'status ' + ln.status, text: bar.statusText + (ln.percent !== null ? ' · ' + ln.percent + '%' : '') }) : '—'));
    });
    main.appendChild(h('section', { class: 'card', 'aria-label': 'Budgets of ' + monthName(r.month) },
      note ? h('p', { class: 'muted', text: note }) : null,
      h('div', { class: 'table-wrap' }, h('table', null,
        h('thead', null, h('tr', null, ['Category', 'Monthly limit', 'Spent', 'Remaining', 'Progress', 'Status'].map(function (x, i) { return h('th', { scope: 'col', class: i > 0 && i < 4 ? 'num' : '', text: x }); }))),
        h('tbody', null, rows),
        h('tfoot', null, h('tr', null, h('td', { text: 'Total' }), h('td', { class: 'num', text: money(b.total_budget) }), h('td', { class: 'num', text: money(b.total_spent) }),
          h('td', { class: 'num', text: money(fromCents(toCents(b.total_budget) - toCents(b.total_spent))) }), h('td'), h('td')))))));
  }
  function copyBudgets() {
    var earlier = Object.keys(state.budgets).filter(function (m) { return m < state.month; }).sort();
    if (!earlier.length) { toast('No earlier month has budgets to copy'); return; }
    var src = earlier[earlier.length - 1];
    state.budgets[state.month] = clone(state.budgets[src]);
    saveAndRefresh('Copied the budgets of ' + monthName(src));
  }

  // ---- goals
  function pageGoals(main) {
    var r = view.report;
    main.appendChild(h('div', { class: 'page-head' }, h('h1', { text: 'Goals' }),
      h('button', { type: 'button', class: 'btn primary', text: '+ Add goal', onclick: function () { goalModal(); } })));
    if (!r.goals.length) { main.appendChild(h('div', { class: 'card' }, h('div', { class: 'empty', text: 'No goals yet. Add a savings goal to see when you will reach it.' }))); return; }
    var cards = h('div', { class: 'grid goal-cards' }, r.goals.map(function (g) {
      var orig = state.goals.filter(function (x) { return x.id === g.id; })[0];
      return h('section', { class: 'card goal-card', 'aria-label': g.name },
        h('div', { class: 'goal' }, ring(g), h('div', null, h('h2', { text: g.name, style: 'margin-bottom:4px' }), h('div', { class: g.status === 'Reached' ? 'good' : 'muted', text: goalText(g) }))),
        h('div', { class: 'kv', style: 'grid-template-columns:repeat(3,auto)' },
          h('div', null, h('span', { class: 'muted', text: 'Target' }), h('b', { text: money(g.target) })),
          h('div', null, h('span', { class: 'muted', text: 'Saved' }), h('b', { text: money(g.saved) })),
          h('div', null, h('span', { class: 'muted', text: 'Per month' }), h('b', { text: money(g.monthly) }))),
        h('div', { class: 'goal-actions' },
          h('button', { type: 'button', class: 'btn small primary', text: 'Add money', 'aria-label': 'Add money to ' + g.name, onclick: function () { addMoneyModal(g); } }),
          h('button', { type: 'button', class: 'btn small', text: 'Edit', 'aria-label': 'Edit ' + g.name, onclick: function () { goalModal(orig); } }),
          h('button', { type: 'button', class: 'btn small danger', text: 'Delete', 'aria-label': 'Delete ' + g.name, onclick: function () {
            var before = state.goals.slice();
            state.goals = state.goals.filter(function (x) { return x.id !== g.id; });
            saveAndRefresh('Goal deleted', { label: 'Undo', fn: function () { state.goals = before; saveAndRefresh('Deletion undone'); } });
          } })));
    }));
    main.appendChild(cards);
    main.appendChild(srTable('Goal progress', ['Goal', 'Progress', 'Status'], r.goals.map(function (g) { return [g.name, g.progress + '%', goalText(g)]; })));
  }

  // ---- import / export
  function download(name, text, type) {
    var url = URL.createObjectURL(new Blob([text], { type: type }));
    var a = h('a', { href: url, download: name });
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }
  function exportCsv(all) {
    var txs = all ? state.transactions : state.transactions.filter(function (t) { return t.date.slice(0, 7) === state.month; }).concat(
      (view.report.recurring_transactions || []));
    api('/api/export/csv', { transactions: txs, categories: state.categories }, true).then(function (text) {
      download(all ? 'spendwise-all.csv' : 'spendwise-' + state.month + '.csv', text, 'text/csv');
      toast('CSV exported');
    }, function (err) { toast(errText(err)); });
  }
  function readFile(file, cb) {
    if (file.size > 1048576) { toast('File is larger than 1 MB'); return; }
    var fr = new FileReader();
    fr.onload = function () { cb(String(fr.result)); };
    fr.onerror = function () { toast('Could not read the file'); };
    fr.readAsText(file, 'utf-8');
  }
  function previewCsv(text) {
    view.previewCsv = text;
    api('/api/import/preview', { csv: text, existing: state.transactions, categories: state.categories }).then(function (p) { view.preview = p; draw(); },
      function (err) { view.preview = null; toast(errText(err)); draw(); });
  }
  function doImport() {
    var p = view.preview; if (!p || !p.valid.length) { return; }
    p.new_categories.forEach(function (c) { if (state.categories[c.type].indexOf(c.name) < 0) { state.categories[c.type].push(c.name); } });
    p.valid.forEach(function (t) { state.transactions.push(Object.assign({ id: uid() }, t)); });
    var n = p.valid.length; view.preview = null;
    saveAndRefresh('Imported ' + n + ' row' + (n === 1 ? '' : 's'));
  }
  function pageImport(main) {
    main.appendChild(h('div', { class: 'page-head' }, h('h1', { text: 'Import / Export' })));
    var input = h('input', { type: 'file', id: 'csv-file', accept: '.csv,text/csv', class: 'sr-only', tabindex: '-1', onchange: function (e) { if (e.target.files[0]) { readFile(e.target.files[0], previewCsv); } } });
    var drop = h('div', { class: 'drop', id: 'drop' },
      h('p', null, h('strong', { text: 'Drop a CSV file here' }), ' or choose one.'),
      h('p', { class: 'muted', text: 'Columns: date, description, category, amount, type, note (any order, header row required, up to 1 MB and 5,000 rows).' }),
      input, h('label', { for: 'csv-file', class: 'btn', tabindex: '0', onkeydown: function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); } } }, 'Choose CSV file'));
    ['dragenter', 'dragover'].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add('over'); }); });
    ['dragleave', 'drop'].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove('over'); }); });
    drop.addEventListener('drop', function (e) { var f = e.dataTransfer && e.dataTransfer.files[0]; if (f) { readFile(f, previewCsv); } });
    var imp = h('section', { class: 'card', 'aria-labelledby': 'h-imp' }, h('h2', { id: 'h-imp', text: 'Import CSV' }), drop);
    var p = view.preview;
    if (p) {
      imp.appendChild(h('div', { 'aria-live': 'polite' },
        h('div', { class: 'kv' },
          h('div', null, h('b', { text: String(p.valid.length) }), 'rows to import'), h('div', null, h('b', { text: String(p.duplicates) }), 'skipped as duplicates'),
          h('div', null, h('b', { text: String(p.errors.length) }), 'rows with errors'), h('div', null, h('b', { text: String(p.new_categories.length) }), 'new categories')),
        p.new_categories.length ? h('p', null, 'New categories: ', p.new_categories.map(function (c) { return c.name + ' (' + c.type + ')'; }).join(', ')) : null,
        p.errors.length ? h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, h('th', { text: 'Row' }), h('th', { text: 'Problem' }))),
          h('tbody', null, p.errors.map(function (e) { return h('tr', null, h('td', { text: String(e.row) }), h('td', { text: e.message })); })))) : null,
        p.valid.length ? h('div', { class: 'table-wrap' }, h('table', null, h('caption', { class: 'muted', text: 'First rows to import', style: 'text-align:left' }),
          h('thead', null, h('tr', null, ['Date', 'Description', 'Category', 'Amount', 'Type'].map(function (x) { return h('th', { scope: 'col', text: x }); }))),
          h('tbody', null, p.valid.slice(0, 10).map(function (t) { return h('tr', null, h('td', { text: t.date }), h('td', { text: t.description }), h('td', null, chip(t.category)), h('td', { class: 'num ' + t.type, text: signed(t.amount, t.type) }), h('td', { text: t.type })); })))) : null,
        h('div', { class: 'row', style: 'margin-top:16px' },
          h('button', { type: 'button', class: 'btn primary', disabled: !p.valid.length, text: 'Import ' + p.valid.length + ' row' + (p.valid.length === 1 ? '' : 's'), onclick: doImport }),
          h('button', { type: 'button', class: 'btn', text: 'Cancel', onclick: function () { view.preview = null; draw(); } }))));
    }
    var backupInput = h('input', { type: 'file', id: 'json-file', accept: '.json,application/json', class: 'sr-only', tabindex: '-1', onchange: function (e) { if (e.target.files[0]) { readFile(e.target.files[0], restoreBackup); e.target.value = ''; } } });
    var exp = h('section', { class: 'card', 'aria-labelledby': 'h-exp' }, h('h2', { id: 'h-exp', text: 'Export and backup' }),
      h('div', { class: 'stack' },
        h('div', { class: 'row' },
          h('button', { type: 'button', class: 'btn', text: 'Export ' + monthName(state.month) + ' (CSV)', onclick: function () { exportCsv(false); } }),
          h('button', { type: 'button', class: 'btn', text: 'Export all months (CSV)', onclick: function () { exportCsv(true); } })),
        h('div', { class: 'row' },
          h('button', { type: 'button', class: 'btn', text: 'Download JSON backup', onclick: function () { download('spendwise-backup.json', JSON.stringify(state, null, 2), 'application/json'); toast('Backup downloaded'); } }),
          backupInput, h('label', { for: 'json-file', class: 'btn', tabindex: '0', onkeydown: function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); backupInput.click(); } } }, 'Restore from JSON backup'))));
    main.appendChild(h('div', { class: 'stack' }, imp, exp));
  }
  function restoreBackup(text) {
    var parsed;
    try { parsed = JSON.parse(text); } catch (e) { toast('That file is not valid JSON'); return; }
    if (!parsed || typeof parsed !== 'object' || !Array.isArray(parsed.transactions)) { toast('That file is not a Spendwise backup'); return; }
    var candidate = normalizeState(parsed);
    api('/api/report', payload(candidate)).then(function () {
      confirmDialog('Restore backup?', 'This replaces all current data with the backup (' + candidate.transactions.length + ' transactions).', 'Restore', function () {
        state = candidate; view.selected = {}; view.preview = null; applyTheme(); saveAndRefresh('Backup restored');
      });
    }, function (err) { toast('Backup rejected: ' + errText(err)); });
  }

  // ---- settings
  function categoryUsed(name) {
    return state.transactions.some(function (t) { return t.category === name; }) || state.recurring.some(function (r) { return r.category === name; }) ||
      Object.keys(state.budgets).some(function (m) { return Object.prototype.hasOwnProperty.call(state.budgets[m], name); });
  }
  function renameCategory(type, name) {
    openModal({ title: 'Rename category', submit: 'Rename', fields: [{ name: 'name', label: 'New name', value: name }],
      onSubmit: function (v) {
        var nn = v.name.trim();
        if (!nn || nn.length > 40) { return [{ field: 'name', message: 'name must have 1 to 40 characters' }]; }
        if (nn !== name && allCategories().some(function (c) { return c.toLowerCase() === nn.toLowerCase(); })) { return [{ field: 'name', message: 'A category with this name exists' }]; }
        state.categories[type] = state.categories[type].map(function (c) { return c === name ? nn : c; });
        state.transactions.forEach(function (t) { if (t.category === name) { t.category = nn; } });
        state.recurring.forEach(function (t) { if (t.category === name) { t.category = nn; } });
        Object.keys(state.budgets).forEach(function (m) { if (Object.prototype.hasOwnProperty.call(state.budgets[m], name)) { var o = {}; Object.keys(state.budgets[m]).forEach(function (k) { o[k === name ? nn : k] = state.budgets[m][k]; }); state.budgets[m] = o; } });
        saveAndRefresh('Category renamed'); return null;
      } });
  }
  function addCategoryModal() {
    openModal({ title: 'Add category', submit: 'Add', fields: [
      { name: 'type', label: 'Type', kind: 'select', options: [{ value: 'expense', label: 'Expense' }, { value: 'income', label: 'Income' }], value: 'expense' },
      { name: 'name', label: 'Name' }],
      onSubmit: function (v) {
        var nn = v.name.trim();
        if (!nn || nn.length > 40) { return [{ field: 'name', message: 'name must have 1 to 40 characters' }]; }
        if (allCategories().some(function (c) { return c.toLowerCase() === nn.toLowerCase(); })) { return [{ field: 'name', message: 'A category with this name exists' }]; }
        state.categories[v.type].push(nn); saveAndRefresh('Category added'); return null;
      } });
  }
  function loadSample() {
    api('/api/sample').then(function (s) {
      var settings = state.settings;
      state = normalizeState(s); state.settings = settings; state.month = s.month;
      view.selected = {}; view.filters = { search: '', type: '', category: '', min: '', max: '', sort: 'date', dir: 'desc', page: 1 };
      saveAndRefresh('Sample data loaded: ' + monthName(state.month));
      if (location.hash !== '#/dashboard') { location.hash = '#/dashboard'; }
    }, function (err) { toast(errText(err)); });
  }
  function pageSettings(main) {
    var s = state.settings;
    main.appendChild(h('div', { class: 'page-head' }, h('h1', { text: 'Settings' })));
    var cur = h('input', { id: 's-cur', maxlength: '3', value: s.currency, style: 'width:80px', onchange: function (e) {
      var v = e.target.value.trim(); if (!v) { e.target.value = s.currency; return; } state.settings.currency = v.slice(0, 3); saveAndRefresh('Currency symbol saved'); } });
    var week = h('select', { id: 's-week', onchange: function (e) { state.settings.weekStart = e.target.value; saveAndRefresh('First day of the week saved'); } },
      [h('option', { value: 'monday', text: 'Monday' }), h('option', { value: 'sunday', text: 'Sunday' })]);
    week.value = s.weekStart;
    var themes = h('fieldset', { class: 'row', style: 'border:none;padding:0;margin:0' }, h('legend', { class: 'sr-only', text: 'Theme' }),
      ['light', 'dark', 'system'].map(function (t) {
        return h('label', { class: 'row', style: 'font-weight:400' }, h('input', { type: 'radio', name: 'theme', value: t, checked: s.theme === t, onchange: function () { state.settings.theme = t; applyTheme(); saveAndRefresh('Theme saved'); } }), t.charAt(0).toUpperCase() + t.slice(1));
      }));
    var catList = function (type, title) {
      return h('div', null, h('h3', { text: title, style: 'margin:8px 0' }), h('ul', { style: 'list-style:none;padding:0;margin:0' }, state.categories[type].map(function (c) {
        var used = categoryUsed(c);
        return h('li', { class: 'row', style: 'justify-content:space-between;padding:4px 0' }, chip(c), h('span', { class: 'row' },
          h('button', { type: 'button', class: 'btn small', text: 'Rename', 'aria-label': 'Rename ' + c, onclick: function () { renameCategory(type, c); } }),
          h('button', { type: 'button', class: 'btn small danger', text: 'Delete', 'aria-label': 'Delete ' + c + (used ? ' (in use)' : ''), disabled: used, title: used ? 'Used by transactions, rules or budgets' : null, onclick: function () {
            state.categories[type] = state.categories[type].filter(function (x) { return x !== c; }); saveAndRefresh('Category deleted'); } })));
      })));
    };
    main.appendChild(h('div', { class: 'stack' },
      h('section', { class: 'card', 'aria-labelledby': 'h-pref' }, h('h2', { id: 'h-pref', text: 'Preferences' }),
        h('div', { class: 'stack' },
          h('div', { class: 'field', style: 'margin:0' }, h('label', { for: 's-cur', text: 'Currency symbol' }), cur),
          h('div', { class: 'field', style: 'margin:0' }, h('label', { for: 's-week', text: 'First day of the week' }), week),
          h('div', null, h('div', { style: 'font-weight:600;font-size:14px;margin-bottom:8px', text: 'Theme' }), themes))),
      h('section', { class: 'card', 'aria-labelledby': 'h-cats' }, h('h2', { id: 'h-cats' }, 'Categories', h('button', { type: 'button', class: 'btn small', text: '+ Add category', onclick: addCategoryModal })),
        catList('expense', 'Expense categories'), catList('income', 'Income categories')),
      h('section', { class: 'card', 'aria-labelledby': 'h-data' }, h('h2', { id: 'h-data', text: 'Data' }),
        h('p', { class: 'muted', text: 'Your data stays in this browser. Nothing is stored on the server.' }),
        h('div', { class: 'row' },
          h('button', { type: 'button', class: 'btn', text: 'Load sample data', onclick: function () {
            if (state.transactions.length) { confirmDialog('Load sample data?', 'This replaces your current data with the sample dataset.', 'Load sample data', loadSample); } else { loadSample(); } } }),
          h('button', { type: 'button', class: 'btn danger', text: 'Reset all data', onclick: function () {
            confirmDialog('Reset all data?', 'This deletes every transaction, rule, budget and goal in this browser.', 'Reset all data', function () {
              state = defaults(); view.selected = {}; view.preview = null; applyTheme(); saveAndRefresh('All data was reset');
            }, 'RESET'); } })))));
  }

  // ------------------------------------------------------------------ router and drawing
  function currentRoute() {
    var r = (location.hash || '').replace(/^#\//, '');
    return ROUTES.indexOf(r) >= 0 ? r : 'dashboard';
  }
  function draw() {
    var route = currentRoute(), main = document.getElementById('main');
    hideTip();
    document.getElementById('month-label').textContent = monthName(state.month);
    Array.prototype.forEach.call(document.querySelectorAll('#nav-list a'), function (a) {
      if (a.getAttribute('data-route') === route) { a.setAttribute('aria-current', 'page'); } else { a.removeAttribute('aria-current'); }
    });
    clear(main);
    if (!view.report) { return; }
    var pages = { dashboard: pageDashboard, transactions: pageTransactions, budgets: pageBudgets, goals: pageGoals, import: pageImport, settings: pageSettings };
    pages[route](main);
    if (view.refocus) {
      var el = document.getElementById(view.refocus);
      if (el) { el.focus(); if (el.setSelectionRange && /^(text|search)$/.test(el.type || '')) { var n = el.value.length; try { el.setSelectionRange(n, n); } catch (e) { /* ignore */ } } }
      view.refocus = null;
    }
  }
  function refresh() {
    var seq = ++view.seq, route = currentRoute();
    var jobs = [api('/api/report', payload())];
    if (route === 'dashboard') { jobs.push(api('/api/transactions/list', Object.assign(payload(), { query: {} }))); }
    if (route === 'transactions') { jobs.push(api('/api/transactions/list', Object.assign(payload(), { query: queryFromFilters() }))); }
    return Promise.all(jobs).then(function (res) {
      if (seq !== view.seq) { return; }
      view.report = res[0]; view.listing = res[1] || null;
      if (route === 'transactions' && view.listing && view.listing.page !== view.filters.page) { view.filters.page = view.listing.page; }
      draw();
    }, function (err) {
      if (seq !== view.seq) { return; }
      var main = document.getElementById('main'); clear(main);
      main.appendChild(h('div', { class: 'card', role: 'alert' }, h('h2', { text: 'Something went wrong' }), h('p', { text: errText(err) }),
        h('button', { type: 'button', class: 'btn', text: 'Try again', onclick: refresh })));
    });
  }

  function setMonth(m) { state.month = m; view.selected = {}; view.filters.page = 1; persist(); refresh(); }
  function init() {
    applyTheme();
    var app = document.getElementById('app');
    try { if (localStorage.getItem('spendwise.sidebar') === 'collapsed') { app.classList.add('collapsed'); } } catch (e) { /* ignore */ }
    var cb = document.getElementById('collapse-btn');
    cb.setAttribute('aria-pressed', app.classList.contains('collapsed') ? 'true' : 'false');
    cb.addEventListener('click', function () {
      var on = app.classList.toggle('collapsed');
      cb.setAttribute('aria-pressed', on ? 'true' : 'false');
      cb.setAttribute('aria-label', on ? 'Expand sidebar' : 'Collapse sidebar');
      try { localStorage.setItem('spendwise.sidebar', on ? 'collapsed' : 'open'); } catch (e) { /* ignore */ }
    });
    document.getElementById('prev-month').addEventListener('click', function () { setMonth(addMonths(state.month, -1)); });
    document.getElementById('next-month').addEventListener('click', function () { setMonth(addMonths(state.month, 1)); });
    document.getElementById('add-tx').addEventListener('click', function () { txModal(); });
    document.getElementById('theme-toggle').addEventListener('click', function () {
      state.settings.theme = resolvedTheme() === 'dark' ? 'light' : 'dark'; applyTheme(); persist();
      if (currentRoute() === 'settings') { draw(); }
    });
    window.addEventListener('hashchange', function () {
      document.getElementById('main').focus({ preventScroll: true });
      refresh();
    });
    refresh();
  }
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', init); } else { init(); }
})();

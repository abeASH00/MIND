// Belanja: Balance Sheet. What you have and what you owe, at the start of a period and at its end (or today).

import * as st from '../store.js';
import { esc, money, addDays, shortDate } from '../util.js';
import { periodFor, shiftPeriod, periodLabel, balances, toBase } from '../calc.js';
import { ACCOUNT_TYPES } from '../csv.js';
import { app, opts, baseCur } from '../app.js';
import { periodBar } from './parts.js';

const GROUPS = [
  ['What you have', ['bank', 'savings', 'cash', 'ewallet', 'investment', 'other'], 1],
  ['What you owe', ['credit', 'loan'], -1],
];

let p = null;

const arrow = (before, now, goodWhenUp) => {
  if (now === before) return '';
  const up = now > before;
  return `<span class="${up === goodWhenUp ? 'up' : 'down'}" aria-label="${up ? 'went up' : 'went down'}">${up ? '▲' : '▼'}</span>`;
};

function render() {
  if (!p) p = periodFor('month', app.today, opts());
  const from = addDays(p.start, -1);
  const to = p.end < app.today ? p.end : app.today;
  const accs = st.accounts(true).filter((a) => a.netWorth !== false);
  const all = st.txs();
  const b0 = balances(accs, all, from);
  const b1 = balances(accs, all, to);
  const val = (a, b) => toBase(b[a.id] || 0, a, baseCur());
  let net0 = 0;
  let net1 = 0;
  let html = `${periodBar(periodLabel(p, opts()))}<div class="bs-head num"><span>${esc(shortDate(from, true))}</span><span>${esc(shortDate(to, true))}</span></div>`;
  for (const [title, types, sign] of GROUPS) {
    const inGroup = accs.filter((a) => types.includes(a.type || 'other') && (!a.archived || val(a, b0) || val(a, b1)));
    // Money you owe shows as a positive amount owed.
    const g0 = inGroup.reduce((s, a) => s + sign * val(a, b0), 0);
    const g1 = inGroup.reduce((s, a) => s + sign * val(a, b1), 0);
    net0 += sign * g0;
    net1 += sign * g1;
    html += `<div class="bs-sec"><span>${title}</span></div>`;
    if (!inGroup.length) { html += `<div class="bs-row"><span class="muted small">Nothing here.</span><span></span><span></span></div>`; continue; }
    html += `<div class="bs-row"><span class="nm"><span>Total</span></span><span class="v">${money(g0)}</span><span class="v now">${money(g1)}${arrow(g0, g1, sign > 0)}</span></div>`;
    for (const type of types) {
      const list = inGroup.filter((a) => (a.type || 'other') === type);
      if (!list.length) continue;
      const t0 = list.reduce((s, a) => s + sign * val(a, b0), 0);
      const t1 = list.reduce((s, a) => s + sign * val(a, b1), 0);
      // The share chip only makes sense when both numbers point the same way (no "-1%" for an overdrawn wallet).
      const share = g1 && t1 / g1 > 0 ? Math.round((t1 / g1) * 100) : null;
      html += `<div class="bs-row"><span class="nm"><span>${esc(ACCOUNT_TYPES[type] || 'Other')}</span>${share != null ? `<span class="pct">${share}%</span>` : ''}</span><span class="v">${money(t0)}</span><span class="v now">${money(t1)}${arrow(t0, t1, sign > 0)}</span></div>`;
      for (const a of list) {
        const v0 = sign * val(a, b0);
        const v1 = sign * val(a, b1);
        html += `<a class="bs-row sub" href="#account-${a.id}"><span class="nm"><span>${esc(a.name)}</span></span><span class="v">${money(v0)}</span><span class="v now">${money(v1)}${arrow(v0, v1, sign > 0)}</span></a>`;
      }
    }
  }
  html += `<div class="bs-sec"><span>Net worth</span></div><div class="bs-row"><span class="nm"><span>Have minus owe</span></span><span class="v">${money(net0)}</span><span class="v now" style="${net1 < 0 ? 'color:var(--neg)' : ''}">${money(net1)}${arrow(net0, net1, true)}</span></div>
    <p class="muted small">Left column: end of ${esc(shortDate(from, true))}. Right column: ${to === app.today ? 'today' : esc(shortDate(to, true))}. Accounts left out of net worth aren't shown.</p>`;
  return html;
}

export default {
  render,
  actions: {
    prev: () => { p = shiftPeriod(p, -1, opts()); app.refresh(); },
    next: () => { p = shiftPeriod(p, 1, opts()); app.refresh(); },
    period: () => { p = periodFor('month', app.today, opts()); app.refresh(); },
  },
};

// Belanja: Items. What you spent (or earned) per item or shop name in a period, biggest first.

import * as st from '../store.js';
import { esc, money, pctText } from '../util.js';
import { periodFor, shiftPeriod, periodLabel, toBase } from '../calc.js';
import { catIconBadge } from '../ui.js';
import { app, go, opts, baseCur } from '../app.js';
import { periodBar, choosePeriodKind } from './parts.js';

let p = null;
let kind = 'e';

function render() {
  if (!p) p = periodFor('month', app.today, opts());
  const acc = st.idx().acc;
  const m = new Map();
  let total = 0;
  for (const t of st.txs()) {
    if (t.type !== kind || t.date < p.start || t.date > p.end) continue;
    const name = (t.title || st.catLabel(t.categoryId)).trim() || 'No name';
    const key = name.toLowerCase();
    const amt = toBase(t.amount, acc.get(t.accountId), baseCur());
    const r = m.get(key) || { name, amount: 0, count: 0, categoryId: t.categoryId };
    r.amount += amt;
    r.count += 1;
    m.set(key, r);
    total += amt;
  }
  const rows = [...m.values()].sort((a, b) => b.amount - a.amount);
  const max = rows.length ? Math.max(...rows.map((r) => Math.abs(r.amount))) : 1;
  let html = `<div class="seg-ctl" style="margin-bottom:12px"><button type="button" class="${kind === 'e' ? 'on' : ''}" data-act="kind" data-v="e">Spending</button><button type="button" class="${kind === 'i' ? 'on' : ''}" data-act="kind" data-v="i">Income</button></div>
    ${periodBar(periodLabel(p, opts()))}
    <div class="bhead" style="margin:4px 2px 10px"><span class="bt">${rows.length} item${rows.length === 1 ? '' : 's'}</span><span class="big num" style="${kind === 'i' ? 'color:var(--pos)' : ''}">${money(total)}</span></div>`;
  if (!rows.length) return html + `<div class="list"><div class="empty">Nothing in this period.</div></div>`;
  html += `<div class="list">${rows
    .slice(0, 150)
    .map((r) => `<button type="button" class="row" data-act="open" data-q="${esc(r.name)}">${catIconBadge(r.categoryId, 34)}<div class="meta"><div class="t">${esc(r.name)}</div><div class="s">${r.count} time${r.count === 1 ? '' : 's'} · ${pctText(total ? r.amount / total : 0)}</div>
      <div class="rank" style="margin-top:6px"><span class="bar" style="display:block"><i style="width:${((Math.abs(r.amount) / max) * 100).toFixed(1)}%;--b:var(--${kind === 'i' ? 'inc' : 'exp'})"></i></span></div></div>
      <div class="a num ${kind === 'i' ? 'inc' : 'exp'}">${money(r.amount)}</div></button>`)
    .join('')}</div>`;
  return html;
}

export default {
  render,
  actions: {
    kind: (b) => { kind = b.dataset.v; app.refresh(); },
    prev: () => { p = shiftPeriod(p, -1, opts()); app.refresh(); },
    next: () => { p = shiftPeriod(p, 1, opts()); app.refresh(); },
    period: async () => {
      const k = await choosePeriodKind(p.kind);
      if (k) { p = periodFor(k, app.today, opts()); app.refresh(); }
    },
    open: (b) => { app.historyFilter = { search: true, q: b.dataset.q }; go('#history'); },
  },
};

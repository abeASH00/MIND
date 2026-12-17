// Belanja: Net Earnings. Money in minus money out, month by month.

import * as st from '../store.js';
import { esc, money, MON } from '../util.js';
import { periodFor, periodLabel, periodSeries } from '../calc.js';
import { columns } from '../charts.js';
import { app, opts, baseCur } from '../app.js';

let months = 6;

const signed = (v) => money(v, { sign: v > 0 ? '+' : undefined });

function render() {
  const o = opts();
  const last = periodFor('month', app.today, o);
  const s = periodSeries(st.txs(), st.idx().acc, last, months, o, baseCur());
  const labels = s.map((x) => MON[Number(x.p.end.slice(5, 7)) - 1]);
  const titles = s.map((x) => periodLabel(x.p, o));
  const t = s.reduce((a, x) => ({ income: a.income + x.income, expense: a.expense + x.expense }), { income: 0, expense: 0 });
  const net = t.income - t.expense;
  // The average counts only the months since your records start, so empty months don't pull it down.
  const first = s.findIndex((x) => x.income || x.expense);
  const counted = first < 0 ? 0 : s.length - first;
  const avg = counted ? Math.round(net / counted) : 0;
  return `<div class="seg-ctl" style="margin-bottom:12px">${[3, 6, 12].map((n) => `<button type="button" class="${months === n ? 'on' : ''}" data-act="months" data-v="${n}">${n} months</button>`).join('')}</div>
    <div class="mcard" style="margin-top:0">
      <div class="bhead"><span class="bt">Net earnings</span><span class="big num" style="color:${net < 0 ? 'var(--neg)' : 'var(--pos)'}">${signed(net)}</span></div>
      <div class="estats">
        <div><span>Money in</span><b class="num">${money(t.income)}</b></div>
        <div><span>Money out</span><b class="num">${money(t.expense)}</b></div>
        <div><span>Average a month</span><b class="num" style="color:${avg < 0 ? 'var(--neg)' : 'var(--pos)'}">${signed(avg)}</b></div>
      </div>
      ${columns({ labels, titles, label: 'Money in and out by month', series: [{ name: 'Income', color: 'inc', values: s.map((x) => x.income) }, { name: 'Spent', color: 'exp', values: s.map((x) => x.expense) }] })}
    </div>
    <div class="list" style="margin-top:12px">${s
      .map((x, i) => ({ x, title: titles[i] }))
      .reverse()
      .map(({ x, title }) => {
        const n = x.income - x.expense;
        const empty = !x.income && !x.expense;
        return `<div class="row"><div class="meta"><div class="t">${esc(title)}</div><div class="s num">${empty ? 'Nothing recorded' : `In ${money(x.income)} · Out ${money(x.expense)}`}</div></div><div class="a num ${n < 0 ? 'exp' : n > 0 ? 'inc' : ''}">${empty ? '–' : signed(n)}</div></div>`;
      })
      .join('')}</div>`;
}

export default {
  render,
  actions: { months: (b) => { months = Number(b.dataset.v); app.refresh(); } },
};

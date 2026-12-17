// Belanja: Main. Cards: what needs a tap, this month, the last 7 days, the budget, the calendar, accounts and recent spending.

import * as st from '../store.js';
import { esc, money, longDate, diffDays, addDays, parseISO, weekday, DOW } from '../util.js';
import { periodFor, periodLabel, totals, balances, netWorth, budgetProgress, childMap, dueDates, nextDates, byCategory, shiftPeriod, sortTx, toBase } from '../calc.js';
import { icon } from '../icons.js';
import { columns, donut, paceBar } from '../charts.js';
import { app, opts, baseCur } from '../app.js';
import { inboxCount } from '../capture.js';
import { dayGroups } from './parts.js';
import { monthGrid } from './calendar.js';

function insights(p, txs, accMap, catMap, overall) {
  const out = [];
  const o = opts();
  const today = app.today;
  if (today < p.start || today > p.end) return out;
  const elapsed = diffDays(p.start, today) + 1;
  const total = diffDays(p.start, p.end) + 1;
  const now = totals(txs.filter((t) => t.date >= p.start && t.date <= today), accMap, baseCur());
  if (overall && elapsed >= 5) {
    const projected = Math.round((now.expense / elapsed) * total);
    if (projected > overall.limit) out.push(`At this pace you'll spend about ${money(projected)} this month, ${money(projected - overall.limit)} over your budget.`);
    else out.push(`On track: about ${money(projected)} by the end of the month, inside your ${money(overall.limit)} budget.`);
  }
  // Compare with the same days of last month.
  const prev = shiftPeriod(p, -1, o);
  const prevEnd = addDays(prev.start, elapsed - 1);
  const a = byCategory(txs.filter((t) => t.date >= p.start && t.date <= today), catMap, accMap, 'expense', baseCur()).parents;
  const b = new Map(byCategory(txs.filter((t) => t.date >= prev.start && t.date <= prevEnd), catMap, accMap, 'expense', baseCur()).parents.map((x) => [x.id, x.amount]));
  let best = null;
  for (const c of a) {
    const before = b.get(c.id) || 0;
    const up = c.amount - before;
    if (before > 0 && up >= 5000 && up / before >= 0.25 && (!best || up > best.up)) best = { name: c.name, up };
  }
  if (best) out.push(`${best.name} is ${money(best.up)} higher than at this point last month.`);
  return out.slice(0, 2);
}

// The month's total budget: one for everything if set, else the category budgets added up
// (a category's own budget is skipped when its group already has one).
export function budgetTotal(list) {
  const overall = list.find((b) => !b.budget.categoryId);
  if (overall) return { limit: overall.limit, spent: overall.spent };
  const cat = st.idx().cat;
  const ids = new Set(list.map((b) => b.budget.categoryId));
  let limit = 0;
  for (const b of list) {
    const c = cat.get(b.budget.categoryId);
    if (c && c.parentId && ids.has(c.parentId)) continue;
    limit += b.limit;
  }
  return { limit, spent: null };
}

function render() {
  const s = st.S.settings;
  const o = opts();
  const p = periodFor('month', app.today, o);
  const all = st.txs();
  const { acc: accMap, cat: catMap } = st.idx();
  const inP = all.filter((t) => t.date >= p.start && t.date <= p.end);
  const t = totals(inP, accMap, baseCur());
  const kids = childMap(st.S.categories);
  const budgets = st.S.budgets.filter((b) => !b.deleted).map((b) => budgetProgress(b, all, kids, accMap, p, app.today, baseCur()));
  const bt = budgetTotal(budgets);
  const elapsed = diffDays(p.start, app.today) + 1;
  const days = diffDays(p.start, p.end) + 1;
  const pace = Math.min(1, elapsed / days);
  const accs = st.accounts();
  const bal = balances(st.accounts(true), all);
  const nw = netWorth(st.accounts(true), bal, baseCur());
  const nInbox = inboxCount();

  let html = '';
  if (app.demo && !s.hideDemoNote) html += `<div class="banner" style="margin-top:0"><span>A demo with example data. What you add stays in this browser only.</span><button type="button" data-act="hideNote">Got it</button></div>`;
  if (app.trial && !s.hideDemoNote) html += `<div class="banner" style="margin-top:0"><span>Test version: everything stays in this browser only. For daily use, install your own copy.</span><button type="button" data-act="hideNote">Got it</button></div>`;

  // Things that need a tap.
  if (nInbox) html += `<a class="cta" href="#inbox"><span class="ico">${nInbox}</span><span class="meta"><b>${nInbox} payment${nInbox === 1 ? '' : 's'} to check</b><span>Belanja filled in the details. Tap to confirm.</span></span><span class="chev">${icon('next', 18)}</span></a>`;
  const rules = st.S.recurring.filter((r) => !r.deleted && r.active !== false);
  const due = rules.filter((r) => r.mode === 'remind' && dueDates(r, app.today).length);
  const soon = rules.filter((r) => r.mode === 'remind' && !due.includes(r) && nextDates(r, app.today, 3, 1).length);
  if (due.length || soon.length) {
    const names = [...due, ...soon].map((r) => r.template.title || 'Bill').slice(0, 3).join(', ');
    html += `<a class="cta" href="#bills"><span class="ico">${icon('bell', 18)}</span><span class="meta"><b>${due.length ? `${due.length} bill${due.length === 1 ? '' : 's'} due` : 'Bills coming up'}</b><span>${esc(names)}</span></span><span class="chev">${icon('next', 18)}</span></a>`;
  }
  for (const a of accs.filter((x) => x.type === 'credit' && x.dueDay && (bal[x.id] || 0) < 0)) {
    const { y, m } = parseISO(app.today);
    let dueDate = `${y}-${String(m).padStart(2, '0')}-${String(Math.min(28, a.dueDay)).padStart(2, '0')}`;
    if (dueDate < app.today) dueDate = addDays(dueDate, 30);
    const left = diffDays(app.today, dueDate);
    if (left <= 7) html += `<a class="cta" href="#account-${a.id}"><span class="ico">${icon('card', 18)}</span><span class="meta"><b>Pay ${esc(a.name)} ${left === 0 ? 'today' : `in ${left} day${left === 1 ? '' : 's'}`}</b><span>Balance ${money(-bal[a.id])}</span></span><span class="chev">${icon('next', 18)}</span></a>`;
  }

  // This month.
  html += `<section class="mcard"><h3><span>${esc(periodLabel(p, o))}</span><a href="#history">Details</a></h3>
    <div class="bhead"><span class="bt">Spent</span><span class="big num">${money(t.expense)}</span></div>
    <div class="avg num"><div><span>Income</span><span style="color:var(--pos)">${money(t.income)}</span></div><div><span>Left over</span><span style="${t.net < 0 ? 'color:var(--neg)' : ''}">${money(t.net, { sign: t.net > 0 ? '+' : undefined })}</span></div></div>
  </section>`;

  const tips = insights(p, all, accMap, catMap, bt.limit ? { limit: bt.limit } : null);
  if (tips.length) html += `<div class="stack" style="margin-top:12px">${tips.map((x) => `<div class="insight">${icon('spark', 16)}<span>${esc(x)}</span></div>`).join('')}</div>`;

  // Daily summary: the last 7 days, and averages.
  const daysBack = (n) => Array.from({ length: n }, (_, i) => addDays(app.today, i - n + 1));
  const spentOn = new Map();
  for (const x of all) if (x.type === 'e' && x.date > addDays(app.today, -30) && x.date <= app.today) spentOn.set(x.date, (spentOn.get(x.date) || 0) + toBase(x.amount, accMap.get(x.accountId), baseCur()));
  const week = daysBack(7);
  const sumOf = (list) => list.reduce((a, d) => a + (spentOn.get(d) || 0), 0);
  html += `<section class="mcard"><h3><span>Daily summary</span><a href="#calendar">Calendar</a></h3>
    ${columns({ labels: week.map((d) => DOW[weekday(d)]), titles: week.map((d) => longDate(d)), label: 'Spending in the last 7 days', valueLabels: true, height: 170, series: [{ name: 'Spent', color: 'exp', values: week.map((d) => Math.max(0, spentOn.get(d) || 0)) }] })}
    <div class="avg num"><div><span>7-day average</span><span class="amt-red">−${money(Math.round(sumOf(week) / 7))}</span></div><div><span>30-day average</span><span class="amt-red">−${money(Math.round(sumOf(daysBack(30)) / 30))}</span></div></div>
  </section>`;

  // Budget summary: where this month's money went, and the month's budget.
  const cats = byCategory(inP, catMap, accMap, 'expense', baseCur());
  if (cats.total > 0 || bt.limit) {
    const top = cats.parents.slice(0, 3).map((x) => ({ name: x.name, value: x.amount, color: x.color || 'c0' }));
    const rest = cats.parents.slice(3).reduce((a, x) => a + x.amount, 0);
    if (rest > 0) top.push({ name: 'Others', value: rest, color: 'c0' });
    const pct = bt.limit ? cats.total / bt.limit : 0;
    html += `<section class="mcard"><h3><span>Budget summary</span><a href="#budgets">Budget</a></h3>
      ${cats.total > 0 ? donut(top) : '<p class="muted small" style="margin:0">Nothing spent yet this month.</p>'}
      <div class="btable num"><div class="th"><span>Category</span><span>Actual</span><span>Budget</span></div>
        <div class="tr"><span>Expense</span><span class="amt-red">${money(cats.total)}</span><span>${bt.limit ? money(bt.limit) : '—'}</span></div></div>
      ${bt.limit ? `<div style="margin-top:8px">${paceBar(pct, pace, pct > 1 ? 'over' : pct > pace + 0.15 ? 'near' : 'ok')}</div>` : `<p class="muted small" style="margin:8px 0 0">No budgets yet. Set some in the Budget tab.</p>`}
    </section>`;
  }

  // Calendar.
  html += `<section class="mcard"><h3><span>Calendar</span><a href="#calendar">Open</a></h3>${monthGrid(app.today.slice(0, 8) + '01', app.today, { mini: true }).html}</section>`;

  // Accounts.
  html += `<section class="mcard"><h3><span>Accounts · ${money(nw.net)}</span><a href="#accounts">All</a></h3><div class="list" style="border:0">${accs
    .slice(0, 8)
    .map((a) => `<a class="row" href="#account-${a.id}" style="padding:9px 2px"><div class="meta"><div class="t">${esc(a.name)}</div></div><div class="a num ${(bal[a.id] || 0) < 0 ? 'exp' : ''}">${money(bal[a.id] || 0, { cur: a.currency || baseCur() })}</div></a>`)
    .join('')}</div></section>`;

  // Recent.
  const recent = all.filter((x) => x.date <= app.today).sort(sortTx);
  html += `<section class="mcard"><h3><span>Recent</span><a href="#history">All</a></h3>${recent.length ? dayGroups(recent.slice(0, 6)) : `<div class="empty">Nothing yet. Tap + to add your first expense.</div>`}</section>`;
  return html;
}

export default {
  render,
  appbar: () => `<button type="button" class="iconbtn flat" data-act="search" aria-label="Search">${icon('search', 20)}</button>`,
  actions: {
    hideNote: () => st.setSettings({ hideDemoNote: true }),
    search: () => { app.historyFilter = { search: true }; location.hash = '#history'; },
    calDay: (b) => { app.calendarDay = b.dataset.d; location.hash = '#calendar'; },
  },
};

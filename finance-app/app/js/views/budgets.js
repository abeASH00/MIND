// Belanja: Budget. The month's total spending against its budget, then each category group
// (tap to open or close) with its categories. Every bar shows how much is used and where today is.

import * as st from '../store.js';
import { esc, money, diffDays, pctText } from '../util.js';
import { periodFor, shiftPeriod, periodLabel, periodDays, budgetProgress, childMap, lines, toBase } from '../calc.js';
import { icon } from '../icons.js';
import { paceBar } from '../charts.js';
import { keypad, pickCategory, pickFrom, toast, catIconBadge } from '../ui.js';
import { app, opts, baseCur } from '../app.js';
import { periodBar } from './parts.js';
import { budgetTotal } from './home.js';

let p = null;
let showAll = false;
const closed = new Set();

const stateOf = (pct, pace) => (pct > 1 ? 'over' : pace != null && pct > pace + 0.15 ? 'near' : 'ok');
const leftText = (spent, limit) => (spent <= limit ? `${money(limit - spent)} left from ${money(limit)}` : `${money(spent - limit)} over ${money(limit)}`);
const pctChip = (pct) => `<span class="pct${pct > 1 ? ' over' : ''}">${Math.round(pct * 100)}%</span>`;

function render() {
  if (!p) p = periodFor('month', app.today, opts());
  const all = st.txs();
  const kids = childMap(st.S.categories);
  const accMap = st.idx().acc;
  const list = st.S.budgets.filter((b) => !b.deleted).map((b) => budgetProgress(b, all, kids, accMap, p, app.today, baseCur()));
  const byCat = new Map(list.filter((b) => b.budget.categoryId).map((b) => [b.budget.categoryId, b]));
  const live = p.start <= app.today && app.today <= p.end;
  const pace = live ? (diffDays(p.start, app.today) + 1) / periodDays(p) : null;

  // Spending per category in this period (splits counted per part, refunds take away).
  const spent = new Map();
  let total = 0;
  for (const t of all) {
    if (t.type !== 'e' || t.date < p.start || t.date > p.end) continue;
    const acc = accMap.get(t.accountId);
    for (const ln of lines(t)) {
      const v = toBase(ln.amount, acc, baseCur());
      spent.set(ln.categoryId, (spent.get(ln.categoryId) || 0) + v);
      total += v;
    }
  }

  const bt = budgetTotal(list);
  let html = periodBar(periodLabel(p, opts()));
  html += `<section class="bsum"><div class="bhead"><span class="bt">Expense</span><span class="big num">${money(total)}</span></div>`;
  if (bt.limit) {
    const pct = total / bt.limit;
    html += `<div class="bline">${pctChip(pct)}<span class="num">${leftText(total, bt.limit)}</span></div>${paceBar(pct, pace, stateOf(pct, pace))}`;
  } else {
    html += `<div class="bline"><span>No budget yet</span><button type="button" class="link" data-act="add">Set one</button></div>`;
  }
  html += `</section>`;

  // Groups with spending but no budget at all wait at the bottom in one short list,
  // unless "Show every category" is on.
  const loose = [];
  for (const parent of st.parents('expense')) {
    const children = st.children(parent.id);
    const ids = [parent.id, ...children.map((c) => c.id)];
    const pSpent = ids.reduce((s, id) => s + (spent.get(id) || 0), 0);
    const own = byCat.get(parent.id);
    const kidLimits = children.reduce((s, c) => s + (byCat.get(c.id)?.limit || 0), 0);
    const pLimit = own ? own.limit : kidLimits;
    if (!showAll && !pLimit) {
      if (pSpent) loose.push({ parent, pSpent });
      continue;
    }
    const shownKids = children.filter((c) => showAll || spent.get(c.id) || byCat.has(c.id));
    const isClosed = closed.has(parent.id);
    html += `<div class="bgroup"><button type="button" class="bparent" data-act="toggle" data-id="${parent.id}" aria-expanded="${!isClosed}">
        <span class="r1"><span class="gchev${isClosed ? ' closed' : ''}">${icon('down', 16)}</span><b>${esc(parent.name)}</b><span class="amt-red num">${money(pSpent)}</span></span>
        ${pLimit ? `<span class="bline">${pctChip(pSpent / pLimit)}<span class="num">${leftText(pSpent, pLimit)}</span></span>${paceBar(pSpent / pLimit, pace, stateOf(pSpent / pLimit, pace))}` : ''}
      </button>`;
    if (!isClosed) {
      html += `<div class="bkids">`;
      for (const c of shownKids) {
        const b = byCat.get(c.id);
        const v = spent.get(c.id) || 0;
        if (b) {
          html += `<button type="button" class="bkid" data-act="edit" data-cat="${c.id}">
            <span class="r1">${catIconBadge(c.id, 34)}<span class="nm">${esc(c.name)}</span><span class="amt-red num">${money(v)}</span></span>
            <span class="bline">${pctChip(v / b.limit)}<span class="num">${leftText(v, b.limit)}</span></span>${paceBar(v / b.limit, pace, stateOf(v / b.limit, pace), { label: false })}
          </button>`;
        } else {
          const sub = pLimit ? `${pctText(v / pLimit)} of the group's budget` : 'No budget · tap to set one';
          html += `<button type="button" class="bkid" data-act="edit" data-cat="${c.id}">
            <span class="r1">${catIconBadge(c.id, 34)}<span class="nm2"><span class="nm">${esc(c.name)}</span><span class="sub">${sub}</span></span><span class="amt-red num">${money(v)}</span></span>
          </button>`;
        }
      }
      const foot = own ? `${esc(parent.name)} budget: ${money(own.limit)} a month` : `Set one budget for all of ${esc(parent.name)}`;
      html += `<button type="button" class="bkid foot" data-act="edit" data-cat="${parent.id}"><span class="r1"><span>${foot}</span>${icon(own ? 'edit' : 'plus', 16)}</span></button>`;
      html += `</div>`;
    }
    html += `</div>`;
  }
  if (loose.length) {
    const sum = loose.reduce((s, x) => s + x.pSpent, 0);
    html += `<div class="bgroup"><div class="bnohead"><b>No budget set</b><span class="amt-red num">${money(sum)}</span></div><p class="muted small">Spending in these groups still counts in the total above. Tap one to give it a budget.</p><div class="bkids">${loose
      .map(({ parent, pSpent }) => `<button type="button" class="bkid" data-act="edit" data-cat="${parent.id}">
        <span class="r1">${catIconBadge(parent.id, 34)}<span class="nm2"><span class="nm">${esc(parent.name)}</span><span class="sub">${pctText(total ? pSpent / total : 0)} of the month's spending</span></span><span class="amt-red num">${money(pSpent)}</span></span>
      </button>`)
      .join('')}</div></div>`;
  }
  html += `<label class="field card" style="margin-top:18px;padding:12px" for="b-all"><span class="v"><span>Show every category</span></span><span class="switch"><input type="checkbox" id="b-all" ${showAll ? 'checked' : ''}><span></span></span></label>`;
  return html;
}

function mount(el) {
  el.querySelector('#b-all')?.addEventListener('change', (e) => { showAll = e.target.checked; app.refresh(); });
}

function setLimit(categoryId, current) {
  keypad({
    title: 'Monthly budget',
    value: current ? current.amount : 0,
    onDone: (v) => {
      if (!(v > 0)) return;
      if (current) st.save('budgets', { ...current, amount: v });
      else st.save('budgets', { categoryId: categoryId || null, amount: v }).then(() => toast('Budget set'));
    },
  });
}

async function editFor(categoryId) {
  const bud = st.S.budgets.find((x) => !x.deleted && (x.categoryId || null) === (categoryId || null));
  if (!bud) return setLimit(categoryId, null);
  const v = await pickFrom(st.catLabel(categoryId, true), [{ value: 'amount', label: 'Change the monthly budget', sub: money(bud.amount) }, { value: 'delete', label: 'Remove this budget' }]);
  if (v === 'amount') setLimit(categoryId, bud);
  if (v === 'delete') {
    await st.remove('budgets', bud.id);
    toast('Budget removed', { label: 'Undo', run: () => st.save('budgets', { ...bud, deleted: false }) });
  }
}

export default {
  render,
  mount,
  appbar: () => `<button type="button" class="iconbtn flat" data-act="add" aria-label="Add a budget">${icon('plus', 20)}</button>`,
  actions: {
    prev: () => { p = shiftPeriod(p, -1, opts()); app.refresh(); },
    next: () => { p = shiftPeriod(p, 1, opts()); app.refresh(); },
    period: () => { p = periodFor('month', app.today, opts()); app.refresh(); },
    toggle: (b) => { const id = b.dataset.id; if (closed.has(id)) closed.delete(id); else closed.add(id); app.refresh(); },
    edit: (b) => editFor(b.dataset.cat),
    add: async () => {
      const v = await pickFrom('Budget for', [{ value: '__all', label: 'All spending', sub: 'One number for the whole month' }, { value: '__cat', label: 'One category or group' }]);
      if (v === '__all') return editFor(null);
      if (v === '__cat') {
        const id = await pickCategory({ kind: 'expense', allowParent: true, title: 'Budget for which category?' });
        if (id) editFor(id);
      }
    },
  },
};

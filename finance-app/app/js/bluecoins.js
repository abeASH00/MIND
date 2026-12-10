// Belanja: reads a Bluecoins backup file (.fydb) directly, so you don't need to export a CSV.
// It only reads the file; it never changes it.
//
// How Bluecoins stores things (worked out from a real backup):
// - Amounts are in millionths of the currency: -13900000 means -13.90. Expenses are negative.
// - transactionTypeID: 2 = starting balance, 3 = expense, 4 = income, 5 = transfer (1 = account created, amount 0).
// - deletedTransaction: 5 = deleted, 6 = normal.
// - A transfer is two rows with the same transferGroupID: money out (negative) and money in (positive).
// - Rows with reminderTransaction set are future dates of a repeating bill, not real transactions.
//   Each reminderGroupID is one repeating bill.
// - Category groups: 3 = spending, 2 = income. Names in brackets, like "(Transfer)", are Bluecoins' own.
// - Budgets: a category's budget is on when its budgetEnabled... column is 0 and it has an amount.

import { uid, addDays, addMonths, diffDays } from './util.js';

const TYPE = { 3: 'e', 4: 'i', 5: 't' };
const ACCOUNT_TYPE = { 1: 'other', 2: 'other', 3: 'bank', 4: 'cash', 5: 'investment', 6: 'other', 7: 'other', 8: 'credit', 9: 'loan', 10: 'loan', 11: 'loan', 12: 'other', 13: 'loan', 15: 'ewallet', 16: 'investment' };
const GROUP_KIND = { 3: 'expense', 2: 'income' };
const FREQ = { 1: 'daily', 2: 'weekly', 4: 'monthly', 5: 'yearly' };
const COLORS = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8'];

const sen = (micro) => Math.round(Number(micro || 0) / 10000);
const dayOf = (s) => String(s || '').slice(0, 10);
const timeOf = (s) => String(s || '').slice(11, 16);
const clean = (s) => String(s ?? '').replace(/\s+/g, ' ').trim();
const isSpecial = (name) => /^\(.*\)$/.test(clean(name));
const lower = (s) => clean(s).toLowerCase();

/* ---------------- Opening the file (in the app) ---------------- */

let sqlReady = null;
// Loads sql.js (MIT licence, in app/vendor/sqljs), the small library that reads database files.
function loadSqlJs(dir = window.BELANJA_SQL_DIR || 'vendor/sqljs/') {
  // The test version uses the plain-JavaScript build (from the jsDelivr CDN), for pages that can't run WebAssembly.
  const asm = !!window.BELANJA_SQL_ASM;
  if (!sqlReady) {
    sqlReady = new Promise((resolve, reject) => {
      if (window.initSqlJs) return resolve(window.initSqlJs);
      const s = document.createElement('script');
      s.src = dir + (asm ? 'sql-asm.js' : 'sql-wasm.js');
      s.onload = () => resolve(window.initSqlJs);
      s.onerror = () => { sqlReady = null; reject(new Error("Couldn't load the backup reader. Check your internet connection and try again.")); };
      document.head.appendChild(s);
    }).then((init) => init({ locateFile: (f) => dir + f }));
  }
  return sqlReady;
}

export const looksLikeBackup = (bytes) => new TextDecoder().decode(bytes.slice(0, 15)) === 'SQLite format 3';

export async function openBackup(buffer) {
  const SQL = await loadSqlJs();
  const db = new SQL.Database(new Uint8Array(buffer));
  try {
    return readTables(db);
  } finally {
    db.close();
  }
}

// Pulls the tables Belanja needs out of an open sql.js database.
export function readTables(db) {
  const has = new Set(db.exec("SELECT name FROM sqlite_master WHERE type = 'table'")[0]?.values.map((v) => v[0]) || []);
  for (const t of ['TRANSACTIONSTABLE', 'ACCOUNTSTABLE', 'CHILDCATEGORYTABLE', 'PARENTCATEGORYTABLE', 'ITEMTABLE']) {
    if (!has.has(t)) throw new Error("This file isn't a Bluecoins backup.");
  }
  const all = (sql) => {
    const res = db.exec(sql);
    if (!res.length) return [];
    const { columns, values } = res[0];
    return values.map((v) => Object.fromEntries(columns.map((c, i) => [c, v[i]])));
  };
  return {
    accounts: all('SELECT * FROM ACCOUNTSTABLE'),
    parents: all('SELECT * FROM PARENTCATEGORYTABLE'),
    children: all('SELECT * FROM CHILDCATEGORYTABLE'),
    txs: all('SELECT * FROM TRANSACTIONSTABLE'),
    items: all('SELECT * FROM ITEMTABLE'),
    labels: has.has('LABELSTABLE') ? all('SELECT * FROM LABELSTABLE') : [],
  };
}

/* ---------------- Turning the tables into Belanja data ----------------
   Gives the same shape as csv.js buildImport, plus budgets, repeating bills and account details.
   Every transaction remembers its Bluecoins id (importKey), so importing a newer backup later
   only adds what's new. */

export function convertBackup(T, existing, opts = {}) {
  const now = opts.now || Date.now();
  const batch = opts.batchId || uid();
  const base = opts.base || 'MYR';
  const problems = [];

  // Accounts: reuse yours with the same name (keeping what helps read notifications), add the rest.
  const live = existing.accounts.filter((a) => !a.deleted);
  const byName = new Map(live.map((a) => [lower(a.name), a]));
  const accMap = new Map();
  const newAccounts = [];
  const accountPatches = [];
  for (const r of T.accounts) {
    const name = clean(r.accountName);
    if (!name || !r.accountTypeID || r.accountsTableID <= 0) continue; // "(No Account)" placeholders
    const type = ACCOUNT_TYPE[r.accountTypeID] || 'other';
    const credit = type === 'credit';
    const limit = credit && r.creditLimit > 0 ? sen(r.creditLimit) : undefined;
    const due = credit && r.creditCardDueDate >= 1 && r.creditCardDueDate <= 28 ? r.creditCardDueDate : undefined;
    const found = byName.get(lower(name));
    if (found) {
      accMap.set(r.accountsTableID, found.id);
      const patch = {};
      if (limit && !found.creditLimit) patch.creditLimit = limit;
      if (due && !found.dueDay) patch.dueDay = due;
      if (Object.keys(patch).length) accountPatches.push({ id: found.id, ...patch });
      continue;
    }
    const currency = clean(r.accountCurrency) || base;
    const a = {
      id: uid(), name, type, currency, rate: currency === base ? 1 : r.accountConversionRateNew ? 1 / r.accountConversionRateNew : 1,
      opening: 0, netWorth: true, archived: !!r.accountHidden, order: live.length + newAccounts.length,
      aliases: [], notifApps: [], cardDigits: '', creditLimit: limit, dueDay: due, createdAt: now, updatedAt: now, importBatch: batch,
    };
    byName.set(lower(name), a);
    accMap.set(r.accountsTableID, a.id);
    newAccounts.push(a);
  }

  // Categories: groups become parents, the rest children. Reuse yours with the same names.
  const cats = existing.categories.filter((c) => !c.deleted);
  const key = (kind, parentId, name) => `${kind}|${parentId || ''}|${lower(name)}`;
  const catIdx = new Map(cats.map((c) => [key(c.kind, c.parentId, c.name), c]));
  const newCategories = [];
  const parentMap = new Map();
  const parentKind = new Map();
  let colour = cats.filter((c) => !c.parentId).length;
  for (const p of [...T.parents].sort((a, b) => a.parentCategoryTableID - b.parentCategoryTableID)) {
    const kind = GROUP_KIND[p.categoryGroupID];
    const name = clean(p.parentCategoryName);
    if (!kind || !name || isSpecial(name)) continue;
    let c = catIdx.get(key(kind, null, name));
    if (!c) {
      c = { id: uid(), kind, name, parentId: null, color: COLORS[colour++ % COLORS.length], order: cats.length + newCategories.length, createdAt: now, updatedAt: now, importBatch: batch };
      catIdx.set(key(kind, null, name), c);
      newCategories.push(c);
    }
    parentMap.set(p.parentCategoryTableID, c);
    parentKind.set(p.parentCategoryTableID, kind);
  }
  const childMap = new Map();
  const childKind = new Map();
  for (const ch of T.children) {
    const parent = parentMap.get(ch.parentCategoryID);
    const name = clean(ch.childCategoryName);
    if (!parent || !name || isSpecial(name)) continue;
    let c = catIdx.get(key(parent.kind, parent.id, name));
    if (!c) {
      c = { id: uid(), kind: parent.kind, name, parentId: parent.id, color: parent.color, order: newCategories.length, createdAt: now, updatedAt: now, importBatch: batch };
      catIdx.set(key(parent.kind, parent.id, name), c);
      newCategories.push(c);
    }
    childMap.set(ch.categoryTableID, c.id);
    childKind.set(ch.categoryTableID, parent.kind);
  }

  const items = new Map(T.items.map((i) => [i.itemTableID, clean(i.itemName)]));
  const labels = new Map();
  for (const l of T.labels) {
    const n = clean(l.labelName).replace(/\s+/g, '');
    if (!n) continue;
    if (!labels.has(l.transactionIDLabels)) labels.set(l.transactionIDLabels, []);
    const list = labels.get(l.transactionIDLabels);
    if (!list.includes(n)) list.push(n);
  }

  const seenKeys = new Set(existing.transactions.filter((t) => !t.deleted && t.importKey).map((t) => t.importKey));
  const seenOpen = new Set(existing.accounts.flatMap((a) => a.importOpenKeys || []));
  const seenRules = new Set((existing.recurring || []).filter((r) => !r.deleted && r.importKey).map((r) => r.importKey));
  let skipped = 0;

  const rows = T.txs.filter((r) => r.deletedTransaction !== 5);
  const real = rows.filter((r) => r.reminderTransaction == null);
  const reminders = rows.filter((r) => r.reminderTransaction != null);

  const base0 = (r) => ({
    id: uid(), date: dayOf(r.date), time: timeOf(r.date), title: items.get(r.itemID) || '', notes: clean(r.notes),
    labels: labels.get(r.transactionsTableID) || [], status: r.status === 1 ? 'pending' : 'cleared',
    source: 'import', importBatch: batch, createdAt: now, updatedAt: now,
  });
  const fxOf = (r) => {
    const cur = clean(r.transactionCurrency);
    if (!cur || cur === base || !r.conversionRateNew || r.conversionRateNew === 1) return undefined;
    return { currency: cur, amount: Math.abs(Math.round((Number(r.amount) * r.conversionRateNew) / 10000)), rate: 1 / r.conversionRateNew };
  };

  // Starting balances.
  const openings = [];
  for (const r of real.filter((x) => x.transactionTypeID === 2 || x.transactionTypeID === 1)) {
    const accountId = accMap.get(r.accountID);
    const k = 'bco:' + r.transactionsTableID;
    if (!accountId || !sen(r.amount)) continue;
    if (seenOpen.has(k)) { skipped++; continue; }
    openings.push({ accountId, amount: sen(r.amount), key: k });
  }

  // Expenses and income (rows sharing a split id become one transaction with parts).
  const txs = [];
  const splitGroups = new Map();
  for (const r of real.filter((x) => x.transactionTypeID === 3 || x.transactionTypeID === 4)) {
    const k = r.newSplitTransactionID ? `s${r.newSplitTransactionID}` : `r${r.transactionsTableID}`;
    if (!splitGroups.has(k)) splitGroups.set(k, []);
    splitGroups.get(k).push(r);
  }
  for (const g of splitGroups.values()) {
    const r = g[0];
    const k = 'bc:' + r.transactionsTableID;
    if (seenKeys.has(k)) { skipped++; continue; }
    const type = TYPE[r.transactionTypeID];
    // Bluecoins expenses are negative; one that is positive is money back (a refund).
    const signed = (x) => (type === 'e' ? -sen(x.amount) : sen(x.amount));
    const accountId = accMap.get(r.accountID) || null;
    if (!accountId) problems.push(`A ${type === 'e' ? 'payment' : 'receipt'} on ${dayOf(r.date)} has no account, so it was left out.`);
    if (!accountId) continue;
    const t = { ...base0(r), type, accountId, importKey: k };
    if (g.length > 1) {
      t.splits = g.map((x) => ({ categoryId: childMap.get(x.categoryID) || null, amount: signed(x), notes: clean(x.notes) }));
      t.amount = t.splits.reduce((s, x) => s + x.amount, 0);
      t.categoryId = t.splits[0].categoryId;
    } else {
      t.amount = signed(r);
      t.categoryId = childMap.get(r.categoryID) || null;
      const fx = fxOf(r);
      if (fx) t.fx = fx;
    }
    txs.push(t);
  }

  // Transfers: pair the money-out row with the money-in row.
  let unpaired = 0;
  const tGroups = new Map();
  for (const r of real.filter((x) => x.transactionTypeID === 5)) {
    const k = r.transferGroupID ? `g${r.transferGroupID}` : `r${r.transactionsTableID}`;
    if (!tGroups.has(k)) tGroups.set(k, []);
    tGroups.get(k).push(r);
  }
  for (const g of tGroups.values()) {
    const out = g.find((r) => r.amount < 0) || g.find((r) => r.accountReference === 1) || g[0];
    const into = g.find((r) => r !== out) || null;
    const k = 'bc:' + out.transactionsTableID;
    if (seenKeys.has(k)) { skipped++; continue; }
    if (!into) unpaired++;
    const t = { ...base0(out), type: 't', amount: Math.abs(sen(out.amount)), accountId: accMap.get(out.accountID) || null, toAccountId: into ? accMap.get(into.accountID) || null : null, categoryId: null, importKey: k };
    if (into && Math.abs(sen(into.amount)) !== t.amount) t.toAmount = Math.abs(sen(into.amount));
    if (!t.title) t.title = '';
    txs.push(t);
  }

  // Repeating bills: one rule per reminder group, starting from its next date.
  const recurring = [];
  const rGroups = new Map();
  for (const r of reminders) {
    if (!rGroups.has(r.reminderGroupID)) rGroups.set(r.reminderGroupID, []);
    rGroups.get(r.reminderGroupID).push(r);
  }
  for (const [gid, g] of rGroups) {
    const k = 'bcr:' + gid;
    if (seenRules.has(k)) { skipped++; continue; }
    const first = g[0];
    const type = TYPE[first.transactionTypeID];
    if (!type) continue;
    const outs = type === 't' ? g.filter((r) => r.amount < 0) : g;
    const dates = [...new Set(outs.map((r) => dayOf(r.date)))].sort();
    if (!dates.length) continue;
    const { freq, interval } = cadence(dates, first);
    const out = outs.find((r) => dayOf(r.date) === dates[0]) || outs[0];
    const into = type === 't' ? g.find((r) => r.transferGroupID === out.transferGroupID && r !== out) : null;
    recurring.push({
      id: uid(), active: true, mode: first.reminderAutomaticLogTransaction === 1 ? 'auto' : 'remind', freq, interval,
      startDate: dates[0], endDate: null, count: first.reminderEndingType === 1 ? undefined : dates.length, doneThrough: null,
      template: {
        type, title: items.get(out.itemID) || '', amount: Math.abs(sen(out.amount)), accountId: accMap.get(out.accountID) || null,
        toAccountId: into ? accMap.get(into.accountID) || null : null, categoryId: type === 't' ? null : childMap.get(out.categoryID) || null,
        notes: clean(out.notes), labels: labels.get(out.transactionsTableID) || [], time: timeOf(out.date),
      },
      importBatch: batch, importKey: k, createdAt: now, updatedAt: now,
    });
  }

  // Monthly budgets you had switched on.
  const budgets = [];
  const hasBudget = new Set((existing.budgets || []).filter((b) => !b.deleted).map((b) => b.categoryId || ''));
  const addBudget = (catId, micro, k) => {
    if (!catId || !(micro > 0) || hasBudget.has(catId)) return;
    hasBudget.add(catId);
    budgets.push({ id: uid(), categoryId: catId, amount: sen(micro), importBatch: batch, importKey: k, createdAt: now, updatedAt: now });
  };
  for (const p of T.parents) {
    if (parentKind.get(p.parentCategoryTableID) === 'expense' && p.budgetEnabledCategoryParent === 0) addBudget(parentMap.get(p.parentCategoryTableID)?.id, p.budgetAmountCategoryParent, 'bcb:p' + p.parentCategoryTableID);
  }
  for (const ch of T.children) {
    if (childKind.get(ch.categoryTableID) === 'expense' && ch.budgetEnabledCategoryChild === 0) addBudget(childMap.get(ch.categoryTableID), ch.budgetAmount, 'bcb:c' + ch.categoryTableID);
  }

  txs.sort((a, b) => (a.date + a.time < b.date + b.time ? -1 : 1));
  const counts = { e: 0, i: 0, t: 0 };
  for (const t of txs) counts[t.type]++;
  return {
    kind: 'bluecoins', batch, txs, newAccounts, newCategories, openings, budgets, recurring, accountPatches,
    skipped, problems, unpaired, counts, range: txs.length ? { start: txs[0].date, end: txs[txs.length - 1].date } : null,
  };
}

// Works out how often a repeating bill comes, from its upcoming dates (falls back to Bluecoins' own code).
function cadence(dates, r) {
  if (dates.length >= 2) {
    const [a, b] = dates;
    for (let m = 1; m <= 12; m++) if (addMonths(a, m) === b) return m === 12 ? { freq: 'yearly', interval: 1 } : { freq: 'monthly', interval: m };
    const gap = diffDays(a, b);
    if (gap > 0 && gap % 7 === 0) return { freq: 'weekly', interval: gap / 7 };
    if (gap === 365 || gap === 366) return { freq: 'yearly', interval: 1 };
    if (gap > 0) return { freq: 'daily', interval: gap };
  }
  return { freq: FREQ[r.reminderFrequency] || 'monthly', interval: r.reminderRepeatEvery || 1 };
}

export { addDays };

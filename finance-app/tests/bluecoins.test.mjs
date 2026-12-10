// Reading a Bluecoins backup (.fydb). Uses a small made-up backup built here, never anyone's real data.
// Run: node --test tests/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import initSqlJs from 'sql.js';
import { readTables, convertBackup, looksLikeBackup } from '../app/js/bluecoins.js';
import { balances } from '../app/js/calc.js';

const M = 1e6; // Bluecoins stores amounts in millionths

async function fakeBackup() {
  const SQL = await initSqlJs();
  const db = new SQL.Database();
  db.run(`
    CREATE TABLE ACCOUNTSTABLE (accountsTableID INTEGER, accountName TEXT, accountTypeID INTEGER, accountHidden INTEGER, accountCurrency TEXT, accountConversionRateNew REAL, creditLimit INTEGER, creditCardDueDate INTEGER);
    CREATE TABLE PARENTCATEGORYTABLE (parentCategoryTableID INTEGER, parentCategoryName TEXT, categoryGroupID INTEGER, budgetEnabledCategoryParent INTEGER, budgetAmountCategoryParent INTEGER);
    CREATE TABLE CHILDCATEGORYTABLE (categoryTableID INTEGER, childCategoryName TEXT, parentCategoryID INTEGER, budgetEnabledCategoryChild INTEGER, budgetAmount INTEGER);
    CREATE TABLE ITEMTABLE (itemTableID INTEGER, itemName TEXT);
    CREATE TABLE LABELSTABLE (labelsTableID INTEGER, labelName TEXT, transactionIDLabels INTEGER);
    CREATE TABLE TRANSACTIONSTABLE (transactionsTableID INTEGER, itemID INTEGER, amount INTEGER, transactionCurrency TEXT, conversionRateNew REAL, date TEXT,
      transactionTypeID INTEGER, categoryID INTEGER, accountID INTEGER, notes TEXT, status INTEGER, accountReference INTEGER, transferGroupID INTEGER,
      deletedTransaction INTEGER, newSplitTransactionID INTEGER, reminderTransaction INTEGER, reminderGroupID INTEGER, reminderFrequency INTEGER,
      reminderRepeatEvery INTEGER, reminderEndingType INTEGER, reminderAutomaticLogTransaction INTEGER);
  `);
  const ins = (table, cols, rows) => {
    const st = db.prepare(`INSERT INTO ${table} (${cols}) VALUES (${cols.split(',').map(() => '?').join(',')})`);
    for (const r of rows) st.run(r);
    st.free();
  };
  ins('ACCOUNTSTABLE', 'accountsTableID,accountName,accountTypeID,accountHidden,accountCurrency,accountConversionRateNew,creditLimit,creditCardDueDate', [
    [-1, '(No Account)', 0, 0, 'MYR', 1, 0, 1], [1, 'Maybank', 3, 0, 'MYR', 1, 0, 1], [2, 'Touch Wallet', 15, 0, 'MYR', 1, 0, 1],
    [3, 'My Card', 8, 0, 'MYR', 1, 3000 * M, 15], [4, 'Cash', 4, 0, 'MYR', 1, 0, 1],
  ]);
  ins('PARENTCATEGORYTABLE', 'parentCategoryTableID,parentCategoryName,categoryGroupID,budgetEnabledCategoryParent,budgetAmountCategoryParent', [
    [2, '(New Account)', 0, 1, null], [3, '(Transfer)', 1, 1, null], [10, 'Food', 3, 0, 500 * M], [11, 'Pay', 2, 1, null],
  ]);
  ins('CHILDCATEGORYTABLE', 'categoryTableID,childCategoryName,parentCategoryID,budgetEnabledCategoryChild,budgetAmount', [
    [2, '(New Account)', 2, 1, 0], [3, '(Transfer)', 3, 1, 0], [20, 'Lunch', 10, 1, 0], [21, 'Snacks ', 10, 0, 50 * M], [30, 'Salary', 11, 1, 0],
  ]);
  ins('ITEMTABLE', 'itemTableID,itemName', [[1, 'Nasi Lemak'], [2, 'Salary'], [3, 'Reload'], [4, 'Refund lunch'], [5, 'Netflix']]);
  ins('LABELSTABLE', 'labelsTableID,labelName,transactionIDLabels', [[1, 'Work ', 3]]);
  const cols = 'transactionsTableID,itemID,amount,transactionCurrency,conversionRateNew,date,transactionTypeID,categoryID,accountID,notes,status,accountReference,transferGroupID,deletedTransaction,newSplitTransactionID,reminderTransaction,reminderGroupID,reminderFrequency,reminderRepeatEvery,reminderEndingType,reminderAutomaticLogTransaction';
  const row = (id, item, amount, date, type, cat, acc, extra = {}) => [
    id, item, amount, extra.cur || 'MYR', extra.rate || 1, date, type, cat, acc, extra.notes || '', extra.status ?? 2, extra.ref ?? 1, extra.group ?? null,
    extra.del ?? 6, extra.split ?? 0, extra.rem ?? null, extra.rgroup ?? null, 4, 1, extra.end ?? 1, extra.auto ?? 1,
  ];
  ins('TRANSACTIONSTABLE', cols, [
    row(1, 0, 1000 * M, '2024-01-01 00:00:00', 2, 2, 1, { ref: 3 }),
    row(2, 0, -200 * M, '2024-01-01 00:00:00', 2, 2, 3, { ref: 3 }),
    row(3, 1, -12.5 * M, '2026-11-02 12:30:00', 3, 20, 2, { notes: 'with teh tarik' }),
    row(4, 4, 5 * M, '2026-11-03 09:00:00', 3, 20, 2),
    row(5, 2, 3000 * M, '2026-11-25 08:00:00', 4, 30, 1),
    row(6, 3, -100 * M, '2026-11-04 10:00:00', 5, 3, 1, { group: 900, ref: 1 }),
    row(7, 3, 100 * M, '2026-11-04 10:00:00', 5, 3, 2, { group: 900, ref: 2 }),
    row(8, 1, -99 * M, '2026-11-05 10:00:00', 3, 20, 2, { del: 5 }),
    row(9, 1, -10 * M, '2026-11-06 13:00:00', 3, 20, 4, { split: 77 }),
    row(10, 1, -5 * M, '2026-11-06 13:00:00', 3, 21, 4, { split: 77 }),
    row(11, 5, -44.7 * M, '2026-11-07 20:00:00', 3, 20, 1, { cur: 'USD', rate: 10 / 44.7 }),
    row(12, 5, -45 * M, '2026-12-15 07:00:00', 3, 20, 1, { rem: 9, rgroup: 555, end: 2 }),
    row(13, 5, -45 * M, '2027-01-15 07:00:00', 3, 20, 1, { rem: 9, rgroup: 555, end: 2 }),
    row(14, 5, -45 * M, '2027-02-15 07:00:00', 3, 20, 1, { rem: 9, rgroup: 555, end: 2 }),
    row(15, 3, -50 * M, '2026-12-20 07:00:00', 5, 3, 1, { rem: 9, rgroup: 556, group: 901, auto: 2 }),
    row(16, 3, 50 * M, '2026-12-20 07:00:00', 5, 3, 2, { rem: 9, rgroup: 556, group: 901, auto: 2, ref: 2 }),
    row(17, 3, -50 * M, '2027-01-20 07:00:00', 5, 3, 1, { rem: 9, rgroup: 556, group: 902, auto: 2 }),
    row(18, 3, 50 * M, '2027-01-20 07:00:00', 5, 3, 2, { rem: 9, rgroup: 556, group: 902, auto: 2, ref: 2 }),
  ]);
  const bytes = db.export();
  db.close();
  return { SQL, bytes };
}

test('reads a Bluecoins backup into accounts, categories, transactions, budgets and repeats', async () => {
  const { SQL, bytes } = await fakeBackup();
  assert.ok(looksLikeBackup(bytes));
  const db = new SQL.Database(bytes);
  const T = readTables(db);
  db.close();
  const existing = { accounts: [{ id: 'mine', name: 'maybank', type: 'bank', opening: 0, aliases: ['mbb'] }], categories: [], transactions: [], recurring: [], budgets: [] };
  const r = convertBackup(T, existing, { now: 1 });

  assert.deepEqual(r.newAccounts.map((a) => [a.name, a.type]), [['Touch Wallet', 'ewallet'], ['My Card', 'credit'], ['Cash', 'cash']]);
  assert.equal(r.newAccounts[1].creditLimit, 300000);
  assert.equal(r.newAccounts[1].dueDay, 15);
  assert.deepEqual(r.counts, { e: 4, i: 1, t: 1 });
  assert.equal(r.problems.length, 0);

  const byTitle = (t) => r.txs.find((x) => x.title === t);
  assert.equal(byTitle('Nasi Lemak').amount, 1250);
  assert.deepEqual(byTitle('Nasi Lemak').labels, ['Work']);
  assert.equal(byTitle('Nasi Lemak').time, '12:30');
  assert.equal(byTitle('Refund lunch').amount, -500, 'a positive Bluecoins expense is a refund');
  assert.equal(r.txs.find((x) => x.splits).amount, 1500);
  assert.deepEqual(byTitle('Netflix').fx.currency, 'USD');
  assert.equal(byTitle('Netflix').fx.amount, 1000);
  const tr = r.txs.find((x) => x.type === 't');
  assert.deepEqual([tr.accountId, tr.amount], ['mine', 10000]);
  assert.ok(!r.txs.some((x) => x.amount === 9900), 'deleted rows are left out');

  const names = new Map([...existing.accounts, ...r.newAccounts].map((a) => [a.name.toLowerCase(), a]));
  const accounts = [...existing.accounts, ...r.newAccounts].map((a) => ({ ...a }));
  for (const o of r.openings) accounts.find((a) => a.id === o.accountId).opening += o.amount;
  const b = balances(accounts, r.txs);
  assert.equal(b.mine, 100000 + 300000 - 10000 - 4470);
  assert.equal(b[names.get('touch wallet').id], -1250 + 500 + 10000);
  assert.equal(b[names.get('my card').id], -20000);
  assert.equal(b[names.get('cash').id], -1500);

  assert.equal(r.recurring.length, 2);
  const netflix = r.recurring.find((x) => x.template.title === 'Netflix');
  assert.deepEqual([netflix.freq, netflix.interval, netflix.startDate, netflix.count, netflix.mode, netflix.template.amount], ['monthly', 1, '2026-12-15', 3, 'auto', 4500]);
  const reload = r.recurring.find((x) => x.template.type === 't');
  assert.deepEqual([reload.startDate, reload.count, reload.mode, reload.template.accountId], ['2026-12-20', undefined, 'remind', 'mine']);
  assert.equal(reload.template.toAccountId, names.get('touch wallet').id);

  assert.deepEqual(r.budgets.map((x) => x.amount).sort(), [5000, 50000]);

  const again = convertBackup(T, { accounts: accounts.map((a) => ({ ...a, importOpenKeys: r.openings.filter((o) => o.accountId === a.id).map((o) => o.key) })), categories: r.newCategories, transactions: r.txs, recurring: r.recurring, budgets: r.budgets }, {});
  assert.equal(again.txs.length + again.openings.length + again.recurring.length + again.budgets.length, 0, 'importing the same backup twice adds nothing');
});

test('a file that is not a Bluecoins backup is refused', async () => {
  const SQL = await initSqlJs();
  const db = new SQL.Database();
  db.run('CREATE TABLE notes (id INTEGER)');
  assert.throws(() => readTables(db), /isn't a Bluecoins backup/);
  db.close();
  assert.ok(!looksLikeBackup(new TextEncoder().encode('Date,Amount\n')));
});

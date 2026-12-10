// The notification reader on a wide set of example messages in the styles Malaysian bank and
// e-wallet apps use, in English and Malay. Run: node --test tests/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { parseNotification } from '../app/js/smart.js';

const accounts = [
  { id: 'rhb', name: 'RHB Bank', type: 'bank', aliases: ['rhb'], notifApps: ['rhb'] },
  { id: 'cimb', name: 'CIMB Bank', type: 'bank', aliases: ['cimb bank', 'cimb'], notifApps: ['cimb'] },
  { id: 'visa', name: 'CIMB Petronas Visa-i', type: 'credit', aliases: ['petronas visa', 'visa-i'], notifApps: ['cimb'], cardDigits: '4321' },
  { id: 'may', name: 'Maybank', type: 'bank', aliases: ['maybank'], notifApps: ['maybank', 'mae'] },
  { id: 'tng', name: 'TnG', type: 'ewallet', aliases: ['tng', 'touch n go', "touch 'n go"], notifApps: ['tng', "touch 'n go"] },
  { id: 'setel', name: 'SETEL', type: 'ewallet', aliases: ['setel'], notifApps: ['setel'] },
  { id: 'grab', name: 'GrabPay', type: 'ewallet', aliases: ['grabpay'], notifApps: ['grab'] },
  { id: 'wallet', name: 'Wallet', type: 'cash', aliases: ['cash'], notifApps: [] },
];
const cat = (id, key, parentId = 'p') => ({ id, name: id, key, parentId, kind: key.startsWith('inc') ? 'income' : 'expense' });
const categories = [
  { id: 'p', name: 'Parent', parentId: null, kind: 'expense' },
  { id: 'pi', name: 'Income', parentId: null, kind: 'income' },
  cat('fuel', 'trans.fuel'), cat('toll', 'trans.toll'), cat('parking', 'trans.parking'), cat('ehailing', 'trans.ehailing'),
  cat('dining', 'food.dining'), cat('grocery', 'food.grocery'), cat('online', 'shop.online'), cat('pharmacy', 'health.pharmacy'),
  cat('electricity', 'util.electricity'), cat('water', 'util.water'),
  cat('salary', 'inc.salary', 'pi'), cat('refund', 'inc.refund', 'pi'),
];
const read = (app, text) => parseNotification({ app, text, receivedAt: 0 }, { accounts, categories, memory: [] });

// [app, message, expected fields]
const CASES = [
  ['Maybank MAE', "You've successfully paid RM15.00 to KEDAI RUNCIT AH HOCK via DuitNow QR.", { kind: 'expense', amount: 1500, accountId: 'may', merchant: 'Kedai Runcit Ah Hock' }],
  ['Maybank MAE', 'RM8.50 spent at FAMILYMART SS15 on 10/12.', { kind: 'expense', amount: 850, categoryId: 'grocery', merchant: 'Familymart SS15' }],
  ['CIMB OCTO', 'Your card ending 4321 was charged MYR 120.00 at SHOPEE MALAYSIA.', { kind: 'expense', amount: 12000, accountId: 'visa', categoryId: 'online' }],
  ['CIMB OCTO', 'Transaction of RM45.90 at GUARDIAN PAVILION has been approved.', { kind: 'expense', accountId: 'cimb', categoryId: 'pharmacy', merchant: 'Guardian Pavilion' }],
  ['GrabPay', 'You paid RM12.00 to Grab for your ride.', { kind: 'expense', accountId: 'grab', categoryId: 'ehailing' }],
  ['Boost', 'You have paid RM7.20 at KFC using Boost.', { kind: 'expense', accountId: null, categoryId: 'dining', merchant: 'KFC' }],
  ['TNG eWallet', 'Reload RM50.00 to your eWallet via FPX was successful.', { kind: 'transfer', accountId: null, toAccountId: 'tng' }],
  ['TNG eWallet', 'You received RM20.00 from AHMAD BIN ALI.', { kind: 'income', accountId: 'tng', merchant: 'Ahmad Bin Ali' }],
  ['Shopee', 'Refund of RM12.90 for your cancelled order has been credited to ShopeePay.', { kind: 'income', categoryId: 'refund' }],
  ['RHB Mobile', 'Your payment of RM30.00 to ABC TRADING was unsuccessful.', { kind: 'junk' }],
  ['RHB Mobile', 'You have paid RM96.30 to TNB for bill 22011234.', { kind: 'expense', accountId: 'rhb', categoryId: 'electricity', merchant: 'TNB' }],
  ['CIMB OCTO', 'JomPAY payment of RM25.00 to AIR SELANGOR successful.', { kind: 'expense', accountId: 'cimb', categoryId: 'water' }],
  ['RHB Mobile', 'RM4,800.00 has been credited into your account from ACME SDN BHD - SALARY NOV.', { kind: 'income', amount: 480000, accountId: 'rhb', categoryId: 'salary', merchant: 'Acme SDN BHD' }],
  ['CIMB OCTO', 'Cash withdrawal of RM200.00 at ATM CIMB SS2.', { kind: 'transfer', accountId: 'cimb', toAccountId: 'wallet' }],
  ['RHB Mobile', 'You have paid RM800.00 to CIMB CREDIT CARD 4321.', { kind: 'transfer', accountId: 'rhb', toAccountId: 'visa' }],
  ['Maybank MAE', 'You have transferred RM50.00 to SITI AMINAH via DuitNow.', { kind: 'expense', accountId: 'may', categoryId: null, merchant: 'Siti Aminah' }],
  ['SETEL', "You've paid RM60.00 for fuel at Shell Batu Tiga.", { kind: 'expense', accountId: 'setel', categoryId: 'fuel', merchant: 'Shell Batu Tiga' }],
  ['Flexi Parking', 'RM2.00 deducted for parking at MBPJ zone A.', { kind: 'expense', amount: 200, categoryId: 'parking' }],
  ['TNG eWallet', 'Toll payment of RM5.70 at PLUS - SG BULOH.', { kind: 'expense', accountId: 'tng', categoryId: 'toll', merchant: 'Plus' }],
  ['Maybank MAE', 'Anda telah membayar RM12.50 kepada NASI KANDAR PELITA.', { kind: 'expense', amount: 1250, accountId: 'may', categoryId: 'dining', merchant: 'Nasi Kandar Pelita' }],
  ['SETEL', 'Pembayaran RM50.00 di PETRON JALAN KUCHING berjaya.', { kind: 'expense', accountId: 'setel', categoryId: 'fuel', merchant: 'Petron Jalan Kuching' }],
  ['TNG eWallet', 'Anda telah menerima RM20.00 daripada AHMAD.', { kind: 'income', accountId: 'tng', merchant: 'Ahmad' }],
  ['RHB Mobile', 'Pindahan RM200.00 ke TOUCH N GO EWALLET berjaya.', { kind: 'transfer', accountId: 'rhb', toAccountId: 'tng' }],
  ['RHB Mobile', 'Kod TAC anda ialah 123456. Jangan kongsi.', { kind: 'junk' }],
  ['Unifi', 'Bil anda RM139.00 perlu dibayar sebelum 15/12.', { kind: 'junk' }],
  ['CIMB OCTO', 'Pembayaran RM30.00 tidak berjaya.', { kind: 'junk' }],
  ['Shopee', 'Your order #2512ABC of RM89.00 has been placed.', { kind: 'junk' }],
  ['Lazada', 'Nikmati diskaun sehingga RM50 hari ini!', { kind: 'junk' }],
  ['CIMB OCTO', 'Your card ending 4321 transaction of RM300.00 at ZALORA was declined.', { kind: 'junk' }],
];

for (const [app, text, want] of CASES) {
  test(`${app}: ${text}`, () => {
    const got = read(app, text);
    for (const [k, v] of Object.entries(want)) assert.equal(got[k], v, `${k} (reason: ${got.reason})`);
  });
}

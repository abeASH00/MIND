# Claude memory: read this first in every new chat

Updated: 2026-12-10 MYT

## About the user
- Not a developer. Wants plain-word steps and complete copy-paste files, not diffs.
- Builds from an Android phone only. No desktop IDE.
- Usual stack: plain HTML/CSS/JS, no frameworks. Firebase (Firestore, Google sign-in).
  Cloudflare Worker for anything that needs a secret. PWA (installs to home screen).
- Works in small phases: a clickable preview first, then one feature at a time.
- Lives in Malaysia, uses MYR. Explain technical terms the first time they come up.
- Keeps a "three-lane focus rule": only three active projects at a time.

## Project: personal finance / expense app (started 2026-11-26)
### Background (settled, don't redo)
- Uses Bluecoins (Android) daily and likes it.
- Bluecoins has no API. The only way in from outside is CSV import
  (Settings → Data → CSV Import). Columns: Date, Content, Notes, Account, Category, Amount, Type
  (Type: e = expense, i = income, t = transfer). It's a bulk import, not per-transaction.
- Bluecoins can already auto-log from bank SMS / app notifications (Settings → Notifications).
  The user hasn't said yet whether this is on.
- Writing straight into the Bluecoins backup file was REJECTED: restoring replaces the whole ledger.
- Accounts: RHB Bank, CIMB Bank, CIMB Petronas Visa-i, Affin Bank, TnG, SETEL, Wallet.
- Categories (parent → child): Food & Drinks (Dining Out, Take Away, Grocery),
  Transportation (Fuel, Toll), Shopping, Utilities, Housing, Debt, ...
  Get the exact list from a Bluecoins CSV export before writing import code.

### Routes on the table (receipt-scanner idea)
- A (recommended): app stores receipts, weekly CSV export → one Bluecoins import a week.
- B: app reads the receipt and shows a filled card; user types it into Bluecoins.
- C: write into the backup database. Rejected.

### Status
- 2026-11-26: DECIDED: build own app that REPLACES Bluecoins (routes A/B/C above are now moot).
- Bluecoins notification auto-log IS on, but user finds it bad: it logs every notification blindly.
  User wants it "intelligent" (skip junk, guess category/account, merge duplicates).
- Key limit told to user: a web app (PWA) cannot read Android notifications by itself.
  Proposed: free Android automation app (MacroDroid) forwards bank/e-wallet notifications
  to a Cloudflare Worker; an AI model filters and drafts the transaction; user taps to confirm
  in an "Inbox" screen. Receipts: share photo to the app (PWA share target) → AI reads it.
- Proposed phases: 1 clickable preview (fake data) → 2 manual entry + Firebase save →
  3 import Bluecoins history from CSV → 4 receipt photo reading → 5 smart notification inbox
  → 6 reports/budgets.
- App name (working): "Belanja".
- PHASE 1 DONE: clickable preview, example data only.
  File: finance-app/preview.html (in this repo). Live link: https://claude.ai/artifact/16JTfHjTjvdRvQnCYcTcV7
  Screens: Home (month spent vs RM2,500 budget, account balances, recent), Inbox (smart
  notification cards: Looks right / Possible duplicate / Transfer, plus "Skipped by Belanja" junk list
  with "Not junk"), Add (expense/income/transfer, keypad, category + account pickers, note, date),
  Receipt scan (sample Lotus's receipt, one entry vs split by category), History (search + account filter),
  Reports (by category bars, last-14-days bars).
  Preview saves taps in the browser only. Types use Bluecoins letters e / i / t.
- User said "just do it first" and skip the questions for now. Still open: three-lane slot,
  Bluecoins CSV export (needed for exact category names in phase 2/3).
- 2026-11-26/27: User asked for a COMPLETE app that does everything Bluecoins does, plus their smart
  features ("use as many tokens as you need"). Own name, look and code; nothing copied from Bluecoins.
  Full plan and design decisions: finance-app/BUILD-PLAN.md. Read that before continuing.
- WORK WINDOW (if the user asks for overnight work again): 3:30am–7:00am Malaysia time, stop at 7am.
  Commit + push after every file.
- 28 Nov 3:30–4:00am MYT: FIRST FULL VERSION DONE and pushed (branch ccr-78abda8d-frt4ra, folder finance-app/).
  All screens, offline install, share target, Cloudflare server, SETUP.md. Demo with example data:
  https://claude.ai/artifact/16JTfHjTjvdRvQnCYcTcV7 . See finance-app/BUILD-PLAN.md "Status" for details.
- NEXT for the user: follow finance-app/SETUP.md (Cloudflare deploy from GitHub, APP_KEY secret, install,
  import Bluecoins CSV, MacroDroid, optional Firebase + Anthropic key). Then send real notification texts
  that were read wrongly so the rules can be tuned.
- Extras added 28 Nov: Categories › Shops (see/forget learned shops); worker AI code split into
  worker/ai.js with 4 tests of the exact Claude request (17 tests pass in total).
- No further 3:30am session is scheduled: the build is finished. Next work waits for the user.
- 2026-12-10 (user: "can you continue?"): Belanja 1.1.0.
  * Practice Cloudflare deploy (wrangler deploy --dry-run) passes: Worker bundles, 46 app files, Inbox Durable Object, MODEL var.
  * Notification reader: Malay messages (membayar/kepada, di ... berjaya, menerima daripada, pindahan ke), DuitNow,
    ATM cash withdrawal -> transfer to cash, paying a credit card from a bank app -> transfer, failed/declined/cancelled -> skipped,
    shop order updates -> skipped, money sent to a person -> expense. Whole-word account name matching ("eWallet" no longer = "Wallet").
    29 example messages in tests/notifications.test.mjs; 46 tests pass in total.
  * Names tidied better ("AHMAD BIN ALI" -> "Ahmad Bin Ali"; KFC/TNB/SDN BHD kept).
  * Add screen: "Your usual ones" chips above the keypad (2+ times in 90 days) -> one tap fills title, amount, category, account.
  * Demo republished (same link). Other chats' branches (Kuat workout PWA, MIND audit) don't affect Belanja;
    Kuat notes say MIND's GitHub Pages is used by its docs, so Cloudflare stays the plan for Belanja.
- 2026-12-10 (later): user uploaded their Bluecoins backups (.fydb) into the chat (Drive folder was on another
  Google account, ahmadsyahin234@gmail.com; the Drive connector here is a.syahinhisham@gmail.com; Remote Control
  folder "Bluecoins" on PC "SayLOQ" was listed but not offered to cloud sessions).
  Belanja 1.2.0: imports a Bluecoins backup directly (app/js/bluecoins.js + vendored sql.js 1.16.0, MIT).
  Checked privately against the real backup: all account balances match Bluecoins exactly; ~2,000 transactions,
  budgets and repeating bills come across; re-import adds nothing. Real data is NEVER committed (tests use a
  made-up backup). Also: refunds (negative expenses) supported with a Refund switch/tag.
  Bluecoins backup format notes are at the top of app/js/bluecoins.js.
- TEST DRIVE (real app as a link, starts empty, opens a Bluecoins backup, data stays in that browser):
  https://claude.ai/artifact/4ACjGssu5pPDQ4PyaBd3nf  (build: `node tools/build-demo.mjs trial` -> dist/trial.html;
  loads sql.js 1.16.0 asm build from jsDelivr; app.trial flag hides server/cloud/export). Demo with example data:
  https://claude.ai/artifact/16JTfHjTjvdRvQnCYcTcV7 (`node tools/build-demo.mjs`).
- 2026-12-17: user sent two Bluecoins screenshots: "make the app look like these ui". Belanja 1.3.0 = Bluecoins
  LAYOUT with Belanja's own colours/icons/name (don't copy Bluecoins' design). Top bar (☰ menu, title, page actions)
  + swipeable tabs: Main, Inbox, Transactions, Reminders, Budget, Net Earnings, Items, Balance Sheet; round + button
  and small camera button; ☰ drawer holds Accounts, Calendar, Reports, Categories, Scan a receipt, Import & export,
  Settings (the old "More" tab is gone; SETUP.md now says "☰ menu ›"). Main = cards (month, daily summary, budget
  donut + Today bar, mini calendar, accounts, recent). Budget = Bluecoins-style bars with a TODAY marker, % chips,
  "RMx left from RMy", collapsible groups, "No budget set" card. Round category pictures (icons.js categoryIcon).
  Fixed: sw.js offline list was missing js/bluecoins.js (+ the 3 new pages); offline reload now tested.
  Both links above republished with 1.3.0. Checked privately with the real backup: no errors.
- 2026-12-17 (later): user asked "what more?". Offered: (A) put it on their phone for real (SETUP.md, I guide each
  tap). Next features, ranked: 1 Pay Later & loans tracker (their data: heavy Pay Later spending + MARA loan),
  2 "enough until payday?" forecast, 3 find subscriptions/repeating charges -> offer as Reminders, 4 pop-up bill
  reminders on the phone (Web Push from the Worker; needs deploy), 5 monthly summary in plain words (Malay/English)
  + ask questions about spending (AI), 6 savings goals. Not possible: Android home-screen widget for a web app
  (long-press shortcuts already exist: Add expense, Inbox, Scan a receipt). "go" = build 1 -> 2 -> 3 in order.
- STILL WAITING ON THE USER: their pick from the list above; deploy via SETUP.md (step 4 = pick the .fydb backup);
  then real notification texts that were read wrong; optional own repo; feedback on the new look.

### Open questions
1. (answered: replace)
2. One transaction per receipt, or split by line item?
3. Receipt reading: on the phone (free, weaker) or a cloud AI model (better, small cost per receipt)?
4. Which current project comes off the three-lane list to make room?

## Log
- 2026-11-26: Memory file created. Handoff from earlier chat absorbed.
- 2026-11-26: User chose to replace Bluecoins. Plan and phases proposed.
- 2026-11-26: Built and published phase 1 clickable preview (Belanja).
- 2026-11-27: Started the full app (core logic modules done). Resume 3:30am 28 Nov.
- 2026-11-28: Finished the full app v1.0.0 (all screens, server, setup guide, demo).
- 2026-12-10: 1.1.0: smarter notification reader (Malay etc.), usual-ones chips, deploy check.
- 2026-12-10: 1.2.0: Bluecoins backup (.fydb) import; test-drive link.
- 2026-12-17: 1.3.0: Bluecoins-style layout (top tabs, ☰ menu, + button, budget bars with Today marker,
  Net Earnings / Items / Balance Sheet pages). Commit e674153.

# Belanja full app: build plan

The user asked for an app that does everything Bluecoins does, plus their own smart features.
It has its own name, look and code. Nothing is copied from Bluecoins: no name, logo, art or code.
Work window: 3:30am to 7:00am Malaysia time. Commit and push after every finished file.

## Decisions already made (don't revisit)

- Stack: plain HTML/CSS/JS ES modules, no framework, no build step for the real app.
- Data lives on the phone in IndexedDB (database name `belanja`; the demo uses `belanja-demo`).
  Firebase is optional cloud backup and sync, loaded from gstatic 10.12.2 only after the user turns it on.
- Amounts are stored as whole sen (integers). Dates are `YYYY-MM-DD` strings, times `HH:MM`.
- Hosting: one Cloudflare Worker serves both the app (Workers Static Assets, folder `app/`) and the API (`/api/*`).
  It deploys from GitHub through Cloudflare's Git integration, so the user never pastes code.
- Notification queue: a SQLite-backed Durable Object (`Inbox`), so no KV IDs need copying.
- AI: `@anthropic-ai/sdk` 1.8.0 in the Worker. Model comes from env var `MODEL`, default `claude-opus-5-5`.
  Use effort `low` and `output_config.format` json_schema. Add server-side fallbacks
  (`betas: ["server-side-fallback-2026-07-01"]`, `fallbacks: "default"`) and tell the user they're on.
  Check `stop_reason` before reading content.
  Cost estimate: about RM0.10 per receipt and RM0.05 per batch of unclear notifications on Opus 5.5,
  roughly RM10 a month. Haiku 5.5 (`claude-haiku-5-5`) would be about 40x cheaper. That's the user's
  call: change the `MODEL` variable.
- Worker secrets: `ANTHROPIC_API_KEY` and `APP_KEY`. The app and MacroDroid send `APP_KEY` in the
  `x-belanja-key` header or a `?key=` query.
- MacroDroid sends notifications with query params `app`, `title`, `text` (URL-encoded automatically).
  The Worker also accepts form, JSON or plain-text bodies.
- Charts follow the dataviz skill: blue `#257de0`/`#338ced` = income, orange `#f47230`/`#e76624` = expense.
  The green/orange pair FAILS colour-blind checks, so never use it. Category colours use the validated
  8-slot palette in order: blue, orange, aqua, yellow, magenta, green, violet, red.
  Spending is shown as a tall segmented bar (top 5 + Other) plus ranked bars, not a pie.
  Hairline grid, bars ≤24px thick with 4px rounded ends, 2px lines, tooltips on hover and tap.
- Routes are hash-based (`#home`, `#history`, `#add`, `#tx-<id>`, `#inbox`, `#more`, `#accounts`,
  `#account-<id>`, `#reports`, `#budgets`, `#calendar`, `#bills`, `#categories`, `#prefs`, `#data`, `#receipt`,
  `#earnings`, `#items`, `#balance`). Never use `#settings`: claude.ai reserves it.
- Navigation (since 1.3.0, laid out like Bluecoins at the user's request, but Belanja's own colours/icons/name):
  top bar (☰ menu, title, page actions) + swipeable tabs Main, Inbox, Transactions, Reminders, Budget,
  Net Earnings, Items, Balance Sheet; round + button (and a small camera button) bottom right;
  ☰ drawer: Accounts, Calendar, Reports, Categories, Scan a receipt, Import & export, Settings.
- Default accounts (from the user's Bluecoins): RHB Bank (bank), CIMB Bank (bank),
  CIMB Petronas Visa-i (credit), Affin Bank (bank), TnG (e-wallet), SETEL (e-wallet), Wallet (cash).

## Status (28 Nov 2026, 3:55am): first full version DONE

Everything in the original plan is built, tested and pushed:
- Core logic: `app/js/util.js`, `calc.js`, `csv.js`, `smart.js`, `seed.js`, `db.js`, `store.js`, `cloud.js`, `capture.js`, `app.js`
- Screen pieces: `ui.js` (sheets, pickers, calculator keypad), `charts.js`, `icons.js`, `main.js` (router, PIN lock, start-up)
- Screens (`app/js/views/`): home, history, edit (add/edit transaction), inbox, more, accounts, account,
  reports, budgets, calendar, bills, bill, categories, prefs (settings), data (import/export), receipt, welcome
- App shell: `app/index.html`, `app/css/app.css`, `app/manifest.webmanifest` (share target), `app/sw.js` (offline), `app/icons/`
- Server: `worker/index.js` (Durable Object `Inbox`, `/api/notify`, `/api/inbox`, `/api/inbox/ack`, `/api/health`,
  `/api/ai/notifications`, `/api/ai/receipt`), `wrangler.jsonc`, `package.json` + lockfile
- Docs: `SETUP.md` (phone guide for the user)
- Demo: `node tools/build-demo.mjs` -> `dist/demo.html` (gitignored), published at
  https://claude.ai/artifact/16JTfHjTjvdRvQnCYcTcV7 (republish with the same file path, or pass that url)

## How it was tested
- `node --test tests/*.test.mjs`: 13 unit tests (money, periods, budgets, repeats, search, CSV, Bluecoins import, notification reader)
- Playwright against `python3 -m http.server` in `app/`: every screen renders at 400px with no errors;
  Bluecoins CSV import, add expense with keypad, paste notification, save from inbox, PIN lock, offline reload
- `npx wrangler dev` with `.dev.vars` APP_KEY: all API routes, MacroDroid-style query params, duplicates, ack,
  plain-text body, share redirect, and the app's Inbox pulling from the server
- NOT yet tested with a real Anthropic key (no key in this environment) or a real Cloudflare deploy / Firebase project.

## 1.1.0 (10 Dec 2026)
- `wrangler deploy --dry-run` passes (config, bundle, assets, Durable Object, vars).
- smart.js: Malay wording, DuitNow, ATM withdrawals, card bill payments, failed/declined, order updates, money sent to people;
  whole-word account matching. `tests/notifications.test.mjs` has 29 example messages.
- Add screen: "Your usual ones" chips in the keypad (most frequent titles, last 90 days).
- sw.js VERSION belanja-1.1.0 (bump on every change after the first deploy).

## 1.2.0 (10 Dec 2026)
- Import a Bluecoins backup (.fydb) directly: `app/js/bluecoins.js` (`openBackup` -> `readTables` -> `convertBackup`),
  sql.js 1.16.0 vendored in `app/vendor/sqljs` (loaded only when importing). Brings accounts (+credit limit/due day),
  categories, transactions (splits, labels, fx, refunds), starting balances, enabled monthly budgets, repeating bills.
  importKey = Bluecoins row id, so re-importing a newer backup only adds new rows. Undo removes budgets/repeats too.
- Refunds: expenses with negative amounts (Refund tag in lists, Refund switch in the form). Income negative = "Taken back".
- `tests/bluecoins.test.mjs` builds a made-up backup with sql.js. 48 tests pass.
- Verified privately with the user's real backup: every account balance matches Bluecoins.

## 1.3.0 (17 Dec 2026): Bluecoins-style layout
- The user sent two Bluecoins screenshots and asked for the same look. Shell in `index.html` (`#topbar`, `#tabstrip`,
  `#fabs`, `#drawer`); `main.js` shows the bar only on tab pages, swipes left/right between tabs, closes the drawer on Escape.
- Main (`home.js`) is cards: this month, insights, Daily summary (7 days, value labels, 7/30-day averages),
  Budget summary (donut of top 3 + Others with % in the legend, Actual vs Budget, bar with Today marker), mini calendar,
  accounts, recent.
- Budget (`budgets.js`): EXPENSE total, % chip, "RMx left from RMy", bars with a Today marker (overspent part red at the end);
  groups open/close; categories without their own budget show their share of the group's budget;
  groups with no budget at all sit in one "No budget set" card; "Show every category" switch.
- New pages: Net Earnings (`earnings.js`, average counts only months since records start), Items (`items.js`, totals per
  title, tap to see them in Transactions), Balance Sheet (`balance.js`, have/owe at the start and end of the month).
- Round category pictures: `categoryIcon(name, parent)` in `icons.js`, `catIconBadge` in `ui.js`. Spending amounts in red.
- `pctText` in `util.js` ("under 1%" instead of 0%). Example data: card now owes money, wallet stays positive.
- sw.js: added the three new pages AND `js/bluecoins.js` to the offline list (it was missing in 1.2.0, which could stop the
  app opening offline after an update). Offline reload tested.

## Ideas for next (ask the user first)
- Real-world check once the user deploys: MacroDroid message formats from their actual bank apps
  (tune `smart.js` keyword/regex lists with real samples), and their real Bluecoins export columns.
- (Done) Categories › Shops: see and forget the shops Belanja has learned.
- Move the app into its own GitHub repo (e.g. abeash00/belanja) instead of the MIND fork.

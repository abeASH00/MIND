# Session memory

A running log so that the next chat/session knows what happened before.
**Every session: read this first, and update it before you finish.**
Newest session on top.

---

## Session 2 — 2026-12-10 — continue from before

**Ask:** "Can you continue from before."

**What I did:** picked up the open items from session 1's "next steps":

1. **Fixed the time model (BUG-18).** Proved first (simulation with the
   real code) that even in the supported setup (server `TZ` = user's TZ) a
   daily 09:00 reminder created in winter fires at 10:00 in summer, and that
   different server/browser timezones shift reminders by hours. Fix:
   - all times are real UTC epochs (`backend.helpers.current_time()`);
   - reminders have a `timezone` (IANA name, sent by the browser, optional
     in the API, strictly validated); day/week/month/year/weekday repeats
     keep their time of day in it across DST, minute/hour repeats count
     elapsed time (`_find_next_time` in `backend/reminders.py`);
   - DB version 11: adds `reminders.timezone`, converts old times by adding
     the UTC offset of that time (reminders keep firing at the same moment);
   - JS: `window.js` sends `new Date(v)/1000` + timezone, `library.js` /
     `show.js` display without offset arithmetic.
   - New `tests/time_model_test.py` (26 tests) + 2 browser tests.
2. **CI:** `.github/workflows/*.yml` used retired `ubuntu-20.04`; now
   `ubuntu-22.04`, actions v4/v5, tests also on pull requests, Python
   3.8–3.13, plus a browser-test job (Playwright + Chromium). Checked with
   actionlint 1.7.12 (can't run GitHub Actions from here).
3. Atlas updated: section 7 rewritten, BUG-18 added, migration v11, test
   table.

Commits: `b115fb2` (time model), `122b96e` (CI), plus this memory update.

**Status:** 542 tests, all green on Python 3.8, 3.11 and 3.13 (34 browser
tests run where Playwright is installed). Everything pushed to
`ccr-a5821806-a7lub3`. No PR opened (not asked).

**Notes:**
- The harness clock changed: patch `backend.reminders.current_time` (with
  `MindClock(...).now` or `frozen_time(naive_local_dt)`), not `datetime`.
- `RepeatQuantity` members are unhashable (BaseEnum quirk): key dicts by
  `.value`.
- `dateutil.tz.gettz('')` returns the *local* zone and `gettz` accepts file
  paths: always validate names with `is_valid_timezone()` first.

**Follow-up (same day):** the user asked what all this is for and what it
gives them. Explained in plain words: MIND is a self-hosted reminder app
(this repo is a copy of the open-source original by Casvt, from early
2024); the work found and fixed 18 bugs and added tests; the benefit
depends on whether they use MIND. **Open question to the user:** do they
use MIND, and do they want help setting it up or offering the fixes to
the original project? Wait for that answer before doing more work.
**Explain things simply, with few technical words.**

**Follow-up 2:** the user said offering the fixes to the original MIND
project is "maybe okay" if it helps someone (not started: the original
has changed since this copy, so check its latest version first; this
session's GitHub access only covers this repo, so the user would submit
it). Then they asked for something I can run "autonomously" that pays
them weekly, to cover the cost of using Claude. I said honestly that I
can't earn money on my own or guarantee income, and recommended: a small
shop of digital products (templates) that I design and they list, with a
per-job service (websites/CVs made with my help) as the faster, more
reliable but hands-on option. **Waiting for:** what topics they know and
how many hours a week they can spend, before building anything.

**Follow-up 3:** the user shared screenshots of an existing budgeting app
(looks like Bluecoins) and asked for an app with that look, then asked
instead for something easier for quick money. I advised that a clone of
an existing (free) app isn't a quick earner, and suggested, fastest
first: selling things they don't use anymore, tutoring (math/physics/
engineering subjects, I prepare the materials), and small jobs for people
they already know. **Waiting for:** which one they want to try.

**Privacy:** this repository is **public** (a fork of Casvt/MIND), so
this file is public too. Keep anything personal out of it.

**Next steps (ideas):**
1. Open a PR (only if the user asks).
2. The installation docs still stress setting `TZ`; it now only matters
   for reminders without a timezone. Could be softened.
3. Templates don't store a timezone (they have no time), fine as is.

---

## Session 1 — 2026-11-26 — "Operation Big MIND"

**Ask:** "Think of something that will use most of this session's tokens and
run it. It's okay if it's big or useless; we can continue later."

**What I chose:** a full audit of this repo (MIND, a self-hosted Flask
reminder app):
1. Read the whole codebase (~8k lines of Python/JS/HTML).
2. Write an exhaustive test suite.
3. Hunt bugs and prove each with a reproducing test.
4. Write a "codebase atlas" (architecture + bug report).
5. Fix the bugs.

### Status

| Step | State |
|------|-------|
| Read codebase | done |
| Test harness + 455 tests (was 11) | done, commit `f2af902` |
| 16 bugs reproduced with `@known_bug` tests | done |
| Codebase atlas `docs/other_docs/codebase_atlas.md` (+ mkdocs nav entry) | done |
| Fix all 16 bugs (markers removed, regression tests added, 467 tests green on 3.8/3.11/3.13) | done |
| Browser end-to-end tests: `tests/browser_e2e_test.py`, 32 tests (Playwright + Chromium, skipped if not installed) | done |
| Live run of the real `MIND.py` (scratch copy): DB import keep + auto-revert, hosting-change auto-revert | done, found + fixed BUG-17 |

Branch: `ccr-a5821806-a7lub3` (pushed to origin). Commits, oldest first:

1. `f2af902` tests + harness + bug reproductions (455 tests)
2. `e7ca00f` codebase atlas + this memory file + CLAUDE.md
3. `480cd60` fixes for BUG-01..16
4. `2bdffcf` browser end-to-end tests
5. `c6ac817` fix for BUG-17 (restart crash) + `tests/server_test.py`

Final count: **514 tests** (482 without Playwright), all green on Python
3.8, 3.11 and 3.13. No PR opened (the user didn't ask for one).

### How to run the tests

```bash
pip install -r requirements.txt
mkdir -p db
python3 -m unittest discover -s ./tests -p '*.py'
```

- About 30s. Passes on Python 3.8, 3.11 and 3.13.
- Tests marked `@known_bug('BUG-NN')` are expected failures: they describe
  the *correct* behaviour. Once a bug is fixed, the test reports an
  "unexpected success", which fails the run. Then remove the marker.
- `tests/_harness.py` → `MindTestCase` (temp DB per test, fake Apprise,
  `MindClock`, `FakeTimer`). Read its docstring first.
- `tests/_legacy_schemas.py` → old DB schemas v1–v7 for migration tests.
- Files starting with `_` are helpers, not tests. Run single files with
  `python3 -m unittest discover -s ./tests -p 'name_test.py'`, because the
  tests import `_harness` from the tests folder.

### Bugs found (details in the atlas) — all fixed

| ID | Severity | Summary |
|----|----------|---------|
| BUG-01 | High | Scheduler stalls forever after the soonest reminder is deleted or moved later |
| BUG-02 | High (security) | Can link other users' notification services to own reminders/templates/static reminders |
| BUG-03 | Medium | Failed save (bad service id) still saves partial changes / orphan rows |
| BUG-04 | Medium | Reminders at the same time: TypeError crash or double sends |
| BUG-05 | Medium | Monthly/yearly repeats drift (Jan 31 → Feb 28 → Mar 28 …) |
| BUG-06 | Low | Weekday repeat skips the first occurrence if the start day is selected |
| BUG-07 | High | DBs from version ≤5 (MIND before ~mid 2023) crash during migration |
| BUG-08 | Medium | Importing a non-SQLite file → 500 and the upload is left on disk |
| BUG-09 | Low | Wrong upload extension reports InvalidKeyValue, not InvalidDatabaseFile |
| BUG-10 | Low | Color validation is not anchored (`#abcdef;junk` is accepted) |
| BUG-11 | Low | Frontend checks `ApiKeyInvalid`, but the API sends `APIKeyInvalid` |
| BUG-12 | Low | Library search query is not URL-encoded (`&`, `#` break search) |
| BUG-13 | Low | `NaN`/`Infinity` as time → 500 |
| BUG-14 | Medium | Deleting a user leaves their other sessions valid → 500s |
| BUG-15 | High | `/api/notificationservices/available` crashes with current Apprise (frozenset) |
| BUG-16 | High | DB import moves the file without its WAL sidecars → imported data lost |
| BUG-17 | High | Every restart crashed: `execv(MIND.py)` needs +x, which the repo doesn't set (found in a live run) |

### Environment notes

- The repo clone was shallow; I ran `git fetch --unshallow` to dig through history.
- Python 3.8/3.11 venvs were made with `uv` in the session scratchpad
  (not persistent). Recreate with: `uv python install 3.8` then
  `uv venv --python 3.8 venv3.8 && VIRTUAL_ENV=venv3.8 uv pip install -r requirements.txt`.
- `pip install -r requirements.txt` needed `--ignore-installed blinker` in
  the cloud container (blinker was installed by Debian).

### Session end

The user asked to stop at 7am UTC+8 on 27 Nov (no more scheduled
check-ins; the two that had been set up for 28 Nov were cancelled). Work
stopped there with everything committed and pushed.

### Next steps (for a future session)

1. Optional: open a PR (only if the user asks). The branch has 4 commits:
   tests → atlas/memory → fixes → browser tests.
2. Optional ideas: CI workflow for this branch (the existing one only runs
   on `Development`); run the browser tests in CI; look at the time model
   (server TZ must equal browser TZ, atlas §7) — a real fix would mean
   storing true UTC epochs, which needs a DB migration.

### Notes for running the browser tests here

- Python Playwright isn't pre-installed (only the Node one). I ran
  `pip install playwright==1.63.0`; it finds the pre-installed Chromium
  in `/opt/pw-browsers` by itself. Do NOT run `playwright install`.

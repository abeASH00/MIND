# Session memory

A running log so that the next chat/session knows what happened before.
**Every session: read this first, and update it before you finish.**
Newest session on top.

> **Never save anything personal here.** This repository is public (a fork
> of Casvt/MIND), so this file is public too. Only work notes about this
> project: no names, emails, location or timezone, job, hobbies, feelings,
> money, or plans outside this project.

---

## Session 7 — 2026-12-22 — BUG-16 confirmed, its report written

**Asked:** continue. The open point was BUG-16, which was only known from
reading the original's code.

**Did:**
- Confirmed it by running V1.5.4, also through its web-UI, and it is worse than
  expected: when MIND undoes an import after a minute without a login, it can
  destroy the original database. That takes one wrong password and one sent
  reminder in that minute. The import itself has the same cause: something saved
  in the second before the restart ends up in the wrong database.
- Made and tested a small fix (SQLite's backup API in place of renaming files),
  on Python 3.8, 3.11 and 3.14 and together with all other fixes.
- Wrote `tools/upstream_checks/reports/BUG-16_import_undo.md` and
  `BUG-16_fix.patch`, and added the checks `import_undo` and `import_save` to
  `live_reports.py`. The private page has this report too (9 reports now).
- This fork is not affected: same tests, no problems.

**Status:** 9 reports ready, **none posted yet** (checked on GitHub the same
day). The user posts them. Claude must not.

**Next steps:**
1. The user posts U-1, the private one (BUG-14) and BUG-16 first, then the
   others, one or two at a time.
2. When one is posted: put its issue number in the table in
   `tools/upstream_checks/README.md`. Help answer replies.
3. Nothing else is open for the original project.

**Notes:**
- `live.py` stops MIND with SIGTERM to all its processes. That is not a normal
  stop: the newest data is then only in `MIND.db-wal`. The normal ways (Ctrl-C,
  systemd, `docker stop`) were tested and are fine.
- Also fine in V1.5.4: importing twice, importing a file that was copied from
  the `db` folder, and "Keep Hosting Settings".

---

## Session 6 — 2026-12-22 — the other bug reports written

**Asked:** write reports for the other problems in the original too.

**Did:**
- Reproduced every problem again on V1.5.4, through its web-UI where there is
  one, and wrote down the exact steps. New facts are in
  `docs/other_docs/upstream_status.md`, for example: cron schedules are in UTC
  since V1.5.3, and a daily reminder is sent twice on the day that the clocks
  go forward.
- Made and tested a small fix for each. All fixes together fit on a clean
  V1.5.4, and the original's own tests pass. For 22,400 random reminders,
  V1.5.4 gave 6,184 wrong dates. With the fixes: none.
- Wrote 6 more reports in `tools/upstream_checks/reports/` (U-4 + U-5, U-3,
  U-2, BUG-08, U-6, BUG-10 + BUG-13), each with its fix as a patch. New
  scripts: `live_reports.py`, `live.py`, `date_oracle.py`.
- Updated the private page "MIND bug report" (in the user's Claude artifacts):
  all reports, with steps, a Copy button per box and an "I posted this report"
  button.
- **BUG-14 is private.** It goes through GitHub's private form ("Report a
  vulnerability"). Its text is only on that private page. Never put its
  details in this repository, an issue or a commit message before the original
  has fixed it. This fork is not affected.

**Status:** all reports ready, **none posted yet**. The user posts them.
Claude must not.

**Next steps:**
1. The user posts U-1 and the private one first, then the others, one or two
   at a time.
2. When one is posted: put its issue number in the table in
   `tools/upstream_checks/README.md`. Help answer replies.
3. BUG-16 (not confirmed at this point): done in session 7.

**Notes:**
- The page has the same texts as the report files. When a report changes,
  change both. The page's own source is not saved here: in a new chat, read
  the page first and edit that version.
- `U-2_fix.patch` also solves U-1. `U-3_U-4_U-5_fix.patch` goes on top of it.
- Local time must be calculated with `dateutil.tz.tzlocal()` and compared as
  real moments. A first version with plain local time could loop forever in
  the hour that comes twice in autumn.
- Seen but not reported: in V1.5.4, "Download current database" fails in the
  same minute as an automatic backup, because both use the same file name.
- GitHub's forms were not tested, because they need a login.

---

## Session 5 — 2026-12-22 — bug report for the original project written

**Asked:** continue: write the U-1 report (a reminder that repeats on one
weekday is sent again and again), ready for the user to post.

**Did:**
- Checked first that it's still worth sending: the original has no commits
  after V1.5.4, and nobody has reported it (8 search words, all open issues,
  pull requests).
- Reproduced it by clicking through the original's own web-UI: 2,255
  messages in 10 s. New facts: it can start right after saving, it stops at
  midnight UTC, turning off "Enabled" stops it, it is in every release since
  V1.5.0 (V1.4.1 is fine), and this fork is fine (0 wrong of 30,000 cases).
- Tested a 4-line fix on a copy of V1.5.4: 1 message, right next date, no
  wrong results in 60,000 random cases, the original's own tests pass.
- Wrote the report: `tools/upstream_checks/reports/U-1_repeating_weekday.md`
  (one block per box of the form) and `U-1_fix.patch`. New scripts:
  `ui_weekday_loop.py`, `weekday_oracle.py`, `live_midnight.py`.
- Made a private page with a Copy button per box, for posting from a phone:
  "MIND bug report" in the user's Claude artifacts. It has the same text as
  the report file, so change both together.

**Status:** report ready, **not posted yet**. The user posts it from their own
GitHub account. Claude must not post it.

**Next steps:**
1. When it's posted: put the issue number in
   `tools/upstream_checks/README.md` and `upstream_status.md`. Help answer
   replies.
2. The other reports: done in session 6.
3. The original wants an approved contribution request before code, so don't
   open pull requests there.

**Notes:**
- The bug form's boxes have no ids, so a link can fill in only the title.
- `faketime` breaks `time.sleep` in Python 3.11+. `live_midnight.py` shifts
  the server's clock with a `sitecustomize.py` instead.
- The original's tests need the `mock` package (`requirements-dev.txt`), and
  its web-UI must be built (`npm ci --ignore-scripts && npm run build`).

---

## Session 4 — 2026-12-17 — the original project (upstream) checked

**Asked:** continue the MIND work.

**Did:** checked whether the original project, Casvt/MIND, still has the
18 bugs. Its latest release is V1.5.4 (3 Dec 2026, 229 commits after this
copy, reorganised backend, TypeScript web-UI). Report:
`docs/other_docs/upstream_status.md` (also in the docs nav).
- Fixed there: BUG-01, 02, 03, 04, 05, 07, 09, 12, 15, 17, first half of 18.
- Still there: BUG-08, 10, 13, 14; BUG-16 partly.
- New problems found there (U-1 to U-6), the worst: a reminder repeating
  on a single weekday gets the same, past time after it fires, and is
  re-sent until the UTC day ends.
- **Confirmed by running V1.5.4** (after the user said "Go"): U-1 live
  sent 5,435 notifications in 15 s; U-2 to U-6 and BUG-08, 10, 13, 14
  reproduced too. Only BUG-16 is from reading. Scripts and instructions:
  `tools/upstream_checks/` (they need a separate clone of the original).

**Next steps:**
1. Report U-1 to the original project first, then the rest (the user would
   submit; fixes must be rewritten against V1.5.4).

---

## Session 3 — 2026-12-16 — history cleanup, MIND paused

**Asked:** erase the old personal notes from this file's git history, and
pause the MIND work until the user asks to continue.

**Did:**
- Rewrote this branch's history (`git filter-branch` over the commits after
  `e7ca00f`) so that no old version of this file contains personal notes.
  Only `SESSION_MEMORY.md` changed in each commit; the code is identical.
  Force-pushed. The IDs of all commits from the bug-fix commit on changed
  (the references below are updated).
- Checked this repo for a reported attack that plants `.claude/settings.json`
  in GitHub repos: no `.claude/` files in any branch, `.vscode/settings.json`
  is harmless, every push came from the owner's account to Claude session
  branches.
- Also checked the owner's other GitHub repositories (all branches): none
  has the attack's files (`.claude/`, `.gemini/`, `.cursor/`,
  `.vscode/tasks.json`, `.github/setup.js`) and none changed since 2025.
- AI Hulud check finished: nothing found anywhere, nothing to fix.

**Status:** MIND work is paused. Continue only when the user asks.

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

Commits: `dbfd4e3` (time model), `6371594` (CI), plus this memory update.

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

**Open item:** offering these fixes to the original project (Casvt/MIND)
is not started. Check the original's latest version first (it has changed
since this copy). This session's GitHub access only covers this repo, so
the user would submit it.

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
3. `d225714` fixes for BUG-01..16
4. `b28b887` browser end-to-end tests
5. `f4f3490` fix for BUG-17 (restart crash) + `tests/server_test.py`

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

The user asked to stop for the day. No scheduled check-ins are set. Work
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

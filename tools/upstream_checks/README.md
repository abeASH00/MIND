# Checks against the original MIND

Scripts that confirm the findings on
[Upstream Status](../../docs/other_docs/upstream_status.md) by running the
original project ([Casvt/MIND](https://github.com/Casvt/MIND)), V1.5.4.

They don't touch this repository: give them a separate clone of the original
and a Python environment with its `requirements.txt` installed.

```bash
git clone --branch V1.5.4 https://github.com/Casvt/MIND upstream-mind
python3 -m venv venv-upstream
venv-upstream/bin/pip install -r upstream-mind/requirements.txt
mkdir -p upstream-mind/db work1 work2 work3 work4 work5

# U-1, U-2, U-3 (and that BUG-05 is fixed): the repeat calculation, frozen clock
venv-upstream/bin/python -I weekday_probe.py upstream-mind

# U-1: compare the weekday calculation with a day-by-day search, random cases
venv-upstream/bin/python -I weekday_oracle.py upstream-mind

# U-1 on a live server: count how often a weekly reminder is sent
venv-upstream/bin/python -I live_weekday_loop.py upstream-mind/MIND.py work1

# U-1: does it stop when the day ends (server clock just before midnight)?
venv-upstream/bin/python -I live_midnight.py upstream-mind work4

# BUG-10, BUG-13, U-4 and U-5 on a live server (two runs, the second with the
# server clock one hour later, as after daylight saving time starts)
venv-upstream/bin/python -I live_checks.py upstream-mind work2

# BUG-08: upload a file that isn't a database
venv-upstream/bin/python -I live_upload.py upstream-mind work3

# U-1 to U-5: compare the calculated dates with a simple count, for random
# reminders in 7 time zones
venv-upstream/bin/python -I date_oracle.py upstream-mind
```

The next two click through the original's own web-UI. They need its web-UI
built (`npm ci --ignore-scripts && npm run build` in the clone), and Python
with Playwright and Chromium:

```bash
# U-1
python3 -I ui_weekday_loop.py upstream-mind venv-upstream/bin/python work5

# The checks behind the other reports. The last word is one of: utc_weekday,
# start_date, spring, autumn, bad_import, db_folder, input_checks, import_save
# (about half a minute each), import_undo (2 minutes) or night (6 minutes)
python3 -I live_reports.py upstream-mind venv-upstream/bin/python work6 8100 start_date
```

`live_reports.py` prints `ok` or `PROBLEM` for each thing it checks. It makes
its own copy of the program in the work folder, so give it a new work folder
every time. `live.py` is its helper.

The live scripts start the original MIND on `127.0.0.1` (ports 8090–8098;
`live_reports.py` uses the port you give it and the three after that), with a
small local receiver standing in for a notification service, and stop
everything afterwards. Nothing is sent anywhere else.

## Reports

`reports/` holds the bug reports for the original project, one block per box
of its form, and the tested fixes as patches:

| Report | Fix | State |
| ------ | --- | ----- |
| `U-1_repeating_weekday.md` | `U-1_fix.patch` | Written 2026-12-22, not posted yet |
| `BUG-16_import_undo.md` | `BUG-16_fix.patch` | Written 2026-12-22, not posted yet |
| `U-4_U-5_daylight_saving.md` | `U-3_U-4_U-5_fix.patch` | Written 2026-12-22, not posted yet |
| `U-3_weekdays_and_cron_in_utc.md` | `U-3_U-4_U-5_fix.patch` | Written 2026-12-22, not posted yet |
| `U-2_start_date.md` | `U-2_fix.patch` | Written 2026-12-22, not posted yet |
| `BUG-08_import_wrong_file.md` | `BUG-08_fix.patch` | Written 2026-12-22, not posted yet |
| `U-6_custom_database_folder.md` | `U-6_fix.patch` | Written 2026-12-22, not posted yet |
| `BUG-10_BUG-13_api_input.md` | `BUG-10_BUG-13_fix.patch` | Written 2026-12-22, not posted yet |

BUG-14 is not here. It goes to the original's maintainers through GitHub's
private form, so don't add its details to this repository.

To test a fix, apply it to a second clone and run the same scripts on both:
`git -C upstream-fixed apply "$PWD/reports/U-1_fix.patch"`.

- `U-2_fix.patch` also solves U-1. Use it in place of `U-1_fix.patch`, they
  don't fit together.
- `U-3_U-4_U-5_fix.patch` goes on top of `U-2_fix.patch`.
- `BUG-16_fix.patch` goes on top of `U-6_fix.patch`.
- The others can be applied in any order. All of them together (without
  `U-1_fix.patch`) fit on a clean V1.5.4.

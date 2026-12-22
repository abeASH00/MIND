# Upstream Status

This fork found and fixed 18 bugs in MIND V1.4.x (see the
[Codebase Atlas](codebase_atlas.md#12-known-bugs)). The original project,
[Casvt/MIND](https://github.com/Casvt/MIND), has moved on a lot since then: 229
commits, a reorganised backend, a TypeScript web-UI and new features such as
cron schedules, multi-factor login and automatic backups.

This page records which of the 18 bugs still exist in the original's latest
release, **V1.5.4** (commit `866dfa2`, 3 Dec 2026), and lists new problems
found in it. Line numbers refer to that release.

!!! info "How this was checked"
	Everything below was first found by reading the code of V1.5.4, then
	**confirmed by running V1.5.4**: its repeat calculation with a frozen
	clock, and the real server (on a local port, with a local receiver in
	place of a notification service). The scripts are in
	[`tools/upstream_checks`](https://github.com/abeASH00/MIND/tree/ccr-a5821806-a7lub3/tools/upstream_checks).
	The only exception is BUG-16, which is from reading the code.

## Summary

| Bug | Short description | V1.5.4 |
| --- | ----------------- | ------ |
| BUG-01 | Scheduler stops after the soonest reminder is deleted | **Fixed** |
| BUG-02 | Other users' notification services can be linked | **Fixed** |
| BUG-03 | A failed save still writes part of the change | **Fixed** |
| BUG-04 | Same-time reminders crash or are sent twice | **Fixed** |
| BUG-05 | Monthly and yearly repeats drift | **Fixed** |
| BUG-06 | Weekday repeats skip the first occurrence | Changed (see U-2) |
| BUG-07 | Databases of version 5 or older can't be migrated | **Fixed** |
| BUG-08 | Importing a non-SQLite file crashes | Still present |
| BUG-09 | Wrong upload type reports the wrong error | **Fixed** |
| BUG-10 | Color validation accepts more than a color | Still present |
| BUG-11 | Frontend checks for error names that don't exist | Not applicable (web-UI rewritten) |
| BUG-12 | Library search query isn't URL-encoded | **Fixed** |
| BUG-13 | `NaN` / `Infinity` times crash | Still present |
| BUG-14 | Deleting an account leaves its other sessions alive | Still present |
| BUG-15 | Service list crashes with newer Apprise versions | **Fixed** |
| BUG-16 | Database import moves files without their WAL files | Partly fixed |
| BUG-17 | Restarting crashes MIND | **Fixed** (new restart mechanism) |
| BUG-18 | Wrong times across timezones and daylight saving time | Partly fixed (see U-3 to U-5) |

Plus six new problems, **U-1 to U-6**, described below. U-1 is the most
serious.

## The fixed ones

- **BUG-01:** `ReminderHandler._trigger_reminders` always clears the timer and
  arms the next one after processing (`backend/features/reminder_handler.py`
  line 80), also when nothing matched.
- **BUG-02 / BUG-03:** reminders, templates and static reminders create a
  `NotificationService(self.user_id, id)` for every linked service before
  writing anything. That raises `NotificationServiceNotFound` for unknown
  services and services of other users (e.g.
  `backend/implementations/reminders.py` lines 177 and 424).
- **BUG-04:** the trigger doesn't arm a timer in the middle of a batch, the
  rows are fetched as a list, and errors are caught per reminder
  (`reminder_handler.py` line 72).
- **BUG-05:** repeats are calculated as `original + interval × n`
  (`backend/base/helpers.py` lines 424–427), the same fix as in this fork.
- **BUG-07:** the V5 → V6 migration checks the password hash with plain SQL
  (`backend/internals/db_migration.py` line 231).
- **BUG-09:** the file check uses `isinstance(value, DatabaseFileVariable)`.
- **BUG-12:** query strings are built with `URLSearchParams`.
- **BUG-15:** Apprise's choice values are turned into lists
  (`backend/implementations/apprise_parser.py` lines 82 and 116).
- **BUG-17:** MIND now runs itself as a child process with the Python
  executable (`MIND.py` line 179).
- **BUG-18, first half:** since V1.5.3 (commit `d77d5cb`, "Fix timestamp UTC
  value in database") times are real UTC timestamps, and the web-UI sends and
  shows them without offset arithmetic, as in this fork.

## Still present

- **BUG-08:** `import_db` catches only `OperationalError`
  (`backend/internals/db_backup_import.py` line 228). A file that isn't a
  database raises its parent class, `sqlite3.DatabaseError`, which isn't
  caught: the admin gets a 500 and the upload stays on disk. *Fix:* catch
  `DatabaseError`.
  *Confirmed:* uploading a text file named `backup.db` gave HTTP 500 with
  `sqlite3.DatabaseError: file is not a database` (raised in `fetch_key`,
  `db_backup_import.py` line 225), and `MIND_upload.db` was left in the
  database folder.
- **BUG-10:** `color_regex = compile(r'#[0-9a-f]{6}')` is still used with
  `.search()` (`frontend/input_validation.py` lines 38 and 351), so
  `#abcdef;anything` passes. *Fix:* use `fullmatch`.
  *Confirmed:* a reminder with color `#abcdef;background:url(x)` was
  accepted (HTTP 201) and stored as is.
- **BUG-13:** `TimeVariable.validate` is still
  `isinstance(self.value, (float, int))`, so `NaN`/`Infinity` pass and
  `round()` raises later. *Fix:* also require `math.isfinite`.
  *Confirmed:* a reminder with `"time": NaN` gave HTTP 500
  (`ValueError: cannot convert float NaN to integer` in
  `backend/implementations/reminders.py` line 402).
- **BUG-14:** deleting your own account removes only the API key of that
  request, and `AuthManager.remove_user` (used when the admin deletes a user)
  stops after the first matching key (`frontend/api.py` line 106: `break`).
  Other sessions of the deleted user stay valid. *Fix:* remove every key of
  that user.
  *Confirmed:* after deleting an account from one session, a second session
  of that account still got HTTP 200 from `/api/auth/status`.
- **BUG-16, partly:** before swapping files, the import now runs
  `PRAGMA wal_checkpoint(TRUNCATE)` (`db_backup_import.py` line 261), which
  flushes this connection's WAL. But it still renames the live database while
  other connections are open (lines 262–269), so requests served until the
  restart can still write into the WAL that ends up next to the imported
  file. A checkpoint also can't complete while other connections read.
  *Fix:* copy with SQLite's backup API, as in this fork. (Not confirmed by
  running: it needs requests racing a restart.)

## New problems found in V1.5.4

### U-1 — A reminder that repeats on one weekday is sent again and again

*Severity: high.* `backend/base/helpers.py`, `find_next_time`, lines 429–452.
In every release since V1.5.0; V1.4.1 handles it. **The bug report for the
original project is ready to post:**
[`U-1_repeating_weekday.md`](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-1_repeating_weekday.md).

For weekday repeats, the next time is calculated from **now**:

1. If today is a selected weekday and the reminder's time hasn't passed yet,
   the target is today. Otherwise the target is
   `next_selected_day(weekdays, today)`.
2. `new_time = now + relativedelta(weekday=target, hour=…, minute=…, second=…)`.

With a single selected weekday, `next_selected_day([0], 0)` returns `0`
again (it wraps to the first selected day), and `relativedelta(weekday=0)`
keeps the date if it already is a Monday (dateutil documents this: "if the
calculated date is already Monday, using MO(+1) won't change the day"). So
right after "every Monday at 09:00" fires, its next time is **that same
Monday 09:00**, which is in the past.

The trigger saves that time, then `set_reminder_timer()` takes
`MIN(time)` (`backend/internals/db_models.py` line 750, no "in the future"
filter) and arms a timer with a negative delay. It fires at once, sends the
reminder again, and so on until the day changes in UTC.

Selecting two or more weekdays avoids it, because the next selected day is
then a different day.

It can also start right after saving: on a Tuesday at 15:00 UTC, a reminder
for each Tuesday whose first date is next Tuesday at 09:00 gets today 09:00
as its time (U-2), and starts sending at once.

*Confirmed:*

- On a live V1.5.4 server, a reminder repeating on one weekday was sent
  **5,435 times in 15 seconds** to a local receiver, and its next time stayed
  at the time it had just fired. A second reminder, due at the same moment but
  repeating on two weekdays, was sent once and moved to its next weekday.
- Created by clicking through the original's own web-UI in Chromium: 2,255
  times in 10 seconds. Turning off "Enabled" stopped it. A weekly reminder
  made with "At Interval" moved to next week, but was sent twice: the next
  round starts before the previous one is committed to the database, so it
  still sees the old time of other reminders due in the same minute.
- With the server's clock set to just before midnight, the last message was
  sent at 23:59:59 UTC, and the next time was then correct.
- Compared with a day-by-day search for 60,000 random cases, the calculation
  is wrong only if the one selected weekday is today and the time has passed
  (936 of 936 cases), and never otherwise.

*Fix:* if the result isn't after now, add a week
([patch](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-1_fix.patch)).
Tested on a copy of V1.5.4: one message, next time a week later, no wrong
results in the random comparison, the original's own tests pass.

### U-2 — Weekday repeats ignore the chosen start date

*Severity: medium.* Same function. Because the calculation starts from
**now**, not from the picked date, a weekday reminder set to start next month
starts this week. *Fix:* start from `max(original_time, now)`.
*Confirmed:* "every Monday 09:00, starting Monday 1 February", created on
Monday 4 January at 08:00, was scheduled for 4 January 09:00.

### U-3 — Weekdays are taken in UTC, not in the user's timezone

*Severity: medium (for users far from UTC).* Same function. Both "which
weekday is it" and the time of day are taken in UTC. For a user in UTC+8,
"Monday 07:00" is Sunday 23:00 UTC, so a reminder for Mondays at 07:00 fires
on Tuesdays at 07:00 local time. Any user whose local date differs from the
UTC date at the reminder's time is affected. *Confirmed:* stored as Sunday
23:00 UTC with weekdays `[0]`, the next time was Monday 23:00 UTC, which is
Tuesday 07:00 at UTC+8. *Fix:* send the browser's
timezone with each reminder and calculate weekdays in it, as this fork does
(`backend/reminders.py`, `_find_next_time`).

### U-4 — After a daylight saving change, repeats go back to the old hour

*Severity: medium (timezones with daylight saving time).*
`backend/features/tz_shifter.py` and `db_models.py` line 822.

Repeats are calculated in UTC, so a daily 09:00 reminder made in winter in
Amsterdam is 08:00 UTC, which becomes 10:00 local in summer. The timezone
shifter corrects for that when it notices the change (at startup and daily
at 03:05): it adds the difference to every reminder. But it only updates
`time`, not `original_time` (`SET time = time + :offset`). The next repeat is
calculated from `original_time` again, so after one occurrence the reminder
is back at 10:00. *Fix:* calculate repeats in the reminder's timezone
(as in this fork) instead of shifting.
*Confirmed:* restarting the server with its clock one hour later (UTC+1 →
UTC+2, as when daylight saving time starts) moved a daily reminder's `time`
from 08:00 to 07:00 UTC but left `original_time` at 08:00 UTC, and the next
time calculated after it fires is 08:00 UTC again: 10:00 instead of 09:00.

### U-5 — The shifter moves one-off reminders an hour

*Severity: medium (timezones with daylight saving time).* Same code. Since
V1.5.3 one-off reminders are stored as real UTC timestamps, so they don't
need shifting. A one-off reminder made in winter for 09:00 on a summer date
is stored correctly as 07:00 UTC. When daylight saving time starts, the
shifter moves it by −1 hour, and it fires at 08:00. *Fix:* don't shift
one-off reminders, or drop the shifter as in U-4.
*Confirmed:* in the same restart, a one-off reminder at 2027-07-01 07:00 UTC
was moved to 06:00 UTC.

### U-6 — A custom database folder breaks uploads and automatic backups

*Severity: low.* `frontend/input_validation.py` line 531 and
`backend/internals/settings.py` line 57.

MIND can be started with its own database folder (`-d`). Uploaded databases
are still saved to the `db` folder inside the program folder, and the
automatic backups default to it too. If that folder doesn't exist, both
fail: an upload gives HTTP 500 (`FileNotFoundError: …/db/MIND_upload.db`) and
the backup timer thread crashes (`FileNotFoundError` in `list_files`). Seen
in the logs while running V1.5.4 with `-d`. *Fix:* use the configured
database folder for both.

## Next steps

1. Post the U-1 report first: it floods users with notifications. It is
   written and tested, and had not been reported by anyone on 22 Dec 2026.
2. Then the rest, one issue per problem. U-3, U-4 and U-5 should mention the
   original's closed issues about timezones: #89, #100 and #101. The last one
   already suspected U-4 but hadn't confirmed it.
3. The original asks for an approved contribution request before anyone starts
   on code (its `CONTRIBUTING.md`), so bug reports come before pull requests.
   This fork's code and tests for BUG-08, 10, 13, 14, 16 and 18 can be ported,
   but the original's code has moved, so the fixes need to be rewritten
   against V1.5.4.

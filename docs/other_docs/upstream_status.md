# Upstream Status

This fork found and fixed 18 bugs in MIND V1.4.x (see the
[Codebase Atlas](codebase_atlas.md#12-known-bugs)). The original project,
[Casvt/MIND](https://github.com/Casvt/MIND), has moved on a lot since then: 229
commits, a reorganised backend, a TypeScript web-UI and new features such as
cron schedules, multi-factor login and automatic backups.

This page records which of the 18 bugs still exist in the original's latest
release, **V1.5.4** (commit `866dfa2`, 3 Dec 2026), and lists new problems
found in it. Line numbers refer to that release.

!!! warning "How this was checked"
	Everything below was found by **reading the code** of V1.5.4 and, for
	`dateutil`, its documented behaviour. Running the original's code was not
	possible in the session that wrote this page, so none of it has been
	confirmed by running yet. Confirm a finding before reporting it to the
	original project.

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

Plus five new problems, **U-1 to U-5**, described below. U-1 is the most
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
- **BUG-10:** `color_regex = compile(r'#[0-9a-f]{6}')` is still used with
  `.search()` (`frontend/input_validation.py` lines 38 and 351), so
  `#abcdef;anything` passes. *Fix:* use `fullmatch`.
- **BUG-13:** `TimeVariable.validate` is still
  `isinstance(self.value, (float, int))`, so `NaN`/`Infinity` pass and
  `round()` raises later. *Fix:* also require `math.isfinite`.
- **BUG-14:** deleting your own account removes only the API key of that
  request, and `AuthManager.remove_user` (used when the admin deletes a user)
  stops after the first matching key (`frontend/api.py` line 106: `break`).
  Other sessions of the deleted user stay valid. *Fix:* remove every key of
  that user.
- **BUG-16, partly:** before swapping files, the import now runs
  `PRAGMA wal_checkpoint(TRUNCATE)` (`db_backup_import.py` line 261), which
  flushes this connection's WAL. But it still renames the live database while
  other connections are open (lines 262–269), so requests served until the
  restart can still write into the WAL that ends up next to the imported
  file. A checkpoint also can't complete while other connections read.
  *Fix:* copy with SQLite's backup API, as in this fork.

## New problems found in V1.5.4

### U-1 — A reminder that repeats on one weekday is sent again and again

*Severity: high, if confirmed.* `backend/base/helpers.py`, `find_next_time`,
lines 429–452.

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
then a different day. *Fix:* if the result isn't after now, add 7 days (or
keep moving to the next selected day until it is).

### U-2 — Weekday repeats ignore the chosen start date

*Severity: medium.* Same function. Because the calculation starts from
**now**, not from the picked date, a weekday reminder set to start next month
starts this week. *Fix:* start from `max(original_time, now)`.

### U-3 — Weekdays are taken in UTC, not in the user's timezone

*Severity: medium (for users far from UTC).* Same function. Both "which
weekday is it" and the time of day are taken in UTC. For a user in UTC+8,
"Monday 07:00" is Sunday 23:00 UTC, so a reminder for Mondays at 07:00 fires
on Tuesdays at 07:00 local time. Any user whose local date differs from the
UTC date at the reminder's time is affected. *Fix:* send the browser's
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

### U-5 — The shifter moves one-off reminders an hour

*Severity: medium (timezones with daylight saving time).* Same code. Since
V1.5.3 one-off reminders are stored as real UTC timestamps, so they don't
need shifting. A one-off reminder made in winter for 09:00 on a summer date
is stored correctly as 07:00 UTC. When daylight saving time starts, the
shifter moves it by −1 hour, and it fires at 08:00. *Fix:* don't shift
one-off reminders, or drop the shifter as in U-4.

## Next steps

1. Confirm U-1 to U-5 and the "still present" bugs by running V1.5.4 (each
   comes with a concrete scenario above).
2. Report them to the original project, or send pull requests. This fork's
   code and tests for BUG-08, 10, 13, 14, 16 and 18 can be ported, but the
   original's code has moved, so the fixes need to be rewritten against
   V1.5.4.

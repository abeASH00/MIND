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
	place of a notification service). On 22 Dec 2026 it was checked again
	through the original's own web-UI, and a small fix was tested for each
	problem. The scripts, bug reports and fixes are in
	[`tools/upstream_checks`](https://github.com/abeASH00/MIND/tree/ccr-a5821806-a7lub3/tools/upstream_checks).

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
| BUG-14 | Account logins | Still present, details not public yet |
| BUG-15 | Service list crashes with newer Apprise versions | **Fixed** |
| BUG-16 | Importing a database can damage it, or the original one | Still present |
| BUG-17 | Restarting crashes MIND | **Fixed** (new restart mechanism) |
| BUG-18 | Wrong times across timezones and daylight saving time | Partly fixed (see U-3 to U-5) |

Plus six new problems, **U-1 to U-6**, described below. U-1 and BUG-16 are the
most serious.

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
  caught. *Fix (tested):* catch `DatabaseError`.
  *Confirmed:* uploading a text file named `notes.db` on the admin page gave
  HTTP 500. The page shows no message, its Import button keeps loading, and
  `MIND_upload.db` stays in the database folder. A database of another app is
  handled well.
  [Report](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/BUG-08_import_wrong_file.md).
- **BUG-10:** `color_regex = compile(r'#[0-9a-f]{6}')` is still used with
  `.search()` (`frontend/input_validation.py` lines 38 and 351), so
  `#abcdef;anything` passes. *Fix (tested):* use `fullmatch`.
  *Confirmed:* a reminder with color `#abcdef and more text` was accepted
  (HTTP 201) and stored as is. The page then shows no background color. Only
  the API is affected, because the web-UI sends good colors.
  [Report](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/BUG-10_BUG-13_api_input.md) (together with BUG-13).
- **BUG-13:** `TimeVariable.validate` is still
  `isinstance(self.value, (float, int))`, so `NaN` and `Infinity` pass and
  `round()` raises later. *Fix (tested):* also require
  `0 <= self.value < 10**11`.
  *Confirmed:* `NaN`, `Infinity` and `1e20` gave HTTP 500. So did a time in
  milliseconds for a repeating reminder. A one-off reminder with a time in
  milliseconds is accepted, for the year 58943.
- **BUG-14:** still present. It is about account security, so it goes to the
  original's maintainers through GitHub's private form. There are no details
  here until they have fixed it. This fork is not affected.
- **BUG-16:** still present, and more serious than it looked from reading the
  code. *Severity: high.* An import renames the database files while other
  connections are open, and so does the automatic undo after a minute without
  a login (`backend/internals/db_backup_import.py` lines 261–269 and 188–193).
  The web threads keep their connection open, and SQLite finds a WAL file by
  its name. So changes of one database are written into the other one.
  *Confirmed* on a live server:
	- **The undo can destroy the original database.** That happens if somebody
	  types a wrong password in that minute, and a reminder is sent after that.
	  A backup of three days old was enough: MIND first sends all the reminders
	  that were missed. The newest reminders were gone, or MIND didn't start
	  anymore (`database disk image is malformed`). Same in V1.5.0 and V1.5.3.
	- If somebody saves something in the second between the import and the
	  restart, rows of the old database end up in the imported one (14 of 14
	  imports). With four people who kept using MIND, it didn't start anymore
	  (8 of 8).

	*Fix (tested):* don't rename the files. Copy with SQLite's backup API, as in
	this fork ([patch](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/BUG-16_fix.patch)). The same tests
	give no problems then, and none in this fork.
	[Report](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/BUG-16_import_undo.md).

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
starts this week. The original's documentation says that the picked date
decides when the reminder starts.
*Confirmed:* in the web-UI on 22 December 2026, "every Monday 09:00" with
Monday 25 January 2027 as its date was scheduled for 28 December 2026.

*Fix (tested):* start at the picked date and go to the first selected weekday
in the future ([patch](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-2_fix.patch)). This also solves U-1.
[Report](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-2_start_date.md).

### U-3 — Weekdays are taken in UTC, not in the user's timezone

*Severity: medium (for users far from UTC).* Same function. Both "which
weekday is it" and the time of day are taken in UTC. Any user whose local date
differs from the UTC date at the reminder's time is affected.

*Confirmed* in the web-UI, with the server and the browser in the same
timezone:

- Tokyo, each Monday at 07:00: scheduled for Tuesday 07:00.
- New York, each Friday at 20:00: scheduled for Thursday 20:00.
- Cron schedules are in UTC too, since V1.5.3 (commit `d77d5cb`). `0 9 * * *`
  comes at 18:00 in Tokyo and at 04:00 in New York. In V1.5.2 it was 09:00.
- In New York, the page shows the wrong day name: "(each Thu)" for a reminder
  on Fridays (`frontend/static/ts/reminders/actions.ts` line 57).

*Fix (tested, together with U-4 and U-5):* calculate in the server's local
time ([patch](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-3_U-4_U-5_fix.patch)). This fork goes further: the browser
sends its timezone with each reminder (`backend/reminders.py`,
`_find_next_time`).
[Report](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-3_weekdays_and_cron_in_utc.md).

### U-4 — After a daylight saving change, repeats go back to the old hour

*Severity: medium (timezones with daylight saving time).*
`backend/features/tz_shifter.py` and `db_models.py` line 822.

Repeats are calculated in UTC, so a daily 09:00 reminder made in winter in
Amsterdam is 08:00 UTC, which becomes 10:00 local in summer. The timezone
shifter corrects for that when it notices the change (at startup and daily
at 03:05): it adds the difference to every reminder. But it only updates
`time`, not `original_time` (`SET time = time + :offset`). The next repeat is
calculated from `original_time` again, so after one occurrence the reminder
is back at 10:00.

*Confirmed* on a live server with its clock set to the changes of March and
October 2027 (Amsterdam): the daily 09:00 reminder was sent at 09:00 and again
at 10:00 on the day of the change in spring, and then stayed at 10:00. After
the change in autumn it was sent at 08:00.

*Fix (tested):* calculate repeats in local time and don't shift
([patch](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-3_U-4_U-5_fix.patch)). The shifter is also meant for a computer
that moves to another timezone. The patch doesn't cover that.
[Report](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-4_U-5_daylight_saving.md) (together with U-5).

### U-5 — The shifter moves one-off reminders an hour

*Severity: medium (timezones with daylight saving time).* Same code. Since
V1.5.3 one-off reminders are stored as real UTC timestamps, so they don't
need shifting. A one-off reminder made in winter for 09:00 on a summer date
is stored correctly as 07:00 UTC. When daylight saving time starts, the
shifter moves it by −1 hour, and it fires at 08:00.

*Confirmed* in the same runs: the reminder for 1 July at 09:00 was sent at
08:00. One for 1 December at 09:00, made in summer, moved to 10:00. The first
date of a weekly reminder that starts after the change moves too.

*Fix (tested):* the same patch as for U-4.

!!! info "How often U-1 to U-5 give a wrong date"
	The calculation was compared with a simple count for 22,400 random
	reminders in 7 timezones (`date_oracle.py`). V1.5.4 was wrong for 6,184
	of them: 53% of the weekday reminders, 86% of the cron schedules, 27% of
	the daily, weekly and monthly ones, and almost none of the yearly ones.
	Repeats of hours and minutes were always right. With the patches for U-2
	to U-5 there were no wrong dates.

### U-6 — A custom database folder breaks uploads and automatic backups

*Severity: low.* `frontend/input_validation.py` line 531,
`frontend/api.py` line 663, `backend/internals/db_backup_import.py` line 296
and `backend/internals/settings.py` line 57.

MIND can be started with its own database folder (`-d`). Uploads, downloads
and the automatic backups still use the `db` folder inside the program folder.

*Confirmed* on a live server with `-d`:

- If the program folder has no `db` folder, there are no backups, and the list
  of backups, the upload and the download give HTTP 500 (`FileNotFoundError`).
- If it has one, everything works, but the backups are inside the program
  folder. The original's steps for updating a manual installation delete that
  folder.

*Fix (tested):* use the folder of the active database everywhere
([patch](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-6_fix.patch)).
[Report](https://github.com/abeASH00/MIND/blob/ccr-a5821806-a7lub3/tools/upstream_checks/reports/U-6_custom_database_folder.md).

## Next steps

1. All reports are written, and nobody had reported these problems on
   22 Dec 2026. Post U-1 (it floods users with notifications), the private
   report for BUG-14 and BUG-16 (it can destroy data) first. Then the others,
   one or two at a time.
2. After posting, add the issue numbers to the table in
   [`tools/upstream_checks`](https://github.com/abeASH00/MIND/tree/ccr-a5821806-a7lub3/tools/upstream_checks).
3. The original asks for an approved contribution request before anyone starts
   on code (its `CONTRIBUTING.md`), so bug reports come before pull requests.
   The patches in `reports/` are for V1.5.4, for when the maintainers want
   them.

# U-4 and U-5: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=Reminders%20are%20an%20hour%20off%20after%20daylight%20saving%20time%20starts%20or%20ends).
One block per box of the form. Written 2026-12-22, not posted yet.

The existing issues were searched on 2026-12-22. None describes this bug.
Related closed issues: #89, #100 and #101 (named in the report).

## Title

````text
Reminders are an hour off after daylight saving time starts or ends
````

## Description of the bug

````text
When daylight saving time starts or ends, MIND moves every reminder by one hour. For most reminders that gives a wrong time:

- A reminder that runs once, on a date after the change. One for 1 July at 9:00, made before the change in spring, was sent at 8:00. One for 1 December at 9:00, made before the change in autumn, moved to 10:00.
- A daily reminder at 9:00. It is right on the day of the change, and then goes back to the old hour: 10:00 in summer, 8:00 in winter. In spring it was sent twice on the day of the change, at 9:00 and at 10:00.
- A weekly reminder that starts after the change. Its first date is an hour off too.

This was tested with the time zone Europe/Amsterdam.
````

## Steps to reproduce

````text
1. Run MIND with a time zone that has daylight saving time, for example TZ=Europe/Amsterdam.
2. In winter, add two reminders for 9:00: one with "Run Once" on 1 July, and one with "At Interval" that repeats every day.
3. Let daylight saving time start. MIND looks for a change when it starts up, and at 3:05 at night.
4. The home page now shows 8:00 for the reminder of 1 July. The daily reminder is sent at 9:00, and again at 10:00.
````

## Expected behaviour

````text
A reminder for 9:00 is sent at 9:00, before and after the change. The documentation says the same: "the reminders are appropriately altered so that they still trigger at the same time".
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4. The server's clock was set to the days around the changes of March and October 2027.

Closed issues about the same subject: #89, #100 and #101.

#### Cause

`TimezoneChangeHandler` adds the difference to `time` for every reminder:

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/internals/db_models.py#L811-L829

- Since V1.5.3 the times in the database are real UTC timestamps. For a reminder that runs once, that timestamp is already right after the change, so it must not move.
- A repeating reminder does have to move, because its next date is calculated in UTC. But only `time` moves. The date after that is calculated from `original_time` again, so the reminder goes back to the old hour.

#### Possible fix

Calculate the next date in the server's local time. Then 9:00 stays 9:00 and nothing has to be moved. This is the changed part of `find_next_time()`:

```python
    # Hours and minutes are elapsed time, so DST doesn't matter for those
    local_timezone = tzlocal()  # from dateutil.tz
    if repeat_quantity in (RepeatQuantity.HOURS, RepeatQuantity.MINUTES):
        local_timezone = timezone.utc
    original_datetime = datetime.fromtimestamp(
        original_time, tz=local_timezone
    )
    new_time = original_datetime

    if cron_schedule is not None:
        cron_instance = Cron(cron_schedule)
        schedule = cron_instance.schedule(
            current_time.astimezone(local_timezone)
        )
        # the rest of this branch stays the same

    # the branch for repeat_quantity and repeat_interval stays the same

    elif weekdays is not None:
        while (
            new_time.weekday() not in weekdays
            or new_time <= current_time
        ):
            new_time += relativedelta(days=1)
```

`TimezoneChangeHandler` must not move the reminders anymore then, so it was removed from `MIND.py` in the test copy. The documentation says that it is also meant for a computer that moves to another time zone. This change does not handle that.

With this change all the reminders above kept the right time, in spring and in autumn, and the existing tests still pass. The calculation was also compared with a simple count, for 11,200 random reminders that repeat every few days, weeks, months or years, in 7 time zones. V1.5.4 gave a wrong time for 2,290 of them. With the change there were none.

#### Log

```
2027-03-28T04:00:00+0200 | MainThread | tz_shifter.pyL89 | INFO | Detected timezone/DST change (3600 to 7200), shifted reminders
```
````

## Environment and version info

The box in the form already has text. Replace all of it.

````text
- MIND Version: V1.5.4
- Python Version: 3.11.18.final.0
- Database Version: 15
- Database Location: the default `db` folder, in a temporary test copy
- Data Folder: temporary test folder
- OS (if relevant): Linux
- Browser (if relevant): Chromium 158
````

# U-3: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=Week%20days%20and%20cron%20schedules%20use%20UTC%20instead%20of%20local%20time).
One block per box of the form. Written 2026-12-22, not posted yet.

The existing issues were searched on 2026-12-22. None describes this bug.
Related closed issue: #101 (named in the report).

## Title

````text
Week days and cron schedules use UTC instead of local time
````

## Description of the bug

````text
"At Week Days" looks at the day in UTC, not at the local day. If those two are different at the time of the reminder, it comes on the wrong day. Two examples, with the server and the browser in the same time zone:

- Asia/Tokyo, each Monday at 7:00: MIND plans it for Tuesday at 7:00.
- America/New_York, each Friday at 20:00: MIND plans it for Thursday at 20:00.

"Custom Cron Schedule" is in UTC too. With `0 9 * * *` the reminder comes at 10:00 in Amsterdam (in winter), at 18:00 in Tokyo and at 4:00 in New York. In V1.5.2 it was 9:00 in all three.

The home page also shows the wrong day names in time zones behind UTC. In New York, a reminder for each Friday at 12:00 has the right date, but the page says "(each Thu)".
````

## Steps to reproduce

````text
1. Run MIND with TZ=Asia/Tokyo and open it in a browser that uses the same time zone.
2. Add a reminder with "At Week Days". Tick only Monday, and set the date to next Monday at 7:00.
3. Save it. The home page shows a date that is a Tuesday, for example "12/29/2026, 7:00:00 AM (each Mon)".
4. Add a reminder with "Custom Cron Schedule" and `0 9 * * *`. The home page shows 6:00 PM, not 9:00 AM.
````

## Expected behaviour

````text
A reminder for Monday at 7:00 comes on Monday at 7:00 local time. Cron schedules use local time, like in V1.5.2. The home page shows the right day names.
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4.

#### Cause

`find_next_time()` calculates with dates in UTC, so `weekday()` is the day in UTC:

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/base/helpers.py#L387-L452

For cron this changed in d77d5cb (the fix for #101). `schedule()` without a start date starts from the current time in UTC.

The day names are made from dates at midnight UTC, but `toLocaleDateString()` uses the time zone of the browser. In America it is still the day before then:

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/frontend/static/ts/reminders/actions.ts#L53-L58

#### Possible fix

For the day names: `toLocaleDateString("en-US", {weekday: 'short', timeZone: 'UTC'})`.

For the dates: go through them in the server's local time. This is the changed part of `find_next_time()`:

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

The time zone handler (`tz_shifter.py`) must not move the reminders anymore then. With this change the 9:00 of a reminder also stays 9:00 when daylight saving time starts or ends.

All the examples above were right after this, and the existing tests still pass. The calculation was also compared with a simple count, for 5,600 random reminders with week days or a cron schedule, in 7 time zones. With the change there were no wrong dates. In V1.5.4 every cron schedule was wrong, except in the time zone UTC.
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

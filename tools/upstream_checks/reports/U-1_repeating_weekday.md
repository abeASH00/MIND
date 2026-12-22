# U-1: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=Reminder%20on%20one%20weekday%20is%20sent%20over%20and%20over%20until%20midnight%20UTC).
One block per box of the form. Written 2026-12-22, not posted yet.

Existing issues were searched on 2026-12-22 (weekday, repeat, twice, spam,
duplicate, multiple, loop, week, all open issues, and pull requests about
weekdays). None describes this bug.

## Title

````text
Reminder on one weekday is sent over and over until midnight UTC
````

## Description of the bug

````text
When a reminder repeats "At Week Days" with only one day ticked, it keeps the same time after it goes off. It should move to next week. Because that time is already in the past, MIND sends the reminder again right away, over and over, until midnight UTC.

In a test on V1.5.4 it was sent 2,255 times in 10 seconds (to a local test receiver).

Reminders with two or more days ticked are fine, and so is "At Interval" with 1 week. V1.4.1 calculates this correctly. V1.5.0 does not.
````

## Steps to reproduce

````text
1. On the home page, click the + to add a reminder.
2. Choose "At Week Days" and tick only today's day (today in UTC).
3. Set the time to one or two minutes from now, choose a notification service, enter a title and save.
4. Wait for the reminder to go off. The notification arrives again and again, and the reminder still shows today's date.

It can also start right after saving. For example, on a Tuesday at 15:00 UTC, add a reminder for each Tuesday and set the date to next Tuesday at 09:00.

Turning off "Enabled" in the reminder stops it.
````

## Expected behaviour

````text
The reminder is sent once and then moves to the same weekday next week.
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4.

#### Cause

The problem is in the `weekdays` branch of `find_next_time()`:

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/base/helpers.py#L429-L452

If today's time has passed, `next_selected_day()` gives the next selected weekday. With only one weekday selected, that is today again. `relativedelta(weekday=...)` does not move a date that is already on that weekday, so `new_time` becomes today at the original time, which is in the past. `ReminderHandler` saves that time and its timer goes off again immediately.

#### Possible fix

This solved it in the tests. It goes at the end of the `weekdays` branch, after `new_time` is calculated:

```python
        if new_time <= current_time:
            # Today is the only selected weekday and the time has passed,
            # so the next one is the same weekday next week
            new_time += relativedelta(weeks=1)
```

With this change the reminder was sent once and moved to next week, and the existing tests still pass. The calculation was also compared with a simple day-by-day search for 60,000 random cases. V1.5.4 gave a wrong time only in this situation (936 out of 936 times). With the change there were no wrong times.

While one reminder is looping, other reminders due in the same minute can be sent twice. That stopped with the change too.

#### Log (DEBUG, other lines left out)

```
2026-12-22T04:21:00+0000 | ReminderHandler | reminders.pyL52 | INFO | Triggering reminder 1
2026-12-22T04:21:00+0000 | ReminderHandler | helpers.pyL455 | DEBUG | original_datetime=datetime.datetime(2026, 12, 22, 4, 21, tzinfo=datetime.timezone.utc), current_time=datetime.datetime(2026, 12, 22, 4, 21, 1, tzinfo=datetime.timezone.utc) and interval of None None and weekdays [1] and cron schedule None leads to new_time=datetime.datetime(2026, 12, 22, 4, 21, tzinfo=datetime.timezone.utc)
2026-12-22T04:21:00+0000 | ReminderHandler | reminders.pyL52 | INFO | Triggering reminder 1
```
````

## Environment and version info

The box in the form already has text. Replace all of it.

````text
- MIND Version: V1.5.4
- Python Version: 3.11.18.final.0
- Database Version: 15
- Database Location: temporary test folder (set with -d)
- Data Folder: temporary test folder
- OS (if relevant): Linux
- Browser (if relevant): Chromium 158
````

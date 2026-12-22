# U-2: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=Week%20day%20reminders%20ignore%20the%20chosen%20start%20date).
One block per box of the form. Written 2026-12-22, not posted yet.

The existing issues were searched on 2026-12-22. None describes this bug.

## Title

````text
Week day reminders ignore the chosen start date
````

## Description of the bug

````text
When a reminder repeats "At Week Days", MIND ignores the date that you pick. It starts on the first ticked day from now.

For example, a reminder for each Monday was added on 22 December 2026, with Monday 25 January 2027 as its date. MIND planned it for 28 December 2026, four weeks early.

The documentation says: "The date of the time set decides when the reminder starts repeating." With "At Interval" that works.
````

## Steps to reproduce

````text
1. On the home page, click the + to add a reminder.
2. Choose "At Week Days" and tick Monday.
3. Pick a Monday that is a month from now, choose a notification service, enter a title and save.
4. The home page shows the first Monday from now, not the Monday that you picked.
````

## Expected behaviour

````text
The first notification comes on the date that was picked. If that is not a ticked day, it comes on the first ticked day after it.
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4.

#### Cause

The `weekdays` branch of `find_next_time()` starts from the current time. From the chosen date it only takes the hour, minute and second:

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/base/helpers.py#L429-L452

#### Possible fix

This can replace the whole `weekdays` branch. `new_time` is already the chosen date at that point:

```python
    elif weekdays is not None:
        # Start at the set date and go to the first selected weekday that is
        # in the future.
        while (
            new_time.weekday() not in weekdays
            or new_time <= current_time
        ):
            new_time += relativedelta(days=1)
```

`next_selected_day()` is not used anymore then.

It also solves the other problem that I reported in this branch, where a reminder on one weekday is sent over and over.

With this change the reminder starts on the chosen date, and the existing tests still pass. The calculation was also compared with a simple day-by-day search for 10,000 random cases in UTC. V1.5.4 gave a wrong date for 1,880 of them (both problems together). With the change there were none.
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

# BUG-10 and BUG-13: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=API%3A%20wrong%20colors%20are%20accepted%2C%20and%20wrong%20times%20give%20a%20server%20error).
One block per box of the form. Written 2026-12-22, not posted yet.

The existing issues were searched on 2026-12-22. None describes this bug.

## Title

````text
API: wrong colors are accepted, and wrong times give a server error
````

## Description of the bug

````text
Two values of a reminder are not checked well enough by the API. This is only about the API, because the home page sends good values.

- `color`: it is enough if there is a color somewhere in the text. "#abcdef and more text" is accepted and saved. The home page then shows the reminder without a background color.
- `time`: NaN, Infinity and very large numbers give HTTP 500. So does a time in milliseconds for a repeating reminder. That is an easy mistake, because `Date.now()` in JavaScript is in milliseconds. If the reminder runs once, the time in milliseconds is accepted, and the reminder is planned for the year 58943.
````

## Steps to reproduce

````text
Send `POST /api/reminders` with a title, a notification service and a good time, and then change one value:

- `"color": "#abcdef and more text"` gives HTTP 201
- `"time": NaN` gives HTTP 500 (`ValueError: cannot convert float NaN to integer`)
- `"time": Infinity` gives HTTP 500 (`OverflowError: cannot convert float infinity to integer`)
- `"time": 100000000000000000000` gives HTTP 500 (`OverflowError: Python int too large to convert to SQLite INTEGER`)
- `"time": 1797914693000`, repeating every day, gives HTTP 500 (`ValueError: year 58943 is out of range`)
- `"time": 1797914693000`, running once, gives HTTP 201
````

## Expected behaviour

````text
HTTP 400 with `InvalidKeyValue` for all of these.
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4.

#### Cause

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/frontend/input_validation.py#L348-L352

`color_regex.search()` finds a color anywhere in the text.

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/frontend/input_validation.py#L232-L233

For the time, only the type is checked. NaN and Infinity are floats too.

#### Possible fix

For the color, use `fullmatch` instead of `search`. For the time:

```python
        # Up to the year 5138. Higher is not a time or is in milliseconds.
        return (
            isinstance(self.value, (float, int))
            and 0 <= self.value < 10**11
        )
```

NaN is not accepted by this either, because a comparison with NaN is always false. With both changes all the values above gave HTTP 400, a normal reminder still worked, and the existing tests still pass.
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
- Browser (if relevant): not relevant
````

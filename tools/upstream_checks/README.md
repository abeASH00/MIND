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
mkdir -p upstream-mind/db work1 work2 work3

# U-1, U-2, U-3 (and that BUG-05 is fixed): the repeat calculation, frozen clock
venv-upstream/bin/python -I weekday_probe.py upstream-mind

# U-1 on a live server: count how often a weekly reminder is sent
venv-upstream/bin/python -I live_weekday_loop.py upstream-mind/MIND.py work1

# BUG-10, BUG-13, BUG-14, U-4 and U-5 on a live server (two runs, the second
# with the server clock one hour later, as after daylight saving time starts)
venv-upstream/bin/python -I live_checks.py upstream-mind work2

# BUG-08: upload a file that isn't a database
venv-upstream/bin/python -I live_upload.py upstream-mind work3
```

The live scripts start the original MIND on `127.0.0.1` (ports 8090–8094),
with a small local receiver standing in for a notification service, and stop
everything afterwards. Nothing is sent anywhere else.

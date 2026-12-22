# BUG-08: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=Importing%20a%20file%20that%20is%20not%20a%20database%20gives%20a%20server%20error%20and%20no%20message).
One block per box of the form. Written 2026-12-22, not posted yet.

The existing issues were searched on 2026-12-22. None describes this bug.

## Title

````text
Importing a file that is not a database gives a server error and no message
````

## Description of the bug

````text
If you choose a wrong file for "Upload Database" on the admin page, it depends on the file what happens:

- A database of another app: the page says "Invalid database file". That is fine.
- A file that is not a database at all, like a text file named notes.db: the server answers with HTTP 500. The page shows no message and the Import button keeps loading. The file also stays in the database folder, as MIND_upload.db.
````

## Steps to reproduce

````text
1. Make a text file with a few lines of text, and name it notes.db.
2. On the admin page, click "Upload Database", choose the file and click "Import".
3. The button keeps loading and there is no message.
````

## Expected behaviour

````text
The page says "Invalid database file", like it does for a database of another app, and the uploaded file is removed.
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4.

#### Cause

`import_db()` catches `OperationalError`. For a file that is not a database, SQLite raises `DatabaseError`, which is the parent class and is not caught:

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/internals/db_backup_import.py#L223-L233

#### Possible fix

```python
        except DatabaseError:
```

`DatabaseError` comes from `sqlite3`, and it also catches `OperationalError`. With this change both files gave HTTP 400 and the message, and MIND_upload.db was removed. The existing tests still pass.

#### Log

```
  File "backend/internals/db_backup_import.py", line 225, in import_db
  File "backend/internals/db_models.py", line 27, in fetch_key
sqlite3.DatabaseError: file is not a database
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

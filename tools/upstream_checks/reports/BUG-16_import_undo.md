# BUG-16: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=Undoing%20a%20database%20import%20can%20destroy%20the%20original%20database).
One block per box of the form. Written 2026-12-22, not posted yet.

The existing issues were searched on 2026-12-22. None describes this bug.

## Title

````text
Undoing a database import can destroy the original database
````

## Description of the bug

````text
After a database import, MIND goes back to the original database if nobody logs in within a minute. That can damage the original database. In tests, the newest reminders were gone, or MIND did not start anymore ("database disk image is malformed").

It happens if somebody tries to log in with a wrong password in that minute, and MIND sends a reminder after that. With an old backup that can easily happen: it may have an older password, and after the import MIND sends all the reminders that were missed.

The import itself has the same problem. If somebody saves something in the second between the import and the restart, data of the old database ends up in the imported one.
````

## Steps to reproduce

````text
1. Make an account with a notification service and a reminder that repeats every minute.
2. On the admin page, download the current database.
3. Add another reminder.
4. On the admin page, upload the downloaded database. Do this in the first half of a minute, so that the reminder is sent after step 5. MIND restarts with the uploaded database.
5. Try to log in with a wrong password, once. Don't log in after that.
6. Wait until MIND has gone back to the original database. That is a minute after the restart.
7. Log in. The reminder of step 3 is gone.

With more reminders (20 before the download and 40 after it), MIND did not start anymore after step 6.
````

## Expected behaviour

````text
MIND goes back to the original database, exactly as it was before the import.
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4. The result was the same in V1.5.0 and V1.5.3.

#### Cause

`import_db()` and `revert_db_import()` rename the database files while MIND still has connections to them:

- import: https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/internals/db_backup_import.py#L261-L269
- going back: https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/internals/db_backup_import.py#L188-L193

The web threads keep their connection open, for example after a login with a wrong password. SQLite finds the WAL file (`MIND.db-wal`) by its name. So after the renaming, the last changes of one database are written into the other one. SQLite warns about this in "How To Corrupt An SQLite Database File", section 2.5:

https://www.sqlite.org/howtocorrupt.html#_unlinking_or_renaming_a_database_file_while_in_use

#### Possible fix

Let SQLite replace the content, with `Connection.backup()`. That is safe while the database is in use.

In `import_db()`, instead of `merge_wal_files()` and the renaming:

```python
    cursor_new.connection.commit()

    original_db_file = join(
        dirname(DBConnection.default_file),
        Constants.DB_ORIGINAL_NAME
    )
    if exists(original_db_file):
        remove(original_db_file)
    get_db().connection.create_backup(original_db_file)
    cursor_new.connection.backup(get_db().connection)

    cursor_new.connection.close()
    remove(new_db_file)
```

In `revert_db_import()`:

```python
    if swap:
        other_connection = DBConnection(db_file=other_db_file)
        other_connection.backup(get_db().connection)
        other_connection.close()

    remove(other_db_file)
```

With this change both databases were right after every import and every undo in the tests, on Python 3.8, 3.11 and 3.14. The existing tests still pass.

#### Log

```
  File "MIND.py", line 79, in _main
  File "backend/internals/db.py", line 350, in setup_db
sqlite3.DatabaseError: database disk image is malformed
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

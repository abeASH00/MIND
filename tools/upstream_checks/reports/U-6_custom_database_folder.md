# U-6: bug report for the original MIND

Ready to paste into the original project's
[bug report form](https://github.com/Casvt/MIND/issues/new?template=1_bug_report.yml&title=Backups%2C%20uploads%20and%20downloads%20ignore%20a%20custom%20database%20folder%20%28-d%29).
One block per box of the form. Written 2026-12-22, not posted yet.

The existing issues were searched on 2026-12-22. None describes this bug.

## Title

````text
Backups, uploads and downloads ignore a custom database folder (-d)
````

## Description of the bug

````text
MIND can use its own database folder with `-d` (`--DatabaseFolder`). These things still use the `db` folder inside the program folder:

- The automatic backups. The documentation says that the default is "the same folder that the active database file is in".
- "Upload Database" on the admin page.
- The button to download the current database.

If there is no `db` folder in the program folder, like after a fresh clone, all of them fail. There are no backups, and the server answers with HTTP 500 for the list of backups, the upload and the download.

If there is a `db` folder, they work, but the backups are inside the program folder. The steps for updating a manual installation delete that folder, so the backups are deleted too.
````

## Steps to reproduce

````text
1. Clone V1.5.4 and install it, without making a `db` folder.
2. Start it with `python3 MIND.py -d /path/to/my-folder`.
3. Log in as the admin and open the admin page. "Database Backup Folder" shows the `db` folder inside the program folder, not /path/to/my-folder.
4. The list of backups stays empty, and downloading the current database gives an error.
````

## Expected behaviour

````text
With `-d`, the backups are saved in the same folder as the database, and uploading and downloading a database works.
````

## Additional context

````text
Claude Code (an AI tool) found this and ran the tests for me, on a running copy of V1.5.4.

#### Cause

The folder is fixed in these places:

- upload: https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/frontend/input_validation.py#L531
- download: https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/frontend/api.py#L663
- importing a backup: https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/internals/db_backup_import.py#L294-L297
- default of the setting: https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/internals/settings.py#L57

`set_db_location()` does change `SettingsValues.db_backup_folder`, but that comes too late. The default value of a dataclass is already set when the class is made:

https://github.com/Casvt/MIND/blob/866dfa24dc73fb384df19214c0865b01ec982376/backend/internals/db.py#L259

#### Possible fix

In the first three places, use `dirname(DBConnection.default_file)` instead of `folder_path("db")`. For the setting:

```python
    db_backup_folder: str = field(
        default_factory=lambda: dirname(DBConnection.default_file)
    )
```

With these changes the backups, the list, the upload and the download all worked with `-d`, with and without a `db` folder in the program folder. The existing tests still pass. An existing installation keeps the old folder, because the setting is already saved in its database.

#### Log

```
FileNotFoundError: [Errno 2] No such file or directory: '/path/to/MIND/db'
FileNotFoundError: [Errno 2] No such file or directory: '/path/to/MIND/db/MIND_upload.db'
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

#-*- coding: utf-8 -*-

"""
Setting up and interacting with the database.
"""

from datetime import datetime
from os import makedirs, remove
from os.path import dirname, exists, isfile, join
from shutil import move
from sqlite3 import Connection, DatabaseError, ProgrammingError, Row
from threading import current_thread, main_thread
from time import time
from typing import Type, Union

from flask import g

from backend.custom_exceptions import InvalidDatabaseFile
from backend.helpers import RestartVars, folder_path
from backend.logging import LOGGER, set_log_level

DB_FILENAME = 'db', 'MIND.db'
__DATABASE_VERSION__ = 11
__DATEBASE_NAME_ORIGINAL__ = "MIND_original.db"

class DB_Singleton(type):
	_instances = {}
	def __call__(cls, *args, **kwargs):
		i = f'{cls}{current_thread()}'
		if (i not in cls._instances
		or cls._instances[i].closed):
			cls._instances[i] = super(DB_Singleton, cls).__call__(*args, **kwargs)

		return cls._instances[i]

class DBConnection(Connection, metaclass=DB_Singleton):
	file = ''

	def __init__(self, timeout: float) -> None:
		LOGGER.debug(f'Creating connection {self}')
		super().__init__(self.file, timeout=timeout)
		super().cursor().execute("PRAGMA foreign_keys = ON;")
		self.closed = False
		return

	def close(self) -> None:
		LOGGER.debug(f'Closing connection {self}')
		self.closed = True
		super().close()
		return

	def __repr__(self) -> str:
		return f'<{self.__class__.__name__}; {current_thread().name}; {id(self)}>'

def setup_db_location() -> None:
	"""Create folder for database and link file to DBConnection class
	"""
	if isfile(folder_path('db', 'Noted.db')):
		move(folder_path('db', 'Noted.db'), folder_path(*DB_FILENAME))

	db_location = folder_path(*DB_FILENAME)
	makedirs(dirname(db_location), exist_ok=True)

	DBConnection.file = db_location
	return

def get_db(output_type: Union[Type[dict], Type[tuple]]=tuple):
	"""Get a database cursor instance. Coupled to Flask's g.

	Args:
		output_type (Union[Type[dict], Type[tuple]], optional):
		The type of output: a tuple or dictionary with the row values.
			Defaults to tuple.

	Returns:
		Cursor: The Cursor instance to use
	"""	
	try:
		cursor = g.cursor
	except AttributeError:
		db = DBConnection(timeout=20.0)
		cursor = g.cursor = db.cursor()

	if output_type is dict:
		cursor.row_factory = Row
	else:
		cursor.row_factory = None

	return g.cursor

def close_db(e=None) -> None:
	"""Savely closes the database connection
	"""	
	try:
		cursor = g.cursor
		db: DBConnection = cursor.connection
		cursor.close()
		delattr(g, 'cursor')
		db.commit()
		if current_thread() is main_thread():
			db.close()
	except (AttributeError, ProgrammingError):
		pass
	return

def migrate_db(current_db_version: int) -> None:
	"""
	Migrate a MIND database from it's current version 
	to the newest version supported by the MIND version installed.
	"""
	LOGGER.info('Migrating database to newer version...')
	cursor = get_db()
	if current_db_version == 1:
		# V1 -> V2
		t = time()
		utc_offset = datetime.fromtimestamp(t) - datetime.utcfromtimestamp(t)
		cursor.execute("SELECT time, id FROM reminders;")
		new_reminders = []
		new_reminders_append = new_reminders.append
		for reminder in cursor:
			new_reminders_append([round((datetime.fromtimestamp(reminder[0]) - utc_offset).timestamp()), reminder[1]])
		cursor.executemany("UPDATE reminders SET time = ? WHERE id = ?;", new_reminders)
		current_db_version = 2
		
	if current_db_version == 2:
		# V2 -> V3
		cursor.executescript("""
			ALTER TABLE reminders
			ADD color VARCHAR(7);
			ALTER TABLE templates
			ADD color VARCHAR(7);
		""")
		current_db_version = 3
		
	if current_db_version == 3:
		# V3 -> V4
		cursor.executescript("""
			UPDATE reminders
			SET repeat_quantity = repeat_quantity || 's'
			WHERE repeat_quantity NOT LIKE '%s';
		""")
		current_db_version = 4

	if current_db_version == 4:
		# V4 -> V5
		cursor.executescript("""
			BEGIN TRANSACTION;
			PRAGMA defer_foreign_keys = ON;

			CREATE TEMPORARY TABLE temp_reminder_services(
				reminder_id,
				static_reminder_id,
				template_id,
				notification_service_id
			);
			
			-- Reminders
			INSERT INTO temp_reminder_services(reminder_id, notification_service_id)
			SELECT id, notification_service
			FROM reminders;
			
			CREATE TEMPORARY TABLE temp_reminders AS
				SELECT id, user_id, title, text, time, repeat_quantity, repeat_interval, original_time, color
				FROM reminders;
			DROP TABLE reminders;
			CREATE TABLE reminders(
				id INTEGER PRIMARY KEY,
				user_id INTEGER NOT NULL,
				title VARCHAR(255) NOT NULL,
				text TEXT,
				time INTEGER NOT NULL,

				repeat_quantity VARCHAR(15),
				repeat_interval INTEGER,
				original_time INTEGER,
				
				color VARCHAR(7),
				
				FOREIGN KEY (user_id) REFERENCES users(id)
			);
			INSERT INTO reminders
				SELECT * FROM temp_reminders;

			-- Templates
			INSERT INTO temp_reminder_services(template_id, notification_service_id)
			SELECT id, notification_service
			FROM templates;

			CREATE TEMPORARY TABLE temp_templates AS
				SELECT id, user_id, title, text, color
				FROM templates;
			DROP TABLE templates;
			CREATE TABLE templates(
				id INTEGER PRIMARY KEY,
				user_id INTEGER NOT NULL,
				title VARCHAR(255) NOT NULL,
				text TEXT,
				
				color VARCHAR(7),

				FOREIGN KEY (user_id) REFERENCES users(id)
			);
			INSERT INTO templates
				SELECT * FROM temp_templates;

			INSERT INTO reminder_services
				SELECT * FROM temp_reminder_services;

			COMMIT;
		""")
		current_db_version = 5

	if current_db_version == 5:
		# V5 -> V6
		# Remove the default account of early versions, if it still has its
		# default password. Plain SQL: the `User` class needs columns that
		# only exist from later versions on.
		from backend.security import get_hash

		user = cursor.execute(
			"SELECT id, salt, hash FROM users WHERE username = 'User1' LIMIT 1;"
		).fetchone()
		if user is not None and get_hash(user[1], 'Password1') == user[2]:
			for table in (
				'reminders', 'templates', 'static_reminders',
				'notification_services'
			):
				cursor.execute(
					f"DELETE FROM {table} WHERE user_id = ?;",
					(user[0],)
				)
			cursor.execute("DELETE FROM users WHERE id = ?;", (user[0],))

		current_db_version = 6

	if current_db_version == 6:
		# V6 -> V7
		cursor.executescript("""
			ALTER TABLE reminders
			ADD weekdays VARCHAR(13);
		""")
		current_db_version = 7

	if current_db_version == 7:
		# V7 -> V8
		from backend.settings import _format_setting, default_settings
		from backend.users import Users

		cursor.executescript("""
			DROP TABLE config;
			CREATE TABLE IF NOT EXISTS config(
				key VARCHAR(255) PRIMARY KEY,
				value BLOB NOT NULL
			);
			"""
		)
		cursor.executemany("""
			INSERT OR IGNORE INTO config(key, value)
			VALUES (?, ?);
			""",
			map(
				lambda kv: (kv[0], _format_setting(*kv)),
				default_settings.items()
			)
		)

		cursor.executescript("""
			ALTER TABLE users
			ADD admin BOOL NOT NULL DEFAULT 0;
					   
			UPDATE users
			SET username = 'admin_old'
			WHERE username = 'admin';
		""")

		Users().add('admin', 'admin', True)

		cursor.execute("""
			UPDATE users
			SET admin = 1
			WHERE username = 'admin';
		""")

		current_db_version = 8

	if current_db_version == 8:
		# V8 -> V9
		from backend.settings import set_setting
		from MIND import HOST, PORT, URL_PREFIX

		set_setting('host', HOST)
		set_setting('port', int(PORT))
		set_setting('url_prefix', URL_PREFIX)

		current_db_version = 9

	if current_db_version == 9:
		# V9 -> V10

		# Nothing is changed in the database
		# It's just that this code needs to run once
		# and the DB migration system does exactly that:
		# run pieces of code once.
		from backend.settings import update_manifest

		url_prefix: str = cursor.execute(
			"SELECT value FROM config WHERE key = 'url_prefix' LIMIT 1;"
		).fetchone()[0]
		update_manifest(url_prefix)

		current_db_version = 10

	if current_db_version == 10:
		# V10 -> V11
		# Times used to be stored as "the UTC wall-clock time read as local
		# time" (`datetime.utcnow().timestamp()`): real UTC epochs shifted by
		# the UTC offset of the server. Convert them to real UTC epochs, with
		# the offset that applied at that time, so that every reminder keeps
		# firing at the moment it would have. Repeats keep their time of day
		# in the new `timezone` column, which is empty (= the timezone of the
		# server) for existing reminders.
		from dateutil.tz import tzlocal

		columns = [r[1] for r in cursor.execute("PRAGMA table_info(reminders);")]
		if 'timezone' not in columns:
			cursor.execute("ALTER TABLE reminders ADD timezone VARCHAR(255);")

		local = tzlocal()
		def to_utc_epoch(t: Union[int, None]) -> Union[int, None]:
			if t is None:
				return None
			offset = datetime.fromtimestamp(t, local).utcoffset()
			return round(t + offset.total_seconds())

		cursor.executemany(
			"UPDATE reminders SET time = ?, original_time = ? WHERE id = ?;",
			[
				(to_utc_epoch(t), to_utc_epoch(o), i)
				for i, t, o in cursor.execute(
					"SELECT id, time, original_time FROM reminders;"
				).fetchall()
			]
		)

		current_db_version = 11

	return

def setup_db() -> None:
	"""Setup the database
	"""
	from backend.settings import (_format_setting, default_settings, get_setting,
	                              set_setting, update_manifest)
	from backend.users import Users

	cursor = get_db()
	cursor.execute("PRAGMA journal_mode = wal;")

	cursor.executescript("""
		CREATE TABLE IF NOT EXISTS users(
			id INTEGER PRIMARY KEY,
			username VARCHAR(255) UNIQUE NOT NULL,
			salt VARCHAR(40) NOT NULL,
			hash VARCHAR(100) NOT NULL,
			admin BOOL NOT NULL DEFAULT 0
		);
		CREATE TABLE IF NOT EXISTS notification_services(
			id INTEGER PRIMARY KEY,
			user_id INTEGER NOT NULL,
			title VARCHAR(255),
			url TEXT,
			
			FOREIGN KEY (user_id) REFERENCES users(id)
		);
		CREATE TABLE IF NOT EXISTS reminders(
			id INTEGER PRIMARY KEY,
			user_id INTEGER NOT NULL,
			title VARCHAR(255) NOT NULL,
			text TEXT,
			time INTEGER NOT NULL,

			repeat_quantity VARCHAR(15),
			repeat_interval INTEGER,
			original_time INTEGER,
			weekdays VARCHAR(13),
			
			color VARCHAR(7),
			timezone VARCHAR(255),
			
			FOREIGN KEY (user_id) REFERENCES users(id)
		);
		CREATE TABLE IF NOT EXISTS templates(
			id INTEGER PRIMARY KEY,
			user_id INTEGER NOT NULL,
			title VARCHAR(255) NOT NULL,
			text TEXT,
			
			color VARCHAR(7),

			FOREIGN KEY (user_id) REFERENCES users(id)
		);
		CREATE TABLE IF NOT EXISTS static_reminders(
			id INTEGER PRIMARY KEY,
			user_id INTEGER NOT NULL,
			title VARCHAR(255) NOT NULL,
			text TEXT,
			
			color VARCHAR(7),
			
			FOREIGN KEY (user_id) REFERENCES users(id)
		);
		CREATE TABLE IF NOT EXISTS reminder_services(
			reminder_id INTEGER,
			static_reminder_id INTEGER,
			template_id INTEGER,
			notification_service_id INTEGER NOT NULL,
			
			FOREIGN KEY (reminder_id) REFERENCES reminders(id)
				ON DELETE CASCADE,
			FOREIGN KEY (static_reminder_id) REFERENCES static_reminders(id)
				ON DELETE CASCADE,
			FOREIGN KEY (template_id) REFERENCES templates(id)
				ON DELETE CASCADE,
			FOREIGN KEY (notification_service_id) REFERENCES notification_services(id)
		);
		CREATE TABLE IF NOT EXISTS config(
			key VARCHAR(255) PRIMARY KEY,
			value BLOB NOT NULL
		);
	""")

	cursor.executemany("""
		INSERT OR IGNORE INTO config(key, value)
		VALUES (?, ?);
		""",
		map(
			lambda kv: (kv[0], _format_setting(*kv)),
			default_settings.items()
		)
	)

	set_log_level(get_setting('log_level'), clear_file=False)
	update_manifest(get_setting('url_prefix'))

	current_db_version = get_setting('database_version')
	if current_db_version < __DATABASE_VERSION__:
		LOGGER.debug(
			f'Database migration: {current_db_version} -> {__DATABASE_VERSION__}'
		)
		migrate_db(current_db_version)
		set_setting('database_version', __DATABASE_VERSION__)

	users = Users()
	if not 'admin' in users:
		users.add('admin', 'admin', True)
		cursor.execute("""
			UPDATE users
			SET admin = 1
			WHERE username = 'admin';
		""")

	return

def _remove_db_file(filepath: str) -> None:
	"""Remove a database file and the WAL files that belong to it.

	Args:
		filepath (str): The path to the database file.
	"""
	for path in (filepath, filepath + '-wal', filepath + '-shm'):
		if exists(path):
			remove(path)
	return

def _copy_db(source_file: str, target: Union[Connection, str]) -> None:
	"""Copy a database into another one using SQLite's backup API.

	Unlike moving files around, this is safe while the target is in use and
	in WAL mode: SQLite keeps the database and its -wal/-shm files together.

	Args:
		source_file (str): The path to the database to copy.
		target (Union[Connection, str]): The connection to, or path of, the
		database to overwrite.
	"""
	source = Connection(source_file, timeout=20.0)
	target_connection = (
		target
		if isinstance(target, Connection) else
		Connection(target, timeout=20.0)
	)
	try:
		source.backup(target_connection)
	finally:
		source.close()
		if target_connection is not target:
			target_connection.close()
	return

def revert_db_import(
	swap: bool,
	imported_db_file: str = ''
) -> None:
	"""Revert the database import process. The original_db_file is the file
	currently used (`DBConnection.file`).

	Args:
		swap (bool): Whether or not to keep the imported_db_file or not,
		instead of the original_db_file.
		imported_db_file (str, optional): The other database file. Keep empty
		to use `__DATABASE_NAME_ORIGINAL__`. Defaults to ''.
	"""
	if not imported_db_file:
		imported_db_file = join(dirname(DBConnection.file), __DATEBASE_NAME_ORIGINAL__)

	if swap:
		_copy_db(imported_db_file, DBConnection.file)

	_remove_db_file(imported_db_file)
	return

def import_db(
	new_db_file: str,
	copy_hosting_settings: bool
) -> None:
	"""Replace the current database with a new one.

	Args:
		new_db_file (str): The path to the new database file.
		copy_hosting_settings (bool): Keep the hosting settings from the current
		database.

	Raises:
		InvalidDatabaseFile: The new database file is invalid or unsupported.
	"""
	LOGGER.info(f'Importing new database; {copy_hosting_settings=}')
	new_db = Connection(new_db_file, timeout=20.0)
	try:
		try:
			cursor = new_db.cursor()
			database_version = cursor.execute(
				"SELECT value FROM config WHERE key = 'database_version' LIMIT 1;"
			).fetchone()
			cursor.close()
			if (
				database_version is None
				or not isinstance(database_version[0], int)
			):
				raise InvalidDatabaseFile
			database_version = database_version[0]

		except (DatabaseError, InvalidDatabaseFile):
			LOGGER.error('Uploaded database is not a MIND database file')
			raise InvalidDatabaseFile

		if database_version > __DATABASE_VERSION__:
			LOGGER.error('Uploaded database is higher version than this MIND installation can support')
			raise InvalidDatabaseFile

		if copy_hosting_settings:
			hosting_settings = get_db().execute("""
				SELECT key, value, value
				FROM config
				WHERE key = 'host'
					OR key = 'port'
					OR key = 'url_prefix'
				LIMIT 3;
				"""
			).fetchall()
			new_db.executemany("""
				INSERT INTO config(key, value)
				VALUES (?, ?)
				ON CONFLICT(key) DO
				UPDATE
				SET value = ?;
				""",
				hosting_settings
			)
			new_db.commit()

		# Keep a copy of the current database for when the import is
		# reverted, then copy the new database into the current one.
		live_db: DBConnection = get_db().connection
		live_db.commit()
		original_db_file = join(dirname(DBConnection.file), __DATEBASE_NAME_ORIGINAL__)
		_remove_db_file(original_db_file)
		_copy_db(DBConnection.file, original_db_file)
		new_db.backup(live_db)

	finally:
		new_db.close()
		_remove_db_file(new_db_file)

	from backend.server import SERVER
	SERVER.restart([RestartVars.DB_IMPORT.value])

	return

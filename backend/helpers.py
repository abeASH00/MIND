#-*- coding: utf-8 -*-

"""
General functions
"""

from datetime import datetime, tzinfo
from enum import Enum
from os.path import abspath, dirname, join
from re import compile
from sys import version_info
from typing import Any, Callable, TypeVar, Union

from dateutil.tz import UTC, gettz, tzlocal

T = TypeVar('T')
U = TypeVar('U')

def folder_path(*folders) -> str:
	"""Turn filepaths relative to the project folder into absolute paths

	Returns:
		str: The absolute filepath
	"""
	return join(dirname(dirname(abspath(__file__))), *folders)


def check_python_version() -> bool:
	"""Check if the python version that is used is a minimum version.

	Returns:
		bool: Whether or not the python version is version 3.8 or above or not.
	"""
	if not (version_info.major == 3 and version_info.minor >= 8):
		from backend.logging import LOGGER

		LOGGER.critical(
			'The minimum python version required is python3.8 ' + 
			'(currently ' + str(version_info.major) + '.' + str(version_info.minor) + '.' + str(version_info.micro) + ').'
		)
		return False
	return True


# An IANA timezone name, like "Europe/Amsterdam", "UTC" or "Etc/GMT-8".
# Checked before handing it to `gettz()`, which also accepts file paths.
timezone_name_regex = compile(r'[A-Za-z][A-Za-z0-9_+\-]*(/[A-Za-z0-9_+\-]+)*')


def current_time() -> float:
	"""The current time as a UTC epoch timestamp (seconds since 1970-01-01
	00:00 UTC), independent of the timezone of the server.

	Returns:
		float: The timestamp.
	"""
	return datetime.now(UTC).timestamp()


def is_valid_timezone(name: Any) -> bool:
	"""Check if a value is a known IANA timezone name.

	Args:
		name (Any): The value to check.

	Returns:
		bool: Whether it's a known timezone name.
	"""
	return (
		isinstance(name, str)
		and timezone_name_regex.fullmatch(name) is not None
		and gettz(name) is not None
	)


def get_timezone(name: Union[str, None]) -> tzinfo:
	"""Get the timezone with the given IANA name.

	Args:
		name (Union[str, None]): The name of the timezone. `None` (or an
		unknown name) gives the local timezone of the server.

	Returns:
		tzinfo: The timezone.
	"""
	if name and is_valid_timezone(name):
		return gettz(name)
	return tzlocal()


def search_filter(query: str, result: dict) -> bool:
	"""Filter library results based on a query.

	Args:
		query (str): The query to filter with.
		result (dict): The library result to check.

	Returns:
		bool: Whether or not the result passes the filter.
	"""
	query = query.lower()
	return (
		query in result["title"].lower()
		or query in result["text"].lower()
	)


def when_not_none(value: Union[T, None], to_run: Callable[[T], U]) -> Union[U, None]:
	"""Run `to_run` with argument `value` iff `value is not None`. Else return
	`None`.

	Args:
		value (Union[T, None]): The value to check.
		to_run (Callable[[T], U]): The function to run.

	Returns:
		Union[U, None]: Either the return value of `to_run`, or `None`.
	"""
	if value is None:
		return None
	else:
		return to_run(value)


class Singleton(type):
	_instances = {}
	def __call__(cls, *args, **kwargs):
		c = str(cls)
		if c not in cls._instances:
			cls._instances[c] = super().__call__(*args, **kwargs)

		return cls._instances[c]


class BaseEnum(Enum):
	def __eq__(self, other) -> bool:
		return self.value == other


class TimelessSortingMethod(BaseEnum):
	TITLE = (lambda r: (r['title'], r['text'], r['color']), False)
	TITLE_REVERSED = (lambda r: (r['title'], r['text'], r['color']), True)
	DATE_ADDED = (lambda r: r['id'], False)
	DATE_ADDED_REVERSED = (lambda r: r['id'], True)


class SortingMethod(BaseEnum):
	TIME = (lambda r: (r['time'], r['title'], r['text'], r['color']), False)
	TIME_REVERSED = (lambda r: (r['time'], r['title'], r['text'], r['color']), True)
	TITLE = (lambda r: (r['title'], r['time'], r['text'], r['color']), False)
	TITLE_REVERSED = (lambda r: (r['title'], r['time'], r['text'], r['color']), True)
	DATE_ADDED = (lambda r: r['id'], False)
	DATE_ADDED_REVERSED = (lambda r: r['id'], True)


class RepeatQuantity(BaseEnum):
	YEARS = "years"
	MONTHS = "months"
	WEEKS = "weeks"
	DAYS = "days"
	HOURS = "hours"
	MINUTES = "minutes"

class RestartVars(BaseEnum):
	DB_IMPORT = "db_import"
	HOST_CHANGE = "host_change"

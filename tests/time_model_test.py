#-*- coding: utf-8 -*-

"""
Tests for MIND's time model (see `docs/other_docs/codebase_atlas.md`,
section 7, and BUG-18):

- Times are real UTC epoch timestamps, whatever the timezone of the server.
- Repeats in days, weeks, months and years, and weekday repeats, keep their
  time of day in the reminder's timezone (or the server's, if it has none),
  also across daylight saving time changes.
- Repeats in minutes and hours count elapsed time.
- Database version 10 -> 11 converts the old, offset-shifted times.
"""

import os
import sqlite3
import time
import unittest
from contextlib import contextmanager
from datetime import datetime
from unittest import mock

from dateutil.tz import gettz

from _harness import RECORDER, MindTestCase, future

from backend.db import DBConnection, get_db, setup_db
from backend.helpers import RepeatQuantity, current_time
from backend.reminders import _find_next_time
from backend.settings import set_setting

DAYS = RepeatQuantity.DAYS
WEEKS = RepeatQuantity.WEEKS
MONTHS = RepeatQuantity.MONTHS
HOURS = RepeatQuantity.HOURS
MINUTES = RepeatQuantity.MINUTES

AMSTERDAM = 'Europe/Amsterdam' # CET (UTC+1), CEST (UTC+2) in summer
TOKYO = 'Asia/Tokyo' # UTC+9, no daylight saving time
NEW_YORK = 'America/New_York'


def ts(tz_name: str, *args) -> int:
	"""UTC epoch of a wall-clock time in a timezone (first one if ambiguous)."""
	return int(datetime(*args, tzinfo=gettz(tz_name)).timestamp())


def wall(tz_name: str, timestamp: float) -> datetime:
	"""The naive wall-clock time of a timestamp in a timezone."""
	return datetime.fromtimestamp(timestamp, gettz(tz_name)).replace(tzinfo=None)


def next_at(now: float, original: int, quantity=None, interval=None, weekdays=None, timezone=None) -> int:
	"""Run `_find_next_time` with "now" frozen at the UTC epoch `now`."""
	with mock.patch('backend.reminders.current_time', lambda: now):
		return _find_next_time(original, quantity, interval, weekdays, timezone)


@contextmanager
def server_timezone(name: str):
	"""Run with the process (server) in another timezone."""
	if not hasattr(time, 'tzset'):
		raise unittest.SkipTest('Needs time.tzset()')
	original = os.environ.get('TZ')
	os.environ['TZ'] = name
	time.tzset()
	try:
		yield
	finally:
		if original is None:
			os.environ.pop('TZ', None)
		else:
			os.environ['TZ'] = original
		time.tzset()


class Test_ServerTimezoneIndependence(MindTestCase):
	def test_current_time_is_utc_everywhere(self):
		for name in ('UTC', TOKYO, NEW_YORK, AMSTERDAM):
			with self.subTest(server=name), server_timezone(name):
				self.assertAlmostEqual(current_time(), time.time(), delta=1)

	def test_timer_waits_the_real_time(self):
		# BUG-18: with the server in UTC+9, MIND used to arm the timer 9 hours
		# off for a reminder sent as a real UTC timestamp.
		key = self.user_key('alice')
		service = self.add_service(key)
		for name in (TOKYO, NEW_YORK):
			with self.subTest(server=name), server_timezone(name):
				target = int(time.time()) + 3600
				self.handler.stop_handling()
				self.handler.thread = None
				self.handler.time = None
				self.add_reminder(key, [service], time=target)
				self.assertAlmostEqual(self.handler.thread.interval, 3600, delta=5)
				self.handler.stop_handling()
				self.sql("DELETE FROM reminders;")

	def test_reminder_fires_on_time_with_server_in_tokyo(self):
		with server_timezone(TOKYO):
			key = self.user_key('alice')
			service = self.add_service(key)
			target = int(time.time()) + 2
			self.add_reminder(key, [service], title='On time', time=target)
			deadline = time.monotonic() + 6
			while time.monotonic() < deadline and not RECORDER.sent:
				time.sleep(0.05)
			self.assertEqual(RECORDER.titles(), ['On time'])
			self.assertGreaterEqual(time.time(), target - 0.5)

	def test_past_check_uses_real_time(self):
		# A time one hour in the past is rejected, whatever the server's
		# timezone (it used to be accepted on servers behind UTC).
		key = self.user_key('alice')
		service = self.add_service(key)
		with server_timezone(NEW_YORK):
			self.assertApiError(
				self.api('POST', '/reminders', key, json={
					'title': 'Too late', 'time': time.time() - 3600,
					'notification_services': [service]
				}),
				'InvalidTime', 400
			)


class Test_CalendarRepeatsKeepTimeOfDay(unittest.TestCase):
	def test_daily_across_spring_forward(self):
		# The BUG-18 scenario: daily at 09:00 in Amsterdam, created in winter
		original = ts(AMSTERDAM, 2027, 1, 10, 9, 0)
		now = ts(AMSTERDAM, 2027, 7, 1, 12, 0)
		result = next_at(now, original, DAYS, 1, timezone=AMSTERDAM)
		self.assertEqual(wall(AMSTERDAM, result), datetime(2027, 7, 2, 9, 0))

	def test_daily_across_fall_back(self):
		original = ts(AMSTERDAM, 2027, 7, 1, 9, 0)
		now = ts(AMSTERDAM, 2027, 12, 1, 12, 0)
		result = next_at(now, original, DAYS, 1, timezone=AMSTERDAM)
		self.assertEqual(wall(AMSTERDAM, result), datetime(2027, 12, 2, 9, 0))

	def test_weekly_and_monthly_across_dst(self):
		original = ts(AMSTERDAM, 2027, 1, 4, 18, 30) # A Monday
		now = ts(AMSTERDAM, 2027, 6, 1, 0, 0)
		weekly = next_at(now, original, WEEKS, 1, timezone=AMSTERDAM)
		self.assertEqual(wall(AMSTERDAM, weekly), datetime(2027, 6, 7, 18, 30))
		monthly = next_at(now, original, MONTHS, 1, timezone=AMSTERDAM)
		self.assertEqual(wall(AMSTERDAM, monthly), datetime(2027, 6, 4, 18, 30))

	def test_timezone_is_independent_of_the_server(self):
		original = ts(AMSTERDAM, 2027, 1, 10, 9, 0)
		now = ts(AMSTERDAM, 2027, 7, 1, 12, 0)
		for server in ('UTC', TOKYO, NEW_YORK):
			with self.subTest(server=server), server_timezone(server):
				result = next_at(now, original, DAYS, 1, timezone=AMSTERDAM)
				self.assertEqual(result, ts(AMSTERDAM, 2027, 7, 2, 9, 0))

	def test_server_timezone_is_the_default(self):
		original = ts(AMSTERDAM, 2027, 1, 10, 9, 0)
		now = ts(AMSTERDAM, 2027, 7, 1, 12, 0)
		with server_timezone(AMSTERDAM):
			result = next_at(now, original, DAYS, 1)
		self.assertEqual(result, ts(AMSTERDAM, 2027, 7, 2, 9, 0))

	def test_wrong_timezone_shifts_by_the_dst_difference(self):
		# Calculated in UTC, the 09:00 Amsterdam reminder becomes 10:00 in
		# summer: the reason the timezone matters.
		original = ts(AMSTERDAM, 2027, 1, 10, 9, 0)
		now = ts(AMSTERDAM, 2027, 7, 1, 12, 0)
		result = next_at(now, original, DAYS, 1, timezone='UTC')
		self.assertEqual(wall(AMSTERDAM, result), datetime(2027, 7, 2, 10, 0))

	def test_nonexistent_time_moves_forward(self):
		# 02:30 doesn't exist in Amsterdam on 2027-03-28 (02:00 -> 03:00)
		original = ts(AMSTERDAM, 2027, 3, 26, 2, 30)
		walls = []
		now = original
		for _ in range(4):
			now = next_at(now, original, DAYS, 1, timezone=AMSTERDAM)
			walls.append(wall(AMSTERDAM, now))
		self.assertEqual(walls, [
			datetime(2027, 3, 27, 2, 30),
			datetime(2027, 3, 28, 3, 30),
			datetime(2027, 3, 29, 2, 30),
			datetime(2027, 3, 30, 2, 30),
		])

	def test_ambiguous_time_uses_the_first(self):
		# 02:30 happens twice in Amsterdam on 2027-10-31 (03:00 -> 02:00)
		original = ts(AMSTERDAM, 2027, 10, 30, 2, 30)
		result = next_at(original, original, DAYS, 1, timezone=AMSTERDAM)
		self.assertEqual(result, int(datetime(2027, 10, 31, 0, 30, tzinfo=gettz('UTC')).timestamp()))
		self.assertEqual(wall(AMSTERDAM, result), datetime(2027, 10, 31, 2, 30))

	def test_months_end_in_a_timezone(self):
		original = ts(NEW_YORK, 2027, 1, 31, 23, 0) # Feb 1 04:00 UTC
		now = ts(NEW_YORK, 2027, 3, 1, 0, 0)
		result = next_at(now, original, MONTHS, 1, timezone=NEW_YORK)
		self.assertEqual(wall(NEW_YORK, result), datetime(2027, 3, 31, 23, 0))


class Test_ElapsedTimeRepeats(unittest.TestCase):
	def test_hourly_across_spring_forward(self):
		original = ts(AMSTERDAM, 2027, 3, 28, 0, 0)
		results = []
		now = original
		for _ in range(4):
			now = next_at(now, original, HOURS, 1, timezone=AMSTERDAM)
			results.append(now)
		self.assertEqual([b - a for a, b in zip(results, results[1:])], [3600] * 3)
		self.assertEqual(
			[wall(AMSTERDAM, r).hour for r in results],
			[1, 3, 4, 5] # 02:00 doesn't exist that night
		)

	def test_minutes_ignore_the_timezone(self):
		original = ts(TOKYO, 2027, 1, 1, 0, 0)
		now = original + 1000
		for timezone in (None, TOKYO, NEW_YORK):
			with self.subTest(timezone=timezone):
				self.assertEqual(
					next_at(now, original, MINUTES, 15, timezone=timezone),
					original + 1800
				)


class Test_WeekdaysInTimezone(unittest.TestCase):
	def test_weekday_is_taken_in_the_timezone(self):
		# Monday 00:30 in Tokyo is still Sunday in UTC
		original = ts(TOKYO, 2027, 1, 4, 0, 30)
		now = original - 60
		self.assertEqual(
			next_at(now, original, weekdays=[0], timezone=TOKYO),
			original
		)
		# Read in UTC, it's a Sunday: the next Monday is a day later
		self.assertEqual(
			next_at(now, original, weekdays=[0], timezone='UTC'),
			original + 86400
		)

	def test_weekdays_keep_time_of_day_across_dst(self):
		original = ts(AMSTERDAM, 2027, 3, 22, 7, 0) # A Monday, CET
		now = ts(AMSTERDAM, 2027, 3, 29, 6, 0) # The next Monday, CEST
		result = next_at(now, original, weekdays=[0, 3], timezone=AMSTERDAM)
		self.assertEqual(wall(AMSTERDAM, result), datetime(2027, 3, 29, 7, 0))


class Test_TimezoneApi(MindTestCase):
	def setUp(self):
		super().setUp()
		self.key = self.user_key('alice')
		self.service = self.add_service(self.key)

	def post(self, **fields):
		data = {'title': 'T', 'time': future(), 'notification_services': [self.service]}
		data.update(fields)
		return self.api('POST', '/reminders', self.key, json=data)

	def test_timezone_is_stored_and_returned(self):
		code, body = self.post(timezone=AMSTERDAM, repeat_quantity='days', repeat_interval=1)
		self.assertEqual(code, 201)
		self.assertEqual(body['result']['timezone'], AMSTERDAM)
		self.assertEqual(self.api('GET', '/reminders', self.key)[1]['result'][0]['timezone'], AMSTERDAM)

	def test_timezone_defaults_to_none(self):
		self.assertIsNone(self.post()[1]['result']['timezone'])

	def test_invalid_timezones(self):
		for bad in ('Mars/Olympus', '', '/etc/localtime', '../UTC', 'Europe/../UTC', 5, ['UTC']):
			with self.subTest(timezone=bad):
				self.assertApiError(self.post(timezone=bad), 'InvalidKeyValue', 400)
		self.assertEqual(self.api('GET', '/reminders', self.key)[1]['result'], [])

	def test_edit_keeps_or_changes_timezone(self):
		self.post(timezone=AMSTERDAM)
		code, body = self.api('PUT', '/reminders/1', self.key, json={'title': 'Renamed'})
		self.assertEqual(body['result']['timezone'], AMSTERDAM)
		code, body = self.api('PUT', '/reminders/1', self.key, json={'timezone': TOKYO})
		self.assertEqual(body['result']['timezone'], TOKYO)

	def test_scheduler_uses_the_timezone(self):
		# Daily at 09:00 Amsterdam, created in winter. After it fires in
		# summer, the next occurrence is 09:00 Amsterdam again.
		from _harness import FakeTimer, MindClock
		clock = MindClock(ts(AMSTERDAM, 2027, 1, 10, 8, 0))
		self._patch('backend.reminders.current_time', clock.now)
		self._patch('backend.reminders.Timer', FakeTimer)
		self.handler.thread = None
		self.handler.time = None
		self.post(time=ts(AMSTERDAM, 2027, 1, 10, 9, 0), repeat_quantity='days',
			repeat_interval=1, timezone=AMSTERDAM)

		# Jump to the summer and let the stale timer fire
		clock.ts = ts(AMSTERDAM, 2027, 7, 1, 12, 0)
		self.handler.thread.fire()
		stored = self.api('GET', '/reminders/1', self.key)[1]['result']['time']
		self.assertEqual(wall(AMSTERDAM, stored), datetime(2027, 7, 2, 9, 0))


class Test_MigrationV10(MindTestCase):
	"""Database version 10 stored `real UTC epoch - server UTC offset`."""

	def make_v10_reminders(self, rows):
		with self.ctx():
			cursor = get_db()
			cursor.execute(
				"INSERT INTO notification_services(user_id, title, url) VALUES (1, 's', 'json://x');"
			)
			for time_, original in rows:
				cursor.execute(
					"INSERT INTO reminders(user_id, title, time, original_time) VALUES (1, 't', ?, ?);",
					(time_, original)
				)
			set_setting('database_version', 10)
		# Make it a real version 10 schema, without the timezone column
		con = sqlite3.connect(DBConnection.file)
		con.execute("ALTER TABLE reminders DROP COLUMN timezone;")
		con.commit()
		con.close()

	def migrate(self):
		with self.ctx():
			setup_db()

	def test_converts_with_the_server_offset(self):
		with server_timezone(TOKYO):
			old = 1893456000 # As stored by version 10 in UTC+9
			self.make_v10_reminders([(old, old - 86400), (old + 60, None)])
			self.migrate()
			self.assertEqual(
				self.sql("SELECT time, original_time, timezone FROM reminders ORDER BY id;"),
				[(old + 9 * 3600, old - 86400 + 9 * 3600, None), (old + 60 + 9 * 3600, None, None)]
			)

	def test_converts_with_the_offset_of_that_date(self):
		with server_timezone(AMSTERDAM):
			winter = int(datetime(2030, 1, 15, 8, 0).timestamp()) # Local naive
			summer = int(datetime(2030, 7, 15, 8, 0).timestamp())
			self.make_v10_reminders([(winter, None), (summer, None)])
			self.migrate()
			self.assertEqual(
				[r[0] for r in self.sql("SELECT time FROM reminders ORDER BY id;")],
				[winter + 3600, summer + 7200]
			)

	def test_reminders_keep_firing_at_the_same_moment(self):
		# Version 10 fired when `utcnow().timestamp() == time`, i.e. at the
		# real UTC epoch `time + offset`. After the migration, the stored
		# time is exactly that epoch.
		with server_timezone(NEW_YORK):
			stored = int(datetime(2030, 3, 1, 9, 0).timestamp()) # Local naive
			self.make_v10_reminders([(stored, None)])
			fires_at_v10 = stored + datetime.fromtimestamp(stored).astimezone().utcoffset().total_seconds()
			self.migrate()
			self.assertEqual(self.sql("SELECT time FROM reminders;")[0][0], fires_at_v10)

	def test_schema_and_version_after_migration(self):
		self.make_v10_reminders([])
		self.migrate()
		columns = {r[1] for r in self.sql("PRAGMA table_info(reminders);")}
		self.assertIn('timezone', columns)
		self.assertEqual(
			self.sql("SELECT value FROM config WHERE key = 'database_version';"),
			[(11,)]
		)


if __name__ == '__main__':
	unittest.main()

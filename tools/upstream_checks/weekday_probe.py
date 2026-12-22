"""Probe upstream MIND's find_next_time. Usage: python -I weekday_probe.py <repo>"""
import sys
sys.path.insert(0, sys.argv[1])
from datetime import datetime, timezone
from unittest import mock

import backend.base.helpers as h
from backend.base.definitions import RepeatQuantity

def at(now_utc):
	class Fake(datetime):
		@classmethod
		def now(cls, tz=None):
			return now_utc if tz else now_utc.replace(tzinfo=None)
	return mock.patch.object(h, 'datetime', Fake)

def ts(*a):
	return int(datetime(*a, tzinfo=timezone.utc).timestamp())

def show(t):
	return datetime.fromtimestamp(t, timezone.utc).strftime('%a %Y-%m-%d %H:%M:%S UTC')

MON_9 = ts(2027, 1, 4, 9, 0)   # 2027-01-04 is a Monday

print('U-1  Every Monday 09:00, just fired (now = Mon 09:00:00):')
with at(datetime(2027, 1, 4, 9, 0, 0, tzinfo=timezone.utc)):
	print('     next =', show(h.find_next_time(MON_9, None, None, [0], None)))
print('U-1  Same, 5 minutes later (now = Mon 09:05):')
with at(datetime(2027, 1, 4, 9, 5, 0, tzinfo=timezone.utc)):
	print('     next =', show(h.find_next_time(MON_9, None, None, [0], None)))
print('ok   Every Monday and Wednesday 09:00, just fired on Monday:')
with at(datetime(2027, 1, 4, 9, 0, 0, tzinfo=timezone.utc)):
	print('     next =', show(h.find_next_time(MON_9, None, None, [0, 2], None)))
print('U-2  Every Monday 09:00 starting Mon 1 Feb 2027, created Mon 4 Jan 08:00:')
with at(datetime(2027, 1, 4, 8, 0, 0, tzinfo=timezone.utc)):
	print('     next =', show(h.find_next_time(ts(2027, 2, 1, 9, 0), None, None, [0], None)))
print('U-3  "Monday 07:00" for a user in Tokyo (UTC+9) is stored as Sun 22:00 UTC; weekdays=[0]:')
with at(datetime(2027, 1, 3, 12, 0, 0, tzinfo=timezone.utc)):
	nxt = h.find_next_time(ts(2027, 1, 3, 22, 0), None, None, [0], None)
	local = datetime.fromtimestamp(nxt + 9 * 3600, timezone.utc).strftime('%a %H:%M')
	print('     next =', show(nxt), '= in Tokyo:', local)
print('BUG-05 (fixed?) Monthly from Jan 31 09:00, now = Apr 1:')
with at(datetime(2027, 4, 1, 0, 0, 0, tzinfo=timezone.utc)):
	print('     next =', show(h.find_next_time(ts(2027, 1, 31, 9, 0), RepeatQuantity('months'), 1, None, None)))

"""Compare upstream's weekday calculation with a plain day-by-day search.

Usage: python -I weekday_oracle.py <repo> [number of random cases]

For random moments, times and sets of weekdays, the right answer is the first
selected weekday at the reminder's time of day that is still in the future."""
import random, sys
sys.path.insert(0, sys.argv[1])
from collections import Counter
from datetime import datetime, timedelta, timezone
from unittest import mock

import backend.base.helpers as h

CASES = int(sys.argv[2]) if len(sys.argv) > 2 else 60000
rng = random.Random(20261222)
state = {}

class Clock(datetime):
	@classmethod
	def now(cls, tz=None):
		return state['now']

def expected(now, original, days):
	"The first selected weekday at the original time of day, after now (+1 s, like the original code)."
	now += timedelta(seconds=1)
	for n in range(9):
		t = (now + timedelta(days=n)).replace(hour=original.hour, minute=original.minute, second=original.second)
		if t.weekday() in days and t > now:
			return t

total, wrong, past = Counter(), Counter(), 0
base = datetime(2027, 1, 1, tzinfo=timezone.utc)
with mock.patch.object(h, 'datetime', Clock):
	for _ in range(CASES):
		original = base + timedelta(minutes=rng.randrange(60 * 24 * 400))
		days = sorted(rng.sample(range(7), rng.randint(1, 7)))
		# half of the time: at the very moment a reminder goes off
		now = base + timedelta(seconds=rng.randrange(86400 * 400))
		if rng.random() < 0.5:
			now = now.replace(hour=original.hour, minute=original.minute, second=0)
		state['now'] = now
		got = datetime.fromtimestamp(h.find_next_time(int(original.timestamp()), None, None, list(days), None), timezone.utc)
		only_today = days == [now.weekday()] and (now + timedelta(seconds=1)).time() >= original.time()
		kind = 'one weekday: today, time has passed' if only_today else 'everything else'
		total[kind] += 1
		if got != expected(now, original, days):
			wrong[kind] += 1
			past += got <= now
for kind in total:
	print(f'  {kind}: {wrong[kind]} wrong of {total[kind]}')
print(f'  wrong answers that are not in the future: {past} of {sum(wrong.values())}')
sys.exit(bool(wrong))

"""Compare the next date that MIND calculates with a simple count, for random reminders in several time zones.

Usage: python -I date_oracle.py <MIND folder> [cases per time zone and kind of reminder] [time zones]
The expected date: the first one that fits, not before the set date, in the future, in the server's local time."""
import os, random, sys, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.abspath(sys.argv[1]))
import backend.base.helpers as helpers
from backend.base.definitions import RepeatQuantity
from dateutil.relativedelta import relativedelta

class Frozen(datetime):
	moment = 0
	@classmethod
	def now(cls, tz=None): return cls.fromtimestamp(cls.moment, tz)
helpers.datetime = Frozen

ZONES = sys.argv[3:] or ('UTC', 'Europe/Amsterdam', 'America/New_York', 'America/St_Johns', 'Asia/Tokyo', 'Asia/Kolkata', 'Australia/Lord_Howe')
KINDS = os.environ.get('KINDS', 'weekdays days weeks months years hours minutes cron').split()
CASES = int(sys.argv[2]) if sys.argv[2:] else 250
rnd = random.Random(7)

def changes(zone):
	"Moments in 2027 and 2028 when the clocks change."
	at = [datetime(2027, 1, 1, tzinfo=timezone.utc) + timedelta(hours=h) for h in range(0, 24 * 730)]
	return [int(b.timestamp()) for a, b in zip(at, at[1:]) if a.astimezone(zone).utcoffset() != b.astimezone(zone).utcoffset()]

def special(local):
	"This wall clock time doesn't exist or comes twice, because the clocks change."
	back = datetime.fromtimestamp(local.timestamp(), timezone.utc).astimezone(local.tzinfo)
	return back.replace(tzinfo=None) != local.replace(tzinfo=None) or local.utcoffset() != local.replace(fold=1).utcoffset()

wrong, past, total, example = {k: 0 for k in KINDS}, {k: 0 for k in KINDS}, {k: 0 for k in KINDS}, {}
for name in ZONES:
	os.environ['TZ'] = name; time.tzset()
	zone = ZoneInfo(name); moments = changes(zone)
	for kind in KINDS:
		for _ in range(CASES):
			near = moments and rnd.random() < 0.5
			now = rnd.choice(moments) + rnd.randrange(-3 * 86400, 3 * 86400) if near else int(datetime(2027, 1, 1, tzinfo=timezone.utc).timestamp()) + rnd.randrange(700 * 86400)
			short = kind in ('hours', 'minutes')
			original = now + (rnd.randrange(-2 * 86400, 86400) if short else rnd.randrange(-300 * 86400, 60 * 86400))
			original -= original % 60
			if rnd.random() < 0.3: now = now - now % 86400 + original % 86400  # exactly at the set time
			days = sorted(rnd.sample(range(7), rnd.randrange(1, 4))); step = rnd.randrange(1, 4) if not short else rnd.choice((1, 5, 15, 45))
			start, limit = datetime.fromtimestamp(original, zone), now + 1
			args = [original, None, None, None, None]
			if kind == 'weekdays':
				args[3] = list(days); want = start
				while want.weekday() not in days or want.timestamp() <= limit: want += timedelta(days=1)
			elif kind == 'cron':
				hour, minute, day = rnd.randrange(24), rnd.randrange(60), rnd.choice((None, rnd.randrange(7)))
				args[4] = f'{minute} {hour} * * {"*" if day is None else (day + 1) % 7}'
				want = datetime.fromtimestamp(now, zone).replace(hour=hour, minute=minute, second=0, fold=0)
				while want.timestamp() <= limit or (day is not None and want.weekday() != day): want = (want + timedelta(days=1)).replace(fold=0)
			else:
				args[1:3] = RepeatQuantity(kind), step; n, want = 0, start
				while want.timestamp() <= limit:
					n += 1
					want = datetime.fromtimestamp(original + n * step * (3600 if kind == 'hours' else 60), zone) if short else start + relativedelta(**{kind: n * step})
			Frozen.moment = now
			got = helpers.find_next_time(*args)
			total[kind] += 1
			if got <= now: past[kind] += 1
			if got != int(want.timestamp()) and not (not short and got > now and special(want)):
				wrong[kind] += 1
				example.setdefault((kind, 'past' if got <= now else 'wrong'), f'{name}, now {datetime.fromtimestamp(now, zone):%a %d %b %Y %H:%M}, set {start:%a %d %b %Y %H:%M}, {args[1:]}: got {datetime.fromtimestamp(got, zone):%a %d %b %Y %H:%M}, expected {want:%a %d %b %Y %H:%M}')
print(f'{sum(total.values())} random reminders, wrong: {sum(wrong.values())}, not in the future: {sum(past.values())}')
for k in KINDS: print(f'  {k}: {wrong[k]} of {total[k]} wrong, {past[k]} not in the future')
for (kind, what), text in example.items(): print(f'  example ({kind}, {what}): {text}')

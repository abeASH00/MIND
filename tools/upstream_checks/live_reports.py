"""The checks behind the bug reports for the original MIND, on the real app.

Usage: python3 live_reports.py <MIND folder, web page built> <python with its requirements> <work dir> <port> <check>
Checks: utc_weekday, start_date, spring, autumn, bad_import, db_folder, input_checks, import_save (about half a minute each),
import_undo (two minutes) and night (6 minutes)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live import *
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

SOURCE, PYTHON, WORK, PORT, CHECK = *(os.path.abspath(a) for a in sys.argv[1:4]), int(sys.argv[4]), sys.argv[5]
mind = lambda name='mind', port=PORT, **options: Mind(SOURCE, PYTHON, f'{WORK}/{name}', port, **options)

def show(good, text):
	print(('  ok       ' if good else '  PROBLEM  ') + text, flush=True)

def next_day(tz, weekday, hour, minute=0, at_least=1):
	"The next local date with this weekday, at least so many days ahead."
	day = datetime.now(ZoneInfo(tz)) + timedelta(days=at_least)
	while day.weekday() != weekday: day += timedelta(days=1)
	return day.replace(hour=hour, minute=minute, second=0, microsecond=0)

def browser_check(run):
	from playwright.sync_api import sync_playwright
	with sync_playwright() as p:
		b = p.chromium.launch(); run(b); b.close()

def shown_date(text):
	return datetime.strptime(text.replace('\u202f', ' ').split(' (')[0], '%m/%d/%Y, %I:%M:%S %p')

def utc_weekday():
	"U-3 (and cron): weekdays and cron schedules use UTC, not local time."
	def run(b):
		for n, (tz, day, name, hour) in enumerate((('America/New_York', 4, 'Friday', 20), ('Asia/Tokyo', 0, 'Monday', 7), ('Europe/Amsterdam', 0, 'Monday', 9))):
			with mind(f'mind{n}', tz=tz) as m:
				m.account('tester'); page = m.page(b); m.web_login(page, 'tester')
				when = next_day(tz, day, hour)
				text = web_add(page, 'weekly', 'At Week Days', when, days=[day])
				got = shown_date(text)
				show((got.weekday(), got.hour) == (day, hour), f'{tz}: each {name} at {hour}:00, picked {when:%a %d %b %H:%M}. The page shows "{text}", which is a {got:%A}')
				text = web_add(page, 'cron', 'Custom Cron Schedule', cron='0 9 * * *'); got = shown_date(text)
				show(got.hour == 9, f'{tz}: cron "0 9 * * *". The page shows "{text}"')
				if n == 0: page.screenshot(path=f'{WORK}/utc_weekday.png')
				noon = next_day(tz, day, 12); text = web_add(page, 'at noon', 'At Week Days', noon, days=[day])
				show(f'each {name[:3]})' in text, f'{tz}: each {name} at 12:00. Name of the day on the page: "{text}"')
	browser_check(run)

def start_date():
	"U-2: the date picked for a weekday reminder doesn't decide when it starts."
	def run(b):
		with mind(tz='Europe/Amsterdam') as m:
			m.account('tester'); page = m.page(b); m.web_login(page, 'tester')
			for title, day, pick, days in (('Mondays', 0, 0, [0]), ('Mon and Thu', 0, 0, [0, 3]), ('picked a Tuesday', 1, 1, [0, 3])):
				when = next_day('Europe/Amsterdam', pick, 9, at_least=30)
				text = web_add(page, title, 'At Week Days', when, days=days); got = shown_date(text)
				want = when.replace(tzinfo=None)
				while want.weekday() not in days: want += timedelta(days=1)
				show(got == want, f'{title}: picked {when:%a %d %b %Y %H:%M}, expected {want:%a %d %b %Y}. The page shows "{text}"')
	browser_check(run)

AMS = ZoneInfo('Europe/Amsterdam')
ams = lambda month, day, hour, minute=0, second=0: datetime(2027, month, day, hour, minute, second, tzinfo=AMS)
short = lambda t: f'{t.astimezone(AMS):%a %d %b %H:%M}'

def reminders(m, key):
	return {r['title']: short(datetime.fromtimestamp(r['time'], timezone.utc)) for r in m.call('GET', '/reminders', key)[1]}

def add_reminders(m, *items):
	key, sid = m.account('tester')
	for title, when, repeat in items:
		assert m.call('POST', '/reminders', key, {'title': title, 'time': when.timestamp(), 'notification_services': [sid], **repeat})[0] == 201
	return key

def clock_change(season, saturday, sunday, once, weekly, wrong, once_window, once_expected):
	daily, single, later = 'daily 9:00', f'once on {once:%d %b} 9:00', f'weekly from {weekly:%d %b} 9:00'
	def run(name, port, start, seconds, prepare=None):
		"Run MIND from this moment for so many seconds: (messages it sent, dates of its reminders)"
		with mind(name, port, tz='Europe/Amsterdam', clock=start) as m:
			key = prepare(m) if prepare else m.login('tester')
			while m.now() < start + timedelta(seconds=seconds): time.sleep(0.2)
			return [f'{title}: {at.astimezone(AMS):%a %d %b %H:%M:%S}' for at, title in m.received], reminders(m, key)
	sent, dates = run('mind', PORT, saturday - timedelta(seconds=9), 11, lambda m: add_reminders(m, (daily, saturday, {'repeat_quantity': 'days', 'repeat_interval': 1}),
		(single, once, {}), (later, weekly, {'repeat_quantity': 'weeks', 'repeat_interval': 1})))
	print(f'  {season}. The day before the clocks change, sent: {sent}')
	run('mind', PORT, sunday.replace(hour=4), 2)  # MIND looks for a change at start-up and at 3:05
	sent, dates = run('mind', PORT, sunday - timedelta(seconds=9), 11)
	show(sent == [f'{daily}: {short(sunday)}:00'], f'the day of the change around 9:00, sent: {sent}')
	show(dates[daily] == short(sunday + timedelta(days=1)), f'"{daily}" comes next at {dates[daily]}')
	show(dates[single] == short(once), f'"{single}" is now set to {dates[single]}')
	show(dates[later] == short(weekly), f'"{later}" is now set to {dates[later]}')
	shutil.copytree(f'{WORK}/mind', f'{WORK}/later')
	import sqlite3
	c = sqlite3.connect(f'{WORK}/later/db/MIND.db'); c.execute('UPDATE notification_services SET url = ?', (f'json://127.0.0.1:{PORT + 3}/',)); c.commit(); c.close()
	with ThreadPoolExecutor() as pool:
		a = pool.submit(run, 'mind', PORT, wrong - timedelta(seconds=9), 11); b = pool.submit(run, 'later', PORT + 2, once_window - timedelta(seconds=9), 11)
		sent = [s for s in a.result()[0] if daily in s]; show(not sent, f'{short(wrong)}, sent: {sent}')
		sent = [s for s in b.result()[0] if single in s]; show(sent == once_expected, f'{short(once_window)}, sent: {sent}')
	print('  log:', next((l.split('] ')[-1] for l in Mind(SOURCE, PYTHON, f'{WORK}/mind', PORT).log().splitlines() if 'timezone/DST change' in l), 'no change noticed'))

def spring():
	"U-4 and U-5: the clocks go forward (Amsterdam, 28 March 2027)."
	clock_change('Spring', ams(3, 27, 9), ams(3, 28, 9), ams(7, 1, 9), ams(4, 5, 9), wrong=ams(3, 28, 10), once_window=ams(7, 1, 8), once_expected=[])

def autumn():
	"U-4 and U-5: the clocks go back (Amsterdam, 31 October 2027)."
	clock_change('Autumn', ams(10, 30, 9), ams(10, 31, 9), ams(12, 1, 9), ams(11, 8, 9), wrong=ams(11, 1, 8), once_window=ams(12, 1, 9), once_expected=['once on 01 Dec 9:00: Wed 01 Dec 09:00:00'])

def night():
	"U-5: the same in spring without a restart (takes 6 minutes: MIND looks for a change at 3:05)."
	with mind(tz='Europe/Amsterdam', clock=ams(3, 28, 1, 59, 45)) as m:
		key = add_reminders(m, ('daily 9:00', ams(3, 28, 9), {'repeat_quantity': 'days', 'repeat_interval': 1}), ('once on 01 Jul 9:00', ams(7, 1, 9), {}))
		print('  before:', short(m.now()), reminders(m, key))
		while m.now() < ams(3, 28, 3, 5, 6): time.sleep(1)
		dates = reminders(m, key); print('  after:', short(m.now()), dates)
		show(dates['once on 01 Jul 9:00'] == 'Thu 01 Jul 09:00', f'"once on 01 Jul 9:00" is now set to {dates["once on 01 Jul 9:00"]}')

def bad_import():
	"BUG-08: uploading a file that isn't a database."
	import sqlite3
	os.makedirs(f'{WORK}/files', exist_ok=True)
	with open(f'{WORK}/files/notes.db', 'w') as f: f.write('This is a text file, not a database.\n' * 40)
	c = sqlite3.connect(f'{WORK}/files/other_app.db'); c.execute('CREATE TABLE IF NOT EXISTS x(a)'); c.commit(); c.close()
	def run(b):
		with mind() as m:
			for file, what in (('other_app.db', 'database of another app'), ('notes.db', 'text file named .db')):
				page = m.page(b); answers = []
				m.web_login(page, 'admin', 'admin')
				page.on('response', lambda r: answers.append(r.status) if '/api/admin/database' in r.url and r.request.method == 'POST' else None)
				page.click('#open-upload-db'); page.set_input_files('#database-file', f'{WORK}/files/{file}'); page.click('#submit-upload-db')
				page.wait_for_timeout(3000)
				spinning = page.locator('#submit-upload-db.spinning').count() == 1
				message = page.locator('#upload-db-dialog .error-input-container').count() == 1
				left = os.path.exists(f'{m.home}/db/MIND_upload.db')
				page.screenshot(path=f'{WORK}/{file}.png')
				show(answers == [400] and message and not spinning and not left, f'{what}: HTTP {answers}, message "Invalid database file" shown: {message}, button still loading: {spinning}, upload left in the db folder: {left}')
				if left: os.remove(f'{m.home}/db/MIND_upload.db')
				page.context.close()
			lines = [l for l in m.log().splitlines() if 'DatabaseError' in l]
			print('  log:', lines[-1] if lines else 'no DatabaseError')
	browser_check(run)

def db_folder():
	"U-6: MIND with its own database folder (-d)."
	def files(folder): return sorted(f for f in os.listdir(folder) if f.endswith('.db')) if os.path.isdir(folder) else 'no such folder'
	def look(name, port, make_db_folder):
		out, home, own = [], f'{WORK}/{name}', f'{WORK}/{name}-database'
		copy_program(SOURCE, home)
		if make_db_folder: os.makedirs(f'{home}/db', exist_ok=True)
		with mind(name, port, args=['-d', own]) as m:
			time.sleep(1.5); admin = m.login('admin', 'admin')
			setting = m.call('GET', '/admin/settings', admin)[1]['db_backup_folder']
			out.append((setting == own, f'backup folder in the settings: {setting.replace(WORK, "...")} (the database is in {own.replace(WORK, "...")})'))
			ours, theirs = files(own), files(f'{home}/db')
			out.append((len(ours) == 2, f'after the first automatic backup: {own.replace(WORK, "...")}: {ours} | {home.replace(WORK, "...")}/db: {theirs}'))
			out.append((m.call('GET', '/admin/database/backups', admin)[0] == 200, f'list of backups: HTTP {m.call("GET", "/admin/database/backups", admin)[0]}'))
			for folder in (own, f'{home}/db'):  # a download in the same minute as the backup would get the same file name
				if os.path.isdir(folder):
					for f in os.listdir(folder):
						if f.startswith('MIND_'): os.remove(f'{folder}/{f}')
			req = urllib.request.Request(f'http://127.0.0.1:{port}/api/admin/database?api_key={admin}')
			try:
				with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r: status, data = r.status, r.read()
			except urllib.error.HTTPError as e: status, data = e.code, b''
			out.append((status == 200, f'"Download current database": HTTP {status}'))
			import sqlite3
			db = f'{WORK}/{name}-valid.db'
			src = sqlite3.connect(f'{own}/MIND.db'); dst = sqlite3.connect(db); src.backup(dst); dst.close(); src.close()
			raw = open(db, 'rb').read(); mark = b'----mind'
			body = b'--' + mark + b'\r\nContent-Disposition: form-data; name="file"; filename="backup.db"\r\n\r\n' + raw + b'\r\n--' + mark + b'--\r\n'
			req = urllib.request.Request(f'http://127.0.0.1:{port}/api/admin/database?copy_hosting_settings=true&api_key={admin}', data=body, method='POST', headers={'Content-Type': 'multipart/form-data; boundary=' + mark.decode()})
			try:
				with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r: status = r.status
			except urllib.error.HTTPError as e: status = e.code
			out.append((status == 200, f'uploading a good MIND database: HTTP {status}'))
			errors = sorted({l.strip().replace(WORK, '...') for l in m.log().splitlines() if 'FileNotFoundError' in l})
		return out, errors
	with ThreadPoolExecutor() as pool:
		a = pool.submit(look, 'new', PORT, False); b = pool.submit(look, 'used', PORT + 2, True)
		for label, job in (('Fresh install, the program folder has no "db" folder:', a), ('The program folder has an empty "db" folder:', b)):
			out, errors = job.result(); print(' ', label)
			for good, text in out: show(good, text)
			for e in errors: print('  log:', e)

def difference(before, after, new=None):
	"""What is different between two results of Mind.tables(). Reminders with the title `new` may be added.
	The one that is sent every minute isn't compared, because its time keeps changing."""
	if isinstance(after, str): return after
	added, out = {r[0] for r in after['reminders'] if new in r}, []
	for table in before:
		old, now = ([r for r in rows[table] if 'every minute' not in r] for rows in (before, after))
		more = [r for r in now if r not in old and not (table in ('reminders', 'reminder_services') and r[0] in added)]
		less = [r for r in old if r not in now]
		if more or less: out.append(f'{table}: {len(more)} rows too many, {len(less)} missing')
	return ', '.join(out)

def import_undo():
	"BUG-16: nobody logs in after an import, so MIND undoes it after a minute."
	def many():
		"The same with more reminders, through the API."
		with mind('many', PORT + 2) as m:
			key, sid = m.account('tester'); admin = m.login('admin', 'admin')
			add = lambda title, **more: m.call('POST', '/reminders', key, {'title': title, 'time': int(time.time()) + 10 ** 7, 'notification_services': [sid], 'text': 'some text ' * 15, **more})
			add('every minute', time=int(time.time()) // 60 * 60 + 60, repeat_quantity='minutes', repeat_interval=1)
			for n in range(20): add(f'old {n}')
			time.sleep(1); backup = m.download(admin)
			other, sid = m.account('other'); key = other
			for n in range(40): add(f'new {n}')
			before = m.tables()
			m.upload(admin, backup); m.restarted(); time.sleep(1)
			m.call('POST', '/auth/login', body={'username': 'admin', 'password': 'wrong'})
			back = m.restarted(75); after = m.tables()
			return back, difference(before, after), [l for l in m.log().replace('\x1b[0m', '').splitlines() if l.startswith('sqlite3.')][-1:]
	def run(b):
		while not 1 <= time.time() % 60 <= 20: time.sleep(0.2)  # the reminder has to be sent after the wrong password
		with ThreadPoolExecutor() as pool, mind() as m:
			job = pool.submit(many)
			m.account('tester'); user = m.page(b); m.web_login(user, 'tester')
			web_add(user, 'every minute', 'At Interval', datetime.now(timezone.utc) + timedelta(minutes=1), interval=(1, 'Minute(s)'))
			admin = m.page(b); m.web_login(admin, 'admin', 'admin')
			m.remove_backups()
			with admin.expect_download() as d: admin.click('#download-db')
			d.value.save_as(f'{WORK}/downloaded.db')
			web_add(user, 'new reminder', 'Run Once', datetime.now(timezone.utc) + timedelta(days=30))
			before = m.tables()
			admin.click('#open-upload-db'); admin.set_input_files('#database-file', f'{WORK}/downloaded.db'); admin.click('#submit-upload-db')
			show(m.restarted(), 'the import: MIND restarts with the imported database'); time.sleep(1)
			page = m.page(b); page.fill('#login-username', 'admin'); page.fill('#login-password', 'wrong'); page.click('#login-form button[type=submit]')
			page.wait_for_selector('.error-input-container #login-password'); print(f'  one login with a wrong password, at {m.now():%H:%M:%S}'); m.received.clear()
			back = m.restarted(75); print('  sent after that:', [f'{t} at {at:%H:%M:%S}' for at, t in m.received]); after = m.tables(); what = difference(before, after)
			show(back, 'after the undo, MIND starts again'); show(not what, f'the original database is back: {what or "no difference"}')
			if back:
				page = m.page(b); m.web_login(page, 'tester'); page.wait_for_timeout(500)
				titles = [e.inner_text() for e in page.locator('#reminder-tab .entry h2').all()]; page.screenshot(path=f'{WORK}/after_undo.png')
				show('new reminder' in titles, f'reminders on the page: {titles}')
			back, what, log = job.result(); print('  The same with 20 old and 40 new reminders:')
			show(back, 'after the undo, MIND starts again'); show(not what, f'the original database is back: {what or "no difference"}')
			for l in log: print('  log:', l)
	browser_check(run)

def import_save():
	"BUG-16: others save a reminder in the second between an import and the restart."
	def one(name, port, people, pause, label):
		with mind(name, port) as m:
			keys = [m.account(f'user{n}') for n in range(people)]; admin = m.login('admin', 'admin')
			add = lambda n, title: m.call('POST', '/reminders', keys[n][0], {'title': title, 'time': int(time.time()) + 10 ** 7, 'notification_services': [keys[n][1]], 'text': 'some text ' * 15})[0]
			for n in range(20): add(n % people, f'old {n}')
			time.sleep(1); backup = m.download(admin); want = m.tables(backup)
			for n in range(30): add(n % people, f'new {n}')
			stop = threading.Event()
			def use(n):
				while True:
					try: add(n, 'saved'); m.call('GET', '/reminders', keys[n][0])
					except OSError: return
					if not pause or stop.wait(pause): return
			m.upload(admin, backup)
			with ThreadPoolExecutor() as pool:
				for n in range(people): pool.submit(use, n)
				back = m.restarted(8); stop.set()
			what = difference(want, m.tables(), new='saved')
			return back and not what, f'{label}: MIND starts again: {back}. The imported database compared with the backup: {what or "the same"}'
	with ThreadPoolExecutor() as pool:
		for job in (pool.submit(one, 'one', PORT, 1, 0, 'one save'), pool.submit(one, 'busy', PORT + 2, 4, 0.05, 'four people who keep using MIND')): show(*job.result())

def input_checks():
	"BUG-10 and BUG-13: values that the API should refuse."
	with mind() as m:
		key, sid = m.account('tester')
		now = int(time.time())
		body = lambda **more: json.dumps({'title': 'test', 'time': now + 9999, 'notification_services': [sid], **more}).encode()
		status, result = m.call('POST', '/reminders', key, raw=body(color='#abcdef'))
		show(status == 201, f'color "#abcdef": HTTP {status}')
		for label, more in (('color "#abcdef and more text"', {'color': '#abcdef and more text'}), ('color "text #abcdef"', {'color': 'text #abcdef'}), ('color "#abcdef12"', {'color': '#abcdef12'}),
				('time NaN', {'time': float('nan')}), ('time Infinity', {'time': float('inf')}), ('time 1e20', {'time': 10 ** 20}),
				('daily, time in milliseconds', {'time': now * 1000, 'repeat_quantity': 'days', 'repeat_interval': 1}), ('once, time in milliseconds', {'time': now * 1000})):
			status, result = m.call('POST', '/reminders', key, raw=body(**more))
			show(status == 400, f'{label}: HTTP {status} ' + (f'saved with color {result["color"]!r}, time {result["time"]}' if status == 201 else str(result)))
		m.call('POST', '/reminders', key, {'title': 'normal reminder', 'time': int(time.time()) + 3, 'notification_services': [sid]})
		time.sleep(5)
		show([t for _, t in m.received] == ['normal reminder'], f'a normal reminder after all these, sent: {[t for _, t in m.received]}')
		for l in sorted({l.strip().replace('\x1b[0m', '') for l in m.log().splitlines() if l.startswith(('ValueError', 'OverflowError'))}): print('  log:', l)

print(f'{CHECK}: {globals()[CHECK].__doc__}'); globals()[CHECK]()

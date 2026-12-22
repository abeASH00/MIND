"""Start the original MIND for a check: own copy of the program folder, own port, optional time zone and clock."""
import json, os, shutil, signal, sqlite3, subprocess, tempfile, threading, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

# Python loads sitecustomize.py from PYTHONPATH at startup: it moves the server's clock
CLOCK = '''import datetime as _dt, os, time as _t
_shift, _real, _local = float(os.environ.get('CLOCK_SHIFT', 0)), _t.time, _t.localtime
class datetime(_dt.datetime):
	@classmethod
	def now(cls, tz=None):
		return cls.fromtimestamp(_real() + _shift, tz)
_dt.datetime = datetime
_t.time = lambda: _real() + _shift
class _Localtime:  # not a function, because logging keeps it as a class attribute
	def __call__(self, secs=None):
		return _local(_real() + _shift if secs is None else secs)
_t.localtime = _Localtime()
'''

def copy_program(source, home):
	"Copy the program, without its database folder and what only developers need."
	shutil.copytree(source, home, ignore=lambda folder, names: ['db', '.git', 'node_modules'] if folder == source else [])

class Mind:
	"""The original MIND as a running server, with a receiver on the next port that keeps the messages it sends.

	Use it with `with`. `clock` is the moment at which the server's clock starts."""
	def __init__(self, source, python, home, port, tz='UTC', clock=None, args=()):
		self.home, self.port, self.tz, self.python, self.args = home, port, tz, python, list(args)
		self.shift = clock.timestamp() - time.time() if clock else 0
		self.received = []
		if not os.path.isdir(home):
			copy_program(source, home)

	def __enter__(self):
		me = self
		class Receiver(BaseHTTPRequestHandler):
			def do_POST(self):
				title = json.loads(self.rfile.read(int(self.headers['Content-Length']))).get('title', '')
				if not title.startswith('MIND: '):  # the test message for a new service
					me.received.append((me.now(), title))
				self.send_response(200); self.end_headers()
			def log_message(self, *a): pass
		self.receiver = HTTPServer(('127.0.0.1', self.port + 1), Receiver)
		threading.Thread(target=self.receiver.serve_forever, daemon=True).start()
		env = dict(os.environ, NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost', TZ=self.tz, PYTHONDONTWRITEBYTECODE='1')
		if self.shift:
			os.makedirs(f'{self.home}-clock', exist_ok=True)
			with open(f'{self.home}-clock/sitecustomize.py', 'w') as f: f.write(CLOCK)
			env.update(PYTHONPATH=f'{self.home}-clock', CLOCK_SHIFT=str(self.shift))
		os.makedirs(f'{self.home}-logs', exist_ok=True)
		self.out = open(f'{self.home}-out.txt', 'a')
		self.proc = subprocess.Popen([self.python, f'{self.home}/MIND.py', '-l', f'{self.home}-logs', '-o', '127.0.0.1', '-p', str(self.port), *self.args],
			env=env, start_new_session=True, stdout=self.out, stderr=subprocess.STDOUT)
		for _ in range(80):
			try:
				if self.call('GET', '/settings')[0] == 200: return self
			except OSError: time.sleep(0.25)
		raise RuntimeError('MIND did not start:\n' + open(f'{self.home}-out.txt').read()[-1500:])

	def __exit__(self, *exc):
		if self.proc.poll() is None:
			os.killpg(self.proc.pid, signal.SIGTERM)
			try: self.proc.wait(timeout=15)
			except subprocess.TimeoutExpired: os.killpg(self.proc.pid, signal.SIGKILL)
		self.receiver.shutdown(); self.receiver.server_close(); self.out.close()

	def now(self):
		return datetime.fromtimestamp(time.time() + self.shift, timezone.utc)

	def call(self, method, path, key=None, body=None, raw=None):
		"(HTTP status, result or error name)"
		data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
		req = urllib.request.Request(f'http://127.0.0.1:{self.port}/api{path}' + (('&' if '?' in path else '?') + f'api_key={key}' if key else ''),
			method=method, data=data, headers={'Content-Type': 'application/json'} if data is not None else {})
		try:
			with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=15) as r:
				text = r.read(); return r.status, json.loads(text or b'{}').get('result')
		except urllib.error.HTTPError as e:
			text = e.read().decode(errors='replace')
			try: return e.code, json.loads(text).get('error')
			except ValueError: return e.code, 'no JSON answer'

	def login(self, name, password='pw'):
		return self.call('POST', '/auth/login', body={'username': name, 'password': password})[1]['api_key']

	def account(self, name):
		"New account with one notification service: (login key, service id)"
		self.call('POST', '/user/add', body={'username': name, 'password': 'pw'})
		key = self.login(name)
		return key, self.call('POST', '/notificationservices', key, {'title': 'test receiver', 'url': f'json://127.0.0.1:{self.port + 1}/'})[1]['id']

	def log(self):
		return ''.join(open(f'{self.home}-logs/{f}').read() for f in sorted(os.listdir(f'{self.home}-logs'), reverse=True)) + open(f'{self.home}-out.txt').read()

	# --- databases
	def _database(self, key, data=None):
		mark = 'mind-test-file'
		body = data and f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="backup.db"\r\n\r\n'.encode() + data + f'\r\n--{mark}--\r\n'.encode()
		req = urllib.request.Request(f'http://127.0.0.1:{self.port}/api/admin/database?copy_hosting_settings=true&api_key={key}', data=body,
			headers={'Content-Type': f'multipart/form-data; boundary={mark}'} if body else {})
		with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=15) as r: return r.read()

	def remove_backups(self):
		"A download in the same minute as an automatic backup fails, because both have the same file name."
		for f in os.listdir(f'{self.home}/db'):
			if f.startswith('MIND_2'): os.remove(f'{self.home}/db/{f}')

	def download(self, admin):
		"The current database, like the download button."
		self.remove_backups(); return self._database(admin)

	def upload(self, admin, data):
		"Import this database and keep the hosting settings."
		self._database(admin, data)

	def restarted(self, seconds=15):
		"Wait until the server has stopped and answers again. False if it doesn't."
		end, down = time.time() + seconds, False
		while time.time() < end:
			try:
				self.call('GET', '/settings')
				if down: return True
			except OSError: down = True
			time.sleep(0.05)
		return False

	def tables(self, data=None):
		"What SQLite reads from MIND's database and its WAL file (or from this file content), on a copy: {table: rows}, or the error"
		with tempfile.TemporaryDirectory() as tmp:
			if data: open(f'{tmp}/x.db', 'wb').write(data)
			else:
				for end in ('', '-wal'):
					if os.path.exists(f'{self.home}/db/MIND.db{end}'): shutil.copy(f'{self.home}/db/MIND.db{end}', f'{tmp}/x.db{end}')
			c = sqlite3.connect(f'{tmp}/x.db')
			try: return {t: c.execute(f'SELECT * FROM {t}').fetchall() for t in ('users', 'notification_services', 'reminders', 'reminder_services', 'templates', 'static_reminders')}
			except sqlite3.DatabaseError as e: return str(e)
			finally: c.close()

	# --- in the browser
	def page(self, browser, tz=None, **options):
		page = browser.new_context(timezone_id=tz or self.tz, viewport={'width': 1100, 'height': 760}, **options).new_page()
		page.goto(f'http://127.0.0.1:{self.port}/')
		return page

	def web_login(self, page, name, password='pw'):
		page.fill('#login-username', name); page.fill('#login-password', password)
		page.click('#login-form button[type=submit]')
		wait_path(page, '/admin' if name == 'admin' else '/reminders')

def wait_path(page, path):
	"Wait until the page is at this path and has settled. Patient with quick double redirects."
	end = time.time() + 20
	while time.time() < end:
		if page.url.split('?')[0].endswith(path):
			try: page.wait_for_load_state('networkidle', timeout=5000); return
			except Exception: pass
		page.wait_for_timeout(100)
	raise RuntimeError(f'still at {page.url}, expected {path}')

def web_add(page, title, repetition, when=None, days=(), cron=None, interval=None):
	"Fill in the 'Add a reminder' window and save. Returns the date that the page shows."
	page.click('#add-reminder')
	page.select_option('#repetition-selection', label=repetition)
	if when: page.fill('#time-input', when.strftime('%Y-%m-%dT%H:%M'))
	for day in days: page.locator('#weekday-container input').nth(day).check()
	if cron: page.fill('#cron-schedule', cron)
	if interval: page.fill('#repeat-interval', str(interval[0])); page.select_option('#repeat-quantity', label=interval[1])
	if page.locator('#ns-container').get_attribute('open') is None: page.click('#ns-container summary')
	page.select_option('#ns-selection', label='test receiver')
	page.fill('#title-input', title)
	page.click('#submit-editor')
	page.wait_for_selector('#editor-dialog', state='hidden')
	return page.locator(f'#reminder-tab .entry:has-text("{title}") p').inner_text()

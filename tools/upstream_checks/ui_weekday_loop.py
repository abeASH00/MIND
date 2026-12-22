"""Create a one-weekday reminder in upstream MIND's own web page, as a user
would, and count how often it is sent.

Usage: python -I ui_weekday_loop.py <MIND folder with the web page built> <python with its requirements> <work dir> [port]

Needs Playwright (Python) with Chromium. Everything runs on 127.0.0.1."""
import json, os, shutil, signal, subprocess, sys, threading, time, urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from playwright.sync_api import sync_playwright

MIND, PYTHON, WORK = (os.path.abspath(a) for a in sys.argv[1:4])
PORT = int(sys.argv[4]) if len(sys.argv) > 4 else 8095
SITE, CATCHER_PORT = f'http://127.0.0.1:{PORT}', PORT + 1
WATCH = 10  # seconds
received = Counter()

class Catcher(BaseHTTPRequestHandler):
	def do_POST(self):
		body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
		title = json.loads(body).get('title', '?')
		if not title.startswith('MIND: '):  # the test message for a new service
			received[title] += 1
		self.send_response(200); self.end_headers()
	def log_message(self, *a):
		pass

catcher = HTTPServer(('127.0.0.1', CATCHER_PORT), Catcher)
threading.Thread(target=catcher.serve_forever, daemon=True).start()

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(method, path, key=None, body=None):
	req = urllib.request.Request(f'{SITE}/api{path}' + (f'?api_key={key}' if key else ''), method=method,
		data=json.dumps(body).encode() if body is not None else None,
		headers={'Content-Type': 'application/json'} if body is not None else {})
	with opener.open(req, timeout=10) as r:
		return json.loads(r.read() or b'{}').get('result')

def say(text):
	print(f'[{datetime.now(timezone.utc):%H:%M:%S}] {text}', flush=True)

env = dict(os.environ, NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost', TZ='UTC')
for d in ('db', 'logs'):
	os.makedirs(f'{WORK}/{d}', exist_ok=True)
proc = subprocess.Popen([PYTHON, f'{MIND}/MIND.py', '-d', f'{WORK}/db', '-l', f'{WORK}/logs',
	'-o', '127.0.0.1', '-p', str(PORT)], env=env, start_new_session=True,
	stdout=open(f'{WORK}/mind.out', 'w'), stderr=subprocess.STDOUT)
try:
	for _ in range(60):
		try:
			call('GET', '/settings'); break
		except Exception:
			time.sleep(0.5)
	admin = call('POST', '/auth/login', body={'username': 'admin', 'password': 'admin'})['api_key']
	call('PUT', '/admin/settings', admin, {'log_level': 10})  # DEBUG, as the bug form asks
	say(f'about: {call("GET", "/about")}')
	call('POST', '/user/add', body={'username': 'tester', 'password': 'pw'})
	key = call('POST', '/auth/login', body={'username': 'tester', 'password': 'pw'})['api_key']
	call('POST', '/notificationservices', key, {'title': 'test receiver', 'url': f'json://127.0.0.1:{CATCHER_PORT}/'})

	with sync_playwright() as p:
		browser = p.chromium.launch()
		page = browser.new_page(timezone_id='UTC', viewport={'width': 1100, 'height': 760})
		page.goto(SITE)
		page.fill('#login-username', 'tester'); page.fill('#login-password', 'pw')
		page.click('#login-form button[type=submit]')
		page.wait_for_url('**/reminders')

		def add(title, when, repetition, tick=None, interval=None):
			"Fill in the 'Add reminder' window and click Save."
			page.click('#add-reminder')
			page.select_option('#repetition-selection', label=repetition)
			page.fill('#time-input', when.strftime('%Y-%m-%dT%H:%M'))
			if tick is not None:
				page.locator('#weekday-container input').nth(tick).check()
			if interval is not None:
				page.fill('#repeat-interval', str(interval[0]))
				page.select_option('#repeat-quantity', label=interval[1])
			if page.locator('#ns-container').get_attribute('open') is None:
				page.click('#ns-container summary')
			page.select_option('#ns-selection', label='test receiver')
			page.fill('#title-input', title)
			page.screenshot(path=f'{WORK}/form - {title}.png')
			page.click('#submit-editor')
			page.wait_for_selector('#editor-dialog', state='hidden')
			page.wait_for_selector(f'#reminder-tab .entry:has-text("{title}")')

		def shown(title):
			return page.locator(f'#reminder-tab .entry:has-text("{title}") p').inner_text()

		def times():
			return {r['title']: datetime.fromtimestamp(r['time'], timezone.utc).strftime('%a %Y-%m-%d %H:%M') for r in call('GET', '/reminders', key)}

		# 1. Two weekly reminders that are due at the same minute, made in two ways
		due = (datetime.now(timezone.utc) + timedelta(seconds=85)).replace(second=0, microsecond=0)
		add('At Week Days', due, 'At Week Days', tick=due.weekday())
		add('At Interval', due, 'At Interval', interval=(1, 'Week(s)'))
		say(f'saved, both due {due:%a %H:%M} UTC; the page shows: "{shown("At Week Days")}" and "{shown("At Interval")}"')
		time.sleep(max(0, (due - datetime.now(timezone.utc)).total_seconds()) + 0.5)
		shutil.copy(f'{WORK}/logs/MIND.log', f'{WORK}/first moments.log')  # before the log rotates
		time.sleep(max(0, (due - datetime.now(timezone.utc)).total_seconds() + WATCH))
		say(f'messages received {WATCH} s after they were due: {dict(received)}')
		say(f'next times now: {times()}')
		page.reload(); page.wait_for_selector('#reminder-tab .entry:has-text("At Week Days")')
		page.screenshot(path=f'{WORK}/library - after.png')

		# 2. Can the user stop it in the page?
		page.click('#reminder-tab .entry:has-text("At Week Days")')
		page.wait_for_selector('#editor-dialog', state='visible')
		page.wait_for_function("document.querySelector('#title-input').value === 'At Week Days'")
		page.locator('#enabled-toggle').uncheck()
		page.click('#submit-editor')
		page.wait_for_selector('#editor-dialog', state='hidden')
		time.sleep(2); before = received['At Week Days']; time.sleep(5)
		say(f'after switching it off in the page: {received["At Week Days"] - before} new messages in 5 s')

		# 3. A new reminder for this weekday NEXT week, at a time that is already past today
		now = datetime.now(timezone.utc)
		first = (now + timedelta(days=7)).replace(hour=max(now.hour - 1, 0), minute=0)
		add('Starts next week', first, 'At Week Days', tick=first.weekday())
		time.sleep(5)
		say(f'new reminder with first date {first:%a %Y-%m-%d %H:%M} (next week): {received["Starts next week"]} messages in its first 5 s')
		say(f'next times now: {times()}')
		browser.close()
finally:
	os.killpg(proc.pid, signal.SIGTERM)
	try:
		proc.wait(timeout=15)
	except subprocess.TimeoutExpired:
		os.killpg(proc.pid, signal.SIGKILL)
	catcher.shutdown()
	say('MIND stopped')

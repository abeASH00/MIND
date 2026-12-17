"""Run upstream MIND for real and count how often a weekly reminder is sent.
Usage: python -I live_weekday_loop.py <upstream MIND.py> <work dir>"""
import json, os, signal, subprocess, sys, threading, time, urllib.request
from collections import Counter
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

MIND_PY, WORK = sys.argv[1], sys.argv[2]
API, CATCHER_PORT = 'http://127.0.0.1:8090/api', 8091
received = Counter()

class Catcher(BaseHTTPRequestHandler):
	def do_POST(self):
		body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
		try:
			received[json.loads(body).get('title', '?')] += 1
		except Exception:
			received['?'] += 1
		self.send_response(200); self.end_headers()
	def log_message(self, *a):
		pass

catcher = HTTPServer(('127.0.0.1', CATCHER_PORT), Catcher)
threading.Thread(target=catcher.serve_forever, daemon=True).start()

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(method, path, key=None, body=None):
	url = API + path + (f'?api_key={key}' if key else '')
	req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
		headers={'Content-Type': 'application/json'} if body is not None else {})
	try:
		with opener.open(req, timeout=10) as r:
			return r.status, json.loads(r.read())
	except urllib.error.HTTPError as e:
		return e.code, json.loads(e.read() or b'{}')

env = dict(os.environ, NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost')
os.makedirs(f'{WORK}/db', exist_ok=True); os.makedirs(f'{WORK}/logs', exist_ok=True)
proc = subprocess.Popen([sys.executable, MIND_PY, '-d', f'{WORK}/db', '-l', f'{WORK}/logs',
	'-o', '127.0.0.1', '-p', '8090'], env=env, start_new_session=True,
	stdout=open(f'{WORK}/mind.out', 'w'), stderr=subprocess.STDOUT)
try:
	for _ in range(60):
		try:
			if call('GET', '/settings')[0] == 200: break
		except Exception:
			time.sleep(0.5)
	print('MIND started:', call('GET', '/about')[1].get('result', {}).get('version'))
	print('register:', call('POST', '/user/add', body={'username': 'probe', 'password': 'pw'})[0])
	status, body = call('POST', '/auth/login', body={'username': 'probe', 'password': 'pw'})
	key = body['result']['api_key']
	status, body = call('POST', '/notificationservices', key, {'title': 'catcher', 'url': f'json://127.0.0.1:{CATCHER_PORT}/'})
	service = body['result']['id']
	today = datetime.now(timezone.utc).weekday()
	due = int(time.time()) + 4
	for title, days in (('one weekday', [today]), ('two weekdays', sorted({today, (today + 2) % 7}))):
		s, b = call('POST', '/reminders', key, {'title': title, 'time': due,
			'notification_services': [service], 'weekdays': days})
		print(f'add "{title}" {days}: {s}')
	time.sleep(4 + 15)
	print('notifications received in the 15 s after they were due:', dict(received))
	for r in call('GET', '/reminders', key)[1]['result']:
		print(f'  "{r["title"]}" next time:', datetime.fromtimestamp(r['time'], timezone.utc).strftime('%a %Y-%m-%d %H:%M:%S UTC'))
finally:
	os.killpg(proc.pid, signal.SIGTERM)
	try:
		proc.wait(timeout=15)
	except subprocess.TimeoutExpired:
		os.killpg(proc.pid, signal.SIGKILL)
	catcher.shutdown()
	print('MIND stopped')

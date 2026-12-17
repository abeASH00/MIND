"""Run upstream MIND for real to confirm BUG-10/13/14 and U-4/U-5.
Usage: python -I live_checks.py <upstream repo> <work dir>"""
import glob, json, os, signal, sqlite3, subprocess, sys, threading, time, urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

REPO, WORK = sys.argv[1], sys.argv[2]
API = 'http://127.0.0.1:8092/api'

class Catcher(BaseHTTPRequestHandler):
	def do_POST(self):
		self.rfile.read(int(self.headers.get('Content-Length', 0)))
		self.send_response(200); self.end_headers()
	def log_message(self, *a):
		pass
catcher = HTTPServer(('127.0.0.1', 8093), Catcher)
threading.Thread(target=catcher.serve_forever, daemon=True).start()

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(method, path, key=None, body=None, raw=None, ctype='application/json', query=''):
	url = API + path + '?' + '&'.join(x for x in (f'api_key={key}' if key else '', query) if x)
	data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
	req = urllib.request.Request(url, method=method, data=data, headers={'Content-Type': ctype} if data else {})
	try:
		with opener.open(req, timeout=10) as r:
			return r.status, json.loads(r.read() or b'{}')
	except urllib.error.HTTPError as e:
		try:
			return e.code, json.loads(e.read() or b'{}')
		except Exception:
			return e.code, {}

def start(tz):
	env = dict(os.environ, TZ=tz, NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost')
	p = subprocess.Popen([sys.executable, f'{REPO}/MIND.py', '-d', f'{WORK}/db', '-l', f'{WORK}/logs',
		'-o', '127.0.0.1', '-p', '8092'], env=env, start_new_session=True,
		stdout=open(f'{WORK}/mind-{tz.replace("/", "_")}.out', 'w'), stderr=subprocess.STDOUT)
	for _ in range(60):
		try:
			if call('GET', '/settings')[0] == 200:
				return p
		except Exception:
			time.sleep(0.5)
	raise RuntimeError('MIND did not start')

def stop(p):
	os.killpg(p.pid, signal.SIGTERM)
	try:
		p.wait(timeout=15)
	except subprocess.TimeoutExpired:
		os.killpg(p.pid, signal.SIGKILL)

def utc(*a):
	return int(datetime(*a, tzinfo=timezone.utc).timestamp())
def show(t):
	return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
def rows():
	db = glob.glob(f'{WORK}/db/*.db')[0]
	con = sqlite3.connect(db)
	r = con.execute("SELECT title, time, original_time FROM reminders WHERE title LIKE 'U-%' ORDER BY id;").fetchall()
	con.close()
	return r

os.makedirs(f'{WORK}/db', exist_ok=True); os.makedirs(f'{WORK}/logs', exist_ok=True)

print('=== Run 1: server clock at UTC+1 (winter in Amsterdam)')
p = start('Etc/GMT-1')
try:
	call('POST', '/user/add', body={'username': 'probe', 'password': 'pw'})
	key = call('POST', '/auth/login', body={'username': 'probe', 'password': 'pw'})[1]['result']['api_key']
	sid = call('POST', '/notificationservices', key, {'title': 'c', 'url': 'json://127.0.0.1:8093/'})[1]['result']['id']

	s, b = call('POST', '/reminders', key, {'title': 'color', 'time': utc(2030, 1, 1), 'notification_services': [sid], 'color': '#abcdef;background:url(x)'})
	print(f'BUG-10 color "#abcdef;background:url(x)": HTTP {s} -> stored color: {b.get("result", {}).get("color")!r}')

	s, b = call('POST', '/reminders', key, raw=('{"title": "nan", "time": NaN, "notification_services": [%d]}' % sid).encode())
	print(f'BUG-13 time NaN: HTTP {s} {b.get("error")!r}')

	call('POST', '/user/add', body={'username': 'probe2', 'password': 'pw'})
	k1 = call('POST', '/auth/login', body={'username': 'probe2', 'password': 'pw'})[1]['result']['api_key']
	k2 = call('POST', '/auth/login', body={'username': 'probe2', 'password': 'pw'})[1]['result']['api_key']
	print(f'BUG-14 delete account with session 1: HTTP {call("DELETE", "/user", k1)[0]};',
		f'session 2 status afterwards: HTTP {call("GET", "/auth/status", k2)[0]}')

	call('POST', '/reminders', key, {'title': 'U-5 one-off', 'time': utc(2027, 7, 1, 7, 0), 'notification_services': [sid]})
	call('POST', '/reminders', key, {'title': 'U-4 daily', 'time': utc(2027, 1, 10, 8, 0), 'notification_services': [sid], 'repeat_quantity': 'days', 'repeat_interval': 1})
	before = rows()
	for t, tm, orig in before:
		print(f'  {t}: time {show(tm)}' + (f', original_time {show(orig)}' if orig else ''))
finally:
	stop(p)

print('=== Run 2: server clock at UTC+2 (as after daylight saving time starts)')
p = start('Etc/GMT-2')
try:
	time.sleep(1)
	after = rows()
	for (t, tm, orig), (_, tm0, orig0) in zip(after, before):
		print(f'  {t}: time {show(tm)} (moved {tm - tm0:+d} s)' + (f', original_time {show(orig)} (moved {orig - orig0:+d} s)' if orig else ''))
finally:
	stop(p)
catcher.shutdown()

sys.path.insert(0, REPO)
from unittest import mock
import backend.base.helpers as h
from backend.base.definitions import RepeatQuantity
daily = [r for r in after if r[0] == 'U-4 daily'][0]
class Fake(datetime):
	@classmethod
	def now(cls, tz=None):
		v = datetime.fromtimestamp(daily[1] + 1, timezone.utc)
		return v if tz else v.replace(tzinfo=None)
with mock.patch.object(h, 'datetime', Fake):
	nxt = h.find_next_time(daily[2], RepeatQuantity('days'), 1, None, None)
print(f'U-4 after the shifted daily reminder fires, its next time is {show(nxt)}',
	f'= {datetime.fromtimestamp(nxt + 7200, timezone.utc).strftime("%H:%M")} at UTC+2 (it was 09:00)')

"""Does the loop end when the day ends? The server's clock starts on Monday 23:59:46 UTC.
Usage: python -I live_midnight.py <MIND folder> <work dir> [port]"""
import json, os, signal, subprocess, sys, threading, time, urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
MIND, WORK, PORT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 8097
# Python loads sitecustomize.py from PYTHONPATH at startup: it moves the server's clock
CLOCK = '''"Shift the clock of the test server by CLOCK_SHIFT seconds."
import datetime as _dt, os, time as _time
_shift, _real = float(os.environ.get('CLOCK_SHIFT', 0)), _time.time
class datetime(_dt.datetime):
	@classmethod
	def now(cls, tz=None):
		return cls.fromtimestamp(_real() + _shift, tz)
_dt.datetime = datetime
_time.time = lambda: _real() + _shift
'''
SHIFT = datetime(2027, 1, 4, 23, 59, 46, tzinfo=timezone.utc).timestamp() - time.time()
utc = lambda: datetime.fromtimestamp(time.time() + SHIFT, timezone.utc)
seen = Counter(); last = [None]
class Catcher(BaseHTTPRequestHandler):
	def do_POST(self):
		title = json.loads(self.rfile.read(int(self.headers['Content-Length']))).get('title')
		if title == 'weekly':
			last[0] = utc(); seen[last[0].strftime('%a %H:%M')] += 1
		self.send_response(200); self.end_headers()
	def log_message(self, *a): pass
catcher = HTTPServer(('127.0.0.1', PORT + 1), Catcher)
threading.Thread(target=catcher.serve_forever, daemon=True).start()
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(method, path, key=None, body=None):
	req = urllib.request.Request(f'http://127.0.0.1:{PORT}/api{path}' + (f'?api_key={key}' if key else ''), method=method,
		data=json.dumps(body).encode() if body is not None else None, headers={'Content-Type': 'application/json'} if body is not None else {})
	with opener.open(req, timeout=10) as r: return json.loads(r.read() or b'{}').get('result')
for d in ('db', 'logs', 'clock'): os.makedirs(f'{WORK}/{d}', exist_ok=True)
with open(f'{WORK}/clock/sitecustomize.py', 'w') as f: f.write(CLOCK)
proc = subprocess.Popen([sys.executable, f'{MIND}/MIND.py', '-d', f'{WORK}/db', '-l', f'{WORK}/logs', '-o', '127.0.0.1', '-p', str(PORT)],
	env=dict(os.environ, NO_PROXY='127.0.0.1', no_proxy='127.0.0.1', TZ='UTC', PYTHONPATH=f'{WORK}/clock', CLOCK_SHIFT=str(SHIFT)), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
try:
	for _ in range(40):
		try: call('GET', '/settings'); break
		except Exception: time.sleep(0.3)
	call('POST', '/user/add', body={'username': 'tester', 'password': 'pw'})
	key = call('POST', '/auth/login', body={'username': 'tester', 'password': 'pw'})['api_key']
	call('POST', '/notificationservices', key, {'title': 'r', 'url': f'json://127.0.0.1:{PORT + 1}/'})
	sid = call('GET', '/notificationservices', key)[0]['id']
	first = (utc() + timedelta(days=7)).replace(hour=23, minute=0, second=0, microsecond=0)
	print(f'  clock {utc():%a %d %b %H:%M:%S}: saved "each {utc():%a}", first date {first:%a %d %b %H:%M}')
	call('POST', '/reminders', key, {'title': 'weekly', 'time': int(first.timestamp()), 'notification_services': [sid], 'weekdays': [utc().weekday()]})
	midnight = (utc() + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
	time.sleep((midnight - utc()).total_seconds() + 6)
	nxt = datetime.fromtimestamp(call('GET', '/reminders', key)[0]['time'], timezone.utc)
	print(f'  clock {utc():%a %d %b %H:%M:%S}: messages per minute {dict(seen)}, last one at {last[0] and last[0].strftime("%a %H:%M:%S")}, next time {nxt:%a %d %b %H:%M}')
finally:
	os.killpg(proc.pid, signal.SIGTERM)
	try: proc.wait(timeout=10)
	except subprocess.TimeoutExpired: os.killpg(proc.pid, signal.SIGKILL)

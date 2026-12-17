"""Upload a non-database file to upstream MIND's import. Usage: python -I live_upload.py <repo> <work dir>"""
import glob, json, os, signal, subprocess, sys, time, urllib.request, uuid
REPO, WORK = sys.argv[1], sys.argv[2]
API = 'http://127.0.0.1:8094/api'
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
os.makedirs(f'{WORK}/logs', exist_ok=True)
env = dict(os.environ, NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost')
p = subprocess.Popen([sys.executable, f'{REPO}/MIND.py', '-l', f'{WORK}/logs', '-o', '127.0.0.1', '-p', '8094'],
	env=env, start_new_session=True, stdout=open(f'{WORK}/mind.out', 'w'), stderr=subprocess.STDOUT)
try:
	for _ in range(60):
		try:
			if call('GET', '/settings')[0] == 200: break
		except Exception:
			time.sleep(0.5)
	admin = call('POST', '/auth/login', body={'username': 'admin', 'password': 'admin'})[1]['result']['api_key']
	boundary = uuid.uuid4().hex
	body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="backup.db"\r\n'
		'Content-Type: application/octet-stream\r\n\r\n').encode() + b'definitely not a database ' * 300 + f'\r\n--{boundary}--\r\n'.encode()
	s, b = call('POST', '/admin/database', admin, raw=body, ctype=f'multipart/form-data; boundary={boundary}', query='copy_hosting_settings=false')
	time.sleep(1)
	print(f'BUG-08 upload a non-database file: HTTP {s} {b.get("error")!r}')
	print('files in the db folder afterwards:', sorted(os.path.basename(f) for f in glob.glob(f'{REPO}/db/*')))
	print('server still answering:', call('GET', '/settings')[0])
finally:
	os.killpg(p.pid, signal.SIGTERM)
	try:
		p.wait(timeout=15)
	except subprocess.TimeoutExpired:
		os.killpg(p.pid, signal.SIGKILL)

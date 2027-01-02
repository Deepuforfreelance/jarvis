"""Every check of the phone app: npm install, then python phone/web/test/run.py. It starts and stops its own test servers on ports 4798 and 4799. Needs Chrome."""
import concurrent.futures, os, pathlib, subprocess, sys, urllib.request
T = pathlib.Path(__file__).resolve().parent; W = T.parent; bad = []; sys.stdout.reconfigure(encoding='utf8')
def run(name, cmd, secs, must, env=None):
    try: p = subprocess.run(cmd, cwd=W, capture_output=True, text=True, encoding='utf8', timeout=secs, env=env); out = p.stdout + p.stderr; code = p.returncode
    except subprocess.TimeoutExpired as e: out, code = str(e.stdout or ''), 'took too long'
    fail = code != 0 or 'FAIL' in out or 'STOPPED' in out or must not in out
    print(('FAILED ' if fail else 'passed ') + name + (f' ({out.count("ok  ")} checks)' if 'ok  ' in out else ''))
    if fail: bad.append(name); print(out[-2500:], code)
for f in [*W.glob('*.js'), W / 'api/push.js', W.parent / 'setup.mjs']:
    if subprocess.run(['node', '--check', str(f)], capture_output=True).returncode: bad.append(f.name); print('FAILED syntax', f.name)
run('build', [sys.executable, 'build.py', 'test'], 30, 'built')
def side(port, jobs):
    """A test server of its own, and the checks that use it, one after another."""
    try: urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=2); bad.append(f'port {port} is already in use'); return
    except OSError: pass
    env = {**os.environ, 'PORT': str(port)}; srv = subprocess.Popen(['node', 'dev-server.js'], cwd=W, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf8')
    try:
        first = srv.stdout.readline().strip()
        if first != 'ready': bad.append('test server'); print('The test server did not start:', first, srv.stdout.read(1500)); return
        for name, cmd, secs, must in jobs: run(name, ['node', *cmd], secs, must, env)
    finally: srv.terminate(); srv.wait()
page = 'all Jarvis checks passed'
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    a = pool.submit(side, 4798, [('the page, 375 wide', ['test/jarvis.js', '375'], 160, page)])
    b = pool.submit(side, 4799, [('who can read what', ['test/rules.js'], 40, 'all rules hold'), ('the app', ['test/app.js'], 90, 'all Jarvis app checks passed'), ('the questions, and how much it asks', ['test/live.js'], 90, 'all live checks passed'), ('opening, sheets and fast taps', ['test/open.js', '4799'], 60, 'all opening checks passed'), ('every screen, and using it while it works', ['test/look.js', '4799', '9391', 'own', '360x640'], 120, 'errors []'), ('the steps of a picture', ['test/steps.js', '4799', '9399'], 70, 'all step checks passed'), ('memory', ['test/memory.js', '4799', '9398'], 70, 'all memory page checks passed'), ('our chats', ['test/talks.js', '4799', '9397'], 70, 'all chat checks passed'), ('the island grows smoothly', ['test/island.js', '4799', '9397'], 40, 'all island checks passed'), ('the page, 326 wide', ['test/jarvis.js', '326'], 160, page)])
    a.result(); b.result()
print('ALL PASSED' if not bad else 'FAILED: ' + ', '.join(bad)); sys.exit(1 if bad else 0)

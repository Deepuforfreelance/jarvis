"""python phone/web/build.py [test|live]   Output: dist-test (made-up address, for the checks) or dist-live (your own database, from config.json).
Only the public key belongs in config.json. phone/setup.mjs writes it."""
import base64, hashlib, json, pathlib, shutil, sys
W = pathlib.Path(__file__).resolve().parent; mode = sys.argv[1] if len(sys.argv) > 1 else 'test'; assert mode in ('test', 'live')
D = W / ('dist-' + mode); link = (D / '.vercel/project.json').read_bytes() if (D / '.vercel/project.json').exists() else None
shutil.rmtree(D, ignore_errors=True); (D / 'fonts').mkdir(parents=True); cfg = {}
if mode == 'live':
    cfg = json.loads((W / 'config.json').read_text(encoding='utf8')); k = cfg['key']; assert cfg['url'].startswith('https://') and set(cfg) == {'url', 'key'}
    role = 'anon' if k.startswith('sb_publishable_') else json.loads(base64.urlsafe_b64decode(k.split('.')[1] + '==')).get('role'); assert role == 'anon', 'That is a secret key. Use the public one.'
    if (W / 'push.json').exists(): cfg['push'] = json.loads((W / 'push.json').read_text(encoding='utf8'))['pub']; (D / 'api').mkdir(); shutil.copy2(W / 'api/push.js', D / 'api/push.js')
    if link: (D / '.vercel').mkdir(); (D / '.vercel/project.json').write_bytes(link)  # so that the next upload goes to the same place
for n in ('index.html', 'parse.js', 'size.js', 'cloud.js', 'shell.js', 'launch.js', 'jarvis-steps.js', 'jarvis-cam.js', 'jarvis-day.js', 'jarvis.js', 'style.css', 'web.css', 'icon-180.png', 'icon-512.png'): shutil.copy2(W / n, D / n)
for f in (W / 'fonts').glob('*.woff2'): shutil.copy2(f, D / 'fonts' / f.name)
(D / 'config.js').write_text('window.PHONE_CLOUD = ' + json.dumps({**cfg, 'only': 'jarvis'}) + ';\n', encoding='utf8')
(D / 'manifest.webmanifest').write_text(json.dumps({'id': '/', 'name': 'Jarvis', 'short_name': 'Jarvis', 'start_url': '/', 'scope': '/', 'display': 'standalone', 'background_color': '#070b0f', 'theme_color': '#000000', 'icons': [{'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'}, {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}, {'src': 'icon-180.png', 'sizes': '180x180', 'type': 'image/png'}]}), encoding='utf8')
db = cfg.get('url', ''); csp = f"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; worker-src 'self'; img-src 'self' data: blob: {db}; media-src 'self' blob:; connect-src 'self' data: blob: {db} {db.replace('https:', 'wss:')}; manifest-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
(D / 'vercel.json').write_text(json.dumps({'headers': [{'source': '/(.*)', 'headers': [{'key': k, 'value': v} for k, v in {'Content-Security-Policy': csp, 'X-Robots-Tag': 'noindex, nofollow', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-cache', 'Permissions-Policy': 'camera=(self), microphone=(self), geolocation=()'}.items()]}]}, indent=1), encoding='utf8')
names = ['./'] + sorted('./' + f.relative_to(D).as_posix() for f in D.rglob('*') if f.is_file() and f.name not in ('vercel.json', 'sw.js', 'index.html') and not {'api', '.vercel'} & set(f.relative_to(D).parts))
ver = hashlib.sha256(b''.join((D / ('index.html' if n == './' else n)).read_bytes() for n in names) + (W / 'sw.js').read_bytes()).hexdigest()[:12]
(D / 'sw.js').write_text((W / 'sw.js').read_text(encoding='utf8').replace('__VERSION__', ver).replace('__APP__', 'Jarvis').replace('__FILES__', json.dumps(names)), encoding='utf8', newline='\n')
print(mode, 'built', sum(f.stat().st_size for f in D.rglob('*') if f.is_file()) // 1024, 'KB')

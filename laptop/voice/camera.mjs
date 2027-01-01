// The camera or the live screen as video, for the paired phone only. Nothing is written to a file. There is no sound. How the video travels: live.js.
// node camera.mjs pair : { pub }            -> { pub, root, code }
// node camera.mjs run  : { url, key, topic, secret, profile, screen, hide } -> "on" when the phone can look; ends when its input is closed
import { webcrypto as w } from 'crypto'; import { spawn } from 'child_process'; import { createInterface } from 'readline'; import { createServer } from 'http'; import { existsSync, readFileSync } from 'fs'; import { dirname, join } from 'path'; import { fileURLToPath } from 'url'
const S = w.subtle, b64 = b => Buffer.from(b).toString('base64'), un = t => Buffer.from(t, 'base64'), input = createInterface({ input: process.stdin }), early = []
let hear = l => early.push(l); const a = JSON.parse(await new Promise(r => { input.once('line', l => { input.on('line', x => hear(x)); r(l) }) }))
if (process.argv[2] === 'pair') {
  const me = await S.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']), you = await S.importKey('raw', un(a.pub), { name: 'ECDH', namedCurve: 'P-256' }, false, []), pub = Buffer.from(await S.exportKey('raw', me.publicKey))
  const bits = await S.deriveBits({ name: 'ECDH', public: you }, me.privateKey, 256), hk = await S.importKey('raw', bits, 'HKDF', false, ['deriveBits']), both = Buffer.concat([un(a.pub), pub])
  const root = await S.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt: await S.digest('SHA-256', both), info: Buffer.from('jarvis camera') }, hk, 256)
  const n = new DataView(await S.digest('SHA-256', Buffer.concat([Buffer.from('code'), Buffer.from(root)]))).getUint32(0) % 1000000
  console.log(JSON.stringify({ pub: b64(pub), root: b64(root), code: String(n).padStart(6, '0') })); process.exit(0)
}
// A hidden Chrome of its own takes the picture (live.js) and ends with this program. It is led through a pipe, so no door is opened on this computer.
const here = dirname(fileURLToPath(import.meta.url)), chrome = ['ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'].map(v => join(process.env[v] || '', 'Google', 'Chrome', 'Application', 'chrome.exe')).find(existsSync)
const fail = why => { console.error(why); end(3) }; let p = null
const end = c => { try { p?.kill() } catch {} process.exit(c) }
input.on('close', () => end(0)); process.stdin.on('error', () => end(0))
if (!chrome) fail('Google Chrome was not found')
const page = createServer((q, r) => { r.setHeader('Content-Type', 'text/html'); r.end('<!DOCTYPE html><title>Jarvis</title>') }); await new Promise(r => page.listen(0, '127.0.0.1', r)); const site = `http://127.0.0.1:${page.address().port}/`
p = spawn(chrome, ['--headless=new', '--remote-debugging-pipe', '--user-data-dir=' + a.profile, '--no-first-run', '--no-default-browser-check', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-features=WebRtcHideLocalIpsWithMdns,CalculateNativeWinOcclusion',
  ...(a.test ? ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] : a.screen ? ['--use-fake-ui-for-media-stream=display-media-type=monitor'] : ['--use-fake-ui-for-media-stream']), site], { windowsHide: true, stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] })
p.on('exit', () => fail('the hidden Chrome closed')); p.on('error', () => fail('the hidden Chrome did not start')); p.stdio[3].on('error', () => {})
let got = '', id = 0, session; const waits = new Map()
const call = (method, params = {}) => new Promise((ok, no) => { waits.set(++id, [ok, no]); p.stdio[3].write(JSON.stringify({ id, method, params, ...(session ? { sessionId: session } : {}) }) + '\0') })
p.stdio[4].on('data', d => { got += d; for (let i; (i = got.indexOf('\0')) >= 0;) { const m = JSON.parse(got.slice(0, i)); got = got.slice(i + 1); const w = waits.get(m.id); if (w) { waits.delete(m.id); m.error ? w[1](Error(m.error.message)) : w[0](m.result) } else if (m.method === 'Runtime.bindingCalled') heard(m.params.payload) } })
const heard = t => t === 'ended' ? fail('the picture ended') : console.error(t)
const run = async (expression, userGesture = false) => { const r = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description?.split('\n')[0] || r.exceptionDetails.text); return r.result.value }
// "begin": the red sign stands on the screen, so the picture may start. "pause": a password program is open, or the phone is not looking, so nothing is shown. "go": it is shown again.
let isReady = false, isHid = !!a.hide; let begin; const isShown = new Promise(r => begin = r); hear = l => { if (l === 'begin') return begin(); isHid = l === 'pause'; if (isReady) run(`hide(${isHid})`).catch(() => end(3)) }; early.forEach(hear)
try {
  let t; for (let i = 0; !t && i < 100; i++) { t = (await call('Target.getTargets')).targetInfos.find(x => x.type === 'page' && x.url === site); if (!t) await new Promise(r => setTimeout(r, 60)) }
  session = (await call('Target.attachToTarget', { targetId: t.targetId, flatten: true })).sessionId; await call('Runtime.enable'); await call('Runtime.addBinding', { name: 'report' })
  for (let i = 0; i < 150 && !await run("isSecureContext && document.title === 'Jarvis'").catch(() => false); i++) await new Promise(r => setTimeout(r, 40))
  await isShown // not before the red sign stands on the screen
  const ice = [{ urls: ['stun:stun.cloudflare.com:3478', 'stun:stun.l.google.com:19302'] }]
  await run(`(${readFileSync(join(here, 'live.js'), 'utf8').replace(/^\/\*[\s\S]*?\*\/\s*/, '').trim()})(${JSON.stringify({ url: a.url, key: a.key, topic: a.topic, secret: a.secret, screen: !!a.screen, test: !!a.test, hide: isHid, ice })})`, true)
  isReady = true; await run(`hide(${isHid})`); console.log('on')
} catch (e) { fail(String(e?.message || e).slice(0, 200)) }

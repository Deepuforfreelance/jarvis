// The camera, for the paired phone only. Each picture is locked here with a key that only that phone has too, and passes through a live channel that keeps nothing. Nothing is written to a file. There is no sound.
// node camera.mjs pair : { pub }            -> { pub, root, code }
// node camera.mjs run  : { url, key, topic, secret, ffmpeg, device } -> "on" with the first picture; ends when its input is closed
import { webcrypto as w } from 'crypto'; import { spawn } from 'child_process'; import { createInterface } from 'readline'
const S = w.subtle, b64 = b => Buffer.from(b).toString('base64'), un = t => Buffer.from(t, 'base64'), input = createInterface({ input: process.stdin }), a = JSON.parse(await new Promise(r => input.once('line', r)))
if (process.argv[2] === 'pair') {
  const me = await S.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']), you = await S.importKey('raw', un(a.pub), { name: 'ECDH', namedCurve: 'P-256' }, false, []), pub = Buffer.from(await S.exportKey('raw', me.publicKey))
  const bits = await S.deriveBits({ name: 'ECDH', public: you }, me.privateKey, 256), hk = await S.importKey('raw', bits, 'HKDF', false, ['deriveBits']), both = Buffer.concat([un(a.pub), pub])
  const root = await S.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt: await S.digest('SHA-256', both), info: Buffer.from('jarvis camera') }, hk, 256)
  const n = new DataView(await S.digest('SHA-256', Buffer.concat([Buffer.from('code'), Buffer.from(root)]))).getUint32(0) % 1000000
  console.log(JSON.stringify({ pub: b64(pub), root: b64(root), code: String(n).padStart(6, '0') })); process.exit(0)
}
const key = await S.importKey('raw', un(a.secret), 'AES-GCM', false, ['encrypt']), from = a.device ? ['-f', 'dshow', '-rtbufsize', '32M', '-i', 'video=' + a.device] : ['-re', '-f', 'lavfi', '-i', 'testsrc=size=640x480:rate=10']
const ff = spawn(a.ffmpeg, ['-hide_banner', '-loglevel', 'error', ...from, '-an', '-vf', 'fps=3,scale=640:-2', '-c:v', 'mjpeg', '-q:v', '7', '-f', 'image2pipe', '-'], { windowsHide: true, stdio: ['ignore', 'pipe', 'ignore'] })
const end = c => { try { ff.kill() } catch {} process.exit(c) }
input.on('close', () => end(0)); process.stdin.on('error', () => end(0)); ff.on('exit', () => end(3)); ff.on('error', () => end(3))
// "pause": the phone is not looking, so nothing is sent. "go": it looks again. The first two minutes move smoothly, after that one picture a second saves the phone's data.
let buf = Buffer.alloc(0), next = null, busy = false, n = 0, fails = 0, isPaused = false, from0 = Date.now(), sent = 0
input.on('line', l => { isPaused = l === 'pause'; from0 = Date.now() })
ff.stdout.on('data', d => { buf = Buffer.concat([buf, d]); for (;;) { const e = buf.indexOf(Buffer.from([0xff, 0xd9])); if (e < 0) break; next = buf.subarray(0, e + 2); buf = buf.subarray(e + 2) } send() })
async function send() {
  if (isPaused) next = null; if (busy || !next || Date.now() - from0 > 120000 && Date.now() - sent < 950) return; busy = true; const pic = next; next = null; sent = Date.now()
  try {
    const iv = w.getRandomValues(new Uint8Array(12)), no = Buffer.alloc(4); no.writeUInt32BE(++n); const ct = await S.encrypt({ name: 'AES-GCM', iv, additionalData: no }, key, pic)
    const r = await fetch(a.url + '/realtime/v1/api/broadcast', { method: 'POST', headers: { apikey: a.key, 'Content-Type': 'application/json' }, body: JSON.stringify({ messages: [{ topic: a.topic, event: 'f', payload: { n, iv: b64(iv), d: b64(Buffer.from(ct)) }, private: false }] }), signal: AbortSignal.timeout(8000) })
    await r.arrayBuffer(); if (!r.ok) throw 0; fails = 0; if (n === 1) console.log('on')
  } catch { await new Promise(r => setTimeout(r, Math.min(8000, ++fails * 500))) } // no internet: go on trying
  busy = false; if (next) send()
}

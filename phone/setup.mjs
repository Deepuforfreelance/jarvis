// Prepares your own phone app. It makes the keys on this computer and writes them only into this folder and ~/.claude/nova-voice.
//   node phone/setup.mjs --db https://YOURS.supabase.co --key sb_publishable_... --email you@example.com
//   node phone/setup.mjs --app https://your-jarvis.vercel.app        (after the first upload: turns on alerts)
import fs from 'fs'; import os from 'os'; import path from 'path'; import crypto from 'crypto'; import { fileURLToPath } from 'url'
const D = path.dirname(fileURLToPath(import.meta.url)), W = path.join(D, 'web'), P = path.join(D, 'private'), HOME = process.env.NOVA_HOME || path.join(os.homedir(), '.claude', 'nova-voice'), LINK = path.join(HOME, 'phone.json')
const args = process.argv.slice(2), arg = n => { const i = args.indexOf('--' + n); return i < 0 ? '' : args[i + 1] || '' }, stop = t => { console.error(t); process.exit(1) }
const read = (f, or) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')) } catch { return or } }, write = (f, t) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, typeof t === 'string' ? t : JSON.stringify(t, null, 1) + '\n') }
const db = arg('db').replace(/\/+$/, ''), key = arg('key'), email = arg('email').trim().toLowerCase(), app = arg('app').replace(/\/+$/, '')
if (!db && !app) stop('Tell me your database: --db https://YOURS.supabase.co --key <public key> --email <the one you will sign in with>')
if (db) {
  if (!/^https:\/\/[\w.-]+$/.test(db)) stop('--db must look like https://YOURS.supabase.co')
  if (!/^[^\s'"\\@]+@[^\s'"\\@]+\.[^\s'"\\@]+$/.test(email)) stop('--email is missing or not an email address')
  let role = 'anon'; if (!key.startsWith('sb_publishable_')) try { role = JSON.parse(Buffer.from(key.split('.')[1], 'base64url')).role } catch { role = '' }
  if (role !== 'anon') stop('--key must be the public (publishable or anon) key. Never use the secret one here.')
  const kf = path.join(P, 'feed-key.txt'), feed = fs.existsSync(kf) ? fs.readFileSync(kf, 'utf8').trim() : crypto.randomBytes(32).toString('base64url'); write(kf, feed)
  let push = read(path.join(P, 'push-key.json')); if (!push) { push = { jwk: crypto.generateKeyPairSync('ec', { namedCurve: 'prime256v1' }).privateKey.export({ format: 'jwk' }), token: crypto.randomBytes(32).toString('base64url') }; write(path.join(P, 'push-key.json'), push) }
  const b = t => Buffer.from(t, 'base64url'); write(path.join(W, 'push.json'), { pub: Buffer.concat([Buffer.from([4]), b(push.jwk.x), b(push.jwk.y)]).toString('base64url') }); write(path.join(W, 'config.json'), { url: db, key })
  write(path.join(P, 'database.sql'), fs.readFileSync(path.join(W, 'database.sql'), 'utf8').replaceAll('__EMAIL__', email).replace('__KEY_HASH__', crypto.createHash('sha256').update(feed).digest('hex')))
  write(path.join(P, 'vercel-settings.txt'), `PUSH_KEY=${Buffer.from(JSON.stringify(push.jwk)).toString('base64')}\nPUSH_TOKEN=${push.token}\n`)
}
write(LINK, { ...read(LINK, {}), dir: D.replace(/\\/g, '/'), ...(app ? { push: app + '/api/push' } : {}) })
console.log(app ? 'Alerts are ready. Start Jarvis again, then turn on "Tell this phone" in the app.' : `Done. Next:
1. In Supabase, open SQL Editor, paste phone/private/database.sql and run it.
2. In Supabase, add one user under Authentication, with ${email} and a strong password, and turn off new sign-ups.
3. python phone/web/build.py live
4. Upload the folder phone/web/dist-live to Vercel, with the two settings in phone/private/vercel-settings.txt.
5. node phone/setup.mjs --app <the address Vercel gives you>
Never share the folder phone/private.`)

/* Runs on Vercel. The laptop asks it to pass an alert to the phone's own alert service (Apple, Google, Mozilla or Microsoft).
   Needs two settings there: PUSH_KEY (signs the alerts) and PUSH_TOKEN (only your laptop knows it). It keeps nothing. */
const c = require('crypto');
const b = t => Buffer.from(t, 'base64url'), HOSTS = /^(web\.push\.apple\.com|fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|[\w-]+\.notify\.windows\.com)$/;
// RFC 8291: encrypts the text so that only the phone can read it
function seal(text, sub, salt = c.randomBytes(16), priv) {
  const e = c.createECDH('prime256v1'); priv ? e.setPrivateKey(priv) : e.generateKeys(); const me = e.getPublicKey(), you = b(sub.keys.p256dh), h = (k, s, i, n) => Buffer.from(c.hkdfSync('sha256', k, s, i, n));
  const ikm = h(e.computeSecret(you), b(sub.keys.auth), Buffer.concat([Buffer.from('WebPush: info\0'), you, me]), 32), g = c.createCipheriv('aes-128-gcm', h(ikm, salt, 'Content-Encoding: aes128gcm\0', 16), h(ikm, salt, 'Content-Encoding: nonce\0', 12));
  const head = Buffer.alloc(5); head.writeUInt32BE(4096); head[4] = me.length; return Buffer.concat([salt, head, me, g.update(Buffer.concat([Buffer.from(text), Buffer.from([2])])), g.final(), g.getAuthTag()]);
}
function pass(origin, jwk) { const j = o => Buffer.from(JSON.stringify(o)).toString('base64url'), t = j({ typ:'JWT', alg:'ES256' }) + '.' + j({ aud:origin, exp:Math.floor(Date.now() / 1000) + 43200, sub:'https://' + (process.env.VERCEL_PROJECT_PRODUCTION_URL || 'example.com') }); return `vapid t=${t}.${c.sign('sha256', Buffer.from(t), { key:c.createPrivateKey({ key:jwk, format:'jwk' }), dsaEncoding:'ieee-p1363' }).toString('base64url')}, k=${Buffer.concat([Buffer.from([4]), b(jwk.x), b(jwk.y)]).toString('base64url')}`; }
module.exports = async (q, r) => {
  const sha = x => c.createHash('sha256').update(String(x)).digest(), T = process.env.PUSH_TOKEN; r.setHeader('Cache-Control', 'no-store');
  if (q.method !== 'POST' || !T || !c.timingSafeEqual(sha(q.headers['x-phone'] || ''), sha(T))) return r.status(403).json({});
  const jwk = JSON.parse(Buffer.from(process.env.PUSH_KEY, 'base64').toString()), { subs, alert } = q.body || {}, gone = []; let ok = 0; if (!Array.isArray(subs) || !alert) return r.status(400).json({});
  await Promise.all(subs.slice(0, 6).map(async s => { try { const u = new URL(s.endpoint); if (u.protocol !== 'https:' || !HOSTS.test(u.host)) return; const x = await fetch(u, { method:'POST', headers:{ Authorization:pass(u.origin, jwk), 'Content-Encoding':'aes128gcm', 'Content-Type':'application/octet-stream', TTL:'3600', Urgency:'high' }, body:seal(JSON.stringify(alert).slice(0, 2500), s), signal:AbortSignal.timeout(6000) }); if (x.ok) ok++; else { console.error('push service said', x.status, (await x.text()).slice(0, 120)); if (x.status === 404 || x.status === 410) gone.push(s.endpoint); } } catch (e) { console.error('push failed', e.name); } }));
  r.status(ok ? 200 : 502).json({ ok, gone });
};
module.exports.test = { seal, pass };

/* Outside Claude only: a look through the laptop's camera, or at its screen while Jarvis works, for this phone alone.
   Pairing makes a key that stays on this phone and cannot be read out of it; the laptop has its other half. Each picture is locked with it. Pictures pass through a live channel and are kept nowhere, unless you press Save. */
(() => {
const S = crypto.subtle, enc = t => new TextEncoder().encode(t), b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))), un = t => Uint8Array.from(atob(t), c => c.charCodeAt(0)), hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
let pair = null, isRead = false;
const db = () => new Promise((ok, no) => { const q = indexedDB.open('jarvis-cam', 1); q.onupgradeneeded = () => q.result.createObjectStore('k'); q.onsuccess = () => ok(q.result); q.onerror = () => no(q.error); });
const kept = async (mode, f) => { const d = await db(); return new Promise((ok, no) => { const t = d.transaction('k', mode), q = f(t.objectStore('k')); t.oncomplete = () => { d.close(); ok(q?.result); }; t.onerror = () => no(t.error); }); };
let loading = null; const load = () => loading = loading || (async () => { try { pair = await kept('readonly', k => k.get('pair')) || null; } catch {} isRead = true; })();
/* K: what it is. box: its place on the page; a: what its buttons are called; before: goes into what this phone signs, so that a request for one never opens the other. */
const make = K => {
const $ = s => document.querySelector(s); let C, one, ID, st = 'off', why = '', code = '', me = null, ws = null, beatT = 0, sid = '', key = null, last = 0, seenAt = 0, url = '', blob = null, gen = 0, isHid = false, isBig = false;
const sign = async t => new Uint8Array(await S.sign('HMAC', pair.root, enc(t)));
const rec = () => C.items.get(ID), says = () => { try { return JSON.parse(rec()?.reply || '') || {}; } catch { return {}; } };
const put = c => C.save({ k:'ask', jv:1, id:ID, title:K.title, ctx:JSON.stringify({ jarvis:1, ...c }), st:'sent', sentAt:Date.now(), reply:'' });
const ask = async cam => { const t = Date.now(); put({ cam, t, kid:pair.kid, mac:hex(await sign(K.before + cam + '|' + t)) }); };
const show = (s, w = '') => { st = s; why = w; draw(); };
const wait = ms => new Promise(r => setTimeout(r, ms));
// gen goes up with every new wish, so that whatever was still waiting for an older one gives up.
async function answer(check, secs) { const g = gen; for (const e = Date.now() + secs * 1000; Date.now() < e;) { await wait(900); if (g !== gen) return null; try { await one(rec()); } catch {} if (g !== gen) return null; const r = says(); if (r.cam && check(r)) return r; } return { cam:'off', late:1, why:'Your laptop is not answering. Is it on, unlocked and online, with Jarvis running?' }; }
async function doPair() {
  gen++; show('wait'); me = await S.generateKey({ name:'ECDH', namedCurve:'P-256' }, false, ['deriveBits']); const mine = new Uint8Array(await S.exportKey('raw', me.publicKey)); put({ cam:'pair', pub:b64(mine) });
  let r = await answer(r => r.cam !== 'wait', 40); if (!r) return; if (r.cam !== 'code') return show(r.cam === 'no' ? 'no' : 'off', r.why || 'The yes came before you could compare the number. Try again.');
  const his = un(r.pub), both = new Uint8Array(mine.length + his.length); both.set(mine); both.set(his, mine.length);
  const bits = await S.deriveBits({ name:'ECDH', public:await S.importKey('raw', his, { name:'ECDH', namedCurve:'P-256' }, false, []) }, me.privateKey, 256), root = new Uint8Array(await S.deriveBits({ name:'HKDF', hash:'SHA-256', salt:await S.digest('SHA-256', both), info:enc('jarvis camera') }, await S.importKey('raw', bits, 'HKDF', false, ['deriveBits']), 256));
  const cb = new Uint8Array(4 + 32); cb.set(enc('code')); cb.set(root, 4); const n = String(new DataView(await S.digest('SHA-256', cb)).getUint32(0) % 1000000).padStart(6, '0'); code = n.slice(0, 3) + ' ' + n.slice(3); show('code');
  const hk = await S.importKey('raw', root, { name:'HMAC', hash:'SHA-256' }, false, ['sign']); root.fill(0);
  r = await answer(r => r.cam !== 'code' && r.cam !== 'wait', 100); if (!r) return; if (r.cam !== 'paired') return show('off', r.why); pair = { root:hk, kid:r.kid }; await kept('readwrite', k => k.put(pair, 'pair')); show('off', 'Paired. Only this phone can look now.');
}
const isOff = r => ['off', 'no', 'new'].includes(r.cam), isCam = () => st === 'on' || st === 'starting', isHere = () => !document.hidden && location.hash === '#jarvis';
async function look() { if (!pair) return; gen++; show('starting'); await ask('on'); const r = await answer(r => r.sid || isOff(r), 35); if (r?.late) return stop(r.why); if (r) r.sid ? join(r.sid) : lost(r); }
// The camera is on already, and this phone looks again: after another app, another page, or a new start.
async function rejoin(w = '') { const g = ++gen; isAway = false; show('starting', w); await ask('beat'); const r = await answer(r => r.sid || isOff(r), 20); if (g !== gen || !r) return; if (r.late) return rejoin('Your laptop is not answering. Trying again…'); r.sid ? join(r.sid) : lost(r); }
async function join(id) { const g = gen; sid = id; last = 0; key = await S.importKey('raw', await sign('picture|' + sid), 'AES-GCM', false, ['decrypt']); topic = 'cam-' + hex(await sign('topic|' + sid)).slice(0, 40); if (g !== gen) return; connect(); clearInterval(beatT); let n = 0;
  beatT = setInterval(async () => { if (g !== gen) return; n++; if (n % 6 === 0) say('phoenix', 'heartbeat', {}); try { await one(rec()); } catch {} if (g !== gen) return; const r = says(); if (isOff(r)) return lost(r); isHid = !!r.hid; const b = $('#' + K.box + ' .jvsee b'); if (b) b.textContent = isHid ? 'Hidden: a password program is open' : Date.now() - seenAt > 6000 ? 'Waiting for the picture…' : 'Live'; if (!isHid && Date.now() - seenAt > 14000 || ws?.readyState > 1) connect(); if (n % 2 === 0) ask('beat'); }, 4000); }
let topic = '', ref = 1; const say = (t, event, payload) => ws?.readyState === 1 && ws.send(JSON.stringify({ topic:t, event, payload, ref:String(ref++) }));
function connect() {
  const cfg = window.PHONE_CLOUD, was = ws; seenAt = Date.now(); const w = ws = new WebSocket((cfg.live || cfg.url).replace(/^http/, 'ws') + '/realtime/v1/websocket?apikey=' + encodeURIComponent(cfg.key) + '&vsn=1.0.0'); try { was?.close(); } catch {}
  w.onopen = () => ws === w && say('realtime:' + topic, 'phx_join', { config:{ broadcast:{ self:false, ack:false }, presence:{ key:'' }, private:false } });
  w.onmessage = async e => { let m; try { m = JSON.parse(e.data); } catch { return; } if (m.event !== 'broadcast' || m.payload?.event !== 'f' || ws !== w) return; const p = m.payload.payload; if (!(p?.n > last)) return;
    try { const no = new Uint8Array(4); new DataView(no.buffer).setUint32(0, p.n); const pic = await S.decrypt({ name:'AES-GCM', iv:un(p.iv), additionalData:no }, key, un(p.d)); if (p.n <= last || ws !== w) return; last = p.n; seenAt = Date.now(); blob = new Blob([pic], { type:'image/jpeg' }); const old = url; url = URL.createObjectURL(blob); if (st !== 'on') { show('on'); awake(); } const i = $('#' + K.box + ' img'); if (i) i.src = url; if (old) setTimeout(() => URL.revokeObjectURL(old), 1500); } catch {} };
}
// The phone's own screen stays lit while you look.
let lamp = null; const awake = async () => { try { lamp = await navigator.wakeLock?.request('screen'); if (st !== 'on') lamp?.release(); } catch {} };
const close = () => { big(false); clearInterval(beatT); const w = ws; ws = null; try { w?.close(); } catch {} key = null; sid = ''; if (url) URL.revokeObjectURL(url); url = ''; blob = null; lamp?.release().catch(() => {}); lamp = null; };
const lost = r => { gen++; close(); if (r.cam === 'new' && /not paired/.test(r.why || '')) { pair = null; kept('readwrite', k => k.delete('pair')).catch(() => {}); } show(r.cam === 'no' ? 'no' : 'off', r.why || ''); };
// Off is only said to be off when the laptop has said so. Until then it is asked again and again.
const stop = (w = '') => { if (isCam()) { close(); show('stopping'); off(w); } };
async function off(w = '') { const g = ++gen, tell = () => put({ cam:'off', t:Date.now() }), t0 = Date.now(); tell(); for (;;) { await wait(800); if (g !== gen) return; try { await one(rec()); } catch {} if (g !== gen) return; const r = says(); if (isOff(r)) return show('off', w || K.off); if (rec()?.st === 'done') tell(); else if (!why && Date.now() - t0 > 12000) show('stopping', 'Your laptop is not answering. It goes off as soon as the laptop is online again. Its own red sign has a Stop button too.'); } }
// Leaving the page only stops the looking. The camera stays on, and the picture comes back when you do.
let isAway = false, isChecked = false;
function wake() { if (!C || !isHere() || !isRead) return; if (isAway) return void rejoin(); if (isChecked || !rec()) return; isChecked = true; let c = {}; try { c = JSON.parse(rec().ctx) || {}; } catch {} if (st !== 'off' || !pair) return; if (c.cam === 'off') { if (!isOff(says())) { show('stopping'); off(); } } else if ((c.cam === 'on' || c.cam === 'beat') && !isOff(says())) rejoin(); }
const away = () => { if (isCam() && !isAway) { gen++; close(); st = 'starting'; why = ''; isAway = true; draw(); } };
// A tap makes the picture as large as the phone; another tap makes it small again.
const big = on => { isBig = on; document.documentElement.classList.toggle('jvbig', on); $('#' + K.box)?.classList.toggle('big', on); };
const box = () => {
  const b = (a, t, c = '') => `<button class="${c}" data-a="${a}">${t}</button>`, p = t => `<p class="mut">${t}</p>`, e = t => t ? `<p class="mut" role="status">${C.esc(t)}</p>` : '', off = b(K.a + 'off', K.stop, 'red');
  const ico = `<svg viewBox="0 0 24 24" aria-hidden="true">${K.ico}</svg>`;
  return st === 'on' ? `<h2 class="vh">${K.title}</h2><div class="jvsee" ${K.big ? `data-a="${K.a}big"` : ''}><img alt="${K.alt}"><b>Live</b></div><div class="row">${off}${b(K.a + 'save', 'Save picture')}</div>`
    : `${ico}<h2>${K.big && !pair ? 'Your laptop, live' : K.title}</h2>` + (st === 'starting' ? (why ? e(why) : p('Connecting…')) + `<div class="row">${off}</div>` : st === 'stopping' ? e(why || 'Turning off…') : st === 'wait' ? p('Reaching your laptop…') : st === 'code' ? `<p class="jvcode">${code}</p>${p('Your laptop shows a number too. If it is the same, press Yes there.')}`
    : pair ? (why ? e(why) : p(K.hint)) + `<div class="row">${b(K.a + 'on', K.go, 'red')}</div>` : (why ? e(why) : p(K.big ? 'Pair once, at your laptop. Then only this phone can see its screen and camera.' : 'Pair once, at your laptop. Then only this phone can look.')) + `<div class="row">${b(K.a + 'pair', 'Pair this phone', 'red')}</div>`);
};
const drawn = new WeakMap(), draw = () => { const b = $('#' + K.box); if (!b) return; const h = box(); if (drawn.get(b) !== h) { drawn.set(b, h); b.innerHTML = h; b.dataset.st = st; b.dataset.pair = pair ? 1 : ''; b.dataset.why = why ? 1 : ''; b.classList.toggle('big', isBig); } const i = b.querySelector('img'); if (i && url && !i.src) i.src = url; };
document.addEventListener('visibilitychange', () => document.hidden ? away() : wake()); addEventListener('hashchange', () => location.hash === '#jarvis' ? wake() : away()); addEventListener('pagehide', away);
return { id:() => ID, ready:() => !!pair && isRead && st === 'off', on:() => st === 'off' && look().catch(() => { close(); show('off', 'That did not work. Try again.'); }), off:() => stop(), isOn:() => isCam() || st === 'stopping', start(c, f, id) { C = c; one = f; ID = id; }, html:() => !window.isSecureContext || !window.PHONE_CLOUD?.url ? '' : `<section class="jcam ${K.box}" id="${K.box}" aria-label="${K.title}"></section>`, draw() { draw(); if (!isRead) load().then(() => { draw(); wake(); }); else wake(); },
  ACT:{ [K.a + 'pair']:() => doPair().catch(() => show('off', 'Pairing did not work. Try again.')), [K.a + 'on']:() => look().catch(() => { close(); show('off', 'That did not work. Try again.'); }), [K.a + 'off']:() => stop(), [K.a + 'big']:() => big(!isBig),
    [K.a + 'save']:async () => { if (!blob) return; const f = new File([blob], K.file + new Date().toISOString().slice(0, 19).replace(/[T:]/g, '-') + '.jpg', { type:'image/jpeg' }); const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); C.toast('Saved on this phone.'); } } };
};
window.JARVIS_CAM = make({ box:'jvcam', a:'jvcam', before:'', title:'Camera', ico:'<path d="M4 8.500A2.500 2.500 0 0 1 6.500 6H8l1.500-2h5L16 6h1.500A2.500 2.500 0 0 1 20 8.500v8a2.500 2.500 0 0 1-2.500 2.500h-11A2.500 2.500 0 0 1 4 16.500z"/><circle cx="12" cy="12.500" r="3.500"/>', alt:'What your laptop’s camera sees', off:'The camera is off.', hint:'What your laptop sees', go:'Turn on', stop:'Turn off', file:'laptop-camera-' });
window.JARVIS_SCREEN = make({ box:'jvscr', a:'jvscr', before:'screen-', title:'Laptop screen', ico:'<rect x="3.500" y="5" width="17" height="11" rx="2"/><path d="M2 19.500h20M10.500 9l4 1.800-4 1.700z"/>', alt:'Your laptop’s screen, live', off:'The live screen is off.', hint:'Live, also while it works', go:'See screen', stop:'Stop', file:'laptop-screen-', big:1 });
})();

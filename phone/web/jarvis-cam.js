/* Outside Claude only: a look through the laptop's camera, or at its screen while Jarvis works, for this phone alone.
   Pairing makes a key that stays on this phone and cannot be read out of it; the laptop has its other half. The video is locked, and kept nowhere, unless you press Save. */
(() => {
const S = crypto.subtle, enc = t => new TextEncoder().encode(t), b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))), un = t => Uint8Array.from(atob(t), c => c.charCodeAt(0)), hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
let pair = null, isRead = false;
const db = () => new Promise((ok, no) => { const q = indexedDB.open('jarvis-cam', 1); q.onupgradeneeded = () => q.result.createObjectStore('k'); q.onsuccess = () => ok(q.result); q.onerror = () => no(q.error); });
const kept = async (mode, f) => { const d = await db(); return new Promise((ok, no) => { const t = d.transaction('k', mode), q = f(t.objectStore('k')); t.oncomplete = () => { d.close(); ok(q?.result); }; t.onerror = () => no(t.error); }); };
let loading = null; const load = () => loading = loading || (async () => { try { pair = await kept('readonly', k => k.get('pair')) || null; } catch {} isRead = true; })();
/* K: what it is. box: its place on the page; a: what its buttons are called; before: goes into what this phone signs, so that a request for one never opens the other. */
const make = K => {
const $ = s => document.querySelector(s); const STEPS = window.JARVIS_STEPS; let go = null; /* go: the steps of the connecting that goes on, or that failed */ let C, one, ID, st = 'off', why = '', code = '', me = null, ws = null, beatT = 0, sid = '', key = null, seenAt = 0, gen = 0, isHid = false, isBig = false;
const sign = async t => new Uint8Array(await S.sign('HMAC', pair.root, enc(t)));
const rec = () => C.items.get(ID), says = () => { try { return JSON.parse(rec()?.reply || '') || {}; } catch { return {}; } };
const put = c => C.save({ k:'ask', jv:1, id:ID, title:K.title, ctx:JSON.stringify({ jarvis:1, ...c }), st:'sent', sentAt:Date.now(), reply:'' });
const ask = async cam => { const t = Date.now(); put({ cam, t, kid:pair.kid, mac:hex(await sign(K.before + cam + '|' + t)) }); };
const show = (s, w = '') => { st = s; why = w; draw(); };
const wait = ms => new Promise(r => setTimeout(r, ms));
// gen goes up with every new wish, so that whatever was still waiting for an older one gives up.
async function answer(check, secs) { const g = gen; for (const e = Date.now() + secs * 1000; Date.now() < e;) { await wait(go ? 600 : 900); if (g !== gen) return null; try { await one(rec()); } catch {} if (g !== gen) return null; const r = says(); heardOf(r); if (r.cam && check(r)) return r; } return { cam:'off', late:1, why:'Your laptop is not answering. Is it on, unlocked and online, with Jarvis running?' }; }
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
// What the laptop says about its start. Each of these is a thing that has happened there.
const begin = () => { go = STEPS ? STEPS.run(K.big ? 'screen' : 'cam') : null; go?.say('reach', navigator.onLine === false ? 'This phone is offline' : 'Request sent. Waiting for the laptop to pick it up'); };
function heardOf(r) { if (!go || !r.cam || isOff(r)) return; go.done('reach', 'The laptop answered'); if (r.at === 'sign') go.say('capture', K.big ? 'Red sign is up. Asking Windows for the screen' : 'Red sign is up. Turning the camera on', .6); else if (r.at === 'capture' || r.cam === 'on') go.done('capture', 'Running'); else go.say('capture', 'Starting a hidden browser on the laptop', r.sid ? .1 : 0); }
async function look() { if (!pair) return; gen++; begin(); show('starting'); await ask('on'); const r = await answer(r => r.sid || isOff(r), 35); if (r?.late) return stop(r.why); if (r) r.sid ? join(r.sid) : lost(r); }
// The camera is on already, and this phone looks again: after another app, another page, or a new start.
async function rejoin(w = '') { const g = ++gen; isAway = false; begin(); if (w) go?.say('reach', w); show('starting', w); await ask('beat'); const r = await answer(r => r.sid || isOff(r), 20); if (g !== gen || !r) return; if (r.late) return rejoin('Your laptop is not answering. Trying again…'); r.sid ? join(r.sid) : lost(r); }
async function join(id) { const g = gen; sid = id; key = await S.importKey('raw', await sign('picture|' + sid), 'AES-GCM', false, ['encrypt', 'decrypt']); topic = 'cam-' + hex(await sign('topic|' + sid)).slice(0, 40); if (g !== gen) return; isHid = false; connect(); clearInterval(beatT); let n = 0;
  beatT = setInterval(async () => { if (g !== gen) return; n++; if (n % 6 === 0) raw('phoenix', 'heartbeat', {}); try { await one(rec()); } catch {} if (g !== gen) return; const r = says(); if (isOff(r)) return lost(r); heardOf(r); mark(); if (ws?.readyState > 1 || Date.now() - seenAt > 12000) connect(); if (n % 2 === 0) ask('beat'); }, 4000);
  while (go && !go.is('capture') && g === gen) { await wait(700); if (g !== gen) return; try { await one(rec()); } catch {} if (g !== gen) return; const r = says(); if (isOff(r)) return lost(r); heardOf(r); } }
/* The video comes straight from the laptop (pc). When the two networks do not let them meet within a few seconds, it comes round, through the app's live channel (round), and goes over to the straight road as soon as that opens.
   Every message is locked with the key of the pairing, and says in which direction it goes. */
let topic = '', ref = 1, pc = null, n = 0, wait4 = [], roadT = 0, dec = null, round = null;
const raw = (t, event, payload) => ws?.readyState === 1 && ws.send(JSON.stringify({ topic:t, event, payload, ref:String(ref++) }));
const tell = async o => { const iv = crypto.getRandomValues(new Uint8Array(12)), d = b64(await S.encrypt({ name:'AES-GCM', iv, additionalData:enc('Ps') }, key, enc(JSON.stringify(o)))); raw('realtime:' + topic, 'broadcast', { type:'broadcast', event:'p', payload:{ iv:b64(iv), d } }); };
const unlock = async (kind, p) => new Uint8Array(await S.decrypt({ name:'AES-GCM', iv:un(p.iv), additionalData:enc('L' + kind) }, key, un(p.d)));
const video = document.createElement('video'), paper = document.createElement('canvas'); video.muted = video.playsInline = video.autoplay = true; video.setAttribute('playsinline', ''); video.setAttribute('aria-label', K.alt); paper.setAttribute('role', 'img'); paper.setAttribute('aria-label', K.alt);
const isStraight = () => pc?.connectionState === 'connected' && video.videoWidth > 0;
const mark = () => { const b = $('#' + K.box + ' .jvsee b'); if (b) b.textContent = isHid ? 'Hidden: a password program is open' : Date.now() - seenAt > 7000 ? 'Waiting for the picture…' : 'Live'; };
// The picture is there: it is put on the page.
const shown = () => { if (!ws) return; seenAt = Date.now(); if (go) { for (const x of go.S) go.done(x.k); go.end(); go = null; } if (st !== 'on') { show('on'); awake(); } else draw(); };
video.onplaying = video.onresize = () => { if (video.videoWidth) shown(); };
function dropPc() { const p = pc; pc = null; wait4 = []; if (p) { p.ontrack = p.onicecandidate = p.onconnectionstatechange = null; p.close(); } video.srcObject = null; }
let hiAt = 0;
function hello() {
  hiAt = Date.now(); dropPc(); n = Math.floor(Math.random() * 1e9) + 1; clearTimeout(roadT); tell({ hi:n, round:!!round }); const m = n;
  roadT = setTimeout(() => { if (ws && m === n && !isStraight()) { go?.say('road', 'The networks do not meet. Going round through the app', .5); goRound(); roadT = setTimeout(() => { if (ws && m === n && !isStraight()) dropPc(); }, 25000); } }, 3500);
}
async function signal(m) {
  seenAt = Date.now(); if (m.hid !== undefined && m.hid !== isHid) { isHid = m.hid; if (isHid && st !== 'on') { go = null; show('on'); } mark(); }
  if (go) { go.done('reach', 'The laptop answered'); go.done('lock', 'Only your paired phone has the key'); if (m.up || m.sdp || m.size) go.done('capture', m.size?.[0] ? m.size.join(' × ') : 'Running'); if (m.sdp) go.say('road', 'Testing a direct connection, laptop to phone', .2); else if (!go.S[3].note) go.say('road', 'Agreeing on a path with the laptop'); }
  // The laptop has just come, or did not hear the first hello.
  if (m.up && m.n !== n || m.ok && m.n !== n && Date.now() - hiAt > 2500) return hello();
  if (m.n !== n || !window.RTCPeerConnection) return;
  if (m.sdp) {
    dropPc(); const p = pc = new RTCPeerConnection({ iceServers:[{ urls:['stun:stun.cloudflare.com:3478', 'stun:stun.l.google.com:19302'] }], bundlePolicy:'max-bundle' });
    p.ontrack = e => { for (const k of ['jitterBufferTarget', 'playoutDelayHint']) try { if (k in e.receiver) e.receiver[k] = 0; } catch {} video.srcObject = e.streams[0] || new MediaStream([e.track]); video.play().catch(() => {}); };
    p.onicecandidate = e => e.candidate && pc === p && tell({ n, ice:e.candidate.toJSON() });
    p.onconnectionstatechange = () => { if (pc !== p) return; const c = p.connectionState; if (c === 'connected') { go?.done('road', 'Direct, laptop to phone'); go?.say('pic', 'Waiting for the first full picture'); stopRound(); tell({ round:false }); } if (c === 'failed' || c === 'disconnected') setTimeout(() => { if (pc === p && ['failed', 'disconnected'].includes(p.connectionState)) hello(); }, c === 'failed' ? 0 : 2500); };
    const early = wait4; await p.setRemoteDescription({ type:'offer', sdp:m.sdp }); await p.setLocalDescription(); if (pc !== p) return; await tell({ n, sdp:p.localDescription.sdp }); for (const c of [...early, ...wait4]) await p.addIceCandidate(c).catch(() => {}); wait4 = [];
  } else if (m.ice) pc?.remoteDescription && pc.localDescription ? await pc.addIceCandidate(m.ice).catch(() => {}) : wait4.push(m.ice);
}
// ---- Round: pieces of the same video, put together and drawn here.
function goRound() {
  if (!window.VideoDecoder) { go?.bad('Your phone’s browser is too old to go round through the app. Connect both to the same Wi-Fi.', 'road'); return show('starting', 'Your phone’s browser is too old for this road. Connect both to the same Wi-Fi.'); } if (round) return;
  round = { n:0, parts:[], have:0, next:0, at:0 }; paper.width = 0;
  dec = new VideoDecoder({ error:() => { stopRound(); goRound(); }, output:f => { if (paper.width !== f.displayWidth) { paper.width = f.displayWidth; paper.height = f.displayHeight; } paper.getContext('2d').drawImage(f, 0, 0); f.close(); if (round) { round.seen = true; shown(); } } });
  dec.configure({ codec:'vp09.00.40.08', optimizeForLatency:true }); tell({ round:true }); askKey();
}
function stopRound() { const d = dec; dec = null; round = null; try { d?.close(); } catch {} if (video.videoWidth) shown(); }
const askKey = () => { if (round && Date.now() - round.at > 900) { round.at = Date.now(); round.next = 0; tell({ key:1 }); } };
function piece(b) {
  if (!round || !dec) return; const v = new DataView(b.buffer, b.byteOffset), no = v.getUint32(0), isKey = v.getUint8(4) === 1, i = v.getUint16(5), all = v.getUint16(7); if (no < round.n) return;
  if (no !== round.n) { round.n = no; round.parts = []; round.have = 0; } if (!round.parts[i]) { round.parts[i] = b.subarray(9); round.have++; if (go) { go.done('road', 'Round, through the app'); go.say('pic', `Part ${round.have} of ${all}`, round.have / all); } } if (round.have < all) return;
  if (!isKey && no !== round.next) return askKey(); // something was lost on the way: only a full picture helps
  const whole = new Uint8Array(round.parts.reduce((s, p) => s + p.length, 0)); let at = 0; for (const p of round.parts) { whole.set(p, at); at += p.length; } round.next = no + 1; round.parts = []; round.have = 0; round.n = no + 1;
  dec.decode(new EncodedVideoChunk({ type:isKey ? 'key' : 'delta', timestamp:no * 66000, data:whole }));
}
let line = Promise.resolve();
function connect() {
  const cfg = window.PHONE_CLOUD, was = ws; seenAt = Date.now(); const w = ws = new WebSocket((cfg.live || cfg.url).replace(/^http/, 'ws') + '/realtime/v1/websocket?apikey=' + encodeURIComponent(cfg.key) + '&vsn=1.0.0'); try { was?.close(); } catch {}
  if (go) { go.say('lock', 'Connecting to the live channel'); w.onerror = () => ws === w && go?.say('lock', 'The channel did not open. Trying again'); }
  w.onopen = () => { if (ws !== w) return; go?.say('lock', 'Connected. Waiting for the laptop on it', .5); raw('realtime:' + topic, 'phx_join', { config:{ broadcast:{ self:false, ack:false }, presence:{ key:'' }, private:false } }); };
  // One after the other, in the order in which they came.
  w.onmessage = e => { line = line.then(async () => { const m = JSON.parse(e.data); if (ws !== w) return; if (m.event === 'phx_reply' && m.payload?.status === 'ok' && m.topic !== 'phoenix') return isStraight() ? undefined : hello(); if (m.event !== 'broadcast') return; const p = m.payload; if (p.event === 's') await signal(JSON.parse(new TextDecoder().decode(await unlock('s', p.payload)))); else if (p.event === 'v') piece(await unlock('v', p.payload)); }).catch(() => {}); };
}
// The phone's own screen stays lit while you look.
let lamp = null; const awake = async () => { try { lamp = await navigator.wakeLock?.request('screen'); if (st !== 'on') lamp?.release(); } catch {} };
const close = () => { big(false); paper.width = 0; clearInterval(beatT); const w = ws; ws = null; try { w?.close(); } catch {} clearTimeout(roadT); dropPc(); stopRound(); key = null; sid = ''; lamp?.release().catch(() => {}); lamp = null; };
const lost = r => { gen++; if (r.cam === 'new' || !isCam()) go = null; else { go?.done('reach', 'The laptop answered'); go?.bad(r.why || 'It stopped on the laptop.'); } close(); if (r.cam === 'new' && /not paired/.test(r.why || '')) { pair = null; kept('readwrite', k => k.delete('pair')).catch(() => {}); } show(r.cam === 'no' ? 'no' : 'off', r.why || ''); };
// Off is only said to be off when the laptop has said so. Until then it is asked again and again.
const stop = (w = '') => { if (isCam()) { if (w) go?.bad(w); else go = null; close(); show('stopping'); off(w); } };
async function off(w = '') { const g = ++gen, tell = () => put({ cam:'off', t:Date.now() }), t0 = Date.now(); tell(); for (;;) { await wait(800); if (g !== gen) return; try { await one(rec()); } catch {} if (g !== gen) return; const r = says(); if (isOff(r)) return show('off', w || K.off); if (rec()?.st === 'done') tell(); else if (!why && Date.now() - t0 > 12000) show('stopping', 'Your laptop is not answering. It goes off as soon as the laptop is online again. Its own red sign has a Stop button too.'); } }
// Leaving the page only stops the looking. The camera stays on, and the picture comes back when you do.
let isAway = false, isChecked = false;
function wake() { if (!C || !isHere() || !isRead) return; if (isAway) return void rejoin(); if (isChecked || !rec()) return; isChecked = true; let c = {}; try { c = JSON.parse(rec().ctx) || {}; } catch {} if (st !== 'off' || !pair) return; if (c.cam === 'off') { if (!isOff(says())) { show('stopping'); off(); } } else if ((c.cam === 'on' || c.cam === 'beat') && !isOff(says())) rejoin(); }
const away = () => { if (isCam() && !isAway) { gen++; go = null; close(); st = 'starting'; why = ''; isAway = true; draw(); } };
// A tap makes the picture as large as the phone. There, two fingers or a double tap bring it closer, one finger moves it, and the cross makes it small again.
let zoom = { s:1, x:0, y:0 }; const zoomed = () => { const i = $('#' + K.box + ' .jvin'); if (i) i.style.transform = zoom.s > 1 ? `translate(${zoom.x}px,${zoom.y}px) scale(${zoom.s})` : ''; };
const big = on => { isBig = on; zoom = { s:1, x:0, y:0 }; zoomed(); document.documentElement.classList.toggle('jvbig', on); $('#' + K.box)?.classList.toggle('big', on); };
const near = (s, cx, cy) => { s = Math.min(6, Math.max(1, s)); const k = s / zoom.s, mx = innerWidth / 2, my = innerHeight / 2; move(cx - mx - (cx - mx - zoom.x) * k, cy - my - (cy - my - zoom.y) * k, s); };
const move = (x, y, s = zoom.s) => { const mx = innerWidth * (s - 1) / 2, my = innerHeight * (s - 1) / 2; zoom = { s, x:Math.min(mx, Math.max(-mx, x)), y:Math.min(my, Math.max(-my, y)) }; zoomed(); };
if (K.big) {
  const on = new Map(); let was = null, tapAt = 0, moved = false; const mid = () => { const [a, b] = [...on.values()]; return b ? { d:Math.hypot(a.x - b.x, a.y - b.y), x:(a.x + b.x) / 2, y:(a.y + b.y) / 2 } : { d:0, x:a.x, y:a.y }; };
  const mine = e => isBig && e.target.closest?.('#' + K.box) && !e.target.closest('button');
  document.addEventListener('pointerdown', e => { if (!mine(e)) return; on.set(e.pointerId, { x:e.clientX, y:e.clientY }); was = mid(); if (on.size === 1) moved = false; });
  document.addEventListener('pointermove', e => { if (!on.has(e.pointerId)) return; on.set(e.pointerId, { x:e.clientX, y:e.clientY }); const m = mid(); if (Math.hypot(m.x - was.x, m.y - was.y) > 6 || on.size > 1) moved = true; if (!moved) return; if (m.d && was.d) near(zoom.s * m.d / was.d, m.x, m.y); move(zoom.x + m.x - was.x, zoom.y + m.y - was.y); was = m; });
  const up = e => { if (!on.delete(e.pointerId)) return; if (on.size) { was = mid(); return; } if (moved || e.type !== 'pointerup') return; if (e.timeStamp - tapAt < 320) { zoom.s > 1 ? move(0, 0, 1) : near(2.5, e.clientX, e.clientY); tapAt = 0; } else tapAt = e.timeStamp; };
  document.addEventListener('pointerup', up); document.addEventListener('pointercancel', up);
  document.addEventListener('wheel', e => { if (mine(e)) near(zoom.s * (e.deltaY < 0 ? 1.15 : .87), e.clientX, e.clientY); }, { passive:true });
}
const box = () => {
  const b = (a, t, c = '') => `<button class="${c}" data-a="${a}">${t}</button>`, p = t => `<p class="mut">${t}</p>`, how = '<div class="jgat"></div>', isBad = !!go?.failed(), e = t => t ? `<p class="mut" role="status">${C.esc(t)}</p>` : '', off = b(K.a + 'off', K.stop, 'red');
  const ico = `<svg viewBox="0 0 24 24" aria-hidden="true">${K.ico}</svg>`;
  return st === 'on' ? `<h2 class="vh">${K.title}</h2><div class="jvsee" ${K.big ? `data-a="${K.a}big"` : ''}><div class="jvin"></div><b>Live</b>${K.big ? `<button class="jvout" data-a="${K.a}big" aria-label="Make it small"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>` : ''}</div><div class="row">${off}${b(K.a + 'save', 'Save picture')}</div>`
    : `${ico}<h2>${K.big && !pair ? 'Your laptop, live' : K.title}</h2>` + (st === 'starting' ? (go ? how : why ? e(why) : p('Connecting…')) + `<div class="row">${off}</div>` : st === 'stopping' ? (isBad ? how : '') + e(why || 'Turning off…') + (isBad ? `<div class="row">${b(K.a + 'on', 'Try again', 'red')}</div>` : '') : st === 'wait' ? p('Reaching your laptop…') : st === 'code' ? `<p class="jvcode">${code}</p>${p('Your laptop shows a number too. If it is the same, press Yes there.')}`
    : pair ? (isBad ? how : why ? e(why) : p(K.hint)) + `<div class="row">${b(K.a + 'on', isBad ? 'Try again' : K.go, 'red')}</div>` : (why ? e(why) : p(K.big ? 'Pair once, at your laptop. Then only this phone can see its screen and camera.' : 'Pair once, at your laptop. Then only this phone can look.')) + `<div class="row">${b(K.a + 'pair', 'Pair this phone', 'red')}</div>`);
};
const drawn = new WeakMap(), draw = () => { const b = $('#' + K.box); if (!b) return; const h = box(); if (drawn.get(b) !== h) { drawn.set(b, h); b.innerHTML = h; b.dataset.st = st; b.dataset.pair = pair ? 1 : ''; b.dataset.why = why ? 1 : ''; b.classList.toggle('big', isBig); } if (go) STEPS.put(b.querySelector('.jgat'), go); const i = b.querySelector('.jvin'), v = round?.seen && !isStraight() ? paper : video; if (i && i.firstChild !== v) { i.replaceChildren(v); if (v === video) video.play().catch(() => {}); } };
document.addEventListener('visibilitychange', () => document.hidden ? away() : wake()); addEventListener('hashchange', () => location.hash === '#jarvis' ? wake() : away()); addEventListener('pagehide', away);
return { id:() => ID, ready:() => !!pair && isRead && st === 'off', on:() => st === 'off' && look().catch(() => { go?.bad('That did not work. Try again.'); close(); show('off', 'That did not work. Try again.'); }), off:() => stop(), isOn:() => isCam() || st === 'stopping', start(c, f, id) { C = c; one = f; ID = id; }, html:() => !window.isSecureContext || !window.PHONE_CLOUD?.url ? '' : `<section class="jcam ${K.box}" id="${K.box}" aria-label="${K.title}"></section>`, draw() { draw(); if (!isRead) load().then(() => { draw(); wake(); }); else wake(); },
  ACT:{ [K.a + 'pair']:() => doPair().catch(() => show('off', 'Pairing did not work. Try again.')), [K.a + 'on']:() => look().catch(() => { go?.bad('That did not work. Try again.'); close(); show('off', 'That did not work. Try again.'); }), [K.a + 'off']:() => stop(), [K.a + 'big']:b => { if (!isBig) big(true); else if (b?.classList.contains('jvout')) big(false); },
    [K.a + 'save']:async () => { const v = round?.seen && !isStraight() ? paper : video, c = document.createElement('canvas'); c.width = v.videoWidth || v.width; c.height = v.videoHeight || v.height; if (!c.width) return; c.getContext('2d').drawImage(v, 0, 0); const blob = await new Promise(r => c.toBlob(r, 'image/png')); const f = new File([blob], K.file + new Date().toISOString().slice(0, 19).replace(/[T:]/g, '-') + '.png', { type:'image/png' }); const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); C.toast('Saved on this phone.'); } } };
};
window.JARVIS_CAM = make({ box:'jvcam', a:'jvcam', before:'', title:'Camera', ico:'<path d="M4 8.500A2.500 2.500 0 0 1 6.500 6H8l1.500-2h5L16 6h1.500A2.500 2.500 0 0 1 20 8.500v8a2.500 2.500 0 0 1-2.500 2.500h-11A2.500 2.500 0 0 1 4 16.500z"/><circle cx="12" cy="12.500" r="3.500"/>', alt:'What your laptop’s camera sees', off:'The camera is off.', hint:'What your laptop sees', go:'Turn on', stop:'Turn off', file:'laptop-camera-' });
window.JARVIS_SCREEN = make({ box:'jvscr', a:'jvscr', before:'screen-', title:'Laptop screen', ico:'<rect x="3.500" y="5" width="17" height="11" rx="2"/><path d="M2 19.500h20M10.500 9l4 1.800-4 1.700z"/>', alt:'Your laptop’s screen, live', off:'The live screen is off.', hint:'Live, also while it works', go:'See screen', stop:'Stop', file:'laptop-screen-', big:1 });
})();

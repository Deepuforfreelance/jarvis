/* Stands in for the parts Claude gives the page (saving, photos, downloads, calendar), using your own Supabase.
   With no address in config.js it runs as a test page: sample data, kept in memory only. */
(() => {
const CFG = window.PHONE_CLOUD || {}, APP = 'Jarvis', MINE = CFG.only ? '&or=(data->>jv.eq.1,and(col.eq.lists/know,id.eq.jarvisshot))' : '', DEMO = !CFG.url, $ = s => document.querySelector(s), wait = ms => new Promise(r => setTimeout(r, ms)), err = (code, m) => Object.assign(new Error(m || code), { code });
const KEY = 'phone-session', PASS = 'phone-pass', store = { get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set(k, v) { try { v ? localStorage.setItem(k, JSON.stringify(v)) : localStorage.removeItem(k); } catch {} } };
let ses = null, refreshing = null, key = null, salt = '', writing = Promise.resolve();
// With a passcode, the saved sign-in is encrypted with a key made from it, so nothing opens without the code.
const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))), un64 = t => Uint8Array.from(atob(t), c => c.charCodeAt(0));
const makeKey = async (code, s) => crypto.subtle.deriveKey({ name:'PBKDF2', hash:'SHA-256', salt:un64(s), iterations:400000 }, await crypto.subtle.importKey('raw', new TextEncoder().encode(code), 'PBKDF2', false, ['deriveKey']), { name:'AES-GCM', length:256 }, false, ['encrypt', 'decrypt']);
const openBox = async (x, k) => JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name:'AES-GCM', iv:un64(x.iv) }, k, un64(x.ct))));
const disk = { async get() { const x = store.get(KEY); if (!x?.ct) return x; try { return key ? await openBox(x, key) : null; } catch { return null; } },
  set(v) { return writing = writing.then(async () => { if (!v || !key) return store.set(KEY, v); const iv = crypto.getRandomValues(new Uint8Array(12)); store.set(KEY, { salt, iv:b64(iv), ct:b64(await crypto.subtle.encrypt({ name:'AES-GCM', iv }, key, new TextEncoder().encode(JSON.stringify(v)))) }); }).catch(() => {}); } };

// ---------- a copy on this device, so the phone opens and saves without internet ----------
// Encrypted with the passcode's key when there is one. 'docs' is everything as last known; each 'o:' record is a change not sent yet.
const box = (() => {
  let dbp = null; const mem = new Map(), base = () => dbp = dbp || new Promise((ok, no) => { const q = indexedDB.open('phone', 1); q.onupgradeneeded = () => q.result.createObjectStore('b'); q.onsuccess = () => ok(q.result); q.onerror = () => { dbp = null; no(q.error); }; });
  const run = async (mode, f) => { const d = await base(); return new Promise((ok, no) => { const t = d.transaction('b', mode), q = f(t.objectStore('b')); t.oncomplete = () => ok(q?.result); t.onerror = t.onabort = () => no(t.error); }); };
  const seal = async v => { const t = new TextEncoder().encode(JSON.stringify(v)); if (!key) return { p:t }; const iv = crypto.getRandomValues(new Uint8Array(12)); return { iv, ct:await crypto.subtle.encrypt({ name:'AES-GCM', iv }, key, t) }; };
  const unseal = async x => { if (!x) return null; if (x.p) return JSON.parse(new TextDecoder().decode(x.p)); if (!key) return null; try { return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name:'AES-GCM', iv:x.iv }, key, x.ct))); } catch { return null; } };
  const count = () => { const n = [...mem.keys()].filter(k => k.startsWith('o:')).length; store.set('phone-unsent', n || null); return n; };
  return { mem, count, async put(k, v) { mem.set(k, v); if (k.startsWith('o:')) count(); const x = await seal(v); if (mem.get(k) !== v) return; await run('readwrite', b => b.put(x, k)); }, async del(k) { mem.delete(k); if (k.startsWith('o:')) count(); await run('readwrite', b => b.delete(k)); },
    async all() { const ks = await run('readonly', b => b.getAllKeys()), vs = await run('readonly', b => b.getAll()); for (let i = 0; i < ks.length; i++) { const v = await unseal(vs[i]); if (v) mem.set(ks[i], v); } count(); return mem; },
    async again() { for (const [k, v] of [...mem]) { const x = await seal(v); await run('readwrite', b => b.put(x, k)); } }, async clear() { mem.clear(); store.set('phone-unsent', null); try { await run('readwrite', b => b.clear()); } catch {} } };
})();

// ---------- sign-in ----------
const auth = async (path, body) => { let r; try { r = await fetch(CFG.url + '/auth/v1/' + path, { method:'POST', headers:{ apikey:CFG.key, 'Content-Type':'application/json', ...(ses && path === 'logout?scope=local' ? { Authorization:'Bearer ' + ses.at } : {}) }, body:JSON.stringify(body || {}) }); } catch { throw err('unavailable'); } const j = await r.json().catch(() => ({})); if (!r.ok) throw err(r.status === 429 ? 'slow' : r.status >= 500 ? 'unavailable' : 'denied', j.msg || j.error_description); return j; };
const keep = j => { ses = { at:j.access_token, rt:j.refresh_token, exp:Date.now() + j.expires_in * 1000, id:j.user.id }; disk.set(ses); return ses; };
async function token(force) {
  const d = await disk.get(); if (d && ses && d.id === ses.id && d.exp > ses.exp) ses = d;
  if (!ses) throw err('signed_out'); if (!force && ses.exp - Date.now() > 60000) return ses.at;
  refreshing = refreshing || auth('token?grant_type=refresh_token', { refresh_token:ses.rt }).then(keep).catch(e => { if (e.code === 'denied') { ses = null; gate('Please sign in again.'); } throw e; }).finally(() => { refreshing = null; });
  return (await refreshing).at;
}
async function api(path, o = {}, again) {
  const t = await token(again); let r; try { r = await fetch(CFG.url + path, { ...o, headers:{ apikey:CFG.key, Authorization:'Bearer ' + t, ...(o.headers || {}) } }); } catch { throw err('unavailable'); }
  if (r.status === 401 && !again) return api(path, o, true); if (!r.ok) throw Object.assign(err(r.status === 413 ? 'quota_exceeded' : 'unavailable', 'Error ' + r.status), { status:r.status }); return r;
}

// ---------- saving ----------
const cols = {}, col = p => cols[p] = cols[p] || { d:new Map(), on:[] }, T = '/rest/v1/phone_docs', JS = { 'Content-Type':'application/json' };
let rev = 0, loaded = false, busy = {}, syncing = null;
const snap = p => ({ docs:[...col(p).d].filter(([, v]) => !v.gone).map(([id, v]) => ({ id, exists:true, data:() => structuredClone(v.data) })), metadata:{ fromCache:false } }), fire = p => col(p).on.forEach(f => f(snap(p)));
const take = (r, hit) => { rev = Math.max(rev, r.rev); const c = col(r.col), o = c.d.get(r.id); if (busy[r.col + '/' + r.id] || (o && o.rev >= r.rev)) return; const w = box.mem.get('o:' + r.col + '/' + r.id);
  if (w && r.rev > w.rev) { const m = r.gone || w.data === null ? w.data : merge(w.was, w.data, r.data); box.put('o:' + r.col + '/' + r.id, { ...w, data:m, was:r.gone ? null : r.data, rev:r.rev }).catch(() => {}); c.d.set(r.id, { data:m, gone:m === null, rev:r.rev }); } else c.d.set(r.id, { data:r.data, gone:r.gone, rev:r.rev }); hit.add(r.col); };
// The same record changed here and on another device: keep both. Fields only one side touched are taken from that side; two different texts are joined.
const canon = v => JSON.stringify(v, (k, x) => x && typeof x === 'object' && !Array.isArray(x) ? Object.fromEntries(Object.entries(x).sort((a, b) => a[0] < b[0] ? -1 : 1)) : x), same = (a, b) => canon(a) === canon(b), plain = x => x && typeof x === 'object' && !Array.isArray(x);
function merge(was, mine, theirs, k) {
  if (same(mine, theirs) || same(theirs, was)) return mine; if (same(mine, was)) return theirs;
  if (plain(mine) && plain(theirs)) { const o = {}, w = plain(was) ? was : {}; for (const f of new Set([...Object.keys(theirs), ...Object.keys(mine)])) { const v = merge(w[f], mine[f], theirs[f], f); if (v !== undefined) o[f] = v; } return o; }
  if (k === 'text' && typeof mine === 'string' && typeof theirs === 'string') { if (mine.includes(theirs)) return mine; if (theirs.includes(mine)) return theirs; const b = typeof was === 'string' ? was : ''; return b && mine.startsWith(b) && theirs.startsWith(b) ? theirs.trimEnd() + '\n' + mine.slice(b.length).trim() : theirs.trimEnd() + '\n' + mine; }
  if (Array.isArray(mine) && Array.isArray(theirs)) { const w = new Set((Array.isArray(was) ? was : []).map(canon)), m = mine.map(canon), t = theirs.map(canon); return [...theirs.filter((x, i) => m.includes(t[i]) || !w.has(t[i])), ...mine.filter((x, i) => !t.includes(m[i]) && !w.has(m[i]))]; }
  return mine;
}
async function pull() {
  const hit = new Set(), from = loaded ? Math.max(0, rev - 50) : 0; let last = from;
  for (;;) { const L = await (await api(`${T}?select=col,id,data,gone,rev&rev=gt.${last}&col=neq.lists/backup${MINE}&order=rev&limit=500${loaded ? '' : '&gone=is.false'}`)).json(); L.forEach(r => take(r, hit)); if (L.length < 500) break; last = L[L.length - 1].rev; }
  const first = !loaded; loaded = true; for (const p of first ? Object.keys(cols) : hit) fire(p); lastPull = Date.now(); if (first || hit.size) saveCopy(); if (box.count()) send();
}
const sync = () => syncing = syncing || pull().finally(() => { syncing = null; });
let lastPull = 0, copyT = 0; const copy = () => { clearTimeout(copyT); copyT = 0; if (DEMO || !loaded || !ses) return Promise.resolve(); return box.put('docs', { who:ses.id, rev, rows:Object.entries(cols).flatMap(([p, c]) => [...c.d].map(([id, v]) => [p, id, v.data, v.gone, v.rev])) }).catch(() => {}); }, saveCopy = () => { copyT = copyT || setTimeout(copy, 1200); };
// A change is kept on this device first, then sent. It waits here while there is no internet.
let sending = null, tick = 0; const says = () => dispatchEvent(new Event('phone-unsent'));
let write = async (p, id, data) => {
  const k = 'o:' + p + '/' + id, now = col(p).d.get(id), w = box.mem.get(k); col(p).d.set(id, { data, gone:data === null, rev:now?.rev || 0 });
  const e = { p, id, data, was:w ? w.was : now && !now.gone ? now.data : null, rev:w ? w.rev : now?.rev || 0, n:++tick }; try { await box.put(k, e); } catch { box.mem.set(k, e); await send(); if (box.mem.get(k) === e) throw err('unavailable'); }
  fire(p); saveCopy(); says(); send();
};
const send = () => sending = sending || (async () => {
  for (const k of [...box.mem.keys()].filter(k => k.startsWith('o:'))) for (;;) {
    const e = box.mem.get(k); if (!e || !ses) break; if (Date.now() - lastPull > 30000) { await sync(); continue; } const c = e.p + '/' + e.id; busy[c] = 1; let r;
    try { [r] = await (await api(T + '?on_conflict=user_id,col,id&select=rev', { method:'POST', headers:{ ...JS, Prefer:'resolution=merge-duplicates,return=representation' }, body:JSON.stringify([{ user_id:ses.id, col:e.p, id:e.id, data:e.data, gone:e.data === null }]) })).json(); }
    catch (x) { delete busy[c]; if (x.status >= 400 && x.status < 500) { console.warn('not accepted', x.status); break; } throw x; }
    delete busy[c]; const o = col(e.p).d.get(e.id), L = box.mem.get(k); if (o) o.rev = Math.max(o.rev, r.rev); if (L && L.n !== e.n) { await box.put(k, { ...L, was:e.data, rev:r.rev }).catch(() => {}); continue; } await box.del(k).catch(() => {}); break;
  } saveCopy();
})().catch(() => {}).finally(() => { sending = null; says(); });
// Only this record, for a page that waits for an answer: asking for everything each second would fetch far too much.
// on: hears how much of it has arrived.
const counted = async (q, on) => { const R = q.body.getReader(), D = new TextDecoder(); let s = ''; for (;;) { const { value, done } = await R.read(); if (done) return JSON.parse(s + D.decode()); s += D.decode(value, { stream:true }); on(s.length); } };
const one = async (id, at = '', on) => { if (DEMO || !loaded || !ses) return; const k = rev, hit = new Set(), q = await api(`${T}?select=col,id,data,gone,rev&rev=gt.0&col=eq.${encodeURIComponent(at)}&id=eq.${encodeURIComponent(id)}&limit=1`), [r] = on && q.body ? await counted(q, on) : await q.json(); if (r) take(r, hit); rev = k; for (const p of hit) fire(p); if (hit.size) saveCopy(); };
window.PHONE_SYNC = { one, shot:() => { const v = col('lists/know').d.get('jarvisshot'); return v && !v.gone ? v.data : null; }, noShot:() => write('lists/know', 'jarvisshot', { at:Date.now(), img:'' }), waiting:() => box.count(), async photo(id, get) { const h = box.mem.get('wall'); if (h?.id === id) return (await fetch(h.url)).blob(); const b = await get(); const f = new FileReader(), url = await new Promise((ok, no) => { f.onload = () => ok(f.result); f.onerror = no; f.readAsDataURL(b); }); if (!DEMO) box.put('wall', { id, url }).catch(() => {}); return b; } };
// The locked backup goes straight to the database: no device keeps or downloads it.
if (!DEMO) window.PHONE_BACKUP = { async put(data) { if (!loaded || Date.now() - lastPull > 60000) await sync(); await api(T + '?on_conflict=user_id,col,id', { method:'POST', headers:{ ...JS, Prefer:'resolution=merge-duplicates,return=minimal' }, body:JSON.stringify([{ user_id:ses.id, col:'lists/backup', id:'latest', data, gone:false }]) }); } };
const strip = p => p.replace(/^data\/users\/[^/]+\/?/, '');
const db = { collection:full => { const p = strip(full); return { limit() { return this; }, onSnapshot(f) { col(p).on.push(f); if (loaded) setTimeout(() => f(snap(p))); return () => { col(p).on = col(p).on.filter(x => x !== f); }; }, doc:id => ({ set:v => write(p, id, JSON.parse(JSON.stringify(v))), delete:() => write(p, id, null) }) }; } };

// ---------- photos and files ----------
const S = '/storage/v1/object/', B = 'phone-files', urls = {}, okId = id => /^[\w.-]+$/.test(id || '');
const EXT = { 'image/jpeg':'jpg', 'image/png':'png', 'image/webp':'webp', 'image/gif':'gif', 'image/heic':'heic', 'application/pdf':'pdf', 'application/json':'json', 'text/csv':'csv', 'text/markdown':'md' }, mem = {};
const assets = DEMO ? { async upload(b) { const id = crypto.randomUUID(); mem[id] = URL.createObjectURL(b); return { id }; }, async delete(id) { delete mem[id]; } } : {
  async upload(b) { const id = crypto.randomUUID() + '.' + (EXT[b.type] || 'txt'); await api(`${S}${B}/${ses.id}/${id}`, { method:'POST', headers:{ 'Content-Type':EXT[b.type] ? b.type : 'text/plain' }, body:b }); return { id }; },
  async delete(id) { if (okId(id)) await api(S + B, { method:'DELETE', headers:JS, body:JSON.stringify({ prefixes:[ses.id + '/' + id] }) }); } };
async function link(id) { if (DEMO) return mem[id] || ''; if (!okId(id)) return ''; const u = urls[id]; if (u && u.till > Date.now()) return u.url; const j = await (await api(`${S}sign/${B}/${ses.id}/${id}`, { method:'POST', headers:JS, body:'{"expiresIn":3600}' })).json(); urls[id] = { url:CFG.url + '/storage/v1' + j.signedURL, till:Date.now() + 3e6 }; return urls[id].url; }
window.PHONE_CLOUD_LINK = link;
new MutationObserver(() => document.querySelectorAll('img[data-blob]:not([data-on])').forEach(e => { e.dataset.on = 1; link(e.dataset.blob).then(u => { if (u) e.src = u; }).catch(() => { delete e.dataset.on; }); })).observe(document.documentElement, { childList:true, subtree:true });
document.addEventListener('click', e => {
  const f = e.target.closest?.('[data-file]'); if (f) { e.preventDefault(); const w = window.open('', '_blank'); link(f.dataset.file).then(u => { if (w && u) { w.opener = null; w.location = u; } else if (u) location.href = u; else w?.close(); }).catch(() => w?.close()); }
  if (e.target.closest?.('[data-a=signout]')) (async () => { if (!DEMO) { if (box.count()) await Promise.race([send(), wait(6000)]); if (box.count() && !await unsent('Sign out')) return; await auth('logout?scope=local').catch(() => {}); await disk.set(null); store.set(PASS, null); await box.clear(); } location.hash = ''; location.reload(); })();
}, true);
const downloads = { async save({ filename, data }) { const f = new File([data], filename, { type:'application/json' }); if (/iPhone|iPad/.test(navigator.userAgent) && navigator.canShare?.({ files:[f] })) { try { return await navigator.share({ files:[f] }); } catch (e) { if (e.name === 'AbortError') return; throw e; } } const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = filename; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); } };

// ---------- google calendar: opens it with everything filled in ----------
const mcp = { async callTool(s, t, e) { if (t !== 'create_event') throw err('server_not_connected'); const d = x => x.replace(/[-:]/g, '').slice(0, e.allDay ? 8 : 15), q = new URLSearchParams({ action:'TEMPLATE', text:e.summary, dates:d(e.startTime) + '/' + d(e.endTime) }); if (e.recurrenceData) q.set('recur', e.recurrenceData[0]); const a = document.createElement('a'); a.href = 'https://calendar.google.com/calendar/render?' + q; a.target = '_blank'; a.rel = 'noopener'; a.click(); } };

// ---------- the first screen ----------
let open; const inside = new Promise(r => { open = r; });
const page = h => { const g = $('#gate'); up = true; g.onkeydown = null; g.innerHTML = `<div class="gate">${'<img class="glogo" src="icon-180.png" alt="">'}${h}</div>`; if (g.open) g.close(); g.showModal(); return g; };
let up = false; { const g = $('#gate'); g.addEventListener('cancel', e => e.preventDefault()); g.addEventListener('close', () => { if (up && !g.open) setTimeout(() => { if (up && !g.open) g.showModal(); }); }); }
const cover = on => document.documentElement.classList.toggle('covered', on);
function enter() { up = false; $('#gate').close(); $('#gate').innerHTML = ''; cover(false); open(); }
function gate(msg) {
  const g = page(`<h1>${APP}</h1><form id="gin"><label>Email<input id="gmail" name="email" type="email" autocomplete="username" autocapitalize="none" spellcheck="false" required></label><label>Password<input id="gpass" name="password" type="password" autocomplete="current-password" required></label><p class="err" role="alert" id="gerr">${msg || ''}</p><button class="main">Sign in</button></form>`);
  g.querySelector('#gin').onsubmit = async e => { e.preventDefault(); e.stopPropagation(); const b = g.querySelector('button'), m = g.querySelector('#gerr'); b.disabled = true; b.textContent = 'Signing in…'; m.textContent = '';
    try { keep(await auth('token?grant_type=password', { email:$('#gmail').value.trim(), password:$('#gpass').value })); $('#gpass').value = ''; if (!key) store.set(PASS, null); if (!store.get(PASS)) { await writing; return askPass(true, loaded ? null : begin); } if (box.mem.get('docs') && box.mem.get('docs').who !== ses.id) { await box.clear(); return location.reload(); } if (loaded) { sync().catch(() => {}); return enter(); } await begin(); }
    catch (x) { m.textContent = { denied:'That email or password is not right.', slow:'Too many tries. Wait a few minutes, then try again.' }[x.code] || 'It could not connect. Check your internet, then try again.'; b.disabled = false; b.textContent = 'Sign in'; } };
}
const lost = n => `${n} ${n === 1 ? 'change' : 'changes'} made without internet ${n === 1 ? 'was' : 'were'} not sent yet and will be lost.`;
const unsent = what => new Promise(r => { page(`<h1>Wait</h1><p>${lost(box.count())} Connect to the internet first to keep ${box.count() === 1 ? 'it' : 'them'}.</p><button class="main" id="uno">Go back</button><button id="uyes">${what} anyway</button>`); $('#uno').onclick = () => { enter(); r(false); }; $('#uyes').onclick = () => r(true); });
async function begin() {
  const m = await box.all().catch(() => box.mem), h = m.get('docs');
  if (h && h.who === ses.id) {
    for (const [p, id, data, gone, v] of h.rows) col(p).d.set(id, { data, gone, rev:v }); for (const e of [...m.values()].filter(e => e.n)) { tick = Math.max(tick, e.n); const o = col(e.p).d.get(e.id); col(e.p).d.set(e.id, { data:e.data, gone:e.data === null, rev:o?.rev || e.rev }); }
    rev = h.rev; loaded = true; for (const p in cols) fire(p); enter(); sync().catch(() => {}); return;
  } if (h) await box.clear();
  page(`<h1>${APP}</h1><p class="mut" role="status">Opening…</p>`);
  for (;;) { try { await sync(); break; } catch (e) { if (!ses) return; $('#gate .mut').textContent = 'It could not connect. Trying again…'; await wait(4000); } }
  if (CFG.only || [...col('').d.values(), ...col('lists/days').d.values()].some(v => !v.gone)) return enter();
  const g = page('<h1>Bring in your data</h1><p class="mut">This phone is empty. Choose the move file from your laptop, or start fresh.</p><label class="btn main">Choose the file<input type="file" id="gfile" accept="application/json,.json"></label><button id="gnew">Start empty</button><p class="err" role="alert" id="gerr"></p>');
  $('#gnew').onclick = enter;
  $('#gfile').onchange = async e => { const m = $('#gerr'); try {
    const j = JSON.parse(await e.target.files[0].text()), L = j.docs; if (j.phone !== 1 || !Array.isArray(L) || !L.length || L.some(x => typeof x.col !== 'string' || typeof x.id !== 'string' || !x.data)) throw err('bad');
    for (let i = 0; i < L.length; i += 25) { m.textContent = `Copying ${Math.min(i + 25, L.length)} of ${L.length}…`; await api(T + '?on_conflict=user_id,col,id', { method:'POST', headers:{ ...JS, Prefer:'resolution=merge-duplicates,return=minimal' }, body:JSON.stringify(L.slice(i, i + 25).map(x => ({ user_id:ses.id, col:x.col, id:x.id, data:x.data, gone:false }))) }); }
    await sync(); enter();
  } catch (x) { m.textContent = x.code === 'unavailable' ? 'The connection broke. Choose the file again; nothing is doubled.' : 'This is not the move file.'; e.target.value = ''; } };
}
// ---------- passcode ----------
const dots = n => Array.from({ length:6 }, (_, i) => `<i class="${i < n ? 'on' : ''}"></i>`).join('');
function pad({ title, sub = '', foot = '', done }) {
  let code = '', off = false; const g = page(`<h1 class="ptitle">${title}</h1><p class="mut psub" id="psub" role="status">${sub}</p><div class="pdots" id="pdots6" role="img" aria-label="0 of 6 digits">${dots(0)}</div><div class="pkeys">${[1, 2, 3, 4, 5, 6, 7, 8, 9, '', 0, 'x'].map(k => k === '' ? '<span></span>' : `<button type="button" data-n="${k}" ${k === 'x' ? 'aria-label="Delete the last digit" class="pdel"' : ''}>${k === 'x' ? '⌫' : k}</button>`).join('')}</div>${foot}`);
  const say = t => { const e = $('#psub'); if (e) e.textContent = t; }, show = () => { const e = $('#pdots6'); if (e) { e.innerHTML = dots(code.length); e.setAttribute('aria-label', code.length + ' of 6 digits'); } };
  const hit = async k => { if (off) return; if (k === 'x') code = code.slice(0, -1); else if (code.length < 6) code += k; show(); if (code.length < 6) return; off = true; await wait(90); const c = code; code = ''; await done(c, say); off = false; show(); };
  g.querySelectorAll('[data-n]').forEach(b => { b.onclick = () => hit(b.dataset.n); }); g.onkeydown = e => { if (/^\d$/.test(e.key)) hit(e.key); else if (e.key === 'Backspace') hit('x'); }; return g;
}
function lock(then) {
  if (!store.get(PASS)) return; cover(false); const left = () => Math.ceil(((store.get(PASS)?.until || 0) - Date.now()) / 1000);
  const g = pad({ title:'Enter passcode', sub:left() > 0 ? `Too many tries. Wait ${left()} seconds.` : '', foot:'<button type="button" class="quiet" id="pforgot">Forgot passcode?</button>', async done(c, say) {
    const p = store.get(PASS) || {}, x = store.get(KEY); if (left() > 0) return say(`Too many tries. Wait ${left()} seconds.`); if (!x?.ct) return out();
    let k, v; try { k = await makeKey(c, x.salt); v = await openBox(x, k); } catch { const n = (p.n || 0) + 1; if (n >= 10) return out('Ten wrong passcodes. Sign in with your password.'); store.set(PASS, { ...p, n, until:n >= 5 ? Date.now() + 60000 : 0 }); $('#pdots6')?.classList.add('no'); setTimeout(() => $('#pdots6')?.classList.remove('no'), 400); return say(n >= 5 ? `Wrong passcode. Wait 60 seconds. ${10 - n} ${n === 9 ? 'try' : 'tries'} left.` : 'Wrong passcode. Try again.'); }
    key = k; salt = x.salt; store.set(PASS, { ...p, n:0, until:0 }); if (!ses) ses = v; then ? await then() : enter(); } });
  $('#pforgot').onclick = () => { page(`<h1>Forgot passcode</h1><p>Sign in with your email and password, then set a new passcode. ${store.get('phone-unsent') ? lost(store.get('phone-unsent')) : 'Nothing you saved is lost.'}</p><button class="main" id="pyes">Use my password</button><button id="pno">Go back</button>`); $('#pyes').onclick = () => out(); $('#pno').onclick = () => lock(then); };
  return g;
}
async function out(msg) { ses = null; key = null; await disk.set(null); store.set(PASS, null); await box.clear(); if (loaded) return location.reload(); gate(msg); }
function askPass(first, then) {
  let one = ''; const back = () => then ? then() : enter();
  pad({ title:first ? 'Set a passcode' : 'New passcode', sub:'Six digits, for this device.', foot:`<button type="button" class="quiet" id="pskip">${first ? 'Not now' : 'Cancel'}</button>`, async done(c, say) {
    if (!one) { if (/^(\d)\1{5}$/.test(c) || '01234567890'.includes(c) || '09876543210'.includes(c)) return say('That one is easy to guess. Choose another.'); one = c; return say('Enter it again.'); }
    if (one !== c) { one = ''; return say('They did not match. Choose it again.'); }
    const s = b64(crypto.getRandomValues(new Uint8Array(16))), k = await makeKey(c, s); await writing; key = k; salt = s; store.set(PASS, { after:store.get(PASS)?.after ?? 1, n:0 }); await disk.set(ses); await box.again().catch(() => {}); if (!store.get(KEY)?.ct) { key = null; store.set(PASS, null); return say('It could not be saved on this device.'); } await back(); again(); } });
  $('#pskip').onclick = back;
}
const again = () => dispatchEvent(new HashChangeEvent('hashchange'));
const confirmOld = then => store.get(PASS) ? lock(async () => then()) : then();
window.PHONE_PASS = { html() { if (DEMO) return ''; const p = store.get(PASS), A = [[0, 'At once'], [1, 'After 1 minute'], [5, 'After 5 minutes']]; return `<section class="card"><h2>Passcode</h2>${p ? `<div class="row between"><span><b>On for this device</b><br><small>Asked when you open the app or press Lock</small></span><button data-a="passnew">Change</button></div><label for="passafter" style="display:block;margin:14px 0 6px">Lock when I leave the app</label><select id="passafter">${A.map(([v, t]) => `<option value="${v}" ${v === p.after ? 'selected' : ''}>${t}</option>`).join('')}</select><button class="quiet" data-a="passoff" style="margin-top:10px">Turn off passcode</button>` : '<div class="row between"><span><b>Off</b><br><small>Six digits, set on each device</small></span><button class="main" data-a="passnew">Set a passcode</button></div>'}</section>`; } };
document.addEventListener('change', e => { if (e.target.id === 'passafter') store.set(PASS, { ...store.get(PASS), after:+e.target.value }); }, true);
document.addEventListener('click', e => { const a = e.target.closest?.('[data-a]')?.dataset.a; if (DEMO || !ses) return;
  if (a === 'lock' && store.get(PASS)) { e.preventDefault(); e.stopPropagation(); $('#shade').hidden = true; lock(); }
  if (a === 'passnew') confirmOld(() => askPass(false)); if (a === 'passoff') confirmOld(async () => { key = null; store.set(PASS, null); await disk.set(ses); await box.again().catch(() => {}); enter(); again(); }); }, true);
let leftAt = 0; document.addEventListener('visibilitychange', () => { const p = store.get(PASS); if (DEMO || !p || !loaded || up) return; if (document.visibilityState === 'hidden') { leftAt = Date.now(); cover(true); if (!p.after) lock(); } else if (leftAt && Date.now() - leftAt >= p.after * 60000) lock(); else cover(false); });
addEventListener('storage', e => { if (!DEMO && (e.key === PASS && !e.newValue !== !e.oldValue || e.key === KEY && !e.newValue)) location.reload(); });

function test() {
  const has = [['Saving on this phone', () => { localStorage.setItem('t', 1); localStorage.removeItem('t'); return true; }], ['Pop-up forms', () => !!HTMLDialogElement.prototype.showModal], ['Secure connection', () => !!crypto.randomUUID && isSecureContext], ['Page layout', () => CSS.supports('height:1dvh') && CSS.supports('selector(:has(a))') && CSS.supports('container-type:inline-size')], ['Diary reader', () => new RegExp('(?<=a)b').test('ab')], ['Photos', () => typeof createImageBitmap === 'function'], ['Sound for alarms', () => typeof AudioContext === 'function']].map(([n, f]) => { let k = false; try { k = f(); } catch {} return [n, k]; }), bad = has.filter(x => !x[1]).length, v = (navigator.userAgent.match(/OS (\d+[_\d]*) like/) || [])[1]?.replace(/_/g, '.');
  page(`<h1>Test page</h1><p class="mut">${v ? 'iOS ' + v + '. ' : ''}${bad ? `${bad} of ${has.length} checks failed.` : `All ${has.length} checks passed.`}</p><ul class="gtest">${has.map(([n, k]) => `<li><span>${n}</span><b class="${k ? '' : 'late'}">${k ? 'Works' : 'Does not work'}</b></li>`).join('')}</ul><button class="main" id="ggo">Open the sample phone</button><p class="mut">Everything inside is made up. Nothing you type is kept.</p>`); $('#ggo').onclick = enter;
}
window.C = p => { const c = cols[strip(p)] = cols[strip(p)] || { d:new Map(), on:[] }; return { d:new Proxy({}, { set(_, k, v) { c.d.set(k, { data:v, rev:1 }); return true; }, get:(_, k) => c.d.get(k)?.data }) }; };
if (DEMO) { window.DEMO = true; loaded = true; write = async (p, id, data) => { col(p).d.set(id, { data, gone:data === null, rev:1 }); setTimeout(() => fire(p)); }; }
window.claude = { use:async n => { await inside; return { db, user:{ id:async () => DEMO ? 'u1' : ses?.id }, assets, downloads, mcp }[n] || null; } };
if (!DEMO) { const soon = () => { if (loaded && ses && document.visibilityState === 'visible') sync().catch(() => {}); }; setInterval(soon, 20000); addEventListener('focus', soon); addEventListener('online', soon); document.addEventListener('visibilitychange', () => { soon(); if (document.hidden) copy(); }); addEventListener('pagehide', copy); navigator.storage?.persist?.().catch(() => {});
  if ('serviceWorker' in navigator) { const old = !!navigator.serviceWorker.controller; navigator.serviceWorker.register('sw.js').then(r => { document.addEventListener('visibilitychange', () => { if (!document.hidden) r.update().catch(() => {}); }); }).catch(() => {}); navigator.serviceWorker.addEventListener('controllerchange', () => { if (!old) return; if (up && !document.querySelector('#gate input')?.value) return location.reload(); const t = $('#toast'); t.innerHTML = `<span>${APP} has an update.</span><button>Use it</button>`; t.querySelector('button').onclick = () => location.reload(); t.hidden = false; }); navigator.serviceWorker.addEventListener('message', e => { if (typeof e.data?.go === 'string' && /^[\w/-]*$/.test(e.data.go)) location.hash = e.data.go; }); } }
if (navigator.standalone || matchMedia('(display-mode:standalone)').matches) document.documentElement.classList.add('app-on');
document.documentElement.classList.toggle('haspass', !DEMO && !!store.get(PASS)); setInterval(() => document.documentElement.classList.toggle('haspass', !DEMO && !!store.get(PASS)), 1000);
if (DEMO) test(); else { const x = store.get(KEY); if (x?.ct && store.get(PASS)) lock(begin); else if (x && !x.ct) { ses = x; begin(); } else { store.set(PASS, null); gate(); } }
})();

/* The app around the page: it opens Jarvis and nothing else, and asks the database only for what belongs to Jarvis. */
(() => {
const $ = s => document.querySelector(s), items = new Map(), esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[c]));
let base = null, os = null, toastT = 0, last = ''; const quiet = () => { try { return !!localStorage.getItem('jarvis-quiet'); } catch { return false; } };
window.OS = () => ({ PAGE:{}, ACT:{}, SUBMIT:{}, after() {} });
const render = () => { const m = $('#main'), h = os.PAGE.jarvis().replace(/^<h1>Jarvis<\/h1>/, ''), at = document.activeElement?.id, y = scrollY; if (h !== last && os.keep?.(m, h)) last = h; else if (h !== last) { last = h; m.innerHTML = h; if (at === 'jvq') { const q = $('#jvq'); q?.focus({ preventScroll:true }); q?.setSelectionRange(q.value.length, q.value.length); } scrollTo(0, y); } os.after('jarvis'); };
const C = { esc, items, $, HELP:'<div class="help"><p>Please talk to someone now. <a href="tel:14416">Tele-MANAS 14416</a> is free in India, day and night. If you are in danger, call <a href="tel:112">112</a>.</p></div>', P:window.Parse,
  set:() => ({ id:'settings', jvq:quiet() }), list:k => [...items.values()].filter(x => x.k === k), render,
  save(x) { if (x.id === 'settings') { try { x.jvq ? localStorage.setItem('jarvis-quiet', 1) : localStorage.removeItem('jarvis-quiet'); } catch {} return x; } x.id = x.id || crypto.randomUUID(); items.set(x.id, x); base.doc(x.id).set(x).catch(() => C.toast('Not sent yet. Check your internet.')); render(); return x; },
  drop(id) { items.delete(id); base.doc(id).delete().catch(() => {}); render(); },
  toast(t, undo) { const b = $('#toast'); b.textContent = t; if (undo) { const u = document.createElement('button'); u.textContent = 'Undo'; u.onclick = () => { b.hidden = true; undo(); }; b.append(u); } b.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { b.hidden = true; }, 6000); },
  dialog(h) { const d = $('#dlg'); d.innerHTML = h; d.showModal(); } };
// This app's own address for alerts.
window.PHONE_ALERTS = { async get() { const key = window.PHONE_CLOUD?.push; if (!key || !('serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window)) return { why:/iPhone|iPad|iPod/.test(navigator.userAgent) ? 'Open Jarvis from its icon on your home screen first. Alerts work only there.' : 'This browser cannot receive alerts.' };
  if (await Notification.requestPermission() !== 'granted') return { why:'Alerts are blocked for this app. Allow them in your phone’s settings, then try again.' };
  const r = await navigator.serviceWorker.ready, s = await r.pushManager.getSubscription() || await r.pushManager.subscribe({ userVisibleOnly:true, applicationServerKey:Uint8Array.from(atob(key.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)) }), j = s.toJSON(); return { sub:{ endpoint:j.endpoint, keys:{ p256dh:j.keys.p256dh, auth:j.keys.auth } } }; } };
const doIt = (b, e) => { const a = b.dataset.a; if (a === 'close') return $('#dlg').close(); os.ACT[a]?.(b, e); };
document.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b || b.disabled || b.closest('#gate') || b.dataset.a === 'signout') return; e.preventDefault(); doIt(b, e); });
document.addEventListener('submit', e => { const f = e.target.dataset.f; if (!f) return; e.preventDefault(); os.SUBMIT[f]?.(e); });
addEventListener('hashchange', () => { if (location.hash !== '#jarvis') location.replace('#jarvis'); });
addEventListener('DOMContentLoaded', async () => {
  if (location.hash !== '#jarvis') history.replaceState(null, '', '#jarvis'); os = window.OS(C); const db = await window.claude.use('db'); let isIn = false;
  base = db.collection('data/users/me'); base.onSnapshot(s => { const had = new Set(items.keys()); for (const d of s.docs) { const v = d.data(); if (v.k === 'ask' && v.jv) { items.set(d.id, { ...v, id:d.id }); had.delete(d.id); } } for (const id of had) items.delete(id); isIn = true; $('#main').hidden = $('#foot').hidden = false; render(); });
  setTimeout(() => { if (!isIn) render(); }, 1500);
});
})();

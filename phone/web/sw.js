/* Keeps the app itself on the phone, so it opens without internet, and shows alerts while it is closed.
   build.py fills in the version and the file list. Your data is never handled here. */
const V = '__VERSION__', FILES = __FILES__, NAME = 'phone-' + V;
self.addEventListener('install', e => { e.waitUntil((async () => { const c = await caches.open(NAME); await Promise.all(FILES.map(async f => { const r = await fetch(f, { cache:'no-store' }); if (!r.ok) throw new Error(f); await c.put(f, r); })); await self.skipWaiting(); })()); });
self.addEventListener('activate', e => { e.waitUntil((async () => { for (const k of await caches.keys()) if (k.startsWith('phone-') && k !== NAME) await caches.delete(k); await self.clients.claim(); })()); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return; const f = u.pathname === '/' || u.pathname === '/index.html' ? './' : '.' + u.pathname; if (!FILES.includes(f)) return;
  e.respondWith(caches.open(NAME).then(c => c.match(f)).then(r => r || fetch(e.request)));
});
self.addEventListener('push', e => { let d = {}; try { d = e.data.json(); } catch {} e.waitUntil(self.registration.showNotification(String(d.h || '__APP__').slice(0, 120), { body:String(d.b || '').slice(0, 240), tag:String(d.id || 'phone'), icon:'icon-180.png', data:{ go:/^[\w/-]*$/.test(d.g || '') ? d.g : '' } })); });
self.addEventListener('notificationclick', e => { e.notification.close(); const go = e.notification.data?.go || ''; e.waitUntil((async () => { const L = await self.clients.matchAll({ type:'window', includeUncontrolled:true }); if (L[0]) { await L[0].focus().catch(() => {}); return L[0].postMessage({ go }); } return self.clients.openWindow('/' + (go ? '#' + go : '')); })()); });

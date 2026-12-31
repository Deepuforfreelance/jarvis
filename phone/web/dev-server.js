/* Local testing only. http://localhost:4798/ = the page with no account, nothing is kept.
   http://127.0.0.1:4798/ = the signed-in version against a stand-in Supabase: real Postgres rules (pglite, in memory) running database.sql. */
const http = require('http'), fs = require('fs'), path = require('path'), D = path.join(__dirname, process.env.DIST || 'dist-test');
const T = { js:'text/javascript', css:'text/css', html:'text/html; charset=utf-8', png:'image/png', jpg:'image/jpeg', mp4:'video/mp4', woff2:'font/woff2', webmanifest:'application/manifest+json', json:'application/json' }, SELF = 'http://127.0.0.1:' + (process.env.PORT || 4798);
const OWNER = { id:'11111111-1111-1111-1111-111111111111', email:'me@example.com' }, OTHER = { id:'22222222-2222-2222-2222-222222222222', email:'other@example.com' }, USERS = [OWNER, OTHER]; let db, down = false, offline = false, short = false, n = 0, rts = {};
const ready = (async () => {
  const { PGlite } = require('@electric-sql/pglite'); db = new PGlite();
  await db.exec(`create role anon; create role authenticated; create schema auth; create table auth.users(id uuid primary key, email text); insert into auth.users values ('${OWNER.id}','${OWNER.email}'),('${OTHER.id}','${OTHER.email}');
    create function auth.jwt() returns jsonb language sql stable as $$ select coalesce(current_setting('request.jwt', true), '{}')::jsonb $$; create function auth.uid() returns uuid language sql stable as $$ select (auth.jwt()->>'sub')::uuid $$;
    grant usage on schema auth, public to anon, authenticated; grant execute on all functions in schema auth to anon, authenticated; alter default privileges in schema public grant all on tables to anon, authenticated; alter default privileges in schema public grant all on sequences to anon, authenticated;`);
  const sql = fs.readFileSync(path.join(__dirname, 'database.sql'), 'utf8').replaceAll('__EMAIL__', OWNER.email).replace('__KEY_HASH__', require('crypto').createHash('sha256').update('test-key').digest('hex')); await db.exec(sql); await db.exec(sql); // twice: it must be safe to run again
})();
const as = (u, f) => db.transaction(async t => { await t.query(`select set_config('request.jwt', $1, true)`, [JSON.stringify(u ? { sub:u.id, email:u.email } : {})]); await t.exec(`set local role ${u ? 'authenticated' : 'anon'}`); return f(t); });
const who = q => { const [, id, exp] = (q.headers.authorization || '').match(/^Bearer (\d)\.(\d+)$/) || []; return id && +exp > Date.now() ? USERS[id - 1] : id ? 'old' : null; };
const give = u => { const rt = 'r' + ++n; rts[rt] = u; const s = short ? 2 : 3600; return { access_token:`${USERS.indexOf(u) + 1}.${Date.now() + s * 1000}`, refresh_token:rt, expires_in:s, user:{ id:u.id } }; };
http.createServer(async (q, r) => {
  const u = new URL(q.url, SELF), b = await new Promise(k => { const c = []; q.on('data', x => c.push(x)); q.on('end', () => k(Buffer.concat(c))); }), J = (s, o) => { r.writeHead(s, { 'Content-Type':'application/json' }); r.end(JSON.stringify(o)); }, p = u.pathname;
  try {
    if (p === '/ctl') { down = u.searchParams.has('down') || u.searchParams.has('offline'); offline = u.searchParams.has('offline'); short = u.searchParams.has('short'); if (u.searchParams.has('kill')) rts = {}; if (u.searchParams.has('wipe')) await db.exec('delete from public.phone_docs'); return J(200, {}); }
    if (/^\/(auth|rest)\//.test(p) && down) return q.socket.destroy(); await ready;
    if (p === '/auth/v1/token') { const x = JSON.parse(b); const w = u.searchParams.get('grant_type') === 'password' ? USERS.find(y => y.email === x.email && x.password === 'test-only') : rts[x.refresh_token]; delete rts[x.refresh_token]; return w ? J(200, give(w)) : J(400, { msg:'Invalid login credentials' }); }
    if (p.startsWith('/auth/')) return J(200, {});
    if (p === '/rest/v1/rpc/phone_feed') { const x = JSON.parse(b), w = who(q); return J(200, (await as(w === 'old' ? null : w, t => t.query('select public.phone_feed($1, $2::jsonb) n', [x.k, JSON.stringify(x.docs)]))).rows[0].n); }
    if (p === '/rest/v1/rpc/phone_ideas' || p === '/rest/v1/rpc/phone_idea') { const x = JSON.parse(b), one = p.endsWith('idea'); return J(200, (await as(null, t => one ? t.query('select public.phone_idea($1, $2, $3::jsonb) n', [x.k, x.idea, JSON.stringify(x.answer)]) : t.query('select public.phone_ideas($1) n', [x.k]))).rows[0].n); }
    if (p === '/rest/v1/phone_docs') { const w = who(q); if (w === 'old') return J(401, {});
      if (q.method === 'GET') { const id = u.searchParams.get('id')?.slice(3); if (id) return J(200, (await as(w, t => t.query(`select col,id,data,gone,rev::int from public.phone_docs where col = $2 and id = $1`, [id, (u.searchParams.get('col') || 'eq.').slice(3)]))).rows); const g = +u.searchParams.get('rev').slice(3), l = +u.searchParams.get('limit'); return J(200, (await as(w, t => t.query(`select col,id,data,gone,rev::int from public.phone_docs where rev > $1 ${u.searchParams.get('gone') ? 'and gone is false' : ''} ${u.searchParams.has('or') ? `and (data->>'jv' = '1' or col = 'lists/know' and id = 'jarvisshot')` : ''} order by rev limit $2`, [g, l]))).rows); }
      const out = await as(w, async t => { const o = []; for (const x of JSON.parse(b)) o.push((await t.query(`insert into public.phone_docs(user_id,col,id,data,gone) values ($1,$2,$3,$4,$5) on conflict (user_id,col,id) do update set data=excluded.data,gone=excluded.gone returning rev::int`, [x.user_id, x.col, x.id, x.data === null ? null : JSON.stringify(x.data), x.gone])).rows[0]); return o; }); return J(201, out); }
    const live = q.headers.host.startsWith('127.'), f = path.join(D, p === '/' ? 'index.html' : p); if (!f.startsWith(D) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    const H = Object.fromEntries(JSON.parse(fs.readFileSync(D + '/vercel.json')).headers[0].headers.map(h => [h.key, process.env.LIVE ? h.value.replace("connect-src 'self'", "connect-src 'self' " + process.env.LIVE.replace('https', 'wss')) : h.value])); let o = fs.readFileSync(f);
    if (live && p === '/config.js') o = `window.PHONE_CLOUD = { url:'${SELF}', key:'${process.env.LIVEKEY || 'public'}', push:'', only:'jarvis', live:'${process.env.LIVE || ''}' };`; if (offline) return q.socket.destroy();
    r.writeHead(200, { ...H, 'Content-Type':T[f.split('.').pop()] || 'text/plain' }); r.end(o);
  } catch (e) { J(/row-level|permission denied|not allowed/.test(e.message) ? 403 : 500, { message:e.message }); }
}).listen(+process.env.PORT || 4798, '127.0.0.1');
require('http'); ready.then(() => console.log('ready'), e => { console.error('SETUP FAILED', e.message); process.exit(1); });

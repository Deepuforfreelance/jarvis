/* Outside Claude only: Jarvis, who works the laptop. A request is saved in your own database; Jarvis on the laptop looks there every few seconds and writes back what it does.
   A request is an item { k:'ask', jv:1, title, st, ctx } so the laptop's key can read and answer it (web/feeds.sql). ctx holds JSON: { jarvis:1, stop, ans:{ q, a } }. */
(() => {
const $ = s => document.querySelector(s); let C, esc, text = '', cur = '', timer = 0, spoken = new Set();
const BALL = '<svg class="jvb" viewBox="-36 -36 72 72" aria-hidden="true"><circle r="34" fill="#061018"/><circle r="33" fill="none" stroke="#9fe8ff" stroke-opacity=".4" stroke-width="2"/><g fill="none" stroke-width="4.5"><path class="ja" d="M23.5 8.600A25 25 0 1 1 13.200-21.200" stroke="#9fe8ff"/><path class="jb" d="M-16-5.800A17 17 0 0 1 16-5.800" stroke="#ffb347"/></g><circle r="6" fill="#fff"/></svg>';
const I = { show:'<path d="M4 20V4M4 20h16M8.500 16v-4M13 16V7M17.500 16v-6"/>', mic:'<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3"/>', voice:'<path d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500z"/><path class="on" d="M15.500 9a4.200 4.200 0 0 1 0 6M18 6.500a7.800 7.800 0 0 1 0 11"/>', bell:'<path d="M6 10a6 6 0 0 1 12 0c0 5 2 6 2 7H4c0-1 2-2 2-7M10 20.500a2.300 2.300 0 0 0 4 0"/>', cam:'<rect x="3" y="6.500" width="12.500" height="11" rx="3"/><path d="m15.500 10.500 5.500-3v9l-5.500-3"/>', write:'<path d="M4 20h4L19 9l-4-4L4 16zM13 7l4 4"/>', news:'<path d="M4 6.500A2.500 2.500 0 0 1 6.500 4h11A2.500 2.500 0 0 1 20 6.500v7a2.500 2.500 0 0 1-2.500 2.500H11l-5 4v-4a2 2 0 0 1-2-2z"/>', work:'<path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.600 5.600l2.900 2.900M15.500 15.500l2.900 2.900M18.400 5.600l-2.900 2.900M8.500 15.500l-2.900 2.900"/>', close:'<path d="M6 6l12 12M18 6 6 18"/>', send:'<path d="M12 19V5.500M6 11.500l6-6 6 6"/>', talk:'<path d="M5 10v4M9 7v10M13 4v16M17 8v8M21 10.500v3"/>', rest:'<path d="M19.500 14.500A8 8 0 0 1 9.500 4.500a8 8 0 1 0 10 10z"/>', day:'<rect x="4" y="5.500" width="16" height="14.500" rx="3"/><path d="M4 10.500h16M8.500 3.500v4M15.500 3.500v4"/>', mail:'<rect x="3.500" y="5.500" width="17" height="13" rx="3"/><path d="m4.500 7.500 7.500 6 7.500-6"/>', screen:'<rect x="3.500" y="5" width="17" height="11.500" rx="2.500"/><path d="M9 20h6"/>', down:'<path d="m6 9.500 6 6 6-6"/>', back:'<path d="m14.500 6-6 6 6 6"/>', stop:'<rect x="7" y="7" width="10" height="10" rx="2.500"/>', hand:'<path d="M8 12.500V6.200a1.500 1.500 0 0 1 3 0V11m0-5.800a1.500 1.500 0 0 1 3 0V11m0-4a1.500 1.500 0 0 1 3 0v6.500a6.500 6.500 0 0 1-6.500 6.500c-3 0-4.300-1.700-6.700-5.800a1.500 1.500 0 0 1 2.500-1.600z"/>', copy:'<rect x="8.500" y="8.500" width="11" height="11" rx="2.500"/><path d="M15.500 5.500a2 2 0 0 0-2-2h-7a2.500 2.500 0 0 0-2.500 2.500v7a2 2 0 0 0 2 2"/>', time:'<circle cx="12" cy="12" r="8"/><path d="M12 7.500V12l3 2"/>', mind:'<path d="M9.500 18.500h5M10 21h4M8.500 15.500c-1.700-1.200-3-3-3-5.300a6.500 6.500 0 0 1 13 0c0 2.300-1.300 4.100-3 5.300z"/>', again:'<path d="M5 12a7 7 0 1 0 2.300-5.200M5 4.500v4h4"/>', next:'<path d="M5 12h13M12.500 6l6 6-6 6"/>', ok:'<path d="m5 12.500 4.500 4.500L19 7.500"/>' };
const ic = (n, off) => `<svg viewBox="0 0 24 24" aria-hidden="true">${I[n]}${off ? '<path class="x" d="M4 4l16 16"/>' : ''}</svg>`;
const MID = 'jarvis-mode', OWN = !!window.PHONE_CLOUD?.only, AID = OWN ? 'jarvis-alerts-own' : 'jarvis-alerts', TID = OWN ? 'jarvis-talks-own' : 'jarvis-talks', KID = OWN ? 'jarvis-mem-own' : 'jarvis-mem', CAM = window.JARVIS_CAM, SCR = window.JARVIS_SCREEN, STEPS = window.JARVIS_STEPS, all = () => C.list('ask').filter(x => x.jv && !/^jarvis-(mode|alerts|cam|screen|talks|mem)/.test(x.id)).sort((a, b) => b.sentAt - a.sentAt), live = x => x && (x.st === 'sent' || x.st === 'work');
const says = x => { try { const r = JSON.parse(x.reply || ''); return r && r.jv ? r : {}; } catch { return {}; } }, ctx = x => { try { return JSON.parse(x.ctx) || {}; } catch { return {}; } };
// Several requests can be under way. The main one is what the laptop does now; the others were added to it, or wait their turn.
const lives = () => all().filter(live), main = () => { const L = lives(); return L.filter(y => y.st === 'work').at(-1) || L.at(-1); }; let away = false;
const late = x => x.st === 'sent' && Date.now() - x.sentAt > 15000, one = async x => { try { await window.PHONE_SYNC.one?.(x.id); } catch {} };
const MARK = { done:'<path d="m5 12.500 4.500 4.500L19 7.500"/>', failed:'<path d="M7 7l10 10M17 7 7 17"/>', now:'', todo:'' };
/* Speaking: a tap on the ball starts it, and when you stop talking the words go to the laptop by themselves. The phone's own speech service finds the words.
   Where a phone gives web apps no microphone, the keyboard's microphone is used instead, and dictated words also go by themselves. */
let rec = null, heard = '', quiet = 0, count = 0, isTyped = false, note = '';
const Ear = () => { let no = 0; try { no = +localStorage.jvnoear || 0; } catch {} return Date.now() - no > 864e5 && (window.SpeechRecognition || window.webkitSpeechRecognition); };
const hush = () => { clearTimeout(quiet); const r = rec; rec = null; if (r) { r.onresult = r.onend = r.onerror = null; try { r.abort(); } catch {} } };
const finish = () => { const t = heard; hush(); heard = ''; if (t.trim()) return send(t); cur = ''; note = 'I did not hear anything. Tap the ball and speak.'; redraw(); };
function hear() {
  const E = Ear(); if (!E || rec) return false;
  stopCount(); window.speechSynthesis?.cancel(); unlock(); heard = note = '';
  const r = rec = new E(); r.lang = 'en-IN'; r.interimResults = true; r.continuous = !/Android/.test(navigator.userAgent);
  const wait = ms => { clearTimeout(quiet); quiet = setTimeout(finish, ms); };
  r.onresult = e => { loud = Date.now(); heard = [...e.results].map(x => x[0].transcript.trim()).filter(Boolean).join(' '); const w = $('#jvw'); if (w) w.textContent = heard; wait(1900); };
  r.onend = finish;
  r.onerror = e => {
    if (e.error === 'no-speech' || e.error === 'aborted') return;
    hush(); heard = cur = ''; if (e.error === 'network') note = 'No internet, so I could not find the words.';
    else { try { localStorage.jvnoear = Date.now(); } catch {} note = 'This phone keeps its microphone from the app. Tap the ball again and use the microphone on your keyboard: your words still go by themselves.'; }
    redraw();
  };
  try { r.start(); } catch { hush(); return false; }
  wait(9000); return true;
}
// Dictated words come in whole. One letter typed by hand means the person is writing, and then only Send sends.
const stopCount = () => { clearInterval(count); count = 0; const m = $('#jvcount'); if (m) m.textContent = ''; };
function startCount() {
  stopCount(); let n = 3; const show = () => { const m = $('#jvcount'); if (m) m.textContent = `Sending in ${n}. Tap the words to keep writing.`; }; show();
  count = setInterval(() => { if (!$('#jvq')) return stopCount(); if (--n > 0) return show(); stopCount(); send($('#jvq').value); }, 1000);
}
/* Suggested chats: what fits the time of day, what is going on, and what was asked before. In Chat mode they are for the Claude chat on the laptop. One tap sends one. */
function ideas(not = '') {
  const r = lastOf() || {}, J = Array.isArray(r.jobs) ? r.jobs : [], h = new Date().getHours(), L = isChat() ? [['ok', 'What is done so far?'], ['next', 'What should I do next?'], ['news', 'Explain it in simple words'], ['screen', 'Show it to me as a picture'], ['work', 'What is left to do?']]
    : [...(J.some(j => j.m === 'asks') ? [['work', 'What needs my answer?']] : J.some(j => j.m === 'work') ? [['work', 'What are you working on?']] : []), ...(r.news?.on && r.news.list?.length ? [['news', 'What did I miss?']] : []), ['show', 'Show me how a rainbow forms'], ['day', h < 17 ? 'What is on my calendar today?' : 'What is on my calendar tomorrow?'], ['mail', 'Any new emails?'], ['screen', 'What is on my screen?'], ['cam', 'Take a screenshot'], ['news', 'Open WhatsApp'], ['voice', 'Turn the volume down'], ['time', 'Remind me in 10 minutes to take a break'], ['mind', 'What do you remember about me?'], ['news', 'What did we talk about yesterday?']];
  const had = new Set([not, ...L.map(x => x[1])].map(t => t.toLowerCase())), mine = []; if (!isChat()) for (const y of all()) { const t = y.title.trim(), k = t.toLowerCase(); if (mine.length < 2 && y.st === 'done' && !ctx(y).chat && t.length > 3 && t.length < 45 && !had.has(k)) { had.add(k); mine.push(['again', t]); } }
  return [...L.filter(x => x[1] !== not).slice(0, 10), ...mine];
}
const sug = not => `<section class="jsug" aria-label="Suggested chats"><h3>Suggested chats</h3><div class="jsugs">${ideas(not).map(([i, t]) => `<button data-a="jvtry" data-i="${i}">${ic(i)}<span>${esc(t)}</span></button>`).join('')}</div></section>`;
const hint = () => note || (isChat() ? 'Your words go into the Claude chat on your laptop.' : Ear() ? 'Tap the ball and speak. Then your laptop starts.' : 'Ask for anything on your laptop.');
/* Jarvis's drawings (show.py on the laptop): kind, title, unit, heads, items, and which one is lit (-1: none). What does not fit is left out. */
const HUES = ['#3987E5', '#D98A1F', '#1FA97A', '#9B78E8', '#D9608C'], KIN = { steps:2, bars:2, share:2, line:3, compare:2, map:3 };
function drawing(p) {
  if (!Array.isArray(p) || !KIN[p[0]] || !Array.isArray(p[4]) || p[4].length < KIN[p[0]] || p[4].length > 12) return '';
  const [k, title, unit, heads, L, mark] = p, N = ['bars', 'share', 'line'].includes(k), T = v => esc(String(v ?? '').slice(0, 90)), lit = i => i === mark ? ' class="lit"' : ''; if (L.some(x => !Array.isArray(x) || N && !Number.isFinite(x[1]))) return '';
  const u = String(unit || ''), num = v => { const s = Math.abs(v).toLocaleString('en-IN', { maximumFractionDigits:2 }), m = v < 0 ? '−' : ''; return esc(/^(₹|Rs\.?|INR|\$|€|£)$/.test(u) ? m + u + s : m + s + (u ? (u === '%' ? '' : ' ') + u : '')); }, big = (v, t) => `<p class="jpbig">${num(v)}<small>${T(t)}</small></p>`, sum = N ? L.reduce((a, x) => a + Math.max(0, x[1]), 0) : 0, top = N ? Math.max(...L.map(x => x[1])) : 0, main = L[mark];
  const w = { steps:() => `<ol class="jpsteps">${L.map((x, i) => `<li style="--i:${i}"><i>${i + 1}</i><b>${T(x[0])}</b>${T(x[1])}</li>`).join('')}</ol>`,
    bars:() => (main ? big(main[1], main[0]) : '') + `<ul class="jpbars">${L.map((x, i) => `<li style="--i:${i};--w:${top > 0 ? Math.max(1.5, x[1] / top * 100) : 0}%"${mark < 0 ? ' class="lit"' : lit(i)}><span>${T(x[0])}<b>${num(x[1])}</b></span><i></i></li>`).join('')}</ul>`,
    share:() => { const m = L.find(x => x[1] === top), c = x => Math.round(x[1] / (sum || 1) * 100); return `<p class="jpbig">${c(m)}%<small>${T(m[0])}</small></p><div class="jpshare">${L.map((x, i) => `<i style="--w:${x[1]};--c:${HUES[i % 5]}"></i>`).join('')}</div><ul class="jpkey">${L.map((x, i) => `<li style="--i:${i};--c:${HUES[i % 5]}"><i></i>${T(x[0])}<b>${c(x)}%</b></li>`).join('')}</ul>`; },
    line:() => { const lo = Math.min(0, ...L.map(x => x[1])), hi = top === lo ? lo + 1 : top, n = L.length, X = i => 12 + i * 296 / (n - 1), Y = v => 128 - (v - lo) / (hi - lo) * 108, at = main ? mark : n - 1, each = Math.ceil(n / 6); return big(L[at][1], L[at][0]) + `<svg class="jpline" viewBox="0 0 320 156" role="img" aria-label="${L.map(x => T(x[0]) + ' ' + num(x[1])).join(', ')}"><path class="gr" d="M0 ${Y(lo)}H320"/><path class="ln" pathLength="1" d="M${L.map((x, i) => X(i).toFixed(1) + ' ' + Y(x[1]).toFixed(1)).join('L')}"/><circle cx="${X(at)}" cy="${Y(L[at][1])}" r="6"/>${L.map((x, i) => i % each && i !== n - 1 || i !== n - 1 && n - 1 - i < each ? '' : `<text x="${i ? i === n - 1 ? 320 : X(i) : 0}" y="152" text-anchor="${i ? i === n - 1 ? 'end' : 'middle' : 'start'}">${T(x[0])}</text>`).join('')}</svg>`; },
    compare:() => Array.isArray(heads) && heads.length === 2 ? `<table class="jpcmp"><thead><tr><td></td>${heads.map((h, i) => `<th scope="col"${lit(i)}>${T(h)}${i === mark ? '<small>My pick</small>' : ''}</th>`).join('')}</tr></thead><tbody>${L.map((x, i) => `<tr style="--i:${i}"><th scope="row">${T(x[0])}</th><td${lit(0)}>${T(x[1])}</td><td${lit(1)}>${T(x[2])}</td></tr>`).join('')}</tbody></table>` : '',
    map:() => `<p class="jpidea">${T(title)}</p><ul class="jpmap">${L.map((x, i) => `<li style="--i:${i}"><b>${T(x[0])}</b>${T(x[1])}</li>`).join('')}</ul>` }[k]();
  return w ? `<figure class="jpic new" data-k="${k}">${k === 'map' || !title ? '' : `<figcaption>${T(title)}</figcaption>`}${w}</figure>` : '';
}
/* The way of a screenshot, from this phone to the laptop and back. The laptop tells how far it is (prog in phone.py: at, t, b, n, bad); the last step is counted here as it arrives. */
let pic = null; const ONLY = /^.{0,40}\b(?:screen ?-?shots?|(?:picture|photo|image|snap\w*) of (?:my|the|this) (?:\w+ )?(?:screen|desktop|laptop|computer))\b.{0,40}$/i, LAP = ['capture', 'pack', 'send'], isCame = x => (shot()?.at || 0) >= says(x).shot;
function picOf(x) {
  if (!STEPS || !x) return null; const r = says(x), p = r.prog, isNew = live(x) && (p || ONLY.test(x.title) && !/\band (?:then|after)|\bopen\b/i.test(x.title) && !r.steps?.length);
  if (pic?.id !== x.id) { if (!isNew) return null; pic = { id:x.id, run:STEPS.run('shot') }; } const R = pic.run;
  if (live(x) && !isNew || x.st === 'done' && !r.shot && !p?.bad) return pic = null;
  if (x.st === 'sent') { const off = navigator.onLine === false; off ? R.bad('This phone is offline.', 'reach') : late(x) ? R.bad('Your laptop is not answering. Is it on, unlocked and online, with Jarvis running?', 'reach') : R.say('reach', 'Request sent. Waiting for the laptop to pick it up'); return R; }
  R.done('reach', 'The laptop answered'); const size = p?.b ? STEPS.kb(p.b * .75) : '', T = { capture:'Copied from the screen', pack:size ? 'JPEG, ' + size : '', send:size ? size + ' sent' : 'Sent' }, i = p ? p.at === 'sent' ? 3 : LAP.indexOf(p.at) : -1;
  LAP.forEach((k, j) => { if (r.shot || j < i) R.done(k, T[k], p?.t?.[k]); });
  if (p?.bad) { if (x.st === 'done') R.bad(r.say || 'It did not work on the laptop.', LAP[i]); } else if (p?.at === 'send') R.say('send', `${STEPS.kb((p.n || 0) * .75)} of ${size}`, (p.n || 0) / (p.b || 1) * .9); else if (i >= 0 && i < 3 && !r.shot) R.say(p.at, p.at === 'pack' ? 'Making it smaller, as JPEG' : 'Copying what is on it now');
  if (r.shot) { if (isCame(x)) { R.done('get'); R.end(); return pic = null; } if (!R.failed()) R.say('get', 'Loading the picture'); } return R;
}
function now(x) {
  if (rec) return `<p class="jvw" id="jvw">${esc(heard)}</p><div class="row mid"><button class="red" data-a="jvgo">Send now</button><button data-a="jvquit">Cancel</button></div>`;
  if (!x) return '';
  const r = says(x), a = live(x) && r.ask && ctx(x).ans?.q !== r.ask.q ? r.ask : null, P = a ? null : picOf(x);
  if (P) return `<h2 class="jvh was">${esc(x.title)}</h2><div id="jvprog" aria-live="off"></div>${x.st === 'done' ? `<div class="row mid">${P.failed() ? r.shot ? '<button class="red" data-a="jvget">Load it again</button>' : `<button class="red" data-a="jvagain" data-id="${esc(x.id)}">Try again</button>` : ''}<button data-a="jvnew">New</button></div>` : ctx(x).stop ? '<p class="mut">Stopping…</p>' : ''}`;
  const S = (Array.isArray(r.steps) ? r.steps : []).filter(s => Array.isArray(s));
  return `<h2 class="jvh ${x.st === 'done' ? 'was' : ''}">${esc(x.st === 'done' ? x.title : r.task || x.title)}</h2>${S.length && x.st !== 'done' && !a ? `<ol class="jvs">${S.map(([t, m]) => `<li class="${['done', 'failed', 'now', 'todo', 'act'].includes(m) ? m : 'done'}">${m === 'act' ? '' : `<svg viewBox="0 0 24 24" aria-hidden="true">${MARK[m] || ''}</svg>`}<span>${esc(t)}</span></li>`).join('')}</ol>` : ''}
${a ? `<div class="jva" role="alert"><b>${esc(a.t)}</b>${a.d ? `<p>${esc(a.d)}</p>` : ''}</div>` : ''}
${x.st === 'done' ? `<p class="ireply">${esc(r.say || 'Done.')}</p>${drawing(r.pic)}<div class="row mid"><button data-a="jvagain" data-id="${esc(x.id)}">Do it again</button><button data-a="jvcopy">Copy</button><button data-a="jvnew">New</button></div>` : `<p class="mut">${ctx(x).stop ? 'Stopping…' : late(x) ? 'Your laptop is not answering. Is it on, unlocked and online, with Jarvis running?' : x.st === 'sent' ? 'Reaching your laptop…' : a ? '' : Ear() ? 'Tap the circle to add something by voice.' : 'Working on your laptop…'}</p>`}`;
}
/* What was added while it works, and the request before this one. */
function extras(x) {
  if (!x) return ''; const L = all().filter(y => y !== x && (ctx(y).more === x.id || ctx(x).more === y.id || live(x) && live(y))).reverse().slice(-4), T = y => y.st !== 'done' ? y.st === 'work' ? 'Next in line' : 'Sending…' : says(y).added ? 'Added' : says(y).say || 'Done.';
  return L.length ? `<ul class="jadds" aria-label="Added while it works">${L.map(y => `<li class="${y.st === 'done' ? 'done' : ''}"><svg viewBox="0 0 24 24" aria-hidden="true">${y.st === 'done' ? MARK.done : ''}</svg><span><b>${esc(y.title)}</b><small>${esc(T(y))}</small></span></li>`).join('')}</ul>` : '';
}
/* The running bar: the work goes on while you look at something else, here or in the rest of the phone. One tap goes back to it. */
function runBar() {
  const x = main() || (away && C.items.get(cur)); if (!x) return ''; const r = says(x), d = x.st === 'done', a = !d && r.ask && ctx(x).ans?.q !== r.ask.q, S = (Array.isArray(r.steps) ? r.steps : []).filter(s => Array.isArray(s) && s[1] !== 'act'), n = S.findIndex(s => s[1] === 'now');
  return `${BALL}<span><b>${esc(d ? r.say || 'Done.' : a ? r.ask.t : r.task || x.title)}</b><small>${d ? 'Finished. Tap to see it' : a ? 'Needs your yes or no' : ctx(x).stop ? 'Stopping…' : late(x) ? 'Your laptop is not answering' : n >= 0 ? `${S.length > 1 ? `${n + 1} of ${S.length}: ` : ''}${esc(S[n][0])}` : x.st === 'sent' ? 'Reaching your laptop…' : 'Working…'}</small></span>`;
}
const runSt = () => { const x = main() || (away && C.items.get(cur)); return !x ? '' : x.st === 'done' ? 'done' : says(x).ask && ctx(x).ans?.q !== says(x).ask.q ? 'ask' : 'work'; };
function drawRun() {
  if (OWN || !C) return; const here = location.hash === '#jarvis', s = runSt(), h = $('.jvhome'); if (h) { attr(h, 'class', 'jvhome' + (s ? ' run ' + s : '')); attr(h, 'aria-label', s ? 'Go back to what Jarvis is doing' : 'Ask Jarvis on my laptop'); put1(h, s ? runBar() : BALL); }
  let b = $('#jvfly'); const on = !!s && !here && !(h && /^#?(home)?$/.test(location.hash)); document.body.classList.toggle('jvrun', on); if (!on) return b?.remove(); if (!b) { b = document.createElement('a'); b.id = 'jvfly'; b.href = '#jarvis'; document.body.append(b); } b.className = 'jrun ' + s; b.setAttribute('aria-label', 'Go back to what Jarvis is doing'); put1(b, runBar());
}
/* The page. st: rest, hear, work, ask or done. At rest it shows everything on one screen; tab opens one part of it. The parts that change by themselves are in PARTS and are redrawn alone, so nothing jumps. */
let tab = ''; const st = () => { const x = main() || C.items.get(cur), r = x ? says(x) : {}; return { x, st:rec ? 'hear' : !x || away ? 'rest' : x.st === 'done' ? 'done' : live(x) && r.ask && ctx(x).ans?.q !== r.ask.q ? 'ask' : 'work' }; };
// What Jarvis calls you (call-me.txt on the laptop), such as "sir". The phone keeps it, so it is there before the laptop answers.
const callYou = v => { try { if (v != null && v !== localStorage.getItem('jarvis-call')) localStorage.setItem('jarvis-call', String(v).slice(0, 24)); return localStorage.getItem('jarvis-call') || ''; } catch { return ''; } };
const hello = () => { const h = new Date().getHours(), n = callYou(seenMode?.call); return (h >= 4 && h < 12 ? 'Good morning' : h >= 12 && h < 17 ? 'Good afternoon' : 'Good evening') + (n ? ', ' + esc(n) : '') + '.'; };
const sheet = (k, h) => `<section class="jsheet" data-k="${k}" role="dialog" aria-modal="true"><div class="jgrab" aria-hidden="true"></div><button class="jx" data-a="jvtab" data-v="" aria-label="Close">${ic('close')}</button>${h}</section>`, part = (id, tag = 'div', c = '') => `<${tag} id="${id}" class="${c}"></${tag}>`;
const page = () => {
  const { x, st:s } = st(), ball = `<button class="jvo ${{ hear:'hears', ask:'asks', work:'busy' }[s] || ''}" data-a="jvfocus" aria-label="${rec ? 'Send what I said' : 'Speak to Jarvis'}"></button>`, cam = CAM ? CAM.html() : '', pic = shotBox();
  if (tab === 'shot' && !pic || s !== 'rest') tab = '';
  const isLive = s === 'work' || s === 'ask', form = `<form class="jform" data-f="jvask"><label for="jvq"><span class="vh">Write to Jarvis</span><textarea id="jvq" rows="1" maxlength="1000" required enterkeyhint="send">${esc(text)}</textarea></label><button class="red">${ic('send')}</button></form><p class="mut" id="jvcount" role="status"></p>`;
  if (s !== 'rest') return `<h1>Jarvis</h1><div class="jd" data-view="run" data-st="${s}" data-tab=""><div class="jisle"><div class="jbo"><i class="jib"></i><div class="jin"><div class="jtop"><button class="jback" data-a="jvback">${ic(isLive ? 'down' : 'back')}<span>${isLive ? 'Minimise' : s === 'hear' ? 'Cancel' : 'Back'}</span></button>${part('jvears')}</div><div class="jbig">${ball}</div><section class="jtalk" id="jvnow" aria-live="polite">${now(x)}</section></div></div></div><div>${s === 'hear' ? '' : extras(x)}</div><div>${SCR && (isLive || SCR.isOn()) ? SCR.html() : ''}</div><div>${cam && CAM.isOn() ? cam : ''}</div><div>${s === 'done' ? `${says(x).shot && pic && isCame(x) ? `<section class="jcard">${pic}</section>` : ''}${sug(x.title)}` : ''}</div><div class="jbar">${s === 'hear' ? '' : `<div>${form}</div>${isLive ? `<button class="jstop" data-a="jvstop" ${ctx(x).stop ? 'disabled' : ''}>${ic('stop')}<small>Stop</small></button>` : ''}`}</div></div>`;
  const old = all().filter(y => y.st === 'done').slice(0, 14), run = runSt();
  return `<h1>Jarvis</h1><div class="jd" data-view="rest" data-st="rest" data-tab="${tab}"><div class="jhome"><div class="jisle"><div class="jbo"><i class="jib"></i><div class="jin">${run ? `<div class="jrunrow"><button class="jrun ${run}" data-a="jvopen" aria-label="Go back to what Jarvis is doing">${runBar()}</button>${run === 'done' ? `<button class="jx" data-a="jvseen" aria-label="Close">${ic('close')}</button>` : ''}</div>` : ''}${BALL}${part('jvstat')}</div></div></div><h2 class="jhi">${hello()}<br>What shall I do?</h2><p class="mut jhint" id="jvnow" aria-live="polite"></p>${part('jvtalk')}${form}${SCR || cam ? `<div class="jeyes">${SCR ? SCR.html() : ''}${cam}</div>` : ''}${part('jvsug')}
<div class="jtiles"><button class="jt wide" data-a="jvtab" data-v="now">${part('jvtnow', 'span')}</button><button class="jt" data-a="jvtab" data-v="news" id="jvtn" hidden>${part('jvtnews', 'span')}</button>${pic ? `<button class="jt pic shot" data-a="jvtab" data-v="shot"><img src="data:image/jpeg;base64,${shot().img}" alt=""><b>Laptop screen</b><small>Last screenshot</small></button>` : ''}<button class="jt wide" data-a="jvtab" data-v="mem"><b>Memory</b><small>What Jarvis knows about you. See it, add to it, change it</small></button><button class="jt wide" data-a="jvtab" data-v="old"><b>Our chats</b><small>${old.length ? 'Last: ' + esc(old[0].title) : 'Everything we said, to read or go on with'}</small></button></div>${part('jvsw', 'div', 'jsw')}${part('jvlev')}</div>
${sheet('now', part('jvlive'))}${sheet('mem', part('jvmem'))}${sheet('old', `<h2>Our chats</h2>${part('jvchats')}${old.length ? `<h3 class="jolds">Asked on this phone</h3><ul class="jold">${old.map(y => `<li><b>${esc(y.title)}</b><small>${esc(when(y.sentAt))}</small><p class="ireply">${esc(says(y).say || 'Done.')}</p>${drawing(says(y).pic)}<button class="quiet do" data-a="jvagain" data-id="${esc(y.id)}">Do it again</button><button class="quiet" data-a="jvdrop" data-id="${esc(y.id)}">Delete</button></li>`).join('')}</ul>` : ''}`)}${sheet('news', part('jvnews'))}${sheet('lev', part('jvlevs'))}${pic ? sheet('shot', pic) : ''}
<button class="jscrim" data-a="jvtab" data-v="" tabindex="-1" aria-hidden="true"></button><div class="jdock"><button class="jr" data-a="jvwrite" aria-label="Write">${ic('write')}<small>Write</small></button>${ball}${part('jvwake')}</div></div>`;
};
const when = t => { const d = new Date(t), n = new Date(), c = d.toLocaleTimeString('en-IN', { hour:'numeric', minute:'2-digit' }); return d.toDateString() === n.toDateString() ? c : d.toLocaleDateString('en-IN', { day:'numeric', month:'short' }) + ', ' + c; };
/* Active or Rest, from anywhere with internet. One record is used again and again: the phone writes what it wants ('on', 'off', or 'ask' for how it is now), the laptop writes how it is. */
let shotAt = 0, modeT = 0, modeAt = 0; const mode = () => C.items.get(MID), isChat = () => { const m = mode(), w = wish('talk'); return w ? w === 'chat' : !!m && says(m).talk === 'chat'; }, modeWaits = () => mode()?.st === 'sent' && Date.now() - mode().sentAt < 15000;
/* What was tapped and not yet answered, one wish for each switch. All of them go together, so a second tap never takes the place of the first; the page shows the wish until the laptop has answered that very question. */
const wishes = {}, KIND = v => /^mic/.test(v) ? 'mic' : /mute$/.test(v) ? 'voice' : v === 'on' || v === 'off' ? 'on' : v === 'chat' || v === 'task' ? 'talk' : /^level:/.test(v) ? 'level' : /^ans:/.test(v) ? v.slice(0, v.lastIndexOf(':')) : v === 'halt' ? 'halt' : v.replace(/^app(on|off):/, 'app:').replace(/(on|off)$/, ''), wish = k => wishes[k] && Date.now() - wishes[k].at < 15000 ? wishes[k].v : '';
function heardBack() { const m = mode(); if (m?.st !== 'done' || !Object.keys(wishes).length) return true; const n = says(m).n; if (n != null && n !== ctx(m).n) return false; for (const k in wishes) if (wishes[k].at <= (ctx(m).n || Infinity)) delete wishes[k]; return true; }
/* Everything about the laptop that the page shows, worked out once. */
function how() {
  const m = mode(), r = m ? says(m) : {}, W = wish, busy = modeWaits(), isAway = m?.st === 'sent' && !busy, isMode = !!W('on'), on = isMode ? W('on') === 'on' : !!r.on, known = !!m && ('on' in r || isMode), hasMic = known && 'mic' in r, isMic = !!W('mic'), mic = isMic ? W('mic') === 'micon' : r.mic !== false;
  const bad = isAway || known && r.locked && !isMode, t = isAway ? 'Your laptop is not answering. Is it on and online?' : isMode ? on ? 'Waking Jarvis…' : 'Putting Jarvis to rest…' : !known ? 'Checking your laptop…' : r.locked ? 'Your laptop is locked. Unlock it to use Jarvis.' : !mic ? 'Laptop microphone off. It still works from here' : on ? 'Active: it listens on your laptop' : 'Resting on your laptop';
  const ear = isAway ? 'No answer yet' : isMic ? mic ? 'Turning on…' : 'Turning off…' : !mic ? 'Hears nothing' : r.hears ? 'Listening now' : r.name ? 'Hears only its name' : 'On the laptop';
  // Task: Jarvis does it. Chat: the words go to Claude. The voice switch is for the laptop and this phone together; without an answer from the laptop it is only for this phone.
  const isVoice = !!W('voice'), muted = !!(isVoice ? W('voice') === 'mute' : known && 'muted' in r ? r.muted : C.set().jvq);
  return { on:!!(known && on && mic && !isAway), known, t, bad, hasMic, mic, ear, live:r.hears && !isMic, muted, both:known && 'muted' in r, talks:known && 'talk' in r };
}
const micB = (h, c) => h.hasMic ? `<button class="${c} jvmic ${!h.mic ? 'off' : h.live ? 'live' : ''}" role="switch" aria-checked="${h.mic}" aria-label="Laptop microphone, only for Jarvis" data-a="jvmic" data-v="${h.mic ? 'micoff' : 'micon'}">${ic('mic', !h.mic)}<b>Mic ${h.mic ? 'on' : 'off'}</b><small>${h.ear}</small></button>` : '';
const voiceB = (h, c) => `<button class="${c} jvmute ${h.muted ? 'off' : ''}" role="switch" aria-checked="${!h.muted}" aria-label="Jarvis’s voice" data-a="jvvoice">${ic('voice', h.muted)}<b>${h.muted ? 'Muted' : 'Voice on'}</b><small>${h.both ? h.muted ? 'Laptop and phone silent' : 'On laptop and phone' : h.muted ? 'This phone is silent' : 'On this phone'}</small></button>`;
const PARTS = {
  jvstat:() => { const h = how(); return `<p class="jstat ${h.bad ? 'bad' : h.on ? 'on' : ''}" role="status"><i></i>${h.t}</p>`; },
  jvtalk:() => { const c = isChat(); return how().talks ? `<div class="jvseg" role="group" aria-label="What Jarvis does with my words">${[['task', 'Task'], ['chat', 'Chat']].map(([v, n]) => `<button data-a="jvmode" data-v="${v}" aria-pressed="${c === (v === 'chat')}">${n}</button>`).join('')}</div>` : ''; },
  jvsw:() => { const h = how(); return micB(h, 'jt sm') + voiceB(h, 'jt sm') + tellB(); }, jvears:() => { const h = how(); return micB(h, 'jear') + voiceB(h, 'jear'); },
  jvsug:() => sug(), jvwake:() => { const h = how(); return `<button class="jr" data-a="jvmode" data-v="${h.on ? 'off' : 'on'}" aria-pressed="${h.on}" aria-label="${h.on ? 'Put Jarvis to rest on my laptop' : 'Wake Jarvis on my laptop'}" ${h.hasMic && !h.mic ? 'disabled' : ''}>${ic(h.on ? 'rest' : 'talk')}<small>${h.on ? 'Rest' : 'Wake'}</small></button>`; },
  jvlev:() => levB(), jvlevs:() => levBox(),
  jvtnow:() => `<b>Working on now</b>${jobsList(2)}`, jvtnews:() => newsTile(), jvlive:() => jobsBox(), jvnews:() => newsBox(), jvchats:() => chatsBox(), jvmem:() => memBox(),
};
/* Our chats: every conversation with Jarvis. They live on the laptop. The phone asks for the list or for one of them, shows it, and then empties the record again, so nothing of it stays online. */
const T = { q:'', i:0, sure:false, busy:'', why:'', list:null, now:0, all:0, chat:null }; let findT = 0;
const dayOf = s => { const d = new Date(s * 1000), n = new Date(), c = d.toLocaleTimeString('en-IN', { hour:'numeric', minute:'2-digit' }); return (d.toDateString() === n.toDateString() ? 'Today' : d.toDateString() === new Date(n - 864e5).toDateString() ? 'Yesterday' : d.toLocaleDateString('en-IN', { day:'numeric', month:'short' })) + ', ' + c; };
function chatsBox() {
  const t = T.list?.find(t => t.i === T.i), why = T.why ? `<p class="jnote" role="status">${esc(T.why)}</p>` : '';
  if (T.i) return `<div class="jct"><button class="quiet jcb" data-a="jvcback">${ic('back')}All chats</button><h3>${esc(t?.t || '')}</h3>${why}${T.chat?.i === T.i ? `${T.chat.more ? '<p class="mut">The start of this chat is on your laptop.</p>' : ''}${T.chat.turns.map(u => `<p class="jcd">${esc(dayOf(u.a))}</p><p class="jcme">${esc(u.y)}</p><p class="jche">${esc(u.j)}</p>`).join('')}<div class="row"><button class="red" data-a="jvcgo" ${T.now === T.i || T.busy ? 'disabled' : ''}>${T.now === T.i ? 'This chat goes on' : 'Go on with this chat'}</button><button data-a="jvcdrop" ${T.busy ? 'disabled' : ''}>${T.sure ? 'Yes, delete it' : 'Delete'}</button></div>${T.sure ? '<p class="mut" role="status">It is gone for good then, and Jarvis forgets it.</p>' : ''}` : why ? '' : '<p class="mut" role="status">Opening…</p>'}</div>`;
  return `<div class="jct"><div class="jcf"><input id="jvcq" type="search" placeholder="Search" aria-label="Search our chats" maxlength="80" value="${esc(T.q)}"><button data-a="jvcnew" ${T.busy ? 'disabled' : ''}>New chat</button></div>${why}${T.list ? T.list.length ? `<ul class="jcl">${T.list.map(t => `<li><button data-a="jvcopen" data-i="${t.i}"><b>${esc(t.t)}</b><small class="${t.i === T.now ? 'on' : ''}">${t.i === T.now ? 'Going on now' : esc(dayOf(t.a))}</small><small>${esc(t.s)}</small></button></li>`).join('')}</ul>` : `<p class="mut">${T.q ? 'No chat has those words.' : 'No chats yet. Ask Jarvis something and it is kept here.'}</p>` : why ? '' : '<p class="mut" role="status">Asking your laptop…</p>'}</div>`;
}
/* One question to the laptop in a record of its own, used again and again. The answer comes back with the same number n; then the record is emptied. null: no answer. undefined: something newer was asked meanwhile. */
const asked = {};
async function reach(id, title, what) {
  const n = asked[id] = Math.max(Date.now(), (asked[id] || 0) + 1), t0 = Date.now(); C.save({ k:'ask', jv:1, id, title, ctx:JSON.stringify({ jarvis:1, n, ...what }), st:'sent', sentAt:t0, reply:'' });
  while (Date.now() - t0 < 16000) { await new Promise(r => setTimeout(r, 900)); if (asked[id] !== n) return; const x = C.items.get(id); if (!x) break; await one(x); if (asked[id] !== n) return; const y = C.items.get(id), r = y ? says(y) : {}; if (y?.st === 'done' && r.n === n) { C.save({ ...y, ctx:JSON.stringify({ jarvis:1 }), reply:'' }); return r; } }
  const z = C.items.get(id); if (z) C.save({ ...z, st:'done', ctx:JSON.stringify({ jarvis:1 }), reply:'' }); return null; // taken back, so that it does not happen much later
}
async function askTalks(v) {
  T.busy = v.do; T.why = ''; drawParts(); const r = await reach(TID, 'Our chats', { talks:{ ...v, ...(T.q ? { q:T.q } : {}) } }); if (r === undefined) return null;
  if (r) { T.busy = ''; if (r.shut) T.why = 'Jarvis keeps its memory closed until you say on your laptop who you are.'; if (r.list) { T.list = r.list; T.now = r.now; T.all = r.all; } if (r.turns) { T.chat = r; if (r.now) T.now = r.i; } if (r.gone) { T.i = 0; T.why = 'That chat is not there any more.'; } drawParts(); return r; }
  T.busy = ''; T.why = 'Your laptop is not answering. Is it on and online?'; drawParts(); return null;
}
document.addEventListener('input', e => { if (e.target.id !== 'jvcq') return; T.q = e.target.value; clearTimeout(findT); findT = setTimeout(() => askTalks({ do:'list' }), 450); });
/* Memory: what Jarvis knows about you, kept in two plain lists on the laptop (facts.txt and my-way.txt) and the name it calls you by. It is asked for when you open the page, and each change goes to the laptop at once.
   Like the chats, nothing of it stays online or on this phone. ed: what is being written: { k: f, w or n, old, x }. */
const M = { name:'', rows:null, busy:false, why:'', ed:null, sure:false, n:0 }, KINDS = { f:['About you', 'I like my tea without sugar'], w:['How you like things', 'Keep answers short'], n:['What should Jarvis call you?', 'Leave it empty for no name'] };
const isBusy = () => M.busy === 'save' || M.busy === 'drop'; // only a change that is under way holds the buttons, not the rest of a long list
function memBox() {
  const why = M.why ? `<p class="jmwhy" role="alert">${esc(M.why)}</p>` : '', e = M.ed;
  if (e) return `<div class="jmed"><button class="quiet jcb" data-a="jvmback">${ic('back')}Memory</button><h2 id="jvmh">${e.k === 'n' ? KINDS.n[0] : e.old ? 'Change this memory' : 'New memory'}</h2>${e.k !== 'n' && !e.old ? `<div class="jvseg" role="group" aria-label="What it is about">${['f', 'w'].map(k => `<button data-a="jvmkind" data-v="${k}" aria-pressed="${e.k === k}">${KINDS[k][0]}</button>`).join('')}</div>` : ''}<textarea id="jvmx" rows="${e.k === 'n' ? 1 : 4}" maxlength="${e.k === 'n' ? 24 : 600}" aria-labelledby="jvmh" placeholder="${e.k === 'n' ? KINDS.n[1] : 'For example: ' + KINDS[e.k][1]}"></textarea>${why}<div class="row"><button class="red" data-a="jvmsave" ${isBusy() ? 'disabled' : ''}>${M.busy === 'save' ? 'Saving…' : 'Save'}</button>${e.old ? `<button data-a="jvmdrop" ${isBusy() ? 'disabled' : ''}>${M.busy === 'drop' ? 'Deleting…' : M.sure ? 'Yes, delete it' : 'Delete'}</button>` : ''}</div>${M.sure ? '<p class="mut" role="status">Jarvis forgets it then, on your laptop too.</p>' : ''}</div>`;
  const list = k => { const L = M.rows.map((r, i) => [...r, i]).filter(r => r[0] === k); return `<h3>${KINDS[k][0]}</h3>${L.length ? `<ul class="jml">${L.map(r => `<li><button data-a="jvmopen" data-i="${r[2]}"><span>${esc(r[1])}</span>${ic('write')}<span class="vh">Change or delete</span></button></li>`).join('')}</ul>` : '<p class="mut">Nothing yet.</p>'}`; };
  return `<div class="jmem"><h2>Memory</h2><p class="mut">What Jarvis knows about you, here and on your laptop.</p>${why}${M.rows ? `<button class="red jmadd" data-a="jvmnew">Add a memory</button><ul class="jml"><li><button data-a="jvmname"><span><small>Jarvis calls you</small>${esc(M.name) || 'No name'}</span>${ic('write')}<span class="vh">Change the name</span></button></li></ul>${list('f')}${list('w')}<p class="mut jmend">It also remembers your conversations.</p><button class="quiet jcb" data-a="jvtab" data-v="old">Open our chats</button>` : why ? '<div class="row"><button class="red" data-a="jvmlist">Try again</button></div>' : '<p class="mut" role="status">Asking your laptop…</p>'}</div>`;
}
// One question to the laptop, or one change. A long memory comes in several answers. True when the laptop has done it.
async function askMem(v, as) {
  const g = ++M.n; let rows = [], from = 0, isDone = false; M.busy = as || true; M.why = ''; drawParts();
  for (;;) {
    const r = await reach(KID, 'Memory', { mem:from ? { do:'list', from } : v }); if (g !== M.n || r === undefined) return false;
    if (!r || !Array.isArray(r.rows)) { M.why = r === null ? 'Your laptop is not answering. Is it on and online?' + (as && !isDone ? ' Nothing was changed.' : '') : 'Jarvis on your laptop is too old for this page.'; break; }
    if (r.shut) { M.why = 'Jarvis keeps its memory closed until you say on your laptop who you are.'; M.rows = null; break; }
    if (!from) { isDone = !r.why; M.why = r.why || ''; M.name = String(r.name || ''); callYou(M.name); if (r.why) { M.busy = true; drawParts(); } } rows.push(...r.rows); if (r.next > from) { from = r.next; continue; } M.rows = rows; break;
  }
  M.busy = false; drawParts(); return isDone;
}
const memEd = ed => { M.ed = ed; M.sure = false; M.why = ''; drawParts(); const s = $('.jsheet[data-k=mem]'), q = $('#jvmx'); if (s) s.scrollTop = 0; if (q && ed) { q.value = ed.x; q.focus({ preventScroll:true }); } else s?.querySelector('.jmadd')?.focus({ preventScroll:true }); };
/* What is being worked on now, and news from the other apps on the laptop. Both come with the answer to the question how Jarvis is, so nothing is kept anywhere but in that one record. */
/* How much Jarvis asks. The laptop keeps the choice; Full control is switched on only after its own question. */
const LEV = { all:['Ask for everything', 'You say yes before every step.'], important:['Ask for an important yes', 'You say yes before it sends, deletes or does other big things.'], full:['Full control', 'It does everything by itself and never asks.'] };
const level = () => { const w = wish('level'), r = lastOf(); return w ? w.slice(6) : LEV[r?.asks] ? r.asks : ''; };
const levB = () => { const l = level(); return l ? `<button class="jt wide jlev ${l === 'full' ? 'full' : ''}" data-a="jvtab" data-v="lev">${ic('hand')}<span><b>${LEV[l][0]}</b><small>${LEV[l][1]}</small></span></button>` : ''; };
const levBox = () => { const l = level(); return `<h2>How much should Jarvis ask?</h2><div class="jlevs" role="radiogroup" aria-label="How much should Jarvis ask?">${Object.entries(LEV).map(([k, [b, s]]) => `<button role="radio" aria-checked="${l === k}" data-a="jvlevel" data-v="${k}"><i></i><span><b>${b}</b><small>${s}</small></span></button>`).join('')}</div><p class="mut">Passwords, payments, safety settings and Claude’s own permission questions always stay yours.</p>`; };
/* When Jarvis needs a yes or no, it comes in front of everything, on whatever page you are. The rest is grey and does nothing until you answer. */
const answered = new Set(), qOf = () => { const x = main(), a = x && says(x).ask; if (a && ctx(x).ans?.q !== a.q) return { ...a, x }; const r = mode() ? says(mode()) : {}; return mode()?.st === 'done' && r.ask?.q ? r.ask : null; };
function pop() {
  if (!C) return; let d = $('#jvpop'), a = qOf(); if (a && (answered.has(a.q) || $('#gate')?.open || document.documentElement.classList.contains('covered'))) a = null;
  if (!a) { if (d?.open) { d.close(); d.dataset.q = ''; } return; }
  if (!d) { d = document.createElement('dialog'); d.id = 'jvpop'; d.setAttribute('aria-labelledby', 'jvpopq'); d.addEventListener('cancel', e => e.preventDefault()); d.addEventListener('close', () => setTimeout(pop)); document.body.append(d); }
  if (d.dataset.q !== a.q) { d.dataset.q = a.q; d.innerHTML = `${BALL}<p class="jpn">${callYou() ? `I need you, ${esc(callYou())}` : 'Jarvis needs you'}</p><h2 id="jvpopq">${esc(a.t)}</h2>${a.d ? `<p class="jpd">${esc(a.d)}</p>` : ''}<div class="jpb"><button data-a="jvans" data-v="no" data-q="${esc(a.q)}">No</button><button class="yes" data-a="jvans" data-v="yes" data-q="${esc(a.q)}">Yes</button></div><button class="jph" data-a="jvhalt" data-q="${esc(a.q)}">Stop the whole task</button>`; buzz([35, 70, 35]); }
  if (!d.open) { document.querySelectorAll('dialog[open]').forEach(o => o !== d && o.id !== 'gate' && o.close()); d.showModal(); d.querySelector('.jpb button')?.focus({ preventScroll:true }); }
}
/* The live screen comes by itself while Jarvis works, once you have asked for it, and goes when the work is done. */
let isMine = false, idleAt = 0, triedAt = 0; const likes = v => { try { if (v != null) v ? localStorage.setItem('jarvis-see', 1) : localStorage.removeItem('jarvis-see'); return !!localStorage.getItem('jarvis-see'); } catch { return false; } };
function follow() {
  if (!SCR || document.hidden || location.hash !== '#jarvis') return; const r = lastOf(), busy = !!main() || !!r?.busy;
  if (busy) { idleAt = 0; if (likes() && SCR.ready() && Date.now() - triedAt > 60000) { triedAt = Date.now(); isMine = true; SCR.on(); } }
  else if (isMine && SCR.isOn()) { idleAt ||= Date.now(); if (Date.now() - idleAt > 8000) { isMine = false; triedAt = 0; SCR.off(); } }
}
const FEW = s => s < 60 ? 'just now' : s < 3600 ? Math.floor(s / 60) + ' min' : Math.floor(s / 3600) + ' h', lastOf = () => { const m = mode(), r = m ? says(m) : {}; if (r.jobs) seenMode = r; return seenMode; }; let seenMode = null;
const jobsList = max => {
  const r = lastOf(); if (!r) return '<small>Checking your laptop…</small>'; const J = Array.isArray(r.jobs) ? r.jobs : [], T = { work:'Working', asks:'Needs you', done:'Finished', stopped:'Stopped' };
  return J.length ? `<ul class="jvjobs">${J.slice(0, max).map(j => `<li class="${T[j.m] ? j.m : 'done'}"><i aria-hidden="true"></i><span><b>${esc(j.t)}</b>${j.s ? `<small>${esc(j.s)}</small>` : ''}</span><em>${T[j.m] || ''}<br>${FEW(Math.max(0, r.now - j.since))}</em></li>`).join('')}</ul>` : `<small>Nothing right now.${max < 9 ? '' : ' When Claude or Jarvis works, you see it here live.'}</small>`;
}, jobsBox = () => `<h2>Working on now</h2>${jobsList(99)}`;
const newsTile = () => { const n = lastOf()?.news; if (!n) return ''; const L = Array.isArray(n.list) ? n.list : []; return `<b>News</b>${!n.on ? '<small>Switched off</small>' : `<span class="jnum">${L.length}</span><small>${L.length ? 'Newest from ' + esc(L[0].w || L[0].a) : 'Nothing new'}</small>`}`; };
const sw = (on, v, t, s) => `<button role="switch" aria-checked="${!!on}" data-a="jvnews" data-v="${esc(v)}"><span><b>${t}</b><small>${s}</small></span><i></i></button>`;
function newsBox() {
  const n = lastOf()?.news; if (!n) return ''; const L = Array.isArray(n.list) ? n.list : [], apps = [...new Set([...L.map(x => x.a), ...(n.off || [])])], now = seenMode.now;
  return `<h2>News from your laptop’s apps</h2><div class="jvtell">${sw(n.on, n.on ? 'newsoff' : 'newson', 'Tell me what is new', n.on ? 'New messages and notifications on your laptop.' : 'Off. Jarvis does not look at them.')}${n.on ? sw(n.words, n.words ? 'wordsoff' : 'wordson', 'Show the words too', n.words ? 'The start of each message comes to this phone.' : 'This phone gets only the app and who it is from.') : ''}</div>${n.why ? `<p class="late">${esc(n.why)}</p>` : ''}
${n.on ? L.length ? `<ul class="jvnewsl">${L.map(x => `<li><span><b>${esc(x.a)}</b>${x.w ? `<small>${esc(x.w)}${x.x ? ': ' + esc(x.x) : ''}</small>` : ''}</span><em>${FEW(Math.max(0, now - x.at))}</em></li>`).join('')}</ul>` : '<p class="mut">Nothing new.</p>' : ''}${n.on && apps.length ? `<p class="mut">Tap an app to keep it quiet, or to hear from it again.</p><div class="chips">${apps.map(a => { const off = (n.off || []).includes(a); return `<button data-a="jvnews" data-v="${esc((off ? 'appon:' : 'appoff:') + a)}" aria-pressed="${!off}">${esc(a)}${off ? ' (quiet)' : ''}</button>`; }).join('')}</div>` : ''}`;
}
// Changes what is on the screen into h, touching only what is different: no part is taken away and put back, so nothing flashes and a finger keeps its place.
function morph(old, neu, isPage) {
  const A = [...old.childNodes], B = [...neu.childNodes];
  B.forEach((n, i) => { const o = A[i]; if (!o) return old.append(n); if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName) return o.replaceWith(n); if (isPage && n.nodeType === 1 && (PARTS[n.id] || n.id === 'jvcam' || n.id === 'jvscr' || n.id === 'jvprog' || n.id === 'jvcount') && o.id === n.id) return; if (isPage && n.nodeType === 1 && o.id !== n.id) return o.replaceWith(n); if (n.nodeType !== 1) { if (o.data !== n.data) o.data = n.data; return; }
    for (const a of [...o.attributes]) if (!n.hasAttribute(a.name) && !(isPage && o.id === 'jvq')) o.removeAttribute(a.name); for (const a of [...n.attributes]) if (o.getAttribute(a.name) !== a.value) o.setAttribute(a.name, a.value); if (isPage && o.classList.contains('jvo')) return; morph(o, n, isPage); });
  A.slice(B.length).forEach(o => o.remove());
}
const drawn = new WeakMap(), put1 = (b, h) => { if (drawn.get(b) === h) return; drawn.set(b, h); const t = document.createElement('template'); t.innerHTML = h; morph(b, t.content); }, attr = (e, n, v) => { if (e && e.getAttribute(n) !== v) e.setAttribute(n, v); };
const drawParts = () => { const sg = $('#jvtalk'); if (sg) sg.dataset.v = isChat() ? 'chat' : 'task'; for (const id in PARTS) { const b = $('#' + id); if (b) put1(b, PARTS[id]()); } if (pic) STEPS.put($('#jvprog'), pic.run); const t = $('#jvtn'); if (t && t.hidden !== !newsTile()) t.hidden = !newsTile();
  const h = $('.jhint'), c = isChat(); if (h && h.textContent !== hint()) h.textContent = hint(); attr($('#jvq'), 'placeholder', main() && !away ? 'Add to this work' : c ? 'Write to your Claude chat' : Ear() ? 'Or write what to do' : 'Write, or speak on your keyboard'); attr($('.jform .red'), 'aria-label', c ? 'Send to my Claude chat' : 'Send to my laptop'); CAM?.draw(); SCR?.draw(); pop(); follow(); };
const quietHere = q => { if (!!C.set().jvq !== q) C.save({ ...C.set(), jvq:q, id:'settings' }); if (q) window.speechSynthesis?.cancel(); };
const drawMode = () => { const isTold = heardBack(), m0 = mode(); if (isTold && m0?.st === 'done' && 'muted' in says(m0) && !wish('voice')) quietHere(!!says(m0).muted); drawParts(); };
function setMode(v) { const n = modeAt = Date.now(), m = mode(); if (v !== 'ask') wishes[KIND(v)] = { v, at:n }; const all = Object.values(wishes).filter(w => n - w.at < 20000).map(w => w.v); C.save({ k:'ask', jv:1, id:MID, title:'Jarvis mode', ctx:JSON.stringify({ jarvis:1, mode:v, n, ...(all.length ? { all } : {}) }), st:'sent', sentAt:Date.now(), reply:m?.reply || '' }); drawMode(); watchMode(); }
async function watchMode() {
  clearTimeout(modeT); if (location.hash !== '#jarvis' || document.hidden) return;
  const m = mode(); if (m?.st === 'sent') await one(m); drawMode(); // drawn every time: the app's own sync may have brought the answer first
  if (!heardBack()) return setMode('ask'); // that answer was for an older question: ask again, with every wish
  if (m?.st !== 'sent' && Date.now() - modeAt > (lastOf()?.busy ? 2500 : lastOf()?.jobs?.some(j => j.m === 'work' || j.m === 'asks') ? 8000 : 20000)) return setMode('ask');
  modeT = setTimeout(watchMode, modeWaits() ? 1200 : mode()?.st === 'sent' ? 3000 : 5000);
}
/* Alerts when a long job is done. The phone hands its own alert address to the laptop in one record; the laptop then sends through this app's page. */
let tellNote = '', tellBusy = false; const told = () => { const x = C.items.get(AID); return x ? { x, on:!!says(x).on && !ctx(x).off, waits:x.st === 'sent' } : null; };
function tellB() {
  if (window.DEMO || !window.PHONE_ALERTS) return ''; const a = told(), mine = (() => { try { return localStorage.getItem('jarvis-tell'); } catch { return ''; } })(), on = mine && a && (a.on || a.waits && !ctx(a.x).off);
  return `<button class="jt sm jvtell ${on ? '' : 'off'}" role="switch" aria-checked="${!!on}" aria-label="Alerts on this phone" data-a="jvtell" ${tellBusy ? 'disabled' : ''}>${ic('bell', !on)}<b>Alerts ${on ? 'on' : 'off'}</b><small>${tellBusy ? 'One moment…' : on ? a.waits ? 'Reaching laptop…' : 'Done, or needs you' : 'Tap to get them'}</small></button>${tellNote ? `<p class="jnote" role="status">${tellNote}</p>` : ''}`;
}
const drawTell = () => drawParts();
async function watchTell(n = 0) { const a = told(); if (!a?.waits || n > 12 || location.hash !== '#jarvis') return drawTell(); await one(a.x); if (told()?.waits) return setTimeout(() => watchTell(n + 1), 1500); if (says(told().x).on && !says(told().x).came) tellNote = 'Your laptop has this phone now, but the first alert did not arrive. Check that alerts are allowed for this app.'; drawTell(); }
async function setTell(on) {
  tellBusy = true; tellNote = ''; drawTell();
  try { const g = await window.PHONE_ALERTS.get(); if (g.why) tellNote = on ? g.why : ''; else { C.save({ k:'ask', jv:1, id:AID, title:'Jarvis alerts', ctx:JSON.stringify({ jarvis:1, sub:g.sub, ...(on ? {} : { off:1 }) }), st:'sent', sentAt:Date.now(), reply:'' }); if (on) localStorage.setItem('jarvis-tell', g.sub.endpoint); } if (!on) localStorage.removeItem('jarvis-tell'); }
  catch (e) { console.warn(e); tellNote = 'That did not work. Check your internet, then try again.'; }
  tellBusy = false; drawTell(); watchTell();
}
/* The newest picture of the laptop's screen. Jarvis writes it into lists/know (jarvisshot) when asked; it is taken away after a day. */
const S = () => window.PHONE_SYNC, shot = () => { const d = S()?.shot?.(); return d && /^[A-Za-z0-9+/=]+$/.test(d.img || '') ? d : null; };
const getShot = async () => { const was = shot()?.at; try { await S().one('jarvisshot', 'lists/know'); } catch {} if (shot()?.at !== was) redraw(); };
// The picture that was just asked for: counted while it arrives. What is not there afterwards has failed, and can be loaded again.
async function bringShot(y) {
  const r = says(y), all = r.prog?.b || 0, R = pic?.run; R?.say('get', all ? '0 of ' + STEPS.kb(all * .75) : 'Loading the picture'); drawParts();
  try { await S().one('jarvisshot', 'lists/know', n => pic?.run === R && R?.say('get', all ? `${STEPS.kb(Math.min(n, all) * .75)} of ${STEPS.kb(all * .75)}` : STEPS.kb(n * .75) + ' so far', all ? n / all : 0)); } catch {}
  if (!isCame(y) && pic?.run === R) R?.bad('The picture did not load on this phone. Check your internet.', 'get'); redraw();
}
let shotFile = null; const shotName = d => 'laptop-' + new Date(d.at).toISOString().slice(0, 16).replace(/[T:]/g, '-') + '.jpg';
const shotBox = () => { const d = shot(); if (!d) return ''; if (shotFile?.at !== d.at) { try { const b = atob(d.img), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); shotFile = { at:d.at, f:new File([a], shotName(d), { type:'image/jpeg' }) }; } catch { return ''; } }
  return `<div class="jvshot"><h2>Your laptop’s screen</h2><p class="mut">${esc(new Date(d.at).toLocaleString('en-IN', { day:'numeric', month:'short', hour:'numeric', minute:'2-digit' }))}</p><button class="jvpic" data-a="jvbig" aria-label="Make the picture bigger"><img src="data:image/jpeg;base64,${d.img}" alt="Your laptop’s screen"></button><div class="row"><button data-a="jvsave">Save</button><button data-a="jvtry">Take a new screenshot</button><button class="quiet" data-a="jvshotno">Delete</button></div></div>`; };
/* The same view again: only what is different changes, so what you are writing, the keyboard and the drawing stay as they are. What looks after itself is left alone. */
const tidy = () => { const q = $('#jvq'); if (q && q.value !== text) q.value = text; };
function keep(m, h) {
  const d = m.querySelector(':scope > .jd'); if (!d) return false; const t = document.createElement('template'); t.innerHTML = h; const n = t.content.querySelector('.jd'); if (!n || n.dataset.view !== d.dataset.view) return false; morph(d, n, true); if (d.dataset.st !== n.dataset.st || d.dataset.tab !== n.dataset.tab) { d.dataset.st = n.dataset.st; d.dataset.tab = n.dataset.tab; } tidy(); return true;
}
const redraw = () => { drawRun(); if (location.hash !== '#jarvis') return; $('#main').dataset.for = ''; C.render(); };
// Read aloud with the phone's own voice.
const voice = () => { const V = window.speechSynthesis?.getVoices?.().filter(v => /^en/i.test(v.lang)) || []; return V.find(v => /ava|samantha|isha|veena|karen|moira|female/i.test(v.name)) || V[0]; };
const speak = t => { if (C.set().jvq || !window.speechSynthesis) return; const s = new SpeechSynthesisUtterance(t), v = voice(); if (v) { s.voice = v; s.lang = v.lang; } speechSynthesis.cancel(); speechSynthesis.speak(s); };
const buzz = p => { try { if (navigator.userActivation?.hasBeenActive) navigator.vibrate?.(p); } catch {} };
const aloud = x => { const r = says(x), k = x.st === 'done' ? x.id + 'end' : r.ask ? r.ask.q : ''; if (x.id !== cur || !k || spoken.has(k)) return; spoken.add(k); buzz(x.st === 'done' ? [35] : [35, 70, 35]); speak(x.st === 'done' ? r.say || 'Done.' : r.ask.t); };
const state = x => x ? [x.id, x.st, x.reply, x.ctx, late(x)].join('|') : ''; let seen = '', gotShot = '';
async function watch() {
  clearTimeout(timer); if (!document.hidden) await Promise.all(lives().slice(-4).map(one));
  let y = C.items.get(cur); if (y) aloud(y); if (main() && !live(y)) { cur = main().id; aloud(main()); } const s = [...new Set([C.items.get(cur), ...lives(), ...all().slice(0, 5)])].map(state).join(); if (s !== seen) { seen = s; redraw(); } if (y?.st === 'done' && says(y).shot && says(y).shot !== shot()?.at && gotShot !== y.id) { gotShot = y.id; bringShot(y); }
  if (all().some(live)) timer = setTimeout(watch, document.hidden ? 5000 : pic ? 600 : 1500);
}
// An iPhone speaks later only if it began with a tap.
const unlock = () => { if (!C.set().jvq && window.speechSynthesis) { const s = new SpeechSynthesisUtterance(' '); s.volume = 0; speechSynthesis.speak(s); } };
const SEE = /^(?:(?:hey )?jarvis[, ]*)?(?:please )?(?:(?:can|could) (?:you |i )?)?(?:let me )?(?:see|show(?: me)?|share|watch|open|turn on|start)(?: me)?(?: (?:my|the|your))?(?: live)?(?: (?:laptop|computer|pc)(?:[’']?s)?)?(?: live)? screen(?: ?shar(?:e|ing))?(?: live)?(?: (?:on|to|with) (?:my |the )?(?:phone|mobile))?(?: please)?[.?!]?$/i;
function send(t) {
  stopCount(); hush(); heard = note = ''; isTyped = false;
  t = t.trim(); if (!t) return; if (C.P.crisis(t)) return C.dialog(`<h2>This should not wait</h2>${C.HELP}<div class="row"><button data-a="close">Close</button></div>`);
  document.activeElement?.blur(); unlock();
  // "See my screen" needs no laptop work: the picture comes straight to this phone.
  if (SCR && SEE.test(t) && !/shot|picture|photo|camera/i.test(t)) { text = ''; away = true; redraw(); if (SCR.ready()) ACT.jvscron(); setTimeout(() => $('#jvscr')?.scrollIntoView({ block:'center', behavior:'smooth' }), 120); return; }
  for (const o of all().slice(14)) if (!live(o)) C.drop(o.id); text = ''; const m = main(); away = false; tab = ''; if (!m) cur = ''; const x = C.save({ k:'ask', jv:1, title:t, ctx:JSON.stringify({ jarvis:1, ...(isChat() ? { chat:1 } : {}), ...(m ? { more:m.id } : {}) }), st:'sent', sentAt:Date.now() }); if (!m) cur = x.id; tidy(); redraw(); watch();
}
const put = (x, c) => { C.save({ ...x, ctx:JSON.stringify({ ...ctx(x), ...c }) }); redraw(); watch(); };
const ACT = {
  jvsave:async () => { const f = shotFile?.f; if (!f) return; if (navigator.canShare?.({ files:[f] }) && /iPhone|iPad|Android/.test(navigator.userAgent)) { try { return await navigator.share({ files:[f] }); } catch (e) { if (e.name === 'AbortError') return; } } const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); },
  jvbig:b => { const on = b.classList.toggle('big'); b.setAttribute('aria-label', on ? 'Make the picture smaller' : 'Make the picture bigger'); }, jvshotno:() => { S().noShot(); redraw(); },
  ...(CAM?.ACT || {}), ...(SCR?.ACT || {}), jvscron:() => { likes(true); isMine = false; triedAt = Date.now(); SCR.on(); }, jvscroff:() => { likes(false); isMine = false; SCR.off(); },
  jvlevel:b => { const v = b.dataset.v; if (v === level()) return; if (v === 'full') return C.dialog(`<h2>Turn on Full control?</h2><p>Jarvis will send, delete and click without asking you. If it mishears you or reads something wrong, it can make a mistake that cannot be undone.</p><p>You can switch it off here at any time.</p><div class="row"><button class="red" data-a="jvfull">Turn on</button><button data-a="close">Cancel</button></div>`); setMode('level:' + v); drawParts(); },
  jvfull:() => { $('#dlg').close(); setMode('level:full'); drawParts(); },
  jvhalt:b => { const x = main(), q = b.dataset.q; answered.add(q); if (x && says(x).ask?.q === q) put(x, { stop:1 }); else setMode('halt'); pop(); },
  jvnews:b => setMode(b.dataset.v),
  jvtell:b => setTell(b.getAttribute('aria-checked') !== 'true'), jvmic:b => setMode(b.dataset.v),
  jvmode:b => { if (wish(KIND(b.dataset.v)) !== b.dataset.v) setMode(b.dataset.v); },
  jvcopen:b => { T.i = +b.dataset.i; T.sure = false; T.chat = null; askTalks({ do:'open', i:T.i }); }, jvcback:() => { T.i = 0; T.sure = false; T.why = ''; drawParts(); askTalks({ do:'list' }); },
  jvcgo:async () => { const t = T.list?.find(t => t.i === T.i)?.t || ''; if (await askTalks({ do:'go', i:T.i })) { T.i = 0; if (tab === 'old') ACT.jvtab({ dataset:{ v:'' } }); C.toast('Going on with: ' + t); } }, jvcnew:async () => { if (await askTalks({ do:'new' })) { if (tab === 'old') ACT.jvtab({ dataset:{ v:'' } }); C.toast('A new chat. Just ask.'); } },
  jvcdrop:async () => { if (!T.sure) { T.sure = true; return drawParts(); } const i = T.i; if (await askTalks({ do:'drop', i })) { T.i = 0; T.sure = false; drawParts(); C.toast('Deleted.'); } },
  jvget:() => { const y = C.items.get(cur); if (!y || !pic) return; pic.run.retry(); redraw(); bringShot(y); },
  jvmlist:() => askMem({ do:'list' }), jvmnew:() => memEd({ k:'f', old:'', x:'' }), jvmname:() => memEd({ k:'n', old:'', x:M.name }), jvmopen:b => { const r = M.rows?.[+b.dataset.i]; if (r) memEd({ k:r[0], old:r[1], x:r[1] }); }, jvmback:() => memEd(null), jvmkind:b => { M.ed.k = b.dataset.v; drawParts(); $('#jvmx')?.focus(); },
  jvmsave:async () => { const e = M.ed, x = $('#jvmx')?.value.trim() || ''; if (!e || isBusy()) return; M.sure = false; if (e.k !== 'n' && x.length < 3) { M.why = 'Write a few words first.'; return drawParts(); } if (e.old && x === e.old) return memEd(null); const was = M.ed; if (await askMem(e.k === 'n' ? { do:'name', x } : e.old ? { do:'set', k:e.k, old:e.old, x } : { do:'add', k:e.k, x }, 'save') && M.ed === was) { memEd(null); C.toast('Saved. Jarvis knows it now.'); } },
  jvmdrop:async () => { const e = M.ed; if (!e || isBusy()) return; if (!M.sure) { M.sure = true; M.why = ''; return drawParts(); } if (await askMem({ do:'drop', k:e.k, old:e.old }, 'drop') && M.ed === e) { memEd(null); C.toast('Deleted. Jarvis forgot it.'); } },
  jvtry:b => send(b.textContent), jvwrite:() => { if (tab) ACT.jvtab({ dataset:{ v:'' } }); $('#jvq')?.focus(); }, jvtab:b => { const was = tab; tab = b.dataset.v; const d = $('.jd'); if (!d) return; steps(); if (tab) { if (tab === 'old') { T.i = 0; T.q = ''; T.sure = false; askTalks({ do:'list' }); } if (tab === 'mem') { M.ed = null; M.sure = false; M.why = ''; askMem({ do:'list' }); } d.dataset.tab = tab; inert(); slide($(`.jsheet[data-k=${tab}]`), true); $(`.jsheet[data-k=${tab}] .jx`)?.focus({ preventScroll:true }); } else if (was) { inert(); slide($(`.jsheet[data-k=${was}]`), false).then(() => { const n = $('.jd'); if (n && !tab) n.dataset.tab = ''; }); $(`.jhome [data-a=jvtab][data-v=${was}]`)?.focus({ preventScroll:true }); } }, jvgo:finish, jvquit:() => { hush(); heard = ''; redraw(); },
  jvback:() => { if (rec) return ACT.jvquit(); if (main()) away = true; else { cur = ''; away = false; } tab = ''; redraw(); }, jvopen:() => { away = false; redraw(); }, jvseen:() => { away = false; cur = ''; redraw(); },
  jvagain:b => { const x = C.items.get(b.dataset.id); if (x) send(x.title); }, jvcopy:async () => { try { await navigator.clipboard.writeText(says(C.items.get(cur)).say || 'Done.'); C.toast('Copied.'); } catch { C.toast('This phone did not let me copy it.'); } }, jvfocus:() => { if (rec) return finish(); if (hear()) return redraw(); if (!main() && cur && !$('#jvq')) { cur = ''; redraw(); } if (tab) ACT.jvtab({ dataset:{ v:'' } }); $('#jvq')?.focus(); }, jvnew:() => { cur = ''; away = false; redraw(); $('#jvq')?.focus(); },
  jvans:b => { const x = main(), q = b.dataset.q; answered.add(q); if (x && says(x).ask?.q === q) put(x, { ans:{ q, a:b.dataset.v } }); else setMode(`ans:${q}:${b.dataset.v}`); pop(); },
  jvstop:() => { const x = main(); if (!x) return; if (x.st === 'sent') { for (const y of lives()) C.drop(y.id); cur = ''; away = false; text = x.title; return redraw(); } put(x, { stop:1 }); },
  jvvoice:b => { const off = b.getAttribute('aria-checked') === 'true'; setMode(off ? 'mute' : 'unmute'); quietHere(off); }, jvdrop:b => { const x = C.items.get(b.dataset.id); C.drop(x.id); redraw(); C.toast('Deleted.', () => { C.save(x); redraw(); }); },
};
document.addEventListener('click', e => { const b = e.target.closest?.('.jd [role=switch],.jvseg button,.jlevs button,#jvpop button,.jform .red,.jstop,.jdock .jr'); if (b && !b.disabled) buzz(b.closest('#jvpop') ? [10, 40, 10] : 10); }, true);
document.addEventListener('input', e => { if (e.target.id !== 'jvq') return; text = e.target.value; stopCount();
  if (!text.trim()) isTyped = false; else if (/^delete/.test(e.inputType || '') || (e.data || '').length === 1 && /\S/.test(e.data) || /Paste|LineBreak/.test(e.inputType || '')) isTyped = true;
  if (!isTyped && text.trim().includes(' ') && e.isTrusted !== false) startCount(); });
document.addEventListener('pointerdown', e => { if (count) { isTyped = true; stopCount(); } });
document.addEventListener('keydown', e => { if (e.target.id === 'jvq' && e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(e.target.value); } });
// One tap on the ball opens the page and listens, or else has the keyboard up. An iPhone allows that only during the tap, so a small field holds the keyboard until the page is there.
document.addEventListener('click', e => { if (!e.target.closest?.('a[href="#jarvis"]') || all().some(live)) return; if (hear()) return; const h = document.createElement('input'); h.className = 'jvhold'; h.setAttribute('aria-hidden', 'true'); document.body.append(h); h.focus({ preventScroll:true }); let n = 0; const t = setInterval(() => { const q = $('#jvq'); if (q) q.focus({ preventScroll:true }); if (q && document.activeElement === q || ++n > 40) { clearInterval(t); h.remove(); } }, 50); });
addEventListener('hashchange', () => { if (location.hash !== '#jarvis') { hush(); heard = ''; stopCount(); tab = note = ''; away = false; if (C && !main()) cur = ''; } if (C) drawRun(); });
document.addEventListener('visibilitychange', () => { if (document.hidden && rec) { hush(); heard = ''; redraw(); } if (!document.hidden && C && all().some(live)) watch(); if (!document.hidden && C && location.hash === '#jarvis') watchMode(); });
/* What the drawing needs to know: the state, how loud, and how far the work is. The rings jump when a word comes in, and move while the phone speaks. */
/* A sheet comes up from the bottom and goes back the same way. It can be caught on its way, pulled down by its top, and thrown away. */
const calm = () => window.JARVIS_DAY.calm.matches, inert = () => { for (const q of ['.jhome', '.jdock']) { const e = $('.jd > ' + q); if (e) e.inert = !!tab; } };
function slide(s, up) {
  if (!s) return Promise.resolve(); const y = new DOMMatrix(getComputedStyle(s).transform).m42, h = s.offsetHeight + 40, c = s.parentElement.querySelector('.jscrim'); s.getAnimations().forEach(a => a.cancel()); s.style.transform = '';
  const o = { duration:up ? 440 : 260, easing:up ? 'cubic-bezier(.22,1,.36,1)' : 'cubic-bezier(.4,0,.8,.6)', fill:up ? 'none' : 'forwards' };
  c?.getAnimations().forEach(a => a.cancel()); c?.animate([{ opacity:up ? 0 : 1 }, { opacity:up ? 1 : 0 }], o);
  const a = s.animate(calm() ? [{ opacity:up ? 0 : 1 }, { opacity:up ? 1 : 0 }] : [{ transform:`translateY(${up ? y || h : y}px)` }, { transform:`translateY(${up ? 0 : h}px)` }], calm() ? { ...o, duration:180 } : o); // Never wait longer than the motion itself: a page in the background may not finish it.
  return Promise.race([a.finished, new Promise(r => setTimeout(r, up ? 600 : 400))]).then(() => { if (!up) setTimeout(() => { a.cancel(); c?.getAnimations().forEach(a => a.cancel()); }, 30); }).catch(() => {});
}
let pull = null;
document.addEventListener('pointerdown', e => { const g = e.target.closest?.('.jgrab'); if (!g) return; const s = g.parentElement; g.setPointerCapture(e.pointerId); pull = { s, y:e.clientY, at:[[e.clientY, e.timeStamp]] }; });
document.addEventListener('pointermove', e => { if (!pull) return; const d = e.clientY - pull.y; pull.at = [...pull.at, [e.clientY, e.timeStamp]].slice(-5); pull.s.style.transform = `translateY(${d > 0 ? d : d * 60 / (60 - d)}px)`; });
const drop = () => { if (!pull) return; const { s, y, at } = pull, a = at[0], z = at.at(-1), v = (z[0] - a[0]) / Math.max(1, z[1] - a[1]), d = z[0] - y; pull = null; if (d + v * 180 > s.offsetHeight * .4 && d > 12) { buzz(8); ACT.jvtab({ dataset:{ v:'' } }); } else if (d) { const m = s.style.transform; s.style.transform = ''; s.animate([{ transform:m }, { transform:'none' }], { duration:320, easing:'cubic-bezier(.22,1,.36,1)' }); } };
document.addEventListener('pointerup', drop); document.addEventListener('pointercancel', drop); document.addEventListener('keydown', e => { if (e.key === 'Escape' && tab && !document.querySelector('dialog[open]')) ACT.jvtab({ dataset:{ v:'' } }); });
let loud = 0, stWas = 'rest'; const rise = e => { if (!window.JARVIS_DAY.calm.matches) e?.animate([{ opacity:0, transform:'translateY(18px)' }, { opacity:1, transform:'none' }], { duration:420, easing:'cubic-bezier(.2,.9,.3,1)' }); };
window.JARVIS_DAY.now = () => { const s = $('.jd')?.dataset.st || 'rest', t = performance.now() / 1000, w = Math.abs(Math.sin(t * 5.1) * Math.sin(t * 2.3 + 1)); if (s !== 'work' && s !== 'ask') return { st:s, level:s === 'hear' ? Date.now() - loud < 900 ? .45 + .55 * w : .14 : s === 'done' && window.speechSynthesis?.speaking ? .25 + .6 * w : .08 };
  const S = (says(main() || {}).steps || []).filter(x => Array.isArray(x) && x[1] !== 'act'), d = S.filter(x => x[1] === 'done' || x[1] === 'failed').length; return { st:s, part:S.length ? Math.min(1, (d + (d < S.length ? .35 : 0)) / S.length) : null }; };
/* The island grows and shrinks as one shape: its black follows what it holds, and what it holds shows only where the black already is. */
let isle = null, isleBox = null; const eye = new ResizeObserver(() => grow());
function grow() {
  const n = $('.jin'), b = $('.jib'); if (!n || !b) return; const w = n.offsetWidth, h = n.offsetHeight; if (!w || isle && Math.abs(isle.w - w) < 1.5 && Math.abs(isle.h - h) < 1.5) return;
  const top = b.offsetHeight - h, run = b.getAnimations()[0], from = run ? { w:b.offsetWidth, h:b.offsetHeight - (isleBox === n ? top : 0) } : isle; isle = { w, h }; if (run) run.cancel(); if (!from || calm() || document.hidden) return;
  const o = { duration:560, easing:'cubic-bezier(.22,1,.36,1)' }, t = parseFloat(getComputedStyle($('.jisle')).paddingTop) || 0, x = (w - from.w) / 2, y = h - from.h;
  b.animate([{ width:from.w + 'px', height:from.h + t + 'px' }, { width:w + 'px', height:h + t + 'px' }], o); n.getAnimations().forEach(a => a.cancel());
  n.animate([{ clipPath:`inset(-99px ${x}px ${y}px)` }, { clipPath:'inset(-99px 0px 0px)' }], o);
}
const settle = () => { const d = $('#main > .jd'); if (!d) return; tidy(); const w = d.querySelector('.jvs .now'); if (w) { const l = w.parentElement; l.scrollTop = w.offsetTop - l.offsetTop - l.clientHeight / 2 + 20; } window.JARVIS_DAY.place(d.querySelector('.jvo')); drawParts(); inert(); const J = d.querySelector('.jin'); if (J !== isleBox) { eye.disconnect(); grow(); isleBox = J; if (J) eye.observe(J); } if (d.dataset.st !== stWas) { stWas = d.dataset.st; scrollTo(0, 0); for (const e of stWas === 'rest' ? d.querySelectorAll('.jhome > :not(.jisle)') : [$('#jvnow')]) rise(e); } };
window.PHONE_JARVIS = { home:() => { const s = C ? runSt() : ''; return `<a class="jvhome${s ? ' run ' + s : ''}" href="#jarvis" aria-label="${s ? 'Go back to what Jarvis is doing' : 'Ask Jarvis on my laptop'}">${s ? runBar() : BALL}</a>`; } };
// In its own app the phone's back button or back swipe goes one step back inside Jarvis, and does not close it.
/* Going back takes a moment. Until the phone has gone back, nothing new is put on its way, or the old step would close what was just opened. */
let deep = false, isGoing = false; const steps = () => { if (!OWN || isGoing) return; const is = !!tab || !!$('.jd[data-view=run]'); if (is && !deep) { deep = true; history.pushState({ jarvis:1 }, '', location.href); } else if (!is && deep) { deep = false; isGoing = true; history.back(); } };
if (OWN) addEventListener('popstate', () => { if (isGoing) { isGoing = false; return steps(); } if (!deep) return; deep = false; if (tab) ACT.jvtab({ dataset:{ v:'' } }); else if ($('.jd[data-view=run]')) ACT.jvback(); });
const OS1 = window.OS; window.OS = c => { C = c; esc = c.esc; CAM?.start(c, one, OWN ? 'jarvis-cam-own' : 'jarvis-cam'); SCR?.start(c, one, OWN ? 'jarvis-screen-own' : 'jarvis-screen'); const o = OS1(c), f = o.after; o.PAGE.jarvis = page; o.keep = keep; Object.assign(o.ACT, ACT); Object.assign(o.SUBMIT, { jvask:() => send($('#jvq').value) }); o.after = v => { f(v); drawRun(); pop(); if (v === 'jarvis') { settle(); steps(); } if (v === 'jarvis') { clearTimeout(modeT); modeT = setTimeout(() => { if (Date.now() - shotAt > 20000) { shotAt = Date.now(); getShot(); } if (!mode() || mode().st !== 'sent' && Date.now() - modeAt > 20000) setMode('ask'); else watchMode(); }, 250); } if (all().some(live)) { clearTimeout(timer); timer = setTimeout(watch, 300); } }; return o; };
})();

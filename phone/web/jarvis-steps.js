/* What is happening right now, for things that take a moment: connecting to the live screen or the camera, and sending a screenshot.
   The bar moves only when a step has really ended, or when a counted part of it has arrived. The time left is worked out from how long the same steps took on this phone before. */
(() => {
const KINDS = {
  screen:[['reach', 'Reaching your laptop', 2.5], ['capture', 'Starting the screen capture', 3.5], ['lock', 'Opening a locked channel', .8], ['road', 'Finding the path to this phone', 1.2], ['pic', 'Receiving the first picture', .6]],
  cam:[['reach', 'Reaching your laptop', 2.5], ['capture', 'Starting the camera', 3.5], ['lock', 'Opening a locked channel', .8], ['road', 'Finding the path to this phone', 1.2], ['pic', 'Receiving the first picture', .6]],
  shot:[['reach', 'Reaching your laptop', 2.5], ['capture', 'Capturing the screen', .4], ['pack', 'Compressing the picture', .5], ['send', 'Sending the picture', 1.5], ['get', 'Receiving it on this phone', 1]] };
const MARK = { done:'<path d="m5 12.500 4.500 4.500L19 7.500"/>', bad:'<path d="M7 7l10 10M17 7 7 17"/>' }, KEY = 'jarvis-times', now = () => performance.now() / 1000;
const past = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
const kb = n => n >= 1e6 ? (n / 1e6).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1000)) + ' KB', secs = s => s < 10 ? s.toFixed(1) + ' s' : Math.round(s) + ' s';
function run(kind) {
  const usual = past()[kind] || {}, S = KINDS[kind].map(([k, t, w]) => ({ k, t, w:Math.min(20, Math.max(.2, usual[k] || w)), part:0, note:'', took:null })), all = S.reduce((s, x) => s + x.w, 0);
  let last = now(), isOver = false, bad = '', isSeen = !document.hidden; const R = { el:null }, at = k => S.find(x => x.k === k), cur = () => S.find(x => x.took === null), paint = () => R.el && draw(R.el, R);
  return Object.assign(R, { S, kind,
    // took: the real time of it, when the laptop measured it itself.
    done(k, note, took) { const x = at(k); if (isOver || x.took !== null) { if (x.took !== null && note && x.note !== note) { x.note = note; paint(); } return; } if (document.hidden) isSeen = false; x.took = took ?? now() - last; x.part = 1; if (note != null) x.note = note; last = now(); bad = ''; paint(); },
    say(k, note, part) { const x = at(k); if (isOver || x.took !== null) return; if (part > x.part) { x.part = Math.min(.99, part); last = now(); } if (x.note !== note) x.note = note; paint(); },
    bad(why, k) { const x = k ? at(k) : cur(); if (!x || isOver) return; bad = x.k; x.note = why; x.took = null; paint(); },
    retry() { bad = ''; last = now(); paint(); },
    is:k => at(k).took !== null, failed:() => !!bad,
    end() { if (isOver) return; isOver = true; if (isSeen && !cur()) try { const p = past(), o = p[kind] || {}; for (const x of S) o[x.k] = +((o[x.k] ?? x.took) * .5 + Math.min(20, x.took) * .5).toFixed(2); localStorage.setItem(KEY, JSON.stringify({ ...p, [kind]:o })); } catch {} },
    state() {
      const c = cur(), i = S.indexOf(c), f = S.reduce((s, x) => s + x.w * x.part, 0) / all, e = now() - last, rest = c ? c.w * (1 - c.part) : 0, left = Math.max(0, rest - e) + S.filter(x => x !== c && x.took === null).reduce((s, x) => s + x.w, 0);
      return { c, i, bad, pct:Math.round(f * 100), isOver, time:bad ? '' : !c ? 'Done' : e > rest * 2 + 4 ? 'Taking longer than usual' : left < 1 ? 'Less than 1 s left' : `About ${Math.ceil(left)} s left` };
    } });
}
const text = (e, t) => { if (e.textContent !== t) e.textContent = t; };
function draw(el, R) {
  const s = R.state(), n = R.S.length, head = s.bad ? `Stopped at step ${s.i + 1} of ${n}` : s.c ? `Step ${s.i + 1} of ${n}` : 'All done', bar = el.querySelector('.jgbar');
  text(el.querySelector('.jghead b'), head); text(el.querySelector('.jghead span'), s.time); el.querySelector('.jgo').classList.toggle('bad', !!s.bad);
  bar.firstChild.style.width = s.pct + '%'; bar.setAttribute('aria-valuenow', s.pct); bar.setAttribute('aria-valuetext', head + (s.c ? ': ' + s.c.t : '')); text(el.querySelector('.vh'), head + (s.c ? ': ' + s.c.t : '') + (s.bad ? '. ' + s.c.note : ''));
  R.S.forEach((x, i) => { const l = el.querySelectorAll('li')[i], c = x.took !== null ? 'done' : s.bad === x.k ? 'bad' : x === s.c && !s.bad ? 'now' : 'todo'; if (l.className !== c) { l.className = c; l.querySelector('svg').innerHTML = MARK[c] || ''; } text(l.querySelector('small'), c === 'todo' ? '' : x.note); text(l.querySelector('em'), c === 'done' ? secs(x.took) : c === 'bad' ? 'Failed' : x.part > 0 && c === 'now' ? Math.round(x.part * 100) + '%' : ''); });
}
// Put once into its place, then only what is different changes, so the bar glides and nothing flashes.
function put(el, R) {
  if (!el || !R) return; if (el._run !== R || !el.firstChild) { el._run = R; R.el = el; el.innerHTML = `<div class="jgo"><p class="jghead" aria-hidden="true"><b></b><span></span></p><div class="jgbar" role="progressbar" aria-label="How far it is" aria-valuemin="0" aria-valuemax="100"><i></i></div><p class="vh" role="status"></p><ol>${R.S.map(x => `<li><svg viewBox="0 0 24 24" aria-hidden="true"></svg><span><b>${x.t}</b><small></small></span><em></em></li>`).join('')}</ol></div>`;
    clearInterval(R.tick); R.tick = setInterval(() => { if (!el.isConnected || el._run !== R || R.state().isOver) return clearInterval(R.tick); draw(el, R); }, 500); }
  draw(el, R);
}
window.JARVIS_STEPS = { run, put, kb };
})();

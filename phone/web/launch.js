/* How Jarvis opens. Its rings draw themselves in the middle of the sky, then the same circle glides down to its own place while the page comes up under it.
   It never holds the app back: it waits only while the page is still loading, a touch ends it, and a reload in the same visit skips it. */
(() => {
const box = document.getElementById('jlaunch'), t0 = performance.now(), calm = matchMedia('(prefers-reduced-motion: reduce)').matches; let isOver = false, timer = 0;
if (!box) return;
let seen = false; try { seen = !!sessionStorage.getItem('jarvis-open'); sessionStorage.setItem('jarvis-open', 1); } catch {}
if (seen) return box.remove();
const ready = () => document.querySelector('#main:not([hidden]) .jd'), asks = () => document.querySelector('dialog[open]');
function end(fast) {
  if (isOver) return; isOver = true; clearInterval(timer); box.style.pointerEvents = 'none';
  const ball = box.querySelector('svg'), to = !fast && !calm && !asks() && document.querySelector('.jd[data-view=rest] .jdock .jvo'), home = document.querySelector('.jhome'), out = 'cubic-bezier(.22,1,.36,1)';
  const gone = () => box.remove();
  if (!to) return void box.animate([{ opacity:1 }, { opacity:0 }], { duration:220, easing:'ease-out', fill:'forwards' }).finished.then(gone, gone);
  const a = ball.getBoundingClientRect(), b = to.getBoundingClientRect(), s = b.width / a.width, x = b.left + b.width / 2 - a.left - a.width / 2, y = b.top + b.height / 2 - a.top - a.height / 2;
  box.querySelector('b').animate([{ opacity:1 }, { opacity:0 }], { duration:160, fill:'forwards' });
  box.querySelector('i').animate([{ opacity:1 }, { opacity:0 }], { duration:420, easing:'ease-out', fill:'forwards' });
  home?.animate([{ opacity:0, transform:'translateY(34px) scale(.985)' }, { opacity:1, transform:'none' }], { duration:620, easing:out });
  for (const r of document.querySelectorAll('.jdock .jr')) r.animate([{ opacity:0, transform:'scale(.6)' }, { opacity:1, transform:'none' }], { duration:420, delay:200, easing:out, fill:'backwards' });
  const late = to.animate([{ opacity:0 }, { opacity:0 }], { duration:5000 });
  ball.animate([{ transform:'none' }, { transform:`translate(${x}px,${y}px) scale(${s})` }], { duration:620, easing:'cubic-bezier(.5,0,.1,1)', fill:'forwards' }).finished.then(() => { late.cancel(); return box.animate([{ opacity:1 }, { opacity:0 }], { duration:140, fill:'forwards' }).finished; }).then(gone, gone);
}
timer = setInterval(() => { const t = performance.now() - t0; if (asks() || t > 4000) end(true); else if (ready() && t > (calm ? 250 : 950)) end(); }, 40);
box.addEventListener('pointerdown', () => { if (ready()) end(true); });
})();

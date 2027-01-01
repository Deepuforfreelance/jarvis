/* Jarvis's studio look: one lamp above the page, solid and still, and Jarvis itself, drawn with the same numbers as on the laptop (float.py: orb() small, core() large). Angles are in degrees, clockwise from the right.
   The page (jarvis.js) says what goes on through JARVIS_DAY.now(); the drawing stops when the page is not in view. */
window.JARVIS_DAY = (() => {
const ICE = '159,232,255', AMBER = '#ffb347', R = Math.PI / 180, calm = matchMedia('(prefers-reduced-motion:reduce)'), cv = document.createElement('canvas'), sky = document.createElement('canvas'), g = cv.getContext('2d');
cv.className = 'jvc'; sky.id = 'jsky'; for (const c of [cv, sky]) c.setAttribute('aria-hidden', 'true');
let spin = 0, rate = 1, was = 0, shown = null, level = .05, now = () => ({ st:'rest' });
const arc = (x, y, r, a, s, w, c) => { g.beginPath(); g.arc(x, y, r, a * R, (a + s) * R); g.lineWidth = w; g.strokeStyle = c; g.stroke(); }, disc = (x, y, r, c) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = c; g.fill(); }, line = (x, y, a, b, w, c) => { g.beginPath(); g.moveTo(x, y); g.lineTo(a, b); g.lineWidth = w; g.strokeStyle = c; g.stroke(); };
function orb(x, y, r, t) { for (let i = 0; i < 4; i++) disc(x, y + r * .03, r + (4 - i) * r * .02, 'rgba(3,7,11,.07)'); disc(x, y, r, '#061018'); arc(x, y, r * .97, 0, 360, r * .05, `rgba(${ICE},.4)`); arc(x, y, r * .74, 20 + t * 25 % 360, 262, r * .12, `rgb(${ICE})`); arc(x, y, r * .5, 200 - t * 40 % 360, 140, r * .12, AMBER); disc(x, y, r * (.2 + .1 * level), '#fff'); }
function core(x, y, r, st, t, part) {
  const busy = st === 'work' || st === 'ask', z = r / 74, F = "Geist,system-ui,sans-serif"; disc(x, y, r * 1.05, '#061018');
  const q = g.createLinearGradient(x, y - r, x, y + r); q.addColorStop(0, 'rgba(255,255,255,.75)'); q.addColorStop(.5, `rgba(${ICE},.15)`); q.addColorStop(1, 'rgba(255,179,71,.45)'); arc(x, y, r * 1.05, 0, 360, 1.5, q); for (let i = 0; i < 6; i++) disc(x, y, r * (.95 - i * .13), 'rgba(44,143,176,.047)');
  for (const [start, sweep, width, k, speed, n, alpha] of [[0, .62, 5, .545, 26, 3, .90], [0, .72, 1.6, .63, -17, 5, .69], [40, .36, 7, .7, 11, 2, .31], [0, .55, 1.3, .99, 4, 4, .44]]) for (let i = 0; i < n; i++) arc(x, y, r * k, (start + spin * speed + i * 360 / n) % 360, 360 / n * sweep, width * z, `rgba(${ICE},${alpha})`);
  const loud = st === 'hear' || st === 'done' ? Math.min(1, level * 1.6) : busy ? .16 : .05;
  for (let i = 0; i < 72; i++) { const v = Math.abs(Math.sin(i * .61 + t * 5) * Math.sin(i * .23 - t * 3.1)) * loud, d = i * Math.PI / 36, a = r * .775, b = r * (.8 + .13 * v); line(x + Math.cos(d) * a, y + Math.sin(d) * a, x + Math.cos(d) * b, y + Math.sin(d) * b, 1.7 * z, `rgba(${v > .35 ? '255,255,255' : ICE},${(90 + 165 * Math.min(1, v * 2)) / 255})`); }
  if (part !== null || busy) { const s = part !== null ? -90 : spin * 45 % 360, w = part !== null ? Math.max(8, 360 * part) : 70, d = (s + w) * R; arc(x, y, r * .94, s, w, 3.4 * z, AMBER); disc(x + Math.cos(d) * r * .94, y + Math.sin(d) * r * .94, (3.4 + .7 * Math.sin(t * 5)) * z, '#fff'); }
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.font = `700 ${Math.max(r * .205, 17)}px ${F}`; g.fillText('Jarvis', x, y - Math.max(r * .09, 9)); g.fillStyle = AMBER; g.font = `500 ${Math.max(r * .125, 13)}px ${F}`; g.fillText({ hear:'Listening', work:'Working', ask:'Waiting', done:'Ready' }[st] || '', x, y + Math.max(r * .125, 10));
}
function draw(t, N) {
  const k = Math.min(devicePixelRatio || 1, 2), w = cv.clientWidth; if (!w) return; if (cv.width !== Math.round(w * k)) cv.width = cv.height = Math.round(w * k); g.setTransform(k, 0, 0, k, 0, 0); g.clearRect(0, 0, w, w);
  const step = was ? Math.min(.1, t - was) : 0; was = t; rate += ((N.st === 'work' || N.st === 'ask' ? 2.2 : 1) - rate) * Math.min(1, step * 4); spin += step * rate;
  const l = calm.matches ? .1 : N.level ?? .05; level += (l - level) * .28; shown = N.part == null ? null : shown === null ? N.part : shown + (N.part - shown) * .1;
  if (w < 116 && N.st !== 'rest') { orb(w / 2, w / 2, w * .42, t); if (N.st === 'work' || N.st === 'ask') arc(w / 2, w / 2, w * .475, -90, shown === null ? 70 : Math.max(8, 360 * shown), w * .035, '#e8823f'); return; }
  N.st === 'rest' ? orb(w / 2, w / 2, w * .455, t) : core(w / 2, w / 2, w * .465, N.st, t, calm.matches ? N.part ?? null : shown);
}
/* The light. Where a phone cannot draw it, the page's own colours stay (web.css). */
const FRAG = `precision highp float;uniform vec2 R;uniform float T,L,A;uniform vec3 C;
float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
void main(){vec2 u=gl_FragCoord.xy/R;float k=R.y/R.x,x=abs(u.x-.5),d=(1.-u.y)*k;vec3 c=mix(vec3(.020,.032,.044),vec3(.036,.052,.070),u.y);
float w=.24+d*.30,e=1.-smoothstep(w*.62,w*1.10,x);c+=mix(vec3(.80,.90,1.),vec3(1.,.82,.58),A*.8)*e*exp(-d*.95)*(.36+.06*L);
vec2 p=vec2(u.x-C.x,(u.y-C.y)*k)/C.z;float g=length(p);c+=mix(vec3(.30,.66,.95),vec3(1.,.62,.25),A)*exp(-max(g-1.,0.)*3.6)*(.05+.20*L);
gl_FragColor=vec4(c+(h2(gl_FragCoord.xy)-.5)/62.,1.);}`;
let G = null, U = null, ask = 0; const start = () => { try {
  G = sky.getContext('webgl', { alpha:false, antialias:false, powerPreference:'low-power' }); if (!G) return; const p = G.createProgram();
  for (const [t, s] of [[G.VERTEX_SHADER, 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'], [G.FRAGMENT_SHADER, FRAG]]) { const x = G.createShader(t); G.shaderSource(x, s); G.compileShader(x); if (!G.getShaderParameter(x, G.COMPILE_STATUS)) throw Error('sky'); G.attachShader(p, x); }
  G.linkProgram(p); G.useProgram(p); G.bindBuffer(G.ARRAY_BUFFER, G.createBuffer()); G.bufferData(G.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), G.STATIC_DRAW); const a = G.getAttribLocation(p, 'p'); G.enableVertexAttribArray(a); G.vertexAttribPointer(a, 2, G.FLOAT, false, 0, 0); U = n => G.getUniformLocation(p, n); const u = {}; for (const n of ['R', 'T', 'L', 'A', 'C']) u[n] = U(n); U = u;
} catch { G = null; sky.hidden = true; } };
sky.addEventListener('webglcontextlost', e => { e.preventDefault(); G = null; }); sky.addEventListener('webglcontextrestored', start);
function drawSky(t, N) { if (!G) return; const W = sky.clientWidth, H = sky.clientHeight, w = Math.round(W * .5), h = Math.round(H * .5); if (!w || !h) return; if (sky.width !== w || sky.height !== h) { sky.width = w; sky.height = h; }
  const b = cv.getBoundingClientRect(); ask += ((N.st === 'ask') - ask) * .15; G.viewport(0, 0, w, h); G.uniform2f(U.R, w, h); G.uniform3f(U.C, (b.x + b.width / 2) / W, 1 - (b.y + b.height / 2) / H, Math.max(.02, b.width * .48 / W)); G.uniform1f(U.T, t); G.uniform1f(U.L, level); G.uniform1f(U.A, ask); G.drawArrays(G.TRIANGLES, 0, 3); }
let on = false, last = 0, n = 0;
function frame(ms) { if (!cv.isConnected || document.hidden || location.hash !== '#jarvis') { on = false; was = 0; return; } requestAnimationFrame(frame); if (ms - last < (calm.matches ? 400 : 30)) return; last = ms; const t = calm.matches ? 12 : ms / 1000 + 20, N = now(); draw(t, N); if (n++ % 2 === 0) drawSky(t, N); }
const wake = () => { if (!on && cv.isConnected && !document.hidden) { on = true; requestAnimationFrame(frame); } }; document.addEventListener('visibilitychange', wake);
return { set now(f) { now = f; }, place(b) { if (!sky.isConnected) { document.body.prepend(sky); start(); } if (b && cv.parentNode !== b) b.append(cv); wake(); }, calm };
})();

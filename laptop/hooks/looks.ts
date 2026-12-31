import type { Lesson, Step } from '../types'
import { agent } from './draw'
import type { Mood } from './draw'

// The looks for Jarvis, each a 480 by 300 scene that changes with the mood. "amp" is how alive the voice shape is, "s" how fast it moves.
const LIFE: Record<Mood, { amp: number; s: number }> = {
  idle: { amp: 0.3, s: 7 }, listening: { amp: 0.75, s: 2.6 }, thinking: { amp: 0.22, s: 1.3 }, working: { amp: 0.45, s: 3.6 },
  talking: { amp: 1, s: 1.5 }, done: { amp: 0.35, s: 5 }, you: { amp: 0.5, s: 3.2 },
}
const f = (v: number): string => v.toFixed(1)
const TURN = Math.PI * 2
const anim = (what: string, values: string[], s: number, more = ''): string =>
  `<animate attributeName="${what}" values="${values.join(';')}" dur="${s.toFixed(2)}s" repeatCount="indefinite" ${more}/>`
const move = (kind: string, values: string, s: number, more = ''): string =>
  `<animateTransform attributeName="transform" type="${kind}" values="${values}" dur="${s.toFixed(2)}s" repeatCount="indefinite" ${more}/>`
const soft = (n: number): string => `calcMode="spline" keySplines="${Array(n).fill('.45 0 .55 1').join(';')}"`

// A smooth line through points.
const through = (p: [number, number][]): string => {
  let d = `M${f(p[0]![0])} ${f(p[0]![1])}`
  for (let i = 0; i < p.length - 1; i++) {
    const a = p[i - 1] ?? p[i]!, b = p[i]!, c = p[i + 1]!, e = p[i + 2] ?? c
    d += `C${f(b[0] + (c[0] - a[0]) / 6)} ${f(b[1] + (c[1] - a[1]) / 6)} ${f(c[0] - (e[0] - b[0]) / 6)} ${f(c[1] - (e[1] - b[1]) / 6)} ${f(c[0])} ${f(c[1])}`
  }
  return d
}
// A wave that dies away at both ends and rolls along as it moves.
const wave = (x0: number, x1: number, y: number, high: number, turns: number, phase: number): string =>
  through(Array.from({ length: 15 }, (_, i) => {
    const t = i / 14
    return [x0 + (x1 - x0) * t, y + Math.sin(t * TURN * turns + phase) * high * Math.sin(t * Math.PI) ** 1.4]
  }))
const rolling = (make: (phase: number) => string, s: number, paint: string): string => {
  const d = Array.from({ length: 7 }, (_, i) => make(i * TURN / 6))
  return `<path d="${d[0]}" ${paint}>${anim('d', d, s)}</path>`
}
const scene = (defs: string, body: string): string =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="300" viewBox="0 0 480 300"><defs><clipPath id="c"><rect width="480" height="300" rx="28"/></clipPath>${defs}</defs><g clip-path="url(#c)">${body}</g></svg>`
// The same scene with an empty strip under it, where the subtitles sit.
export const TALL = 372
export const withRoom = (source: string): string => source.replace('viewBox="0 0 480 300"', `viewBox="0 0 480 ${TALL}"`).replace(/(<svg[^>]*?|<rect[^>]*?width="480"[^>]*?) height="300"/g, `$1 height="${TALL}"`)

// A piece of a ring around 0,0: from where it starts, how far it goes round, both in degrees.
const arc = (r: number, from: number, sweep: number, width: number, color: string, alpha = 1): string => {
  const at = (d: number) => `${f(Math.cos(d * TURN / 360) * r)} ${f(Math.sin(d * TURN / 360) * r)}`
  return `<path d="M${at(from)}A${r} ${r} 0 ${sweep > 180 ? 1 : 0} 1 ${at(from + sweep)}" fill="none" stroke="${color}" stroke-width="${width}" opacity="${alpha}"/>`
}
const ICE = '#9FE8FF', AMBER = '#FFB347'
// Jarvis small, for the row above the message box: the Orbit core, turning while she is awake in this chat, faster while she hears.
export const badge = (isOn: boolean, isHearing: boolean): string => {
  const turn = (body: string, way: string, s: number) => `<g>${isOn ? move('rotate', way, isHearing ? s / 3 : s) : ''}${body}</g>`
  return `<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="-36 -36 72 72"><circle r="34" fill="#061018"/><circle r="33" fill="none" stroke="${ICE}" stroke-opacity=".4" stroke-width="2"/>${turn(arc(25, 20, 262, 4.5, ICE, isOn ? 1 : 0.75), '0;360', 14)}${turn(arc(17, 200, 140, 4.5, AMBER, isOn ? 1 : 0.75), '360;0', 9)}<circle r="6" fill="#fff">${isHearing ? anim('r', ['5', '9', '5'], 0.9) : ''}</circle></svg>`
}
const grad = (id: string, stops: [number, string, number?][], more = 'x2="1" y2="0"'): string =>
  `<linearGradient id="${id}" ${more}>${stops.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a ?? 1}"/>`).join('')}</linearGradient>`
const glow = (id: string, color: string, a = 0.9): string =>
  `<radialGradient id="${id}"><stop stop-color="${color}" stop-opacity="${a}"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient>`

// The part every look shares, in its own ink: steps of the plan, thinking dots, a tick, a tap on the shoulder.
const signs = (mood: Mood, steps: Step[], ink: string): string => {
  if (mood === 'working' && steps.length) {
    const w = Math.min(46, 260 / steps.length), x = 240 - w * steps.length / 2
    return steps.map((s, i) => `<rect x="${f(x + i * w + 3)}" y="268" width="${f(w - 6)}" height="6" rx="3" fill="${ink}" opacity="${s.status === 'completed' ? 1 : 0.25}">${s.status === 'in_progress' ? anim('opacity', ['.25', '1', '.25'], 1.4) : ''}</rect>`).join('')
  }
  if (mood === 'thinking') return [0, 1, 2].map(i => `<circle cx="${222 + i * 18}" cy="270" r="5" fill="${ink}" opacity=".25"><animate attributeName="opacity" values=".25;1;.25" dur="1s" begin="${(i * 0.18).toFixed(2)}s" repeatCount="indefinite"/></circle>`).join('')
  if (mood === 'done') return `<path d="m228 268 9 9 17-19" fill="none" stroke="${ink}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="40" stroke-dashoffset="0"><animate attributeName="stroke-dashoffset" values="40;0" dur=".6s"/></path>`
  if (mood === 'you') return `<circle cx="240" cy="268" r="6" fill="${ink}">${anim('r', ['5', '9', '5'], 1.3)}</circle>`
  return ''
}
const pull = (mood: Mood, r: number, ink: string): string => (mood !== 'listening' && mood !== 'talking' ? '' : [0, 1, 2].map(i => {
  const [a, b] = mood === 'listening' ? [r + 75, r + 4] : [r + 4, r + 75]
  return `<circle cx="240" cy="142" r="${r}" fill="none" stroke="${ink}" stroke-width="2" opacity="0"><animate attributeName="r" values="${a};${b}" dur="2.4s" begin="${(i * 0.8).toFixed(1)}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;.55;0" dur="2.4s" begin="${(i * 0.8).toFixed(1)}s" repeatCount="indefinite"/></circle>`
}).join(''))

// The Orbit core: rings that turn, a ring of lines that moves with the voice, and amber for what happens now.
const orbit = (mood: Mood, l: Lesson): string => {
  const { amp, s } = LIFE[mood], isBusy = mood === 'thinking' || mood === 'working', done = l.steps.filter(x => x.status === 'completed').length
  const ring = (n: number, part: number, r: number, width: number, alpha: number, way: string, time: number) =>
    `<g>${move('rotate', way, isBusy ? time / 2 : time)}${Array.from({ length: n }, (_, i) => arc(r, i * 360 / n, 360 / n * part, width, ICE, alpha)).join('')}</g>`
  const lines = Array.from({ length: 60 }, (_, i) => {
    const high = 3 + 13 * amp * Math.abs(Math.sin(i * 0.61) * Math.sin(i * 0.23 + 1))
    return `<g transform="rotate(${i * 6})"><path d="M0-87v-3" stroke="${high > 9 ? '#fff' : ICE}" stroke-width="2" opacity="${high > 9 ? 1 : 0.6}">${anim('d', ['M0-87v-3', `M0-87v-${f(high)}`, `M0-87v-${f(3 + high * 0.3)}`, 'M0-87v-3'], s * (0.6 + (i * 7 % 9) * 0.05))}</path></g>`
  }).join('')
  const far = l.steps.length ? Math.min(359, done / l.steps.length * 360) : 0
  return scene(
    '<radialGradient id="bg"><stop stop-color="#0D2733"/><stop offset=".55" stop-color="#061018"/><stop offset="1" stop-color="#03070B"/></radialGradient>' + glow('g', '#2C8FB0', 0.55),
    `<rect width="480" height="300" fill="url(#bg)"/><g transform="translate(240 132)"><circle r="96" fill="url(#g)"/>${ring(3, 0.62, 61, 7, 0.9, '0;360', 14)}${ring(5, 0.72, 70, 2, 0.7, '360;0', 21)}${ring(2, 0.36, 78, 9, 0.3, '0;360', 33)}${ring(4, 0.55, 117, 1.5, 0.45, '0;360', 80)}${lines}${far ? arc(110, -90, far, 4, AMBER) : ''}${isBusy ? `<g>${move('rotate', '0;360', 3)}${arc(110, 0, 60, 4, AMBER)}<circle cx="55" cy="95.300" r="4" fill="#fff"/></g>` : ''}<circle r="${f(18 + 8 * amp)}" fill="#fff" opacity=".16"/><circle r="12" fill="#fff">${anim('r', ['11', f(12 + 6 * amp), '11'], s, soft(2))}</circle></g>${signs(mood, l.steps, ICE)}`)
}

const glass = (mood: Mood, l: Lesson): string => {
  const { amp, s } = LIFE[mood], h = 58 * amp
  const lobe = (id: string, x: number, dx: number, k: number) => `<ellipse cx="${x}" cy="142" rx="46" ry="${f(18 + h * 0.6)}" fill="url(#${id})">${move('translate', `0 0;${dx} ${-6 * k};0 0`, s * 1.7, soft(2))}${anim('ry', [f(14 + h * 0.4), f(22 + h * 0.8), f(14 + h * 0.4)], s, soft(2))}</ellipse>`
  return scene(
    grad('bg', [[0, '#C9DADF'], [1, '#EEF3F1']], 'x2="1" y2="1"') + glow('a', '#22DCE0', 1) + glow('b', '#FFB45C', 1) + glow('m', '#6FA8FF', 0.7) + grad('ln', [[0, '#12B7C9', 0], [0.3, '#12B7C9'], [0.7, '#FF9A3D'], [1, '#FF9A3D', 0]])
    + `<radialGradient id="gl"><stop offset=".7" stop-color="#fff" stop-opacity=".25"/><stop offset=".95" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff"/></radialGradient><radialGradient id="sh"><stop stop-color="#4C6C76" stop-opacity=".35"/><stop offset="1" stop-color="#4C6C76" stop-opacity="0"/></radialGradient><clipPath id="o"><circle cx="240" cy="142" r="100"/></clipPath>`,
    `<rect width="480" height="300" fill="url(#bg)"/><ellipse cx="240" cy="258" rx="92" ry="13" fill="url(#sh)"/>${pull(mood, 100, '#fff')}<g>${move('translate', '0 0;0 -5;0 0', 5, soft(2))}<circle cx="240" cy="142" r="100" fill="#fff" opacity=".35"/><g clip-path="url(#o)">${lobe('a', 188, 26, 1)}${lobe('b', 294, -24, -1)}${lobe('m', 240, 14, 1)}${rolling(p => wave(146, 334, 142, h, 1.1, p), s, 'fill="none" stroke="url(#ln)" stroke-width="3.500" stroke-linecap="round"')}${rolling(p => wave(146, 334, 142, h * 0.6, 1.5, p + 2), s * 1.4, 'fill="none" stroke="url(#ln)" stroke-width="1.500" opacity=".6"')}</g><circle cx="240" cy="142" r="100" fill="url(#gl)"/><path d="M172 88a86 86 0 0 1 50-31" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/></g>${signs(mood, l.steps, '#24505C')}`)
}

const ribbons = (mood: Mood, l: Lesson): string => {
  const { amp, s } = LIFE[mood]
  const band = (id: string, i: number) => rolling(p => {
    const top = wave(-10, 490, 142, 96 * amp + 8, 0.9 + i * 0.16, p + i * 1.1), low = wave(490, -10, 142, 70 * amp * (i % 2 ? -1 : 1) + 4, 0.7 + i * 0.12, p + i * 0.7)
    return top + 'L' + low.slice(1) + 'Z'
  }, s * (1.5 + i * 0.35), `fill="url(#${id})" opacity=".62"`)
  return scene(
    grad('bg', [[0, '#0E1A4A'], [1, '#23104A']], 'x2="1" y2="1"') + glow('h', '#FF6B4A', 0.45)
    + grad('r0', [[0, '#2E7BFF', 0], [0.4, '#2E7BFF'], [0.75, '#A24BFF', 0.8], [1, '#A24BFF', 0]]) + grad('r1', [[0, '#FF4FA0', 0], [0.5, '#FF4FA0', 0.9], [1, '#FF9A3D', 0]])
    + grad('r2', [[0, '#19D3FF', 0], [0.35, '#19D3FF', 0.8], [1, '#2E7BFF', 0]]) + grad('r3', [[0, '#FFB13D', 0], [0.65, '#FFB13D', 0.9], [1, '#FF4FA0', 0]]) + grad('e', [[0, '#fff', 0], [0.5, '#fff'], [1, '#fff', 0]]),
    `<rect width="480" height="300" fill="url(#bg)"/><ellipse cx="240" cy="142" rx="230" ry="${f(50 + 90 * amp)}" fill="url(#h)"/>${['r0', 'r1', 'r2', 'r3'].map(band).join('')}${[0, 1, 2].map(i => rolling(p => wave(20, 460, 142, 92 * amp + 6, 0.9 + i * 0.2, p + i * 0.9), s * (1.4 + i * 0.3), `fill="none" stroke="url(#e)" stroke-width="${f(2.4 - i * 0.6)}" opacity=".85"`)).join('')}${signs(mood, l.steps, '#fff')}`)
}

const halo = (mood: Mood, l: Lesson): string => {
  const { amp, s } = LIFE[mood]
  const loop = (r: number, high: number, k: number) => (p: number) => through(Array.from({ length: 25 }, (_, i) => {
    const a = i / 24 * TURN, d = r + high * Math.sin(a * k + p) * Math.cos(a * 2 - p)
    return [Math.cos(a) * d, Math.sin(a) * d]
  }))
  const line = (r: number, k: number, w: number, paint: string, time: number, o: number) => rolling(loop(r, 5 + 20 * amp, k), s * time, `fill="none" stroke="url(#${paint})" stroke-width="${w}" opacity="${o}"`)
  return scene(
    grad('bg', [[0, '#2A1633'], [1, '#160F2B']], 'x2="1" y2="1"') + glow('g', '#FF5C7A', 0.5) + glow('g2', '#36C9FF', 0.45)
    + grad('p', [[0, '#FF8A3D'], [0.45, '#FF3D8B'], [1, '#33D6FF']], 'x2="1" y2="1"') + grad('q', [[0, '#33D6FF'], [0.6, '#8C6BFF'], [1, '#FF8A3D']], 'x2="1" y2="1"') + '<filter id="b" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="11"/></filter>',
    `<rect width="480" height="300" fill="url(#bg)"/><circle cx="170" cy="90" r="170" fill="url(#g)"/><circle cx="320" cy="210" r="170" fill="url(#g2)"/>${pull(mood, 92, '#fff')}<g transform="translate(240 142)"><g>${move('rotate', '0;360', mood === 'thinking' ? 2.2 : 16)}<g filter="url(#b)">${line(84, 3, 20, 'p', 1.6, 0.9)}</g>${line(84, 3, 7, 'p', 1.6, 1)}${line(80, 4, 3, 'q', 2.1, 0.9)}${line(89, 5, 1.5, 'q', 1.3, 0.8)}</g></g>${signs(mood, l.steps, '#fff')}`)
}

const sunset = (mood: Mood, l: Lesson): string => {
  const { amp, s } = LIFE[mood]
  const bars = Array.from({ length: 21 }, (_, i) => {
    const mid = 1 - Math.abs(i - 10) / 11, high = 6 + 62 * amp * mid * (0.55 + 0.45 * Math.abs(Math.sin(i * 1.7))), steps = [6, high, high * 0.5, high * 0.85, 6]
    const time = s * (0.55 + (i * 3 % 7) * 0.06)
    return `<rect x="${f(148 + i * 9)}" y="${f(140 - high / 2)}" width="4" height="${f(high)}" rx="2" fill="#fff">${anim('height', steps.map(f), time)}${anim('y', steps.map(v => f(140 - v / 2)), time)}</rect>`
  }).join('')
  const birds = Array.from({ length: 60 }, (_, i) => `<circle cx="${f(230 + (i * 47 % 240))}" cy="${f(18 + (i * 29 % 70))}" r="1.300" fill="#fff" opacity="${(0.15 + (i * 7 % 10) / 22).toFixed(2)}"/>`).join('')
  return scene(
    grad('bg', [[0, '#7C5A78'], [0.45, '#EE9A78'], [0.8, '#FF7430'], [1, '#C93A12']], 'x2="0" y2="1"') + glow('sun', '#FFE2A8', 0.95) + grad('pl', [[0, '#fff', 0.5], [0.5, '#fff', 0.16], [1, '#fff', 0.36]], 'x2="1" y2="1"') + glow('hz', '#4B0F0A', 0.75),
    `<rect width="480" height="300" fill="url(#bg)"/>${birds}<circle cx="240" cy="190" r="150" fill="url(#sun)">${anim('r', ['130', f(150 + 40 * amp), '130'], s * 1.6, soft(2))}</circle><ellipse cx="240" cy="232" rx="170" ry="26" fill="url(#hz)"/><g>${move('translate', '0 0;0 -6;0 0', 4.6, soft(2))}<rect x="118" y="88" width="244" height="104" rx="52" fill="url(#pl)" stroke="#fff" stroke-opacity=".75" stroke-width="1.500"/><path d="M160 98h150" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".6"/>${bars}</g>${mood === 'listening' || mood === 'talking' ? `<rect x="118" y="88" width="244" height="104" rx="52" fill="none" stroke="#fff" stroke-width="2">${anim('stroke-width', ['1', '9', '1'], 1.6)}${anim('stroke-opacity', ['.7', '0', '.7'], 1.6)}</rect>` : ''}${signs(mood, l.steps, '#fff')}`)
}

const bubble = (mood: Mood, l: Lesson): string => {
  const { amp, s } = LIFE[mood]
  const skin = (r: number, high: number, p: number) => through(Array.from({ length: 17 }, (_, i) => {
    const a = i / 16 * TURN, d = r + high * (Math.sin(a * 2 + p) + 0.5 * Math.sin(a * 3 - p))
    return [Math.cos(a) * d, Math.sin(a) * d]
  }))
  const tint = (id: string, x: number, y: number, r: number, k: number) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id})">${move('translate', `0 0;${f(38 * k)} ${f(-28 * k)};${f(-22 * k)} ${f(26 * k)};0 0`, s * (1.8 + Math.abs(k)), soft(3))}</circle>`
  return scene(
    grad('bg', [[0, '#FFF9F3'], [1, '#FFE6DC']], 'x2="1" y2="1"') + glow('a', '#FF8FA3', 1) + glow('b', '#FFC46B', 1) + glow('d', '#8FB6FF', 1) + glow('e', '#8CEBD0', 0.9) + glow('s', '#E98A6A', 0.4)
    + `<radialGradient id="rim"><stop offset=".72" stop-color="#fff" stop-opacity="0"/><stop offset=".97" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#FFB9A8"/></radialGradient><clipPath id="o"><path d="${skin(94, 2 + 6 * amp, 0)}">${anim('d', Array.from({ length: 7 }, (_, i) => skin(94, 2 + 6 * amp, i * TURN / 6)), s * 1.6)}</path></clipPath>`,
    `<rect width="480" height="300" fill="url(#bg)"/><ellipse cx="240" cy="256" rx="110" ry="16" fill="url(#s)"/>${pull(mood, 98, '#F2735C')}<g transform="translate(240 142)"><g clip-path="url(#o)"><rect x="-120" y="-120" width="240" height="240" fill="#FFF1E8"/>${tint('a', -40, 30, 92, 1)}${tint('b', 44, -34, 88, -1)}${tint('d', 40, 48, 84, 0.8)}${tint('e', -46, -46, 74, -0.8)}<circle r="102" fill="url(#rim)"/></g><path d="M-62-44a76 76 0 0 1 34-28" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round"/><circle cx="-70" cy="-24" r="4" fill="#fff"/></g>${signs(mood, l.steps, '#C2412D')}`)
}

const stardust = (mood: Mood, l: Lesson): string => {
  const { amp, s } = LIFE[mood]
  const dots = Array.from({ length: 190 }, (_, i) => {
    const r = Math.sqrt(i + 0.5) * 8.1, a = i * 2.39996, color = ['#7CF5D2', '#D8FFF0', '#FFD66B'][i % 7 === 3 ? 2 : i % 2]
    const small = 1.1 + (i % 3) * 0.3, big = small + 3.6 * amp, wait = (mood === 'listening' ? r : 112 - r) / 112 * s
    return `<circle cx="${f(Math.cos(a) * r)}" cy="${f(Math.sin(a) * r)}" r="${small.toFixed(1)}" fill="${color}"><animate attributeName="r" values="${small.toFixed(1)};${big.toFixed(1)};${small.toFixed(1)};${small.toFixed(1)}" keyTimes="0;.2;.5;1" dur="${s}s" begin="${(wait - s).toFixed(2)}s" repeatCount="indefinite"/></circle>`
  }).join('')
  return scene(
    grad('bg', [[0, '#0A4A46'], [1, '#0B2B3C']], 'x2="1" y2="1"') + glow('g', '#27E0B0', 0.45),
    `<rect width="480" height="300" fill="url(#bg)"/><circle cx="240" cy="142" r="170" fill="url(#g)">${anim('r', ['150', f(165 + 40 * amp), '150'], s * 1.5, soft(2))}</circle><g transform="translate(240 142)"><g>${move('rotate', '0;360', mood === 'thinking' ? 5 : 40)}${dots}</g></g>${signs(mood, l.steps, '#D8FFF0')}`)
}

export const LOOKS: Record<string, { name: string; draw: (mood: Mood, l: Lesson) => string }> = {
  orbit: { name: 'Orbit core', draw: orbit },
  buddy: { name: 'Buddy', draw: (m, l) => agent(l, m) },
  ball: { name: 'Glass', draw: glass },
  ribbons: { name: 'Ribbons', draw: ribbons },
  halo: { name: 'Halo', draw: halo },
  sunset: { name: 'Sunset', draw: sunset },
  bubble: { name: 'Bubble', draw: bubble },
  stardust: { name: 'Stardust', draw: stardust },
}

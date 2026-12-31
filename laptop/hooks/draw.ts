import type { Lesson } from '../types'

const CREAM = '#FFFBF2', INK = '#17212B'

// Simple line icons the picture can use, on a 24 by 24 grid.
export const ICONS: Record<string, string> = {
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
  build: '<path d="m14 7 3 3M5 19l9-9M13 6l5 5 3-3-5-5z"/>',
  page: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M7 13h6M7 16h9"/>',
  file: '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>',
  fix: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2 2M16 16l2 2M18 6l-2 2M8 16l-2 2"/>',
  test: '<path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3M8 15h8"/>',
  check: '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  warning: '<path d="M12 4 2.500 20h19zM12 10v4M12 17v.5"/>',
  person: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  message: '<path d="M4 5h16v11H10l-4 4v-4H4z"/>',
  picture: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m4 19 6-5 4 3 3-3 4 4"/>',
  video: '<rect x="3" y="6" width="12" height="12" rx="2"/><path d="m15 11 6-4v10l-6-4z"/>',
  data: '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 4 16 4 16 0V6M4 12c0 4 16 4 16 0"/>',
  web: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18"/>',
  money: '<circle cx="12" cy="12" r="9"/><path d="M9 8h6M9 11h6M9 8c6 0 6 6 0 6l5 4"/>',
  idea: '<path d="M9 18h6M10 21h4M8 15a6 6 0 1 1 8 0z"/>',
  mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
  phone: '<rect x="7" y="2.500" width="10" height="19" rx="2"/><path d="M11 18.500h2"/>',
  button: '<rect x="3" y="7" width="18" height="10" rx="5"/><path d="M8 12h8"/>',
  folder: '<path d="M3 6h6l2 3h10v10H3z"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}

export const wrap = (text: string, width: number, max: number): string[] => {
  const lines: string[] = []
  let line = ''
  for (const word of text.split(/\s+/).filter(Boolean)) {
    if (line && (line + ' ' + word).length > width) { lines.push(line); line = word }
    else line = line ? line + ' ' + word : word
  }
  if (line) lines.push(line)
  if (lines.length <= max) return lines
  return [...lines.slice(0, max - 1), lines[max - 1]!.slice(0, width - 1) + '…']
}
export type Mood = 'idle' | 'listening' | 'thinking' | 'working' | 'talking' | 'done' | 'you'
// Each mood has its own colour, so a glance across the room is enough: deep, bright, glow.
const SKIES: Record<Mood, [string, string, string]> = {
  idle: ['#0B5563', '#1C9C97', '#7FE0CF'],
  listening: ['#0A4F9E', '#1FA2E0', '#9BE3FF'],
  thinking: ['#54306E', '#B0568F', '#FFC1D6'],
  working: ['#16337F', '#2F6BEA', '#8FB8FF'],
  talking: ['#C9353F', '#FF7A4D', '#FFD08A'],
  done: ['#0A6B4E', '#2FB37C', '#B6F0C0'],
  you: ['#D98200', '#FFB82E', '#FFF0B8'],
}
export const moodOf = (l: Lesson, isTalking: boolean, isListening: boolean): Mood =>
  isTalking ? 'talking' : isListening ? 'listening' : l.phase === 'working' ? 'working' : l.phase === 'idle' ? 'idle' : l.you ? 'you' : 'done'

const n = (v: number): string => v.toFixed(1)
// A soft closed shape through eight points; each phase moves the points, so shapes can melt into each other.
const blob = (r: number, wobble: number, phase: number): string => {
  const at = Array.from({ length: 8 }, (_, i) => {
    const a = i * Math.PI / 4
    const d = r + wobble * (Math.sin(a * 2 + phase) + 0.6 * Math.sin(a * 3 - phase * 2))
    return [Math.cos(a) * d, Math.sin(a) * d] as const
  })
  const p = (i: number) => at[(i + 8) % 8]!
  let d = `M${n(p(0)[0])} ${n(p(0)[1])}`
  for (let i = 0; i < 8; i++) {
    const [a, b, c, e] = [p(i - 1), p(i), p(i + 1), p(i + 2)]
    d += `C${n(b[0] + (c[0] - a[0]) / 6)} ${n(b[1] + (c[1] - a[1]) / 6)} ${n(c[0] - (e[0] - b[0]) / 6)} ${n(c[1] - (e[1] - b[1]) / 6)} ${n(c[0])} ${n(c[1])}`
  }
  return d + 'Z'
}
const living = (r: number, wobble: number, seconds: number, from: number, paint: string): string => {
  const shapes = [0, 1, 2, 3, 4, 5, 6].map(i => blob(r, wobble, from + i * Math.PI / 3))
  return `<path d="${shapes[0]}" ${paint}><animate attributeName="d" dur="${seconds}s" repeatCount="indefinite" values="${shapes.join(';')}"/></path>`
}
const ease = (count: number): string => `calcMode="spline" keySplines="${Array(count).fill('.45 0 .25 1').join(';')}"`

const eyes = (mood: Mood): string => {
  if (mood === 'done') return `<path d="M-32 -6q9 -13 18 0M14 -6q9 -13 18 0" fill="none" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>`
  const tall = mood === 'listening' ? 15 : mood === 'you' ? 14 : 12
  const eye = (x: number) => `<ellipse cx="${x}" cy="-10" rx="8" ry="${tall}" fill="${INK}"><animate attributeName="ry" values="${tall};${tall};1;${tall}" keyTimes="0;.93;.965;1" dur="4.200s" repeatCount="indefinite"/></ellipse><circle cx="${x + 3}" cy="-15" r="2.600" fill="#fff"/>`
  const look = mood === 'working' || mood === 'thinking' ? `<animateTransform attributeName="transform" type="translate" values="0 0;-12 3;-12 3;12 3;12 3;0 0" keyTimes="0;.15;.4;.55;.85;1" dur="5s" repeatCount="indefinite" ${ease(5)}/>`
    : mood === 'idle' ? `<animateTransform attributeName="transform" type="translate" values="0 0;0 0;8 -3;8 -3;0 0" keyTimes="0;.5;.6;.85;1" dur="7s" repeatCount="indefinite" ${ease(4)}/>` : ''
  return `<g>${look}${eye(-23)}${eye(23)}</g>`
}
const mouth = (mood: Mood): string => {
  // While it talks, the mouth is its voice: seven bars that rise and fall.
  if (mood === 'talking') {
    const tall = [8, 16, 24, 30, 22, 17, 9]
    return tall.map((h, i) => {
      const low = 5, x = (i - 3) * 9 - 2.5, steps = [low, h, h * 0.45, h * 0.9, low]
      return `<rect x="${x}" y="${28 - h / 2}" width="5" height="${h}" rx="2.500" fill="${INK}"><animate attributeName="height" values="${steps.map(n).join(';')}" dur="${(0.62 + (i * 3 % 5) * 0.07).toFixed(2)}s" repeatCount="indefinite"/><animate attributeName="y" values="${steps.map(v => n(28 - v / 2)).join(';')}" dur="${(0.62 + (i * 3 % 5) * 0.07).toFixed(2)}s" repeatCount="indefinite"/></rect>`
    }).join('')
  }
  if (mood === 'listening') return `<ellipse cx="0" cy="24" rx="6" ry="7" fill="${INK}"/>`
  const d = mood === 'done' ? 'M-17 16q17 22 34 0' : mood === 'working' || mood === 'thinking' ? 'M-9 23h18' : 'M-12 19q12 12 24 0'
  return `<path d="${d}" fill="none" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>`
}

const arc = (r: number, from: number, to: number): string => {
  const at = (t: number) => `${n(Math.sin(t) * r)} ${n(-Math.cos(t) * r)}`
  return `M${at(from)}A${r} ${r} 0 ${to - from > Math.PI ? 1 : 0} 1 ${at(to)}`
}
// One piece of the ring for each step of the plan: filled when done, pulsing while it is being worked on.
const ring = (l: Lesson): string => {
  const count = l.steps.length
  if (!count) return `<path d="${arc(112, 0, 1.6)}" fill="none" stroke="${CREAM}" stroke-width="7" stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1.800s" repeatCount="indefinite"/></path>`
  const size = 2 * Math.PI / count, gap = count > 1 ? 0.14 : 0.001
  return l.steps.map((s, i) => `<path d="${arc(112, i * size + gap / 2, (i + 1) * size - gap / 2)}" fill="none" stroke="${CREAM}" stroke-width="8" stroke-linecap="round" opacity="${s.status === 'completed' ? 1 : 0.25}">${s.status === 'in_progress' ? '<animate attributeName="opacity" values=".25;.95;.25" dur="1.600s" repeatCount="indefinite"/>' : ''}</path>`).join('')
}
const ripples = (from: number, to: number, seconds: number, color: string): string => [0, 1, 2].map(i =>
  `<circle r="${from}" fill="none" stroke="${color}" stroke-width="3" opacity="0"><animate attributeName="r" values="${from};${to}" dur="${seconds}s" begin="${n(i * seconds / 3)}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;.7;0" dur="${seconds}s" begin="${n(i * seconds / 3)}s" repeatCount="indefinite"/></circle>`).join('')
const burst = (color: string): string => Array.from({ length: 18 }, (_, i) => {
  const a = i * Math.PI / 9, far = 130 + (i * 37 % 60), size = 4 + i % 3 * 2
  return `<circle r="${size}" fill="${i % 3 ? color : CREAM}" opacity="0"><animate attributeName="cx" values="${n(Math.cos(a) * 60)};${n(Math.cos(a) * far)}" dur="1.300s" fill="freeze" ${ease(1)}/><animate attributeName="cy" values="${n(Math.sin(a) * 60)};${n(Math.sin(a) * far * 0.75)}" dur="1.300s" fill="freeze" ${ease(1)}/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.6;1" dur="1.300s" fill="freeze"/></circle>`
}).join('')

export const agent = (l: Lesson, mood: Mood): string => {
  const [deep, bright, glow] = SKIES[mood]
  const drift = (x: number, y: number, r: number, dx: number, dy: number, s: number) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#g)"><animateTransform attributeName="transform" type="translate" values="0 0;${dx} ${dy};0 0" dur="${s}s" repeatCount="indefinite" ${ease(2)}/></circle>`
  const around = mood === 'talking' ? ripples(84, 175, 2.4, CREAM) : mood === 'listening' ? ripples(180, 82, 2.4, CREAM) : mood === 'working' ? ring(l) : mood === 'thinking' ? ring({ ...l, steps: [] }) : mood === 'done' ? burst(glow) : ''
  const sway = mood === 'talking' ? 'values="0 0;0 -5;0 2;0 0" dur="1.600s"' : 'values="0 0;0 -7;0 3;0 0" dur="4.500s"'
  return `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="300" viewBox="0 0 480 300"><defs><linearGradient id="s" x1="0" y1="0" x2="1" y2="1"><stop stop-color="${deep}"/><stop offset="1" stop-color="${bright}"/></linearGradient><radialGradient id="g"><stop stop-color="${glow}" stop-opacity=".65"/><stop offset="1" stop-color="${glow}" stop-opacity="0"/></radialGradient><radialGradient id="b" cx=".38" cy=".3" r=".8"><stop stop-color="#fff"/><stop offset=".6" stop-color="${CREAM}"/><stop offset="1" stop-color="${glow}"/></radialGradient><clipPath id="c"><rect width="480" height="300" rx="28"/></clipPath></defs>`
    + `<g clip-path="url(#c)"><rect width="480" height="300" fill="url(#s)"/>${drift(80, 250, 170, 70, -50, 11)}${drift(410, 50, 150, -60, 60, 13)}`
    + `<g transform="translate(240 150)">${around}<g><animateTransform attributeName="transform" type="translate" ${sway} repeatCount="indefinite" ${ease(3)}/>`
    + `${living(88, 7, 9, 2, `fill="${glow}" opacity=".35"`)}${living(74, mood === 'talking' ? 6 : 3.5, mood === 'talking' ? 3 : 7, 0, 'fill="url(#b)"')}${eyes(mood)}${mouth(mood)}</g></g></g></svg>`
}

import type { Item, Live, Point, Show, Step } from '../types'
import { ICONS, wrap } from './draw'
import { TALL } from './looks'

// Jarvis explains by pointing: the screen she talks about is drawn, all of it goes dim but the part she means,
// and the light and the pointer travel to the next part with her next sentence.
const INK = '#17212B', PAPER = '#FFFFFF', SOFT = '#5B6670', LINE = '#B9C7CD'
const ORANGE = '#FF7A4D', BLUE = '#2F6BEA', GREEN = '#1F9D6B', YELLOW = '#FFB82E', RED = '#D93A3F'
const COLORS = [ORANGE, BLUE, GREEN, YELLOW, '#8A4FD3']
const FONT = 'font-family="Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"'
const n = (v: number): string => (Math.round(v * 100) / 100).toString()
const esc = (t: string): string => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
const EASE = 'calcMode="spline" keySplines=".2 .8 .3 1"'

const words = (t: string, x: number, y: number, size: number, more = '', wide = 99, max = 1): string =>
  wrap(t, wide, max).map((l, i) => `<text x="${n(x)}" y="${n(y + i * size * 1.2)}" ${FONT} font-size="${size}" fill="${INK}" ${more}>${esc(l)}</text>`).join('')
const MID = 'text-anchor="middle" font-weight="600"'
// Appears at a moment, growing into place.
const pop = (x: number, y: number, at: number, inner: string): string =>
  `<g transform="translate(${n(x)} ${n(y)})"><g transform="scale(0)"><animateTransform attributeName="transform" type="scale" values="0;1.1;1" keyTimes="0;.7;1" begin="${n(at)}s" dur=".5s" fill="freeze"/>${inner}</g></g>`
const icon = (name: string, x: number, y: number, size: number, color: string, weight = 2): string =>
  `<g transform="translate(${n(x - size / 2)} ${n(y - size / 2)}) scale(${n(size / 24)})" fill="none" stroke="${color}" stroke-width="${weight}" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] ?? ICONS.idea}</g>`
const loop = (attr: string, values: string, s: number, more = ''): string => `<animate attributeName="${attr}" values="${values}" dur="${s}s" repeatCount="indefinite" ${more}/>`

type Rect = [number, number, number, number]
type State = Point['mood']
const frame = (body: string): string =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="${TALL}" viewBox="0 0 480 ${TALL}"><defs><clipPath id="c"><rect width="480" height="${TALL}" rx="28"/></clipPath></defs><g clip-path="url(#c)"><rect width="480" height="${TALL}" fill="#9DB7C1"/>${body}</g></svg>`
const white = 'style="fill:#fff"'
const box = (r: Rect, round: number, fill: string, more = ''): string => `<rect x="${n(r[0])}" y="${n(r[1])}" width="${n(r[2])}" height="${n(r[3])}" rx="${round}" fill="${fill}" ${more}/>`
const rows = (x: number, y: number, w: number, h: number, count: number, gap = 8): Rect[] => {
  const each = Math.min(62, (h - gap * (count - 1)) / count)
  return Array.from({ length: count }, (_, i) => [x, y + i * (each + gap), w, each])
}
const grid = (x: number, y: number, w: number, h: number, count: number): Rect[] => {
  if (count < 3) return rows(x, y, w, h, count)
  const lines = Math.ceil(count / 2), high = (h - 8 * (lines - 1)) / lines, half = (w - 8) / 2
  return Array.from({ length: count }, (_, i) => [x + (i % 2) * (half + 8), y + Math.floor(i / 2) * (high + 8), i === count - 1 && count % 2 ? w : half, high])
}

// Each kind of screen: its frame, and where its parts sit.
const SCREENS: Record<string, { back: (name: string) => string; seats: (count: number) => Rect[] }> = {
  website: {
    back: name => box([14, 12, 452, 284], 14, PAPER) + `<path d="M14 46V26a14 14 0 0 1 14-14h424a14 14 0 0 1 14 14v20z" fill="${INK}"/>${[30, 44, 58].map((x, i) => `<circle cx="${x}" cy="29" r="4.500" fill="${[RED, YELLOW, GREEN][i]}"/>`).join('')}${box([76, 18, 300, 22], 11, '#33424F')}${words(name, 90, 34, 14, white, 38)}`,
    seats: count => count < 2 ? [[24, 56, 432, 230]] : [[24, 56, 432, 42], ...grid(24, 106, 432, 180, count - 1)],
  },
  app: {
    back: name => box([14, 12, 452, 284], 14, '#F3F6F6') + `<path d="M28 12h84v284H28a14 14 0 0 1-14-14V26a14 14 0 0 1 14-14z" fill="${INK}"/>${words(name, 63, 40, 14, `${MID} ${white}`, 11, 2)}${[84, 112, 140, 168].map((y, i) => box([28, y, [58, 46, 62, 50][i]!, 9], 4.5, '#4A5A68')).join('')}`,
    seats: count => grid(122, 22, 334, 264, count),
  },
  phone: {
    back: name => box([128, 6, 224, 296], 30, INK) + box([136, 14, 208, 280], 23, '#F3F6F6') + box([210, 20, 60, 9], 4.5, INK) + words(name, 240, 52, 16, MID, 21),
    seats: count => rows(146, 64, 188, 220, count, 6),
  },
  chat: {
    back: name => box([60, 12, 360, 284], 16, '#F3F6F6') + `<path d="M60 48V28a16 16 0 0 1 16-16h328a16 16 0 0 1 16 16v20z" fill="${INK}"/>${words(name, 80, 36, 16, white, 34)}`,
    seats: count => rows(72, 58, 270, 228, count).map((r, i) => [i % 2 ? 138 : 72, r[1], r[2], r[3]]),
  },
  files: {
    back: name => box([40, 12, 400, 284], 14, PAPER) + `<path d="M40 48V26a14 14 0 0 1 14-14h372a14 14 0 0 1 14 14v22z" fill="${YELLOW}"/>${words(name, 60, 36, 16, 'font-weight="700"', 38)}`,
    seats: count => rows(50, 58, 380, 228, count, 5),
  },
  settings: {
    back: name => box([40, 12, 400, 284], 14, '#F3F6F6') + words(name, 60, 42, 19, 'font-weight="700"', 34),
    seats: count => rows(50, 58, 380, 228, count),
  },
  document: {
    back: name => box([84, 10, 312, 290], 8, PAPER) + words(name, 104, 40, 18, 'font-weight="700"', 28) + box([104, 49, 80, 5], 2.5, ORANGE),
    seats: count => rows(94, 62, 292, 226, count, 6),
  },
}
export const SCREEN_NAMES = Object.keys(SCREENS)

const badge = (x: number, y: number, state: State, at: number): string => {
  if (state === 'note') return ''
  const mark = state === 'good' ? '<path d="m-5.500 0 4 4.500 7-9" ' : '<path d="M-5-5 5 5M5-5-5 5" '
  const inner = `<circle r="12" fill="${state === 'good' ? GREEN : RED}" stroke="#fff" stroke-width="2.500"/>${mark}fill="none" stroke="#fff" stroke-width="3.200" stroke-linecap="round" stroke-linejoin="round"/>`
  return at ? pop(x, y, at, inner) : `<g transform="translate(${n(x)} ${n(y)})">${inner}</g>`
}
const part = (kind: string, i: Item, r: Rect, k: number, state: State, at: number): string => {
  const [x, y, w, h] = r, mid = y + h / 2, isTall = h > 74
  const fill = kind === 'chat' ? (k % 2 ? '#FFD9C9' : PAPER) : kind === 'website' ? ['#FFE1D5', '#DCE8FF', '#D5F0E3', '#FFF0CC', '#E9DDF8', '#D7EEF1'][k % 6]! : kind === 'files' || kind === 'document' ? '#F3F6F6' : PAPER
  const size = Math.min(isTall ? 38 : 24, h - 10), wide = Math.floor((w - (isTall ? 20 : 66)) / 8.8)
  const lines = wrap(i.text, wide, isTall ? 2 : h > 42 ? 2 : 1)
  const text = isTall
    ? icon(i.icon, x + w / 2, y + h * 0.33, Math.min(size, h * 0.36), INK) + words(i.text, x + w / 2, lines.length > 1 ? Math.min(mid + 24, y + h - 27) : y + h * 0.33 + 40, 16, MID, wide, 2)
    : icon(i.icon, x + 24, mid, size, INK) + words(i.text, x + 44, mid + 5.5 - (lines.length - 1) * 9.5, 16, 'font-weight="600"', wide, lines.length)
  return box(r, Math.min(12, h / 2), fill) + text + badge(x + w - 14, isTall ? y + 14 : mid, state, at)
}

const hole = ([x, y, w, h]: Rect): string => {
  const c = Math.min(14, w / 2, h / 2)
  return `M0 0H480V${TALL}H0ZM${n(x + c)} ${n(y)}h${n(w - c * 2)}q${c} 0 ${c} ${c}v${n(h - c * 2)}q0 ${c} -${c} ${c}h${n(c * 2 - w)}q-${c} 0 -${c} -${c}v${n(c * 2 - h)}q0 -${c} ${c} -${c}z`
}
const grow = ([x, y, w, h]: Rect, by: number): Rect => [x - by, y - by, w + by * 2, h + by * 2]
// The light and the pointer going from one part to the next, and a tag that says what matters there.
const light = (from: Rect | undefined, to: Rect, tag: string, mood: State): string => {
  const a: Rect = from ? grow(from, 5) : [0, 0, 480, TALL], b = grow(to, 5), go = (attr: string, x: string, y: string) => `<animate attributeName="${attr}" values="${x};${y}" begin=".1s" dur=".55s" fill="freeze" ${EASE}/>`
  const tip = (r: Rect): [number, number] => [Math.min(450, r[0] + r[2] - 26), r[1] + r[3] - 14]
  const [px, py] = from ? tip(from) : [430, 330], [qx, qy] = tip(to)
  const label = wrap(tag, 26, 1)[0] ?? '', wide = label.length * 9.4 + 30
  const tx = Math.min(470 - wide / 2, Math.max(10 + wide / 2, to[0] + to[2] / 2)), ty = to[1] + to[3] + 27 < 300 ? to[1] + to[3] + 27 : to[1] - 27 > 16 ? to[1] - 27 : to[1] + 22
  const color = mood === 'good' ? GREEN : mood === 'bad' ? RED : YELLOW
  return `<path d="${hole(a)}" fill="${INK}" fill-rule="evenodd" opacity="${from ? '.62' : '0'}">${go('d', hole(a), hole(b))}${from ? '' : '<animate attributeName="opacity" values="0;.62" begin=".1s" dur=".55s" fill="freeze"/>'}</path>`
    + `<rect x="${n(b[0])}" y="${n(b[1])}" width="${n(b[2])}" height="${n(b[3])}" rx="${n(Math.min(14, b[3] / 2))}" fill="none" stroke="${color}" stroke-width="4">${go('x', n(a[0]), n(b[0]))}${go('y', n(a[1]), n(b[1]))}${go('width', n(a[2]), n(b[2]))}${go('height', n(a[3]), n(b[3]))}<animate attributeName="stroke-opacity" values="1;.45;1" dur="1.500s" repeatCount="indefinite"/></rect>`
    + (label ? pop(tx, ty, 0.6, `<rect x="${n(-wide / 2)}" y="-17" width="${n(wide)}" height="34" rx="17" fill="${color}"/>${words(label, 0, 6, 17, `${MID} ${mood === 'note' ? '' : white}`, 40)}`) : '')
    + `<g transform="translate(${n(qx)} ${n(qy)})"><animateTransform attributeName="transform" type="translate" values="${n(px)} ${n(py)};${n(qx)} ${n(qy)}" begin=".1s" dur=".6s" fill="freeze" ${EASE}/><path d="M0 0v27l6.500-6 5.500 12 6.500-3-5.500-11.500h9.500z" fill="${INK}" stroke="#fff" stroke-width="2.500" stroke-linejoin="round"/></g>`
}

// The moment when Jarvis says her sentence number "at".
export const drawPoint = (show: Show, at: number): string => {
  const screen = SCREENS[show.kind] ?? SCREENS.app!, seats = screen.seats(show.parts.length)
  const now = show.points[at]!, before = show.points[at - 1]
  const state = (k: number, until: number): State => show.points.slice(0, until).filter(p => p.part === k).pop()?.mood ?? 'note'
  return frame(screen.back(show.name) + show.parts.map((p, k) => {
    const isNew = k === now.part && state(k, at) !== now.mood
    return part(show.kind, p, seats[k]!, k, isNew ? now.mood : state(k, at + 1), isNew ? 0.55 : 0)
  }).join('') + light(before && seats[before.part], seats[now.part]!, now.tag, now.mood))
}

// What is being done at this very moment, moving for as long as it goes on.
const DOING: Record<string, string> = { look: 'Looking through it', write: 'Writing it', web: 'On the web', test: 'Checking it works', build: 'Putting it together', run: 'Working on it' }
const doing = (kind: string): string => {
  const sheet = (x: number, y: number, more = '') => `<g transform="translate(${x} ${y})">${more}<rect x="-44" y="-56" width="88" height="112" rx="12" fill="${PAPER}"/>${[-34, -18, -2, 14, 30].map((v, k) => `<rect x="-30" y="${v}" width="${[60, 48, 56, 40, 52][k]}" height="6" rx="3" fill="${LINE}"/>`).join('')}</g>`
  if (kind === 'look') return sheet(130, 150) + sheet(240, 150) + sheet(350, 150) + `<g><animateTransform attributeName="transform" type="translate" values="0 0;110 18;220 0;110 -14;0 0" dur="5s" repeatCount="indefinite"/><circle cx="130" cy="146" r="33" fill="#7FE8E2" opacity=".45"/><circle cx="130" cy="146" r="33" fill="none" stroke="${INK}" stroke-width="7"/><path d="m155 171 24 24" stroke="${INK}" stroke-width="11" stroke-linecap="round"/></g>`
  if (kind === 'write') return `<rect x="130" y="72" width="220" height="160" rx="18" fill="${PAPER}"/>` + [0, 1, 2, 3, 4].map(k => `<rect x="152" y="${94 + k * 26}" width="0" height="9" rx="4.500" fill="${COLORS[k]}">${loop('width', `0;0;${[170, 130, 158, 104, 146][k]};${[170, 130, 158, 104, 146][k]}`, 5, `keyTimes="0;${n(k * 0.16 + 0.01)};${n(k * 0.16 + 0.17)};1"`)}</rect>`).join('') + `<g transform="translate(0 -4)"><animateTransform attributeName="transform" type="translate" values="150 92;322 92;150 118;282 118;150 144;310 144;150 170;256 170;150 196;298 196" dur="5s" repeatCount="indefinite"/><path d="M0 8 6-8 34-36l10 10L16 2z" fill="${ORANGE}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/></g>`
  if (kind === 'web') return `<g transform="translate(240 150)"><circle r="76" fill="${BLUE}"/><g fill="none" stroke="#fff" stroke-width="4" opacity=".9"><path d="M-76 0H76M-66-38H66M-66 38H66"/><ellipse rx="30" ry="76">${loop('rx', '76;0;76', 5)}</ellipse><ellipse rx="60" ry="76">${loop('rx', '38;76;0;38', 5)}</ellipse></g><circle r="94" fill="none" stroke="${ORANGE}" stroke-width="5" stroke-linecap="round" stroke-dasharray="90 500"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2.6s" repeatCount="indefinite"/></circle></g>`
  if (kind === 'test') return [0, 1, 2].map(k => { const y = 98 + k * 52, a = n(0.08 + k * 0.24), b = n(0.14 + k * 0.24); return `<rect x="110" y="${y - 21}" width="260" height="42" rx="14" fill="${PAPER}"/><rect x="162" y="${y - 4}" width="${[150, 118, 136][k]}" height="8" rx="4" fill="${LINE}"/><circle cx="136" cy="${y}" r="12" fill="none" stroke="${LINE}" stroke-width="4"/><g opacity="0">${loop('opacity', '0;0;1;1;0', 5, `keyTimes="0;${a};${b};.94;1"`)}<circle cx="136" cy="${y}" r="14" fill="${GREEN}"/><path d="m129 ${y} 5 5.500 9-11" fill="none" stroke="#fff" stroke-width="3.400" stroke-linecap="round" stroke-linejoin="round"/></g>` }).join('')
  if (kind === 'build') return [[-52, 40, ORANGE], [52, 40, BLUE], [-52, -40, GREEN], [52, -40, YELLOW]].map(([x, y, c], k) => `<g transform="translate(${240 + Number(x)} ${152 + Number(y)})"><g>${`<animateTransform attributeName="transform" type="translate" values="0 -34;0 -34;0 0;0 0;0 0" keyTimes="0;${n(k * 0.17 + 0.01)};${n(k * 0.17 + 0.13)};.95;1" dur="5s" repeatCount="indefinite"/>${loop('opacity', '0;0;1;1;0', 5, `keyTimes="0;${n(k * 0.17 + 0.01)};${n(k * 0.17 + 0.13)};.95;1"`)}`}<rect x="-49" y="-37" width="98" height="74" rx="14" fill="${c}"/></g></g>`).join('')
  const cog = (x: number, y: number, r: number, c: string, way: string) => `<g transform="translate(${x} ${y})"><g><animateTransform attributeName="transform" type="rotate" ${way} dur="6s" repeatCount="indefinite"/>${Array.from({ length: 8 }, (_, k) => `<rect x="${-r * 0.17}" y="${n(-r * 1.25)}" width="${n(r * 0.34)}" height="${n(r * 0.5)}" rx="4" fill="${c}" transform="rotate(${k * 45})"/>`).join('')}<circle r="${r}" fill="${c}"/><circle r="${n(r * 0.42)}" fill="#E1EBEC"/></g></g>`
  return cog(200, 160, 50, ORANGE, 'from="0" to="360"') + cog(296, 122, 34, BLUE, 'from="22" to="-338"')
}
// While work goes on: the plan as a list with the light on the step being done, and what is being done to it beside it.
export const drawLive = (live: Live, steps: Step[]): string => {
  if (live.kind === 'ask') {
    const seats = rows(70, 62, 340, 224, live.items.length)
    return frame(box([50, 12, 380, 284], 16, '#F3F6F6') + words('Pick one', 72, 43, 20, 'font-weight="700"') + live.items.map((i, k) => part('app', i, seats[k]!, k, 'note', 0)).join('')
      + `<g><animateTransform attributeName="transform" type="translate" values="${seats.map(r => `370 ${n(r[1] + r[3] - 16)}`).join(';')};370 ${n(seats[0]![1] + seats[0]![3] - 16)}" dur="${Math.max(2, seats.length * 1.1)}s" repeatCount="indefinite"/><path d="M0 0v27l6.500-6 5.500 12 6.500-3-5.500-11.500h9.500z" fill="${INK}" stroke="#fff" stroke-width="2.500"/></g>`)
  }
  const title = DOING[live.kind] ?? DOING.run!
  if (!steps.length) return frame(box([14, 12, 452, 284], 14, '#E6EEEF') + words(title, 34, 44, 20, 'font-weight="700"') + `<g transform="translate(0 8)">${doing(live.kind)}</g>` + words(live.label, 240, 278, 16, MID, 46))
  const on = Math.max(0, steps.findIndex(s => s.status === 'in_progress')), first = Math.max(0, Math.min(on - 2, steps.length - 5)), list = steps.slice(first, first + 5)
  const seats = rows(24, 56, 252, 230, list.length, 6), seat = seats[on - first] ?? seats[0]!
  return frame(box([14, 12, 272, 284], 14, '#F3F6F6') + words('Step ' + (on + 1) + ' of ' + steps.length, 32, 42, 18, 'font-weight="700"')
    + list.map((s, k) => {
      const [x, y, w, h] = seats[k]!, mid = y + h / 2, lines = wrap(s.text, 23, h > 40 ? 2 : 1)
      return box(seats[k]!, 12, PAPER) + (s.status === 'completed' ? `<g transform="translate(${x + 20} ${n(mid)})"><circle r="11" fill="${GREEN}"/><path d="m-5 0 4 4 6.500-8.500" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g>` : `<circle cx="${x + 20}" cy="${n(mid)}" r="9.500" fill="none" stroke="${s.status === 'pending' ? LINE : ORANGE}" stroke-width="3.500" ${s.status === 'pending' ? '' : 'stroke-dasharray="40 20"'}>${s.status === 'pending' ? '' : `<animateTransform attributeName="transform" type="rotate" from="0 ${x + 20} ${n(mid)}" to="360 ${x + 20} ${n(mid)}" dur="1.200s" repeatCount="indefinite"/>`}</circle>`)
        + words(s.text, x + 40, mid + 5.5 - (lines.length - 1) * 9.5, 16, 'font-weight="600"', 23, lines.length) + (w ? '' : '')
    }).join('')
    + `<path d="${hole(grow(seat, 5))}" fill="${INK}" fill-rule="evenodd" opacity=".55"/><rect x="${n(seat[0] - 5)}" y="${n(seat[1] - 5)}" width="${n(seat[2] + 10)}" height="${n(seat[3] + 10)}" rx="14" fill="none" stroke="${YELLOW}" stroke-width="4">${loop('stroke-opacity', '1;.4;1', 1.5)}</rect>`
    + box([298, 40, 170, 228], 18, '#E6EEEF') + `<g transform="translate(275 78) scale(.45)">${doing(live.kind)}</g>` + words(title, 383, 72, 16, MID, 20) + words(live.label, 383, 204, 15, MID, 19, 3))
}
// What a tool is about to do, as something that can be shown.
export const liveOf = (e: any): Live | undefined => {
  const name = String(e.tool), said = String(e.description ?? ''), file = String(e.file_path ?? e.path ?? '').split(/[\\/]/).pop() ?? ''
  const live = (kind: string, label: string): Live => ({ kind, label: label.slice(0, 80), items: [] })
  if (name === 'AskUserQuestion') return { kind: 'ask', label: '', items: (e.questions?.[0]?.options ?? []).map((o: any) => ({ icon: 'idea', text: String(o.label) })) }
  if (name === 'Bash' || name === 'PowerShell') return live(/\b(test|check|verif|validat|try|measure|confirm)/i.test(said) ? 'test' : /\b(build|make|create|install|render|add|set up)/i.test(said) ? 'build' : /\b(find|look|read|list|search|show)/i.test(said) ? 'look' : 'run', said)
  if (/^(Read|Glob|Grep)$/.test(name)) return live('look', said || file || String(e.pattern ?? ''))
  if (/^(Edit|Write|NotebookEdit)$/.test(name)) return live('write', file)
  if (name === 'WebSearch') return live('web', String(e.query ?? ''))
  if (/WebFetch|[Bb]rowser|chrome/.test(name)) return live('web', String(e.url ?? 'Using the browser').replace(/^https?:\/\/(www\.)?/, '').split(/[/?#]/)[0]!)
  if (/publish|create|write|generate/i.test(name)) return live('build', said)
  return undefined
}

// Which sentence is being spoken now.
export const joined = (show: Show): string => show.points.map(p => p.say).join(' ')
export const pointAt = (show: Show, at: number): number => {
  let end = 0
  for (let i = 0; i < show.points.length; i++) { end += show.points[i]!.say.length + 1; if (at < end) return i }
  return show.points.length - 1
}

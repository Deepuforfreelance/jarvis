import { expect, test } from 'claude-code/testing'

import { moodOf } from './draw'
import { drawLive, drawPoint, joined, liveOf, pointAt, SCREEN_NAMES } from './scenes'
import { caption, chatSoFar, forNova, showOf } from './words'

const PANE = {
  plugin: 'nova', component: 'Pane', requestId: 'nova',
  props: { title: 'Jarvis', isFocused: false, bodyColumns: 50, placement: 'dock', scroll: { offset: 0, bodyRows: 40 }, view: {} },
} as const
const TALK = {
  title: 'Your page is ready', screen: { kind: 'website', name: 'Bakery', parts: [{ icon: 'page', text: 'Header' }, { icon: 'message', text: 'Contact form' }, { icon: 'web', text: 'Map' }] },
  points: [{ say: 'I built the page.', part: 1, tag: 'Done', mood: 'good' }, { say: 'The form is not connected.', part: 2, tag: 'Not yet', mood: 'bad' }],
  unchecked: 'a real phone', todo: ['Test on phone'], you: 'Tell me if you like it',
}
const setup = async ($: any, on: any, isFailing = false, heard: object[] = [], rows: object[] = [], think?: object, isAsleep = false) => {
  const said: string[] = [], filled: string[] = [], sent: string[] = [], store: Record<string, unknown> = {}
  on('command.register', () => ({ value: { command: 'jarvis' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.close', () => ({ value: undefined }))
  on('session.messages', () => ({ value: rows }))
  on('process.close', () => { sent.push('closed'); end?.({ value: { exit: { code: 0, signal: null } } }); return { value: undefined } })
  on('ui.log', () => ({ value: undefined }))
  on('store.get', (_: any, e: any) => ({ value: store[e.key] }))
  on('store.set', (_: any, e: any) => { store[e.key] = e.value; return { value: undefined } })
  on('process.hookEnv', () => ({ value: { CLAUDE_PLUGIN_ROOT: 'C:\\Users\\me\\.claude\\skills\\nova' } }))
  on('process.send', (_: any, e: any) => { sent.push(e.text); return { value: undefined } })
  let queue: any[] = [], end: ((v: any) => void) | undefined
  on('process.open', () => { queue = heard.map(h => ({ stream: 'stdout', text: JSON.stringify(h) + '\n' })); return { value: { token: 'ears' } } })
  on('process.read', () => { const one = queue.shift(); return one ? { value: one } : new Promise(go => { end = go }) })
  on('prompt.read', () => ({ value: { text: '', cursor: 0 } }))
  on('prompt.fill', (_: any, e: any) => { filled.push(e.text); return { isFilled: true } })
  on('ui.copy', (_: any, e: any) => { filled.push('copied ' + e.text); return { value: { isCopied: true } } })
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {} }))
  on('turn.start', (_: any, e: any) => ({ turnId: e.turnId }))
  on('turn.complete', (_: any, e: any) => ({ text: e.answer }))
  on('process.spawn', async function* (_: any, e: any) { said.push(e.input); yield { stream: 'stdout', text: '@0;' }; return { value: { code: 0, signal: null } } })
  on('model.complete', (_: any, e: any) => ({ value: isFailing
    ? { isAnswered: false, reason: 'api-error', status: 500, error: 'server_error', usage: {} }
    : { isAnswered: true, text: JSON.stringify(think ?? TALK), usage: {} } }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  if (!isAsleep) {
    await $.command.run({ command: 'jarvis', args: '' } as any)
    if (!heard.length && !rows.length) { await until(() => said.length > 0); await until(() => false); said.length = 0 }
  }
  return Object.assign(said, { filled, sent, store })
}
const until = async (check: () => boolean) => { for (let i = 0; i < 5000 && !check(); i++) await Promise.resolve() }

test('it says the plan, then the result, and draws both', async ($, on) => {
  const said = await setup($, on)
  await $.turn.start({ text: 'build a page', turnId: 't1' })
  await $.tool.call({ tool: 'mcp__ccd_turn__update_plan', intro: 'I will build it.', items: [{ content: 'Look', status: 'in_progress' }, { content: 'Build', status: 'pending' }] } as any)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /^Look$/ }))?.text).toBe('Look')
  await $.tool.call({ tool: 'Bash', command: 'x', description: 'Check the page' } as any)
  expect((await ui.find({ type: 'Svg' }))?.props.alt).toBe('What is being done now: Check the page')
  await $.turn.complete({ turnId: 't1', answer: 'Built.', durationMs: 1, isAborted: false, reason: 'answer' } as any)
  await until(() => said.length > 1)
  expect(said[0]).toBe('I will build it.')
  expect(said[said.length - 1]).toBe('I built the page. The form is not connected.')
  expect((await ui.find({ type: 'Text', text: /Not checked/ }))?.text).toBe('Not checked yet: a real phone')
  expect((await ui.find({ type: 'Text', text: /Tell me if/ }))?.text).toBe('Tell me if you like it')
  await until(() => false)
  expect((await ui.find({ type: 'Svg' }))?.props.alt).toBe('Jarvis points at Header')
  await ui.press({ key: 'next' })
  expect((await ui.find({ type: 'Svg' }))?.props.alt).toBe('Jarvis points at Contact form')
  expect((await ui.find({ type: 'Text', text: /not connected/ }))?.text).toBe('The form is not connected.')
  await ui.unmount()
})

test('with no summary it still says the reply', async ($, on) => {
  const said = await setup($, on, true)
  await $.turn.start({ text: 'hi', turnId: 't1' })
  await $.turn.complete({ turnId: 't1', answer: 'It **failed**. Try again.', durationMs: 1, isAborted: false, reason: 'answer' } as any)
  await until(() => said.length > 0)
  expect(said[0]).toBe('It failed. Try again.')
  await until(() => false) // lets the talk end before the test does
})

test('timed tasks stay silent', async ($, on) => {
  const said = await setup($, on)
  await $.turn.start({ text: '<scheduled-task name="x">', turnId: 't1' })
  await $.turn.complete({ turnId: 't1', answer: 'Done.', durationMs: 1, isAborted: false, reason: 'answer' } as any)
  await until(() => said.length > 0)
  expect(said.length).toBe(0)
})

test('it draws on every surface', async ($, on) => {
  await setup($, on)
  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect((await ui.find({ type: 'Button' }))?.text).toBe('Talk')
    await ui.unmount()
  }
})

test('its mood follows what is going on', () => {
  const l = { phase: 'done', title: '', now: '', steps: [], todo: [], you: 'Pick one', say: '', ask: '', answer: '' } as const
  const now = l as any
  expect(moodOf(now, true, true)).toBe('talking')
  expect(moodOf(now, false, true)).toBe('listening')
  expect(moodOf(now, false, false)).toBe('you')
  expect(moodOf({ ...now, you: '' }, false, false)).toBe('done')
  expect(moodOf({ ...now, phase: 'working' }, false, false)).toBe('working')
})

test('captions show the words around the voice', () => {
  const text = 'I built the page. Now you can try it on your phone.'
  expect(caption(text, 2).map(w => w.word).join(' ')).toBe('I built the page.')
  expect(caption(text, 2).filter(w => w.isSaid).length).toBe(2)
  expect(caption(text, 18)[0]?.word).toBe('Now')
  expect(caption(text, 45).some(w => w.word === 'phone.')).toBe(true)
})

test('what you say is typed, kept in history, and can be copied', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'ready' }, { state: 'hearing' }, { level: 0.6 }, { state: 'thinking' }, { state: 'heard', text: 'Make the page blue' }])
  await until(() => got.filled.length > 0)
  expect(got.filled[0]).toBe('Make the page blue')
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-history' })
  expect((await ui.find({ type: 'Text', text: /^Make the page blue$/ }))?.text).toBe('Make the page blue')
  await ui.press({ key: 'copy-' + (got.store.said as any)[0].id })
  expect(got.filled[1]).toBe('copied Make the page blue')
  await ui.unmount()
})

test('the shortcut can be changed in settings', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'ready' }, { captured: [18, 78], label: 'Alt + N' }])
  await until(() => (got.store.choices as any)?.label === 'Alt + N')
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-settings' })
  expect((await ui.find({ type: 'Text', text: /^Alt$/ }))?.text).toBe('Alt')
  await ui.press({ key: 'change' })
  expect(got.sent[0]).toBe('{"capture":true}\n')
  await ui.unmount()
})

test('it asks to be set up before it can hear', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'hearing' }, { state: 'need' }])
  await until(() => got.some(x => x.startsWith('Before I can hear')))
  expect(got.some(x => x.startsWith('Before I can hear'))).toBe(true)
  await until(() => false)
})

test('the Talk button starts listening, and words show while you speak', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'ready' }, { state: 'hearing' }, { level: 0.5 }, { part: 'Jarvis can you hear' }])
  await until(() => false)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /can you hear/ }))?.text).toBe('Jarvis can you hear')
  await ui.press({ key: 'finish' })
  expect(got.sent[0]).toBe('{"press":true}\n')
  await ui.unmount()
})

const ICON = { plugin: 'nova', component: 'AbovePrompt', requestId: 'above', props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 8, bodyColumns: 90, scroll: { offset: 0, bodyRows: 8 }, view: {} } } as any
const CHAT = [{ role: 'user', text: 'Build me a page', toolUses: [] }, { role: 'assistant', text: 'I built it.', toolUses: [] }]

test('in a chat where nobody pressed the icon she stays silent and does not listen', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'ready' }], CHAT, undefined, true)
  await $.turn.start({ text: 'build', turnId: 't1' })
  await $.turn.complete({ turnId: 't1', answer: 'Built.', durationMs: 1, isAborted: false, reason: 'answer' } as any)
  await until(() => false)
  expect(got.length).toBe(0)
  const ui = await $.ui.mount({ ...ICON, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /Space/ })).toBe(undefined)
  await ui.press({ key: 'nova' })
  await until(() => got.length > 0)
  await until(() => false)
  expect(got[0]).toBe('I built the page. The form is not connected.')
  expect((await ui.find({ type: 'Text', text: /Windows/ }))?.text).toBe('Windows + Shift')
  await ui.unmount()
})

test('a question to Jarvis is answered out loud, not typed', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'ready' }, { state: 'heard', text: 'Jarvis what is left' }], [], { ...TALK, isWork: false, points: [{ say: 'Only the phone test is left.', part: 9, tag: 'Left', mood: 'bad' }] })
  await until(() => got.includes('Only the phone test is left.'))
  expect(got.includes('Only the phone test is left.')).toBe(true)
  expect(got.filled.length).toBe(0)
  await until(() => false)
})

test('work asked of Jarvis is typed for the chat', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'ready' }, { state: 'heard', text: 'Jarvis make the page blue' }], [], { isWork: true, screen: { kind: 'app', name: '', parts: [] }, points: [] })
  await until(() => got.filled.length > 0)
  expect(got.filled[0]).toBe('make the page blue')
  await until(() => false)
})

test('she can be sent to rest, and woken again', async ($, on) => {
  const got = await setup($, on, false, [{ state: 'ready' }])
  await until(() => got.length > 0)
  await until(() => false)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'sleep' })
  expect(got.sent.includes('closed')).toBe(true)
  await until(() => false)
  expect((await ui.find({ type: 'Text', text: /resting/ }))?.text).toBe('I’m resting')
  const before = got.length
  await $.turn.start({ text: 'build', turnId: 't9' })
  await $.turn.complete({ turnId: 't9', answer: 'Built.', durationMs: 1, isAborted: false, reason: 'answer' } as any)
  await until(() => false)
  expect(got.length).toBe(before)
  await ui.press({ key: 'wake' })
  await until(() => got.length > before)
  expect(got.length > before).toBe(true)
  await until(() => false)
  await ui.unmount()
})

test('she knows how the chat began and its newest part', () => {
  const rows = [{ role: 'user', text: 'Start here' }, ...Array.from({ length: 50 }, (_, i) => ({ role: 'assistant', text: 'step ' + i + ' ' + 'x'.repeat(100) })), { role: 'user', text: 'Newest <system-reminder>hidden</system-reminder>' }]
  const text = chatSoFar(rows, 1000)
  expect(text.startsWith('PERSON: Start here')).toBe(true)
  expect(text.endsWith('PERSON: Newest')).toBe(true)
  expect(text.length < 1100).toBe(true)
  expect(forNova('Hey Jarvis, what is left?')).toBe('what is left?')
  expect(forNova('Make the jarvis page')).toBe(undefined)
})

test('the light follows the words, on every kind of screen', () => {
  const show = showOf(TALK)!
  expect(pointAt(show, 0)).toBe(0)
  expect(pointAt(show, joined(show).indexOf('The form'))).toBe(1)
  expect(pointAt(show, 999)).toBe(1)
  expect(showOf({ screen: { parts: [] }, points: [] })).toBe(undefined)
  for (const kind of SCREEN_NAMES) for (let count = 1; count <= 6; count++) {
    const parts = Array.from({ length: count }, (_, i) => ({ icon: i % 2 ? 'nothing' : 'page', text: 'A <b> & "long" name for part ' + i }))
    const svg = drawPoint({ kind, name: 'A & B', parts, points: parts.map((_, part) => ({ say: 'x', part, tag: 'tag', mood: 'bad' as const })) }, count - 1)
    expect(/NaN|undefined|Infinity|<b>/.test(svg)).toBe(false)
    expect(svg.length < 131072).toBe(true)
  }
  const steps = Array.from({ length: 12 }, (_, i) => ({ text: 'Step number ' + i, status: i < 7 ? 'completed' : i === 7 ? 'in_progress' : 'pending' }) as any)
  for (const e of [{ tool: 'Read', file_path: 'C:\\a\\b.txt' }, { tool: 'Edit', file_path: '/x/y.ts' }, { tool: 'WebSearch', query: 'q' }, { tool: 'Bash', description: 'Build it' }, { tool: 'AskUserQuestion', questions: [{ options: [{ label: 'A' }, { label: 'B' }] }] }]) {
    for (const list of [steps, []]) expect(/NaN|undefined|Infinity/.test(drawLive(liveOf(e)!, list))).toBe(false)
  }
  expect(liveOf({ tool: 'Edit', file_path: 'C:\\a\\page.html' })?.label).toBe('page.html')
})

test('each chat notes what it is doing, that it waits, and that it is done', async ($, on) => {
  const notes: any[] = []
  on('session.id', () => ({ value: 's-1' }))
  on('fs.write', (_: any, e: any) => { notes.push({ path: String(e.path ?? e.file ?? ''), ...JSON.parse(e.text ?? e.content ?? e.data) }); return { value: undefined } })
  const said = await setup($, on)
  await $.turn.start({ text: 'Build a page. Make it blue.', turnId: 't1' })
  await until(() => notes.length > 0)
  await $.tool.call({ tool: 'AskUserQuestion', questions: [{ question: 'Which blue?', options: [{ label: 'Dark' }] }] } as any)
  await until(() => notes.length > 1)
  await $.turn.complete({ turnId: 't1', answer: 'Built. All fine.', durationMs: 1, isAborted: false, reason: 'answer' } as any)
  await until(() => notes.length > 2 && said.length > 1)
  for (let i = 0; i < 20; i++) await until(() => false)
  expect(notes.map(n => n.m)).toEqual(['work', 'asks', 'done'])
  expect(notes[0].t).toBe('Build a page.')
  expect(notes[1].s).toBe('Which blue?')
  expect(notes[2].s).toBe('Built.')
  expect(notes[0].path.replace(/\\/g, '/').endsWith('/nova-voice/chats/s-1.json')).toBe(true)
})

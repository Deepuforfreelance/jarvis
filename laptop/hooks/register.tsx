import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Ears, Lesson, Live, Page, Prefs, Said, Show, Speech } from '../types'
import { moodOf } from './draw'
import { badge } from './looks'
import { historyPage, settingsPage, tabs, talkPage } from './pages'
import { joined, liveOf } from './scenes'
import { ANSWER, ASKED, BRIEF, chatSoFar, firstWords, forNova, nextSteps, plain, SCHEMA, showOf, SPEAK, VOICE } from './words'

const PANE = 'nova'
const EMPTY: Lesson = { phase: 'idle', title: '', now: '', steps: [], todo: [], you: '', say: '', ask: '', answer: '' }
const lesson = atom({ plugin: 'nova', key: 'lesson' } as const, EMPTY, { shape: 'lesson-3' })
const SILENT: Speech = { text: '', at: 0 }
const speech = atom({ plugin: 'nova', key: 'speech' } as const, SILENT, { shape: 'speech-1' })
const DEAF: Ears = { state: 'off', words: '', levels: [], why: '' }
const ears = atom({ plugin: 'nova', key: 'ears' } as const, DEAF, { shape: 'ears-1' })
const FIRST: Prefs = { look: 'orbit', voice: 'en-US-AvaMultilingualNeural', isMuted: false, keys: [91, 16], label: 'Windows + Shift' }
const prefs = atom({ plugin: 'nova', key: 'prefs' } as const, FIRST, { shape: 'prefs-1' })
const said = atom({ plugin: 'nova', key: 'said' } as const, [] as Said[], { shape: 'said-1' })
const page = atom({ plugin: 'nova', key: 'page' } as const, 'talk' as Page)
const note = atom({ plugin: 'nova', key: 'note' } as const, '')
const capturing = atom({ plugin: 'nova', key: 'capturing' } as const, false)
// What she last pointed at, which point is on view when she is quiet, and the work going on right now.
const show = atom({ plugin: 'nova', key: 'show' } as const, null as Show | null, { shape: 'show-1' })
const spot = atom({ plugin: 'nova', key: 'at' } as const, -1)
const live = atom({ plugin: 'nova', key: 'live' } as const, null as Live | null, { shape: 'live-1' })
const busy = atom({ plugin: 'nova', key: 'busy' } as const, false)

// Whether the person has opened Jarvis in this chat. Until then she neither listens, speaks nor thinks here.
const isOn = atom({ plugin: 'nova', key: 'on' } as const, false)

// One voice: what waits is only the newest line, so the talk never falls behind the work.
let waiting = ''
let isRunning = false
let round = 0
let lastSaid = 0
let lastLive = 0
let isQuiet = false
let turn = ''
let recap = ''
let home = ''
let child: any
let isClosing = false
let briefed = -1

// Jarvis's own Python, in the .claude folder that holds this plugin.
const python = () => home.slice(0, home.indexOf('/.claude/') + 8) + '/nova-voice/venv/Scripts/python.exe'

const hush = () => { waiting = ''; round++ }

const talk = async ($: any): Promise<void> => {
  if (isRunning) return
  isRunning = true
  try {
    while (waiting) {
      const line = waiting, mine = round
      waiting = ''
      const { voice } = await read($, prefs)
      const natural = voice !== 'windows' && home ? [[python(), home + '/voice/talk.py', voice]] : []
      for (const argv of [...natural, SPEAK]) {
        let heard = '', at = -1
        for await (const piece of $.process.spawn({ argv, input: line })) {
          if (mine !== round) break
          heard = (heard + piece.text).slice(-60)
          const next = Number([...heard.matchAll(/@(\d+);/g)].pop()?.[1] ?? -1)
          if (next === at) continue
          at = next
          await update($, speech, () => ({ text: line, at: next }))
        }
        // Not a word came out, say with no internet: the Windows voice says it instead.
        if (at >= 0 || mine !== round) break
      }
    }
  } catch (error) {
    $.ui.log('The voice did not work: ' + String(error))
  } finally {
    isRunning = false
    await update($, speech, () => SILENT)
  }
}
const say = async ($: any, words: string, isAsked = false): Promise<void> => {
  const line = plain(words).slice(0, 1500)
  if (!line || (!isAsked && !(await read($, isOn))) || (!isAsked && (isQuiet || (await read($, prefs)).isMuted))) return
  waiting = line
  lastSaid = Date.now()
  void talk($)
}

// Says something while pointing at it. Without a voice it starts at the first point, to be gone through by hand.
const explain = async ($: any, what: Show, isAsked = false): Promise<void> => {
  await update($, show, () => what)
  await update($, spot, () => 0)
  await say($, joined(what), isAsked)
}

const chat = async ($: any): Promise<{ role: string; text: string }[]> => {
  const rows = await $.session.messages({ last: 300 })
  return Array.isArray(rows) ? rows.filter((r: any) => r.text) : []
}

// Asks the small, quick model to turn the last reply into a talk and a picture.
const teach = async ($: any, l: Lesson, more = ''): Promise<{ lesson: Partial<Lesson>; show: Show } | undefined> => {
  const r = await $.model.complete({
    model: 'haiku', thinking: false, effort: 'low', system: VOICE + more, schema: SCHEMA, maxTokens: 2500, timeoutMs: 40000,
    prompt: '<chat_so_far>\n' + chatSoFar(await chat($), l.answer ? 6000 : 20000) + '\n</chat_so_far>\n<request>\n' + l.ask.slice(0, 3000) + '\n</request>\n<report>\n' + (recap + '\n\n' + l.answer).slice(0, 14000) + '\n</report>',
  })
  if (!r.isAnswered) return undefined
  const t = JSON.parse(r.text), what = showOf(t)
  return what && { lesson: { title: t.title, say: joined(what), todo: [...(t.unchecked ? ['Not checked yet: ' + t.unchecked] : []), ...t.todo.slice(0, 3)], you: t.you }, show: what }
}

const finish = async ($: any, id: string): Promise<void> => {
  const l = await read($, lesson)
  let got: Awaited<ReturnType<typeof teach>>
  if (!(await read($, isOn))) {
    await update($, lesson, x => ({ ...x, phase: 'done' as const, title: 'Finished', say: firstWords(recap || l.answer, 3) }))
    return
  }
  await update($, busy, () => true)
  try { got = await teach($, l) } catch (error) { $.ui.log('The picture could not be made: ' + String(error)) }
  await update($, busy, () => false)
  if (turn !== id) return
  const short = got?.lesson ?? { title: 'Finished', say: firstWords(recap || l.answer, 3) }
  await update($, lesson, x => ({ ...x, ...short, phase: 'done' as const }))
  if (got) await explain($, got.show)
  else await say($, short.say ?? '')
}

// Opened in a chat: reads it and says where it stands. Says little if nothing has happened since the last time.
const brief = async ($: any): Promise<void> => {
  const rows = await chat($), l = await read($, lesson)
  if (l.phase === 'working') return void await say($, 'I am here. The work is still going on.')
  if (!rows.length) return void await say($, 'Hi, I am Jarvis. This is a new chat. Tell me what you want to make.')
  if (rows.length === briefed) return void await say($, 'I am back. Go ahead.')
  briefed = rows.length
  const id = turn
  await update($, busy, () => true)
  const got = await teach($, EMPTY, BRIEF).catch(() => undefined)
  await update($, busy, () => false)
  if (id !== turn || !(await read($, isOn))) return
  if (!got) return void await say($, 'I am here, but I could not read this chat just now.')
  await update($, lesson, x => ({ ...x, ...got.lesson, phase: 'done' as const }))
  // Talking over someone who has already begun to speak would be rude.
  if ((await read($, ears)).state !== 'hearing') await explain($, got.show)
}
// Answers a question put to Jarvis from what she knows of the chat. False when it is work for the chat instead.
const answer = async ($: any, question: string): Promise<boolean> => {
  const l = await read($, lesson)
  const now = l.phase === 'working' ? 'Working now: ' + l.now + '. Steps: ' + l.steps.map(s => s.text + ' (' + s.status + ')').join('; ') : 'No work is running.'
  const r = await $.model.complete({
    model: 'haiku', thinking: false, effort: 'low', system: ASKED, schema: ANSWER, maxTokens: 1500, timeoutMs: 25000,
    prompt: '<chat_so_far>\n' + chatSoFar(await chat($), 24000) + '\n</chat_so_far>\n<now>' + now + '</now>\n<spoken_to_nova>\n' + question + '\n</spoken_to_nova>',
  }).catch(() => undefined)
  if (!r?.isAnswered) return false
  const t = JSON.parse(r.text), what = t.isWork ? undefined : showOf(t)
  if (!what) return false
  await update($, lesson, x => (x.phase === 'working' ? x : { ...x, phase: 'done' as const, say: joined(what), title: what.points[0]!.say, you: '' }))
  await explain($, what)
  return true
}

const setPrefs = async ($: any, change: Partial<Prefs>) => {
  await update($, prefs, p => ({ ...p, ...change }))
  await $.store.set('choices', await read($, prefs))
}
const keep = async ($: any, change: (list: Said[]) => Said[]) => {
  // Read afresh, since another chat may have added to it.
  const list = change(((await $.store.get('said')) as Said[] | undefined) ?? []).slice(0, 50)
  await $.store.set('said', list)
  await update($, said, () => list)
}
// Puts the words in the message box, after anything already there. The person presses Enter.
const type = async ($: any, words: string): Promise<boolean> => {
  const draft = (await $.prompt.read()).text.trim()
  return (await $.prompt.fill({ text: (draft ? draft + ' ' : '') + words, mode: 'replace' })).isFilled
}
const order = async ($: any, what: object) => { if (child) await $.process.send({ token: child, text: JSON.stringify(what) + '\n' }) }

const hear = async ($: any, m: any): Promise<void> => {
  const put = (change: Partial<Ears>) => update($, ears, (x: Ears) => ({ ...x, ...change }))
  if ('level' in m) return void await update($, ears, (x: Ears) => (x.state === 'hearing' ? { ...x, levels: [...x.levels, m.level].slice(-18) } : x))
  if ('voice' in m) return void ((await read($, prefs)).voice !== m.voice && (await setPrefs($, { voice: m.voice })))
  if ('mute' in m) {
    if (m.mute) hush()
    return void ((await read($, prefs)).isMuted !== m.mute && (await setPrefs($, { isMuted: m.mute })))
  }
  if ('part' in m) return void await put({ words: m.part })
  if ('captured' in m) {
    await update($, capturing, () => false)
    await update($, note, () => m.why ?? '')
    if (m.captured) await setPrefs($, { keys: m.captured, label: m.label })
    return
  }
  if ('label' in m) return void await setPrefs($, { label: m.label, ...(m.keys ? { keys: m.keys } : {}) })
  switch (m.state) {
    case 'hearing':
      hush()
      await update($, page, () => 'talk' as Page)
      return void await put({ state: 'hearing', words: '', levels: [], why: '' })
    case 'heard': {
      const item: Said = { id: String(Date.now()), at: Date.now(), text: m.text }
      await keep($, list => [item, ...list])
      // The floating icon has already put them in the chat on the screen.
      if (m.isPlaced) return void await put({ state: 'typed', words: m.text })
      const question = forNova(m.text)
      if (question !== undefined) {
        await put({ state: 'thinking', words: m.text })
        if (await answer($, question || m.text)) return void await put({ state: 'ready', words: '' })
      }
      const words = question || m.text
      return void await put({ state: (await type($, words)) ? 'typed' : 'kept', words })
    }
    case 'cancelled': return void await put({ state: 'ready', words: '' })
    case 'need':
      await put({ state: 'need', words: '', why: m.why ?? '' })
      return void await say($, m.why ? 'Chrome did not remember your answer. Please press Set up hearing once more.' : 'Before I can hear you, press Set up hearing, and choose Allow in the small window.')
    case 'taken':
      hush()
      await update($, isOn, () => false)
      return void await put({ state: 'taken' })
    case 'ready': case 'starting': case 'thinking': case 'nothing': case 'error':
      return void await put({ state: m.state, why: m.why ?? '' })
  }
}
const listen = async ($: any): Promise<void> => {
  if (child || !home) return
  await update($, ears, () => ({ ...DEAF, state: 'starting' as const }))
  try {
    const { keys } = await read($, prefs)
    child = (await $.process.open({ argv: [python(), home + '/voice/ears.py', keys.join(',')] })).token
    let rest = ''
    for (;;) {
      const piece = await $.process.read({ token: child })
      if ('exit' in piece) break
      if (piece.stream !== 'stdout') continue
      const lines = (rest + piece.text).split('\n')
      rest = lines.pop()!
      for (const line of lines) if (line.trim()) await hear($, JSON.parse(line))
    }
  } catch (error) {
    await update($, ears, x => ({ ...x, state: 'error' as const, why: String(error) }))
  }
  child = undefined
  if (isClosing) {
    isClosing = false
    await update($, ears, () => DEAF)
    if (await read($, isOn)) void listen($)
    return
  }
  await update($, ears, x => (x.state === 'error' || x.state === 'taken' ? x : { ...x, state: 'error' as const, why: 'My ears closed by themselves.' }))
}

const wake = async ($: any): Promise<void> => {
  await $.ui.open({ id: PANE, title: 'Jarvis' }).catch(() => undefined) // a chat with no window can still talk
  if (await read($, isOn)) return
  await update($, isOn, () => true)
  void listen($)
  void brief($).catch(error => $.ui.log('Jarvis could not read this chat: ' + String(error)))
}
const sleep = async ($: any): Promise<void> => {
  hush()
  await update($, isOn, () => false)
  if (!child) return void await update($, ears, () => DEAF)
  isClosing = true
  await $.process.close({ token: child })
}

// What this chat is doing, for the floating Jarvis: it shows it live, and tells the person when it is done or waits for them. One small file on this computer for each chat.
let began = 0, asked = '', boardAt = 0, isAsking = false
const board = async ($: any, mark: 'work' | 'asks' | 'done' | 'stopped', words = ''): Promise<void> => {
  if (!home || !began || isQuiet) return
  if (mark === 'work' && !isAsking && Date.now() - boardAt < 4000) return
  boardAt = Date.now()
  isAsking = mark === 'asks'
  try { await $.fs.write(home.slice(0, home.indexOf('/.claude/') + 8) + '/nova-voice/chats/' + String(await $.session.id()).replace(/[^\w-]/g, '') + '.json', JSON.stringify({ t: asked, s: words.slice(0, 200), m: mark, since: began, at: Date.now() })) } catch { /* the chat goes on without it */ }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'jarvis', description: 'Open Jarvis, the agent you can talk with' })
    const kept = (await $.store.get('choices')) as Partial<Prefs> | undefined
    await update($, prefs, () => ({ ...FIRST, ...kept, ...((kept as Partial<Prefs> | undefined)?.look === 'glass' ? { look: 'orbit' } : {}) })) // the glass ball was the first logo
    await update($, said, () => [])
    await keep($, list => list)
    await update($, speech, () => SILENT)
    await update($, busy, () => false)
    await update($, capturing, () => false)
    await update($, note, () => '')
    await update($, live, () => null)
    home = ((await $.process.hookEnv()).CLAUDE_PLUGIN_ROOT ?? '').replace(/\\/g, '/')
    // Only after a reload in the middle of a chat: a chat that has just begun waits for its icon to be pressed.
    if (await read($, isOn)) void listen($)
    else await update($, ears, () => DEAF)
    return next(e)
  })

  on('command.run', { command: 'jarvis' }, async $ => {
    await wake($)
    return { text: 'Jarvis is here.' }
  })

  // Closing the panel sends her to rest: no listening, no talking.
  on('ui.close', { id: PANE }, async ($, e, next) => {
    const closed = await next(e)
    await sleep($)
    return closed
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const { Box, Text, Button, Svg } = $.ui.resolve(e) as any
    const isAwake = await read($, isOn), ear = await read($, ears), { label } = await read($, prefs)
    const isHearing = ear.state === 'hearing' || ear.state === 'thinking'
    const words = isHearing ? (ear.words || 'I’m listening') : isAwake && (ear.state === 'ready' || ear.state === 'typed') ? label : ''
    const press = async () => { await wake($) }
    return (
      <Box flexDirection="row" gap="sm" alignItems="center">
        {Svg ? <Button key="nova" label="Talk to Jarvis" plain onPress={press}><Svg source={badge(isAwake, isHearing)} alt="Jarvis" width={32} height={32} /></Button> : <Button key="nova" label="Jarvis" onPress={press} />}
        {words !== '' && <Text dimColor={!isHearing}>{words.length > 80 ? '…' + words.slice(-78) : words}</Text>}
      </Box>
    )
  })

  on('turn.start', async ($, e, next) => {
    if (!e.agentId) {
      hush()
      turn = e.turnId
      began = Date.now()
      if (!/^\s*[<[]/.test(e.text) || !asked) asked = firstWords(e.text.replace(/<[^>]*>/g, ' '), 1).slice(0, 80) // a notice of the app is not a new request
      recap = ''
      await update($, spot, () => -1)
      await update($, live, () => null)
      // Timed tasks run by themselves, so they stay silent.
      await update($, ears, x => (x.state === 'typed' || x.state === 'kept' || x.state === 'nothing' ? { ...x, state: 'ready' as const, words: '' } : x))
      isQuiet = /<scheduled-task\b/.test(e.text)
      boardAt = 0
      void board($, 'work')
      await update($, lesson, () => ({ ...EMPTY, phase: 'working' as const, ask: e.text }))
    }
    return next(e)
  }).catch(($, e, next) => next(e))

  on('tool.call', async ($, e, next) => {
    const it = e as any
    if (it.agentId) return next(e)
    const name = String(it.tool)
    // Many small things can happen in a second: show one, long enough to be seen.
    const doing = liveOf(it)
    if (doing && (doing.kind === 'ask' || Date.now() - lastLive > 1500)) {
      lastLive = Date.now()
      await update($, live, () => doing)
    }
    if (name.endsWith('__update_plan')) {
      const before = (await read($, lesson)).steps
      const steps = nextSteps(before, it)
      const now = steps.find(s => s.status === 'in_progress')?.text ?? ''
      const was = before.find(s => s.status === 'in_progress')?.text ?? ''
      await update($, lesson, l => ({ ...l, steps, now }))
      if (now) void board($, 'work', now)
      if (it.intro) await say($, String(it.intro))
      else if (now && now !== was) await say($, 'Next. ' + now)
    } else if (name.endsWith('__wrap_up')) {
      recap = [it.recap, it.ask && 'Question for the person: ' + it.ask].filter(Boolean).join('\n')
    } else if (name === 'AskUserQuestion') {
      const q = it.questions?.[0]
      if (q) void board($, 'asks', q.question)
      if (q) await say($, 'I have a question for you. ' + q.question + ' You can pick: ' + (q.options ?? []).map((o: any) => o.label).join(', or ') + '.')
    } else if (typeof it.description === 'string' && it.description) {
      void board($, 'work', it.description)
      await update($, lesson, l => (l.steps.length ? l : { ...l, now: it.description }))
      if (Date.now() - lastSaid > 25000) await say($, 'Now I will ' + it.description.charAt(0).toLowerCase() + it.description.slice(1))
    }
    return next(e)
  }).catch(($, e, next) => next(e))

  // Claude waits for a permission. Jarvis only tells the person; the answer stays theirs.
  on('classic.PermissionRequest', async ($, e, next) => {
    void board($, 'asks', 'Claude asks for your permission.')
    return next(e)
  }).catch(($, e, next) => next(e))

  on('turn.complete', async ($, e, next) => {
    if (!e.agentId && e.turnId === turn) void board($, e.isAborted || e.reason !== 'answer' ? 'stopped' : 'done', e.isAborted ? 'You stopped it.' : e.reason === 'answer' ? firstWords(recap.split('\n')[0] || e.answer, 1) : 'Something went wrong, so it is not finished.')
    if (!e.agentId && e.turnId === turn) {
      if (e.isAborted) {
        hush()
        await update($, lesson, l => ({ ...l, phase: 'done' as const, title: 'Stopped', say: 'I stopped before finishing.' }))
      } else if (e.reason !== 'answer') {
        await update($, lesson, l => ({ ...l, phase: 'done' as const, title: 'Something went wrong', say: 'Something went wrong, so this is not finished.' }))
        await say($, 'Something went wrong, so this is not finished.')
      } else {
        await update($, lesson, l => ({ ...l, answer: e.answer, steps: l.steps.map(s => (s.status === 'in_progress' ? { ...s, status: 'completed' as const } : s)) }))
        if (!isQuiet) void finish($, e.turnId)
        else await update($, lesson, l => ({ ...l, phase: 'done' as const, title: 'Finished', say: firstWords(e.answer, 3) }))
      }
    }
    return next(e)
  }).catch(($, e, next) => next(e))

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const ui = $.ui.resolve(e) as any
    const { Box } = ui
    const l = await read($, lesson), sound = await read($, speech), ear = await read($, ears), p = await read($, prefs)
    const what = await read($, show), here = await read($, spot), doing = await read($, live)
    const at = await read($, page), isBusy = await read($, busy), tip = await read($, note), isCapturing = await read($, capturing)
    const width = Math.max(260, Math.min(640, Math.round(((e.props as any).bodyColumns ?? 50) * 7.5)))
    const mood = ear.state === 'hearing' ? 'listening' : ear.state === 'thinking' ? 'thinking' : moodOf(l, sound.text !== '', false)
    const open = (what: string) => async () => { await $.process.run(['explorer.exe', 'ms-settings:' + what]) }
    const openMic = open('privacy-microphone')
    const setUp = async () => { await update($, page, () => 'talk' as Page); await order($, { setup: true }) }
    const go = (to: Page) => async () => {
      if (isCapturing) { await order($, { capture: false }); await update($, capturing, () => false) }
      await update($, note, () => '')
      await update($, page, () => to)
    }

    const body = () => {
      if (at === 'history') {
        return historyPage(ui, said_, Date.now(), tip,
          s => async () => {
            const { isCopied } = await $.ui.copy({ text: s.text, surface: e.surface })
            await update($, note, () => (isCopied ? 'copied-' + s.id : ''))
          },
          s => async () => { if (await type($, s.text)) await $.ui.toast('It’s in your message box.') },
          s => async () => { await keep($, list => list.filter(x => x.id !== s.id)) },
          async () => {
            if (tip !== 'sure') { await update($, note, () => 'sure'); return }
            await keep($, () => [])
            await update($, note, () => '')
          })
      }
      if (at === 'settings') {
        return settingsPage(ui, {
          prefs: p, isCapturing, note: tip, width, setUp, openMic,
          change: async () => {
            if (!child) { await update($, note, () => 'My ears are not running. Go to Talk and press Try again.'); return }
            await update($, note, () => '')
            await update($, capturing, () => true)
            await order($, { capture: true })
          },
          cancel: async () => { await order($, { capture: false }); await update($, capturing, () => false) },
          reset: async () => { await setPrefs($, { keys: FIRST.keys, label: FIRST.label }); await order($, { keys: FIRST.keys }) },
          look: id => async () => { await setPrefs($, { look: id }) },
          voice: async id => { await setPrefs($, { voice: id }) },
          tryVoice: async () => { hush(); await say($, 'Hi, I am Jarvis. This is how I sound. Do you like it?', true) },
          mute: async () => { if (!p.isMuted) hush(); await setPrefs($, { isMuted: !p.isMuted }); await order($, { mute: !p.isMuted }) },
        })
      }
      return talkPage(ui, {
        l, mood, look: p.look, ears: ear, keys: p.label, speech: sound, isBusy, width, setUp, openMic, show: what, at: here, live: doing,
        turnTo: to => async () => { await update($, spot, () => to) },
        wake: async () => { await wake($) },
        sleep: async () => { await sleep($) },
        stop: async () => { hush() },
        again: async () => { hush(); await say($, l.say, true) },
        talkNow: async () => { await order($, { press: true }) },
        listenAgain: async () => { await update($, isOn, () => true); void listen($) },
        deeper: async () => {
          hush()
          await update($, busy, () => true)
          const got = await teach($, l, '\nThis time the person wants to understand it better. Use 5 or 6 points, explain why each thing was done, and use one everyday comparison.').catch(() => undefined)
          await update($, busy, () => false)
          if (!got) { await $.ui.toast('That did not work. Please try again.'); return }
          await update($, lesson, x => ({ ...x, say: got.lesson.say ?? x.say }))
          await explain($, got.show, true)
        },
      })
    }
    const said_ = await read($, said)

    return (
      <Box flexDirection="column" gap="md" padding="sm" width="100%">
        {tabs(ui, at, go)}
        {body()}
      </Box>
    )
  })
}

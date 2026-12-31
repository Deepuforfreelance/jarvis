import type { Ears, Lesson, Live, Page, Prefs, Said, Show } from '../types'
import type { Mood } from './draw'
import { LOOKS, TALL, withRoom } from './looks'
import { drawLive, drawPoint, joined, pointAt } from './scenes'
import { VOICES } from './voices'
import { caption } from './words'

type Press = () => Promise<void>
const ACCENT = '#FF7A4D', AMBER = '#FFB347', INK = '#17212B'
const SAMPLE: Lesson = { phase: 'idle', title: '', now: '', steps: [], todo: [], you: '', say: '', ask: '', answer: '' }

export const tabs = (ui: any, page: Page, go: (p: Page) => Press) => {
  const { Box, Button } = ui
  const all: [Page, string][] = [['talk', 'Talk'], ['history', 'History'], ['settings', 'Settings']]
  return <Box flexDirection="row" gap="sm">{all.map(([id, name]) => <Button key={'tab-' + id} label={name} variant={page === id ? 'primary' : 'secondary'} onPress={go(id)} />)}</Box>
}

// Shows that the microphone hears: a row of bars that rise with the voice.
const meter = (ui: any, levels: number[]) => {
  const { Box } = ui
  const last = [...Array(18).fill(0), ...levels].slice(-18)
  return (
    <Box flexDirection="row" gap="xs" height={3} alignItems="center" justifyContent="center">
      {last.map((v: number) => <Box width={0.6} height={Math.round((0.25 + v * 2.6) * 100) / 100} backgroundColor={v > 0.05 ? ACCENT : 'promptBorder'} />)}
    </Box>
  )
}
// Where your words are now: heard, turned into text, typed.
const track = (ui: any, at: number) => {
  const { Box, Text } = ui
  return (
    <Box flexDirection="row" flexWrap="wrap" gap="md" justifyContent="center">
      {['Hearing you', 'Finding the words', 'Typed in chat'].map((t, i) => (
        <Text weight={i === at ? 'bold' : 'regular'} color={i === at ? ACCENT : undefined} dimColor={i > at}>{(i < at || at === 2 ? '✓ ' : i === at ? '● ' : '○ ') + t}</Text>
      ))}
    </Box>
  )
}

export type Talk = {
  l: Lesson; mood: Mood; look: string; ears: Ears; keys: string; speech: { text: string; at: number }; isBusy: boolean; width: number
  show: Show | null; at: number; live: Live | null; turnTo: (at: number) => Press
  wake: Press; sleep: Press; stop: Press; again: Press; deeper: Press; listenAgain: Press; talkNow: Press; setUp: Press; openMic: Press
}
export const talkPage = (ui: any, t: Talk) => {
  const { Box, Text, Button, Svg } = ui
  const { l, ears, mood } = t
  const isTalking = t.speech.text !== ''
  const isEar = ears.state === 'hearing' || ears.state === 'thinking' || ears.state === 'typed'
  // The screen she points at follows her words. After she stops, the person can go through it again at their own pace.
  const isShowing = t.show !== null && !isEar && (isTalking ? t.speech.text === joined(t.show) : t.at >= 0 && l.phase !== 'working' && !t.isBusy)
  const point = !isShowing ? -1 : isTalking ? pointAt(t.show!, t.speech.at) : Math.min(t.at, t.show!.points.length - 1)
  const stage = (): [string, string] => {
    if (point >= 0) return [drawPoint(t.show!, point), 'Jarvis points at ' + t.show!.parts[t.show!.points[point]!.part]!.text]
    if (!isEar && l.phase === 'working' && t.live) return [drawLive(t.live, l.steps), 'What is being done now: ' + (t.live.label || l.now)]
    return [withRoom((LOOKS[t.look] ?? LOOKS.orbit!).draw(mood, l)), 'Jarvis is ' + (mood === 'you' ? 'waiting for you' : mood)]
  }
  const picture = (source: string, alt: string, height: number) => <Svg source={source} alt={alt} width={t.width} height={Math.round(t.width * height / 480)} isInteractive />
  const line = ears.state === 'hearing' ? (ears.words || 'I’m listening')
    : ears.state === 'thinking' ? (ears.words || 'One moment')
    : ears.state === 'typed' ? ears.words
    : ears.state === 'kept' ? 'I heard you, but couldn’t type it here'
    : ears.state === 'nothing' ? 'I didn’t catch any words'
    : point >= 0 ? t.show!.points[point]!.say
    : ears.state === 'off' ? 'I’m resting'
    : l.phase === 'idle' ? 'What shall we make?' : l.phase === 'done' ? (l.title || 'All done') : (l.now || 'On it')
  const small = ears.state === 'hearing' ? 'Pause when you finish, or press ' + t.keys + ' again'
    : ears.state === 'typed' ? 'It’s in your message box. Press Enter to send.'
    : ears.state === 'kept' ? 'You can copy it from History'
    : ears.state === 'nothing' ? 'Hold ' + t.keys + ' and speak a little closer'
    : ears.state === 'starting' ? 'Waking up my ears'
    : ears.state === 'thinking' ? ''
    : point >= 0 ? (point + 1) + ' of ' + t.show!.points.length
    : ears.state === 'off' ? 'Wake me to talk in this chat'
    : t.isBusy ? 'Getting my words together'
    : mood === 'working' && l.steps.length ? 'Step ' + Math.min(l.steps.length, l.steps.filter(s => s.status === 'completed').length + 1) + ' of ' + l.steps.length
    : ears.state === 'ready' ? 'Hold ' + t.keys + ' and talk' : ''
  const card = (title: string, body: string, buttons: any) => (
    <Box flexDirection="column" gap="sm" padding="lg" borderStyle="round" borderColor={AMBER} backgroundColor={AMBER}>
      <Text weight="bold" size="heading" color={INK}>{title}</Text>
      <Text color={INK}>{body}</Text>
      <Box flexDirection="row" flexWrap="wrap" gap="sm">{buttons}</Box>
    </Box>
  )
  // On the picture itself, like a film: what Jarvis is saying, or what she heard you say.
  const subtitles = (
    <Box {...(Svg ? { position: 'absolute', left: 1, right: 1, bottom: 0.7 } : {})} flexDirection="row" justifyContent="center">
      <Box flexDirection="column" alignItems="center" paddingX="md" paddingY="xs" borderStyle="round" borderColor={INK} backgroundColor={INK}>
        {isTalking && !isEar
          ? <Box flexDirection="row" flexWrap="wrap" justifyContent="center" columnGap="sm">{caption(t.speech.text, t.speech.at).map(w => <Text size="heading" weight="bold" color={w.isSaid ? '#FFFFFF' : '#8E9BA8'}>{w.word}</Text>)}</Box>
          : <Text size="heading" weight="bold" color="#FFFFFF">{line.length > 90 ? '…' + line.slice(-88) : line}</Text>}
        {!isTalking && small !== '' && <Text color="#C3CCD4" size="footnote">{small}</Text>}
      </Box>
    </Box>
  )
  return [
    <Box flexDirection="column" position="relative" alignSelf="flex-start">
      {Svg ? picture(...stage(), TALL) : <Text dimColor>Jarvis</Text>}
      {subtitles}
    </Box>,
    ears.state === 'hearing' && meter(ui, ears.levels),
    isEar && track(ui, ears.state === 'hearing' ? 0 : ears.state === 'thinking' ? 1 : 2),
    ears.state === 'need' && card('Let me hear you', ears.why || 'A small Chrome window will ask for the microphone. Choose “Allow while visiting the site”. Your voice goes to Google, which turns it into words, and only while you are talking to me.', [
      <Button key="setup" label="Set up hearing" variant="primary" onPress={t.setUp} />]),
    (ears.state === 'error' || ears.state === 'taken') && card(ears.state === 'taken' ? 'I’m with you in another chat' : 'My ears stopped working', ears.state === 'taken' ? 'I listen in one chat at a time. Shall I come back here?' : ears.why, [
      <Button key="ears" label={ears.state === 'taken' ? 'Come back here' : 'Try again'} variant="primary" onPress={t.listenAgain} />, <Button key="mic" label="Check the microphone" onPress={t.openMic} />]),
    point >= 0 && !isTalking && t.show!.points.length > 1 && (
      <Box flexDirection="row" justifyContent="center" gap="sm">
        <Button key="back" label="Back" onPress={t.turnTo(point === 0 ? t.show!.points.length - 1 : point - 1)} />
        <Button key="next" label="Next" onPress={t.turnTo((point + 1) % t.show!.points.length)} />
      </Box>
    ),
    <Box flexDirection="row" flexWrap="wrap" justifyContent="center" gap="sm">
      {ears.state === 'off' && <Button key="wake" label="Wake Jarvis" variant="primary" onPress={t.wake} />}
      {ears.state === 'hearing'
        ? <Button key="finish" label="I’m finished" variant="primary" onPress={t.talkNow} />
        : ['ready', 'typed', 'kept', 'nothing'].includes(ears.state) && <Button key="talk" label="Talk to Jarvis" variant="primary" onPress={t.talkNow} />}
      {ears.state === 'ready' && !isTalking && <Button key="sleep" label="Let Jarvis rest" onPress={t.sleep} />}
      {isTalking && <Button key="stop" label="Stop" variant="primary" onPress={t.stop} />}
      {!isTalking && l.phase === 'done' && l.say !== '' && <Button key="again" label="Say it again" onPress={t.again} />}
      {!isTalking && !t.isBusy && l.phase === 'done' && l.answer !== '' && <Button key="deeper" label="Explain more" onPress={t.deeper} />}
    </Box>,
    l.you !== '' && card('Your turn', l.you, []),
    l.todo.length > 0 && (
      <Box flexDirection="column" gap="xs" paddingX="sm">
        <Text weight="bold">Still to do</Text>
        {l.todo.map(x => <Box flexDirection="row" gap="sm"><Text color={ACCENT}>●</Text><Box flexShrink={1}><Text>{x}</Text></Box></Box>)}
      </Box>
    ),
  ]
}

const day = (at: number, now: number): string => {
  const start = (t: number) => new Date(t).setHours(0, 0, 0, 0)
  const gone = Math.round((start(now) - start(at)) / 86400000)
  return gone === 0 ? 'Today' : gone === 1 ? 'Yesterday' : new Date(at).toDateString().slice(0, 10)
}
export const historyPage = (ui: any, said: Said[], now: number, note: string, copy: (s: Said) => Press, use: (s: Said) => Press, remove: (s: Said) => Press, clear: Press) => {
  const { Box, Text, Button } = ui
  const two = (v: number) => String(v).padStart(2, '0')
  let before = ''
  return [
    <Text size="title" weight="bold">What you said</Text>,
    said.length === 0 && <Text dimColor>Nothing yet. Hold your shortcut and talk, and it will be kept here.</Text>,
    ...said.map(s => {
      const d = day(s.at, now), isNew = d !== before, t = new Date(s.at)
      before = d
      return (
        <Box flexDirection="column" gap="sm">
          {isNew && <Text weight="bold" dimColor>{d}</Text>}
          <Box flexDirection="column" gap="sm" padding="md" borderStyle="round" borderColor="promptBorder">
            <Text>{s.text}</Text>
            <Box flexDirection="row" flexWrap="wrap" gap="sm" alignItems="center">
              <Text dimColor tabular>{two(t.getHours()) + ':' + two(t.getMinutes())}</Text>
              <Button key={'copy-' + s.id} label={note === 'copied-' + s.id ? 'Copied' : 'Copy'} variant="primary" onPress={copy(s)} />
              <Button key={'use-' + s.id} label="Use again" onPress={use(s)} />
              <Button key={'del-' + s.id} label="Delete" onPress={remove(s)} />
            </Box>
          </Box>
        </Box>
      )
    }),
    said.length > 1 && <Box flexDirection="row"><Button key="clear" label={note === 'sure' ? 'Yes, delete all of it' : 'Delete all'} onPress={clear} /></Box>,
    said.length > 0 && <Text dimColor size="footnote">The last 50 are kept, only on this computer.</Text>,
  ]
}

export type Settings = {
  prefs: Prefs; isCapturing: boolean; note: string; width: number
  change: Press; cancel: Press; reset: Press; look: (id: string) => Press; voice: (id: string) => Promise<void>; tryVoice: Press; mute: Press; setUp: Press; openMic: Press
}
export const settingsPage = (ui: any, s: Settings) => {
  const { Box, Text, Button, Select, Svg } = ui
  const w = Math.floor((s.width - 24) / 2)
  const part = (title: string, children: any) => <Box flexDirection="column" gap="sm"><Text size="heading" weight="bold">{title}</Text>{children}</Box>
  return [
    part('Shortcut', [
      <Box flexDirection="row" flexWrap="wrap" gap="sm" alignItems="center">
        {s.isCapturing
          ? <Text size="title" weight="bold" color={ACCENT}>Press your new keys now</Text>
          : s.prefs.label.split(' + ').map(k => <Box paddingX="md" paddingY="xs" borderStyle="round" borderColor={ACCENT}><Text size="heading" weight="bold">{k}</Text></Box>)}
      </Box>,
      <Box flexDirection="row" flexWrap="wrap" gap="sm">
        {s.isCapturing ? <Button key="cancel" label="Cancel" onPress={s.cancel} /> : <Button key="change" label="Change" variant="primary" onPress={s.change} />}
        {!s.isCapturing && s.prefs.label !== 'Windows + Shift' && <Button key="reset" label="Back to Windows + Shift" onPress={s.reset} />}
      </Box>,
      s.note !== '' && <Text color={ACCENT}>{s.note}</Text>,
      <Text dimColor>Hold the keys and talk, then let go. Or tap them and stop when you pause. Tap twice quickly to cancel.</Text>,
    ]),
    part('Look', [
      <Box flexDirection="row" flexWrap="wrap" gap="sm">
        {Object.entries(LOOKS).map(([id, look]) => (Svg
          ? (
            <Button key={'look-' + id} label={look.name + (s.prefs.look === id ? ', chosen' : '')} plain onPress={s.look(id)}>
              <Box flexDirection="column" gap="xs">
                <Svg source={look.draw('talking', SAMPLE)} alt={look.name} width={w} height={Math.round(w * 300 / 480)} />
                <Text weight={s.prefs.look === id ? 'bold' : 'regular'} color={s.prefs.look === id ? ACCENT : undefined}>{(s.prefs.look === id ? '✓ ' : '') + look.name}</Text>
              </Box>
            </Button>
          )
          : <Button key={'look-' + id} label={look.name} onPress={s.look(id)} />))}
      </Box>,
    ]),
    part('Voice', [
      <Select key="voice" label="Jarvis’s voice" value={s.prefs.voice} options={VOICES.map(v => ({ value: v.id, label: v.name }))} onSelect={(v: string) => { void s.voice(v) }} />,
      <Box flexDirection="row" flexWrap="wrap" gap="sm">
        <Button key="try" label="Hear it" variant="primary" onPress={s.tryVoice} />
        <Button key="mute" label={s.prefs.isMuted ? 'Turn voice on' : 'Turn voice off'} onPress={s.mute} />
      </Box>,
      <Text dimColor>The natural voices send the words Jarvis speaks to Microsoft’s online voice service.</Text>,
    ]),
    part('Hearing', [
      <Box flexDirection="row" flexWrap="wrap" gap="sm">
        <Button key="set-up" label="Set up hearing again" onPress={s.setUp} />
        <Button key="set-mic" label="Microphone permission" onPress={s.openMic} />
      </Box>,
      <Text dimColor>Google Chrome turns your voice into words, so what you say to Jarvis goes to Google. The microphone is off the rest of the time.</Text>,
    ]),
  ]
}

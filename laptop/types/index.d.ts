export type Step = { text: string; status: 'pending' | 'in_progress' | 'completed' }
export type Item = { icon: string; text: string }
// A sentence Nova says, and the part of the screen she points at while she says it.
export type Point = { say: string; part: number; tag: string; mood: 'good' | 'bad' | 'note' }
export type Show = { kind: string; name: string; parts: Item[]; points: Point[] }
// What is being done right now.
export type Live = { kind: string; label: string; items: Item[] }
export type Lesson = {
  phase: 'idle' | 'working' | 'done'
  title: string
  now: string
  steps: Step[]
  todo: string[]
  you: string
  say: string
  ask: string
  answer: string
}
// What is being said, and how far the voice has got in it. Empty text means silence.
export type Speech = { text: string; at: number }
// What the person is saying: where it has got to, how loud it is, and the words.
export type Ears = {
  state: 'off' | 'starting' | 'ready' | 'hearing' | 'thinking' | 'typed' | 'kept' | 'nothing' | 'need' | 'error' | 'taken'
  words: string
  levels: number[]
  why: string
}
export type Prefs = { look: string; voice: string; isMuted: boolean; keys: number[]; label: string }
export type Said = { id: string; at: number; text: string }
export type Page = 'talk' | 'history' | 'settings'

declare module 'claude-code' {
  interface PluginState {
    nova: {
      lesson: Shaped<Lesson>; speech: Shaped<Speech>; ears: Shaped<Ears>; prefs: Shaped<Prefs>; said: Shaped<Said[]>; show: Shaped<Show | null>; live: Shaped<Live | null>; at: number
      page: Page; busy: boolean; on: boolean; note: string; capturing: boolean
    }
  }
}

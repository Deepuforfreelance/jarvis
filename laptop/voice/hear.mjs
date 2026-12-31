// node hear.mjs <tools folder> <mono 16k f32le> <language> <seconds it may take>  -> one line for each piece of speech: seconds, words. Everything happens on this computer.
import fs from 'fs'; import { createRequire } from 'module'; import { pathToFileURL } from 'url'
const [, , home, src, language] = process.argv
const all = await import(pathToFileURL(createRequire(home + '/x.js').resolve('@huggingface/transformers'))), { pipeline, env } = all.env ? all : all.default
env.allowRemoteModels = false; env.cacheDir = home + '/node_modules/@huggingface/transformers/.cache/'
const b = fs.readFileSync(src), a = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + (b.length & ~3)))
const p = await pipeline('automatic-speech-recognition', 'onnx-community/whisper-small_timestamped', { dtype: 'q8', device: 'cpu', session_options: { intraOpNumThreads: 3 } })
// Silences are left out (after one, the listener would miss what follows), and a long piece is cut where it is quietest, not through a word.
const R = 16000, F = 800, n = Math.floor(a.length / F), loud = Array.from({ length: n }, (_, i) => { let q = 0; for (let j = i * F; j < (i + 1) * F; j += 4) q += a[j] * a[j]; return Math.sqrt(q / (F / 4)) })
const keep = []; let quiet = 99
for (let i = 0; i < n; i++) { quiet = loud[i] < 0.0035 ? quiet + 1 : 0; if (quiet <= 8) keep.push(i) }
const until = Date.now() + (+(process.argv[5] ?? 75)) * 1000; let at = 0, isFirst = true
while (at < keep.length) {
  let end = Math.min(at + 560, keep.length); if (end < keep.length) { let best = end; for (let i = end - 80; i < end; i++) if (loud[keep[i]] < loud[keep[best - 1]]) best = i + 1; end = best }
  if (!isFirst && Date.now() > until) { console.log('stopped\t' + (keep[at] / 20).toFixed(1)); break }
  const part = new Float32Array((end - at) * F); for (let i = at; i < end; i++) part.set(a.subarray(keep[i] * F, (keep[i] + 1) * F), (i - at) * F)
  if (end - at > 5) { const r = await p(part, { return_timestamps: true, language, task: 'transcribe' }); for (const c of r.chunks ?? []) if (c.text.trim()) console.log((keep[Math.min(at + Math.floor((c.timestamp[0] ?? 0) * 20), end - 1)] / 20).toFixed(1) + '\t' + c.text.trim()) }
  at = end; isFirst = false
}

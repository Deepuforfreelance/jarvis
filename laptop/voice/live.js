/* Runs in a hidden Chrome of its own on the laptop, started by camera.mjs: takes the screen or the camera as real video and gives it to the one paired phone.
   Two roads. Straight: laptop to phone, 30 pictures a second, full size (WebRTC, locked by itself; the phone's answer is accepted only when it is locked with the paired key).
   Round: when the networks do not let them meet, the same video, smaller, locked with the paired key, through the app's live channel. Nothing is kept, and there is no sound. */
async a => {
const S = crypto.subtle, un = t => Uint8Array.from(atob(t), c => c.charCodeAt(0)), b64 = b => { let s = ''; b = new Uint8Array(b); for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(s); };
const key = await S.importKey('raw', un(a.secret), 'AES-GCM', false, ['encrypt', 'decrypt']), enc = t => new TextEncoder().encode(t);
// Every message is locked, and says in which direction it goes ("L" from the laptop, "P" from the phone), so none can be sent back.
const lock = async (kind, bytes) => { const iv = crypto.getRandomValues(new Uint8Array(12)); return { iv:b64(iv), d:b64(await S.encrypt({ name:'AES-GCM', iv, additionalData:enc('L' + kind) }, key, bytes)) }; };
const open = async (kind, p) => new Uint8Array(await S.decrypt({ name:'AES-GCM', iv:un(p.iv), additionalData:enc('P' + kind) }, key, un(p.d)));
const size = a.screen ? { width:{ ideal:1920, max:1920 }, height:{ ideal:1080, max:1080 }, frameRate:{ ideal:30 } } : { width:{ ideal:1280 }, height:{ ideal:720 }, frameRate:{ ideal:30 } };
const isScreen = a.screen && !a.test, take = () => isScreen ? navigator.mediaDevices.getDisplayMedia({ video:{ ...size, cursor:'always' }, audio:false }) : navigator.mediaDevices.getUserMedia({ video:size, audio:false });
let stream, track, ready; const isReady = new Promise(r => ready = r);
let isHid = !!a.hide, ws = null, ref = 1, road = '', lastRoad = '';
const raw = (t, event, payload) => ws?.readyState === 1 && ws.send(JSON.stringify({ topic:t, event, payload, ref:String(ref++) }));
const cast = (event, payload) => raw('realtime:' + a.topic, 'broadcast', { type:'broadcast', event, payload });
const tell = async o => cast('s', await lock('s', enc(JSON.stringify(o))));
const took = r => { road = r; if (r && r !== lastRoad) report('road ' + (lastRoad = r)); };
let joined; const isIn = new Promise(r => joined = r);
function connect() {
  const w = ws = new WebSocket(a.url.replace(/^http/, 'ws') + '/realtime/v1/websocket?apikey=' + encodeURIComponent(a.key) + '&vsn=1.0.0');
  w.onopen = () => raw('realtime:' + a.topic, 'phx_join', { config:{ broadcast:{ self:false, ack:false }, presence:{ key:'' }, private:false } });
  w.onmessage = async e => { let m; try { m = JSON.parse(e.data); } catch { return; } if (m.event === 'phx_reply' && m.payload?.status === 'ok') joined(); if (m.event !== 'broadcast' || m.payload?.event !== 'p') return; try { await hear(JSON.parse(new TextDecoder().decode(await open('s', m.payload.payload)))); } catch {} };
  w.onclose = () => { if (ws === w) setTimeout(connect, 1200); };
}
setInterval(() => raw('phoenix', 'heartbeat', {}), 20000);
// ---- The straight road
let pc = null, turn = 0, wait = [];
const drop = () => { const p = pc; pc = null; wait = []; if (p) { p.onicecandidate = p.onconnectionstatechange = null; p.close(); } };
async function offer(n) {
  drop(); turn = n; const p = pc = new RTCPeerConnection({ iceServers:a.ice, bundlePolicy:'max-bundle' }), snd = p.addTrack(track, stream), C = RTCRtpSender.getCapabilities('video').codecs, like = ['video/VP9', 'video/H264', 'video/VP8'];
  p.getTransceivers()[0].direction = 'sendonly'; p.getTransceivers()[0].setCodecPreferences([...like.flatMap(w => C.filter(c => c.mimeType === w)), ...C.filter(c => !like.includes(c.mimeType))]);
  p.onicecandidate = e => e.candidate && pc === p && tell({ n, ice:e.candidate.toJSON() });
  p.onconnectionstatechange = () => { if (pc !== p) return; if (p.connectionState === 'connected') { round(false); took('straight'); } };
  await p.setLocalDescription(); await tell({ n, sdp:p.localDescription.sdp });
  const q = snd.getParameters(); if (q.encodings?.length) { q.encodings[0].maxBitrate = a.screen ? 8e6 : 3e6; q.encodings[0].maxFramerate = 30; q.degradationPreference = a.screen ? 'maintain-resolution' : 'balanced'; await snd.setParameters(q).catch(() => {}); }
}
// The first picture is sharp at once, not after some seconds.
const quick = sdp => sdp.replace(/a=rtpmap:(\d+) (VP9|H264|VP8)\/90000\r\n/g, (l, n) => new RegExp('a=fmtp:' + n + ' ').test(sdp) ? l : l + `a=fmtp:${n} x-google-start-bitrate=3500\r\n`).replace(/a=fmtp:(\d+) (?!apt|x-google)([^\r]*)/g, '$&;x-google-start-bitrate=3500');
async function hear(m) {
  if (m.hi && !track) tell({ n:m.hi, wait:1 }); // the phone knows at once that the channel is open
  await isReady;
  if (m.hi) { round(!!m.round); if (m.hi !== turn || !pc) await offer(m.hi); return tell({ n:m.hi, hid:isHid, size:[track.getSettings().width, track.getSettings().height] }); }
  if (m.key) { needKey = true; return again(); }
  if (m.round !== undefined) return round(m.round);
  if (!pc || m.n !== turn) return;
  if (m.sdp) { await pc.setRemoteDescription({ type:'answer', sdp:quick(m.sdp) }); for (const c of wait) await pc.addIceCandidate(c).catch(() => {}); wait = []; }
  else if (m.ice) pc.remoteDescription ? await pc.addIceCandidate(m.ice).catch(() => {}) : wait.push(m.ice);
}
// ---- The round road
let coder = null, reader = null, needKey = true, last = null, no = 0, sentAt = 0, keyAt = 0, chain = Promise.resolve(), isBusy = 0;
const PART = 90000, GAP = 1000 / 15;
function encode(f) {
  if (!coder || isHid || isBusy > 3 || ws?.bufferedAmount > 250000 || coder.encodeQueueSize > 1) return false;
  const k = needKey; needKey = false; if (k) keyAt = performance.now(); sentAt = performance.now(); coder.encode(f, { keyFrame:k }); return true;
}
// On a still screen no new picture comes by itself, so the last one is shown once more.
function again() { if (!coder || !last || isHid) return; try { const f = new VideoFrame(last, { timestamp:Math.round(performance.now() * 1000) }); encode(f); f.close(); } catch {} }
async function round(on) {
  if (!on) { const r = reader; reader = null; r?.cancel().catch(() => {}); try { coder?.close(); } catch {} coder = null; last?.close(); last = null; return; }
  if (coder) return; took('round'); needKey = true; const s = track.getSettings(), w = Math.min(s.width || 1280, 1920) & ~1, h = Math.round(w * (s.height || 720) / (s.width || 1280)) & ~1;
  const c = coder = new VideoEncoder({ error:() => { if (coder === c) { round(false); report('encoder'); } }, output:chunk => { const b = new Uint8Array(chunk.byteLength); chunk.copyTo(b); const n = ++no, isKey = chunk.type === 'key', all = Math.ceil(b.length / PART); isBusy++;
    chain = chain.then(async () => { for (let i = 0; i < all; i++) { const h = new Uint8Array(9), v = new DataView(h.buffer); v.setUint32(0, n); v.setUint8(4, isKey ? 1 : 0); v.setUint16(5, i); v.setUint16(7, all); const part = b.subarray(i * PART, (i + 1) * PART), x = new Uint8Array(9 + part.length); x.set(h); x.set(part, 9); cast('v', await lock('v', x)); } }).catch(() => {}).finally(() => isBusy--); } });
  const base = { codec:'vp09.00.40.08', width:w, height:h, bitrate:a.screen ? 1.4e6 : 9e5, framerate:15, latencyMode:'realtime' }, hard = { ...base, hardwareAcceleration:'prefer-hardware' };
  const cfg = (await VideoEncoder.isConfigSupported(hard).catch(() => ({}))).supported ? hard : base; if (coder !== c) return; c.configure(cfg);
  // This road uses the free allowance of the app's database, so after ten minutes it takes less.
  setTimeout(() => { if (coder === c) { needKey = true; c.configure({ ...cfg, bitrate:5e5 }); } }, 600000);
  const r = reader = new MediaStreamTrackProcessor({ track, maxBufferSize:1 }).readable.getReader();
  for (;;) { const { value:f, done } = await r.read().catch(() => ({ done:true })); if (done) break; if (reader !== r || isHid) { f?.close(); if (reader !== r) break; continue; } last?.close(); last = f.clone(); if (performance.now() - sentAt > GAP) encode(f); f.close(); }
}
// What moved last is always sent too, and the phone hears every two seconds that all is well.
setInterval(() => { if (coder && last && !isHid && performance.now() - sentAt > 250 && performance.now() - sentAt < 900) again(); }, 200);
setInterval(() => tell({ n:turn, hid:isHid, ok:1 }), 2000);
window.hide = on => { isHid = on; if (track) track.enabled = !on; if (on) { last?.close(); last = null; } else needKey = true; tell({ n:turn, hid:on, ok:1 }); };
connect(); stream = await take(); track = stream.getVideoTracks()[0]; track.contentHint = a.screen ? 'detail' : 'motion'; track.enabled = !isHid; track.onended = () => report('ended'); ready(); report('step capture');
await isIn; await tell({ up:1, n:turn }); return 'on';
}

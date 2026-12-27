/* Confessional (/extras/confessional/), Dec 27, 2026. Built to /assets/confessional.js; only that page loads it.
   The camera is drawn into a canvas, many times a second, on top of a living room this script paints once:
   a warm wall, a lamp, a framed picture, bokeh lights and the back of a velvet sofa. The picture fades into the room at
   its edges (no background removal: that needs a model far over the page budget). While recording, the canvas zooms in
   slowly, a Shade tap (or the space bar) punches in with a sting, the name and title slide in, and the last seconds hold
   the producer's question. The sound is made here with Web Audio and mixed with the microphone into the recording.
   MediaRecorder records the canvas: an MP4 where the browser can make one, otherwise WebM. Nothing is sent anywhere. */
(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const cv = $("cv"), cx = cv.getContext("2d");
  if (!cx) return;
  const TAKE = 20, TAG = 4;                     // seconds of rant, then seconds of the producer's question
  const Q = JSON.parse(($("qs") || {}).textContent || "[]");
  const ui = { cam: $("cam"), rec: $("rec"), shade: $("shade"), stop: $("stop"), save: $("save"), share: $("share"), again: $("again") };
  const nm = $("nm"), tt = $("tt"), pq = $("pq"), pill = $("pill"), out = $("out"), msg = $("msg");
  const say = t => { msg.textContent = t; };
  const show = (...on) => { for (const k in ui) ui[k].hidden = !on.includes(k); };

  /* The name and title are kept on this device only, so the next visit starts with them. */
  const KEY = "cfn";
  try { const s = JSON.parse(localStorage.getItem(KEY) || "{}"); if (s.n) nm.value = s.n; if (s.t) tt.value = s.t; } catch (e) { /* private mode */ }
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify({ n: nm.value.trim(), t: tt.value.trim() })); } catch (e) { /* full or private */ } };
  nm.addEventListener("change", keep); tt.addEventListener("change", keep);
  $("who").addEventListener("submit", e => e.preventDefault());

  let W = cv.width, H = cv.height, room = null;
  let stream = null, video = null, ac = null, dest = null, rec = null, chunks = [], blob = null, url = "";
  let state = "off", t0 = 0, punchAt = -9, cd = 0, question = "", raf = 0, ext = "webm";
  /* elapsed seconds, from the timestamp each animation frame is handed (the page never needs the time of day) */
  let clock = 0;
  const now = () => clock;
  const ease = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ------------------------------------------------------------------------------------------ the set, painted once */
  function paintRoom() {
    room = document.createElement("canvas"); room.width = W; room.height = H;
    const g = room.getContext("2d"), u = Math.min(W, H) / 720;
    let gr = g.createLinearGradient(0, 0, 0, H);                       // the wall: deep plum to warm rose
    gr.addColorStop(0, "#3a1838"); gr.addColorStop(.55, "#6b2b4a"); gr.addColorStop(1, "#2a0f22");
    g.fillStyle = gr; g.fillRect(0, 0, W, H);
    g.strokeStyle = "rgba(255,214,170,.10)"; g.lineWidth = 3 * u;     // panelled wall
    const pw = W / 6;
    for (let i = 0; i < 6; i++) { g.strokeRect(i * pw + 18 * u, 40 * u, pw - 36 * u, H * .55); }
    for (let i = 0; i < 26; i++) {                                     // bokeh: blurred gold and pink lights
      const x = (Math.sin(i * 12.9898) * 43758.5453 % 1 + 1) % 1 * W, y = ((Math.sin(i * 78.233) * 12345.678 % 1 + 1) % 1) * H * .5;
      const r = (14 + (i * 37 % 30)) * u, c = i % 3 ? "255,196,120" : "255,120,190";
      const b = g.createRadialGradient(x, y, 0, x, y, r);
      b.addColorStop(0, `rgba(${c},.34)`); b.addColorStop(1, `rgba(${c},0)`);
      g.fillStyle = b; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    }
    const lx = W * .12, ly = H * .42;                                   // the lamp and its glow
    let gl = g.createRadialGradient(lx, ly, 0, lx, ly, 360 * u);
    gl.addColorStop(0, "rgba(255,206,140,.55)"); gl.addColorStop(1, "rgba(255,206,140,0)");
    g.fillStyle = gl; g.fillRect(0, 0, W, H);
    g.fillStyle = "#f3d9b0"; g.beginPath();
    g.moveTo(lx - 46 * u, ly - 20 * u); g.lineTo(lx + 46 * u, ly - 20 * u); g.lineTo(lx + 70 * u, ly + 50 * u); g.lineTo(lx - 70 * u, ly + 50 * u); g.closePath(); g.fill();
    g.fillStyle = "#c9a15a"; g.fillRect(lx - 4 * u, ly + 50 * u, 8 * u, H * .3);
    const fx = W * .74, fy = H * .14, fw = Math.min(W * .18, 230 * u), fh = fw * 1.25;   // a framed picture: gold frame, our own abstract
    g.fillStyle = "#c9a15a"; g.fillRect(fx, fy, fw, fh);
    let ab = g.createLinearGradient(fx, fy, fx + fw, fy + fh);
    ab.addColorStop(0, "#ff7ab8"); ab.addColorStop(.5, "#ffcf8a"); ab.addColorStop(1, "#7a4cff");
    g.fillStyle = ab; g.fillRect(fx + 10 * u, fy + 10 * u, fw - 20 * u, fh - 20 * u);
    g.fillStyle = "rgba(255,255,255,.35)"; g.beginPath(); g.arc(fx + fw * .4, fy + fh * .42, fw * .22, 0, 7); g.fill();
    const px = W * .9, py = H * .74;                                    // a vase with a tall orchid stem
    g.fillStyle = "#e8e1f0"; g.beginPath(); g.ellipse(px, py, 30 * u, 44 * u, 0, 0, 7); g.fill();
    g.strokeStyle = "#3d6b47"; g.lineWidth = 4 * u; g.beginPath(); g.moveTo(px, py - 40 * u); g.quadraticCurveTo(px - 30 * u, py - 160 * u, px + 10 * u, py - 230 * u); g.stroke();
    g.fillStyle = "#ffd3ea"; for (let i = 0; i < 5; i++) { g.beginPath(); g.arc(px - 14 * u + i * 6 * u, py - 120 * u - i * 26 * u, 12 * u, 0, 7); g.fill(); }
    let so = g.createLinearGradient(0, H * .74, 0, H);                  // the sofa's back, velvet
    so.addColorStop(0, "#7a1f4f"); so.addColorStop(1, "#3c0c27");
    g.fillStyle = so; g.beginPath(); g.roundRect ? g.roundRect(W * .06, H * .76, W * .88, H * .4, 60 * u) : g.rect(W * .06, H * .76, W * .88, H * .4); g.fill();
    let vg = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * .35, W / 2, H / 2, Math.max(W, H) * .75);   // vignette
    vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.55)");
    g.fillStyle = vg; g.fillRect(0, 0, W, H);
  }

  /* the camera picture, cover-fitted and mirrored, faded into the room at its edges */
  const person = document.createElement("canvas"), pc = person.getContext("2d");
  function drawPerson() {
    if (person.width !== W) { person.width = W; person.height = H; }
    pc.globalCompositeOperation = "source-over"; pc.clearRect(0, 0, W, H);
    const vw = video.videoWidth, vh = video.videoHeight;
    if (!vw) return;
    const s = Math.max(W / vw, H / vh) * .92, dw = vw * s, dh = vh * s;
    pc.save(); pc.translate(W / 2 + dw / 2, H - dh); pc.scale(-1, 1);
    if ("filter" in pc) pc.filter = "brightness(1.06) contrast(1.06) saturate(1.12)";
    pc.drawImage(video, 0, 0, dw, dh); pc.restore();
    pc.filter = "none";
    pc.globalCompositeOperation = "source-atop";                       // a warm key light from the lamp's side
    const k = pc.createRadialGradient(W * .3, H * .3, 0, W * .3, H * .3, W * .8);
    k.addColorStop(0, "rgba(255,190,140,.20)"); k.addColorStop(1, "rgba(120,40,90,.18)");
    pc.fillStyle = k; pc.fillRect(0, 0, W, H);
    pc.globalCompositeOperation = "destination-in";                    // the soft edge
    pc.save(); pc.translate(W / 2, H * .58); pc.scale(W > H ? 1.2 : .8, 1);
    const r = H * .56, m = pc.createRadialGradient(0, 0, r * .55, 0, 0, r);
    m.addColorStop(0, "#000"); m.addColorStop(1, "rgba(0,0,0,0)");
    pc.fillStyle = m; pc.beginPath(); pc.arc(0, 0, r, 0, 7); pc.fill(); pc.restore();
    pc.globalCompositeOperation = "source-over";
  }

  /* --------------------------------------------------------------------------------------------- the words on screen */
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  function lowerThird(t) {
    const into = ease((t - 1.2) / .6), away = ease((t - 8) / .5);
    const x = (-1 + into - away) * W * .6;
    if (into <= 0 || away >= 1) return;
    const u = Math.min(W, H) / 720, name = (nm.value.trim() || "You").toUpperCase(), title = tt.value.trim() || "Says It Like It Is";
    cx.save(); cx.translate(x, 0);
    const y = H * .78, bh = 92 * u;
    cx.font = `800 ${46 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`;
    const w1 = cx.measureText(name).width;
    cx.font = `italic 500 ${24 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`;
    const w = Math.max(w1, cx.measureText(`“${title}”`).width) + 70 * u;
    const gr = cx.createLinearGradient(0, 0, w, 0);
    gr.addColorStop(0, css("--accent") || "#c2187a"); gr.addColorStop(1, css("--accent2") || "#6b3fe0");
    cx.fillStyle = gr; cx.fillRect(0, y, 12 * u, bh);
    cx.fillStyle = "rgba(18,6,24,.78)"; cx.fillRect(12 * u, y, w, bh);
    cx.fillStyle = "#fff"; cx.font = `800 ${46 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`; cx.textBaseline = "top";
    cx.fillText(name, 36 * u, y + 10 * u);
    cx.fillStyle = "#ffd9ec"; cx.font = `italic 500 ${24 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`;
    cx.fillText(`“${title}”`, 36 * u, y + 58 * u);
    cx.restore();
  }
  function producer(t) {
    const a = ease((t - TAKE) / .5);
    if (a <= 0) return;
    const u = Math.min(W, H) / 720;
    cx.fillStyle = `rgba(10,3,14,${.45 * a})`; cx.fillRect(0, 0, W, H);
    const n = Math.min(question.length, Math.floor((t - TAKE - .3) * 34));   // typed on
    if (n <= 0) return;
    cx.save(); cx.globalAlpha = a; cx.textAlign = "center"; cx.textBaseline = "middle";
    cx.fillStyle = "#ffcf8a"; cx.font = `700 ${22 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`;
    cx.fillText("PRODUCER (OFF CAMERA)", W / 2, H * .36);
    cx.fillStyle = "#fff"; cx.font = `700 ${44 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`;
    wrap(question.slice(0, n), W / 2, H * .46, W * .8, 54 * u);
    cx.restore();
  }
  function wrap(s, x, y, max, lh) {
    const words = s.split(" "), lines = [];
    let l = "";
    for (const w of words) { const tl = l ? l + " " + w : w; if (cx.measureText(tl).width > max && l) { lines.push(l); l = w; } else l = tl; }
    lines.push(l);
    lines.forEach((ln, i) => cx.fillText(ln, x, y + i * lh));
  }
  function bug() {
    const u = Math.min(W, H) / 720;
    cx.save(); cx.textAlign = "right"; cx.textBaseline = "top"; cx.fillStyle = "rgba(255,255,255,.7)";
    cx.font = `700 ${18 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`;
    cx.fillText("CONFESSIONAL", W - 24 * u, 22 * u);
    cx.font = `500 ${14 * u}px system-ui,-apple-system,"Segoe UI",sans-serif`; cx.fillStyle = "rgba(255,255,255,.5)";
    cx.fillText("clubhousetonight.com", W - 24 * u, 46 * u);
    cx.restore();
  }

  /* -------------------------------------------------------------------------------------------------- each frame */
  function frame(ts) {
    raf = requestAnimationFrame(frame);
    if (ts) clock = ts / 1000;
    const t = state === "rec" ? now() - t0 : 0;
    let z = 1;
    if (state === "rec") {
      z = 1 + .1 * Math.min(t / TAKE, 1);                               // the slow push in
      const p = now() - punchAt;                                        // the shade punch: in fast, hold, out slowly
      if (p < 3) z += .2 * (p < .25 ? ease(p / .25) : p < 2 ? 1 : 1 - ease((p - 2) / 1));
    }
    if (!room) paintRoom();
    cx.save(); cx.translate(W / 2, H * .42); cx.scale(1 + (z - 1) * .4, 1 + (z - 1) * .4); cx.translate(-W / 2, -H * .42);
    cx.drawImage(room, 0, 0); cx.restore();
    if (video && video.readyState >= 2) {
      drawPerson();
      cx.save(); cx.translate(W / 2, H * .42); cx.scale(z, z); cx.translate(-W / 2, -H * .42);
      cx.drawImage(person, 0, 0); cx.restore();
    } else silhouette();
    bug();
    if (state === "rec") { lowerThird(t); producer(t); tick(t); }
    if (state === "count") countdown();
  }
  function silhouette() {
    cx.fillStyle = "rgba(255,255,255,.12)";
    cx.beginPath(); cx.arc(W / 2, H * .42, Math.min(W, H) * .14, 0, 7); cx.fill();
    cx.beginPath(); cx.ellipse(W / 2, H * .95, Math.min(W, H) * .32, Math.min(W, H) * .3, 0, Math.PI, 0); cx.fill();
  }
  function countdown() {
    const left = Math.ceil(cd - now());
    if (left <= 0) { begin(); return; }
    cx.save(); cx.fillStyle = "rgba(10,3,14,.4)"; cx.fillRect(0, 0, W, H);
    cx.fillStyle = "#fff"; cx.textAlign = "center"; cx.textBaseline = "middle";
    cx.font = `800 ${Math.min(W, H) * .3}px system-ui,-apple-system,"Segoe UI",sans-serif`; cx.fillText(String(left), W / 2, H / 2); cx.restore();
  }
  let lastSec = -1;
  function tick(t) {
    if (t >= TAKE + TAG) { finish(); return; }
    const s = Math.ceil(TAKE - t);
    if (s !== lastSec) { lastSec = s; pill.textContent = t < TAKE ? `Recording · ${s}s` : "The producer has a question"; }
    if (t >= TAKE && !tag) { tag = true; sting("end"); ui.shade.hidden = true; ui.stop.hidden = true; }
  }
  let tag = false;

  /* ------------------------------------------------------------------------------------------- the sound, made here */
  function audio() {
    if (ac) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    ac = new AC(); dest = ac.createMediaStreamDestination();
    const mic = stream.getAudioTracks().length ? ac.createMediaStreamSource(stream) : null;
    if (mic) mic.connect(dest);                                         // the microphone goes into the clip, never to the speakers
  }
  function tone(type, f, at, len, vol, f2) {
    const o = ac.createOscillator(), g = ac.createGain();
    o.type = type; o.frequency.setValueAtTime(f, at); if (f2) o.frequency.exponentialRampToValueAtTime(f2, at + len);
    g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(vol, at + .015); g.gain.exponentialRampToValueAtTime(.001, at + len);
    o.connect(g); g.connect(ac.destination); g.connect(dest); o.start(at); o.stop(at + len + .05);
  }
  function hiss(at, len, vol) {
    const n = ac.createBufferSource(), b = ac.createBuffer(1, ac.sampleRate * len, ac.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length);
    const f = ac.createBiquadFilter(), g = ac.createGain();
    f.type = "highpass"; f.frequency.value = 3000; g.gain.value = vol;
    n.buffer = b; n.connect(f); f.connect(g); g.connect(ac.destination); g.connect(dest); n.start(at);
  }
  function chord(notes, at, len, vol) { for (const f of notes) { tone("sawtooth", f, at, len, vol / notes.length); tone("triangle", f / 2, at, len, vol / notes.length); } }
  function sting(kind) {
    if (!ac) return;
    const t = ac.currentTime + .02;
    if (kind === "open") { tone("sine", 70, t, 1.4, .5, 38); chord([220, 261.6, 329.6], t, 1.2, .22); hiss(t, .6, .08); }
    if (kind === "shade") { chord([233.1, 277.2, 349.2], t, .35, .2); chord([207.7, 246.9, 311.1], t + .32, .9, .22); hiss(t, .3, .1); }
    if (kind === "end") { chord([146.8, 174.6, 220], t, .3, .22); chord([146.8, 174.6, 220], t + .38, .3, .22); chord([138.6, 164.8, 207.7], t + .8, 2.2, .26); tone("sine", 55, t + .8, 2.2, .45, 40); }
  }

  /* --------------------------------------------------------------------------------------------- camera and record */
  async function camera() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder || !cv.captureStream) {
      say("This browser can't record from a camera here. Try Chrome, Edge, Firefox or Safari."); return;
    }
    say("Asking for your camera…");
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: "user" }, audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (e) {
      say(e && e.name === "NotAllowedError" ? "The camera is blocked. Allow it in your browser's address bar, then try again." : "No camera answered. Check one is plugged in and not in use by another app.");
      return;
    }
    video = document.createElement("video"); video.muted = true; video.playsInline = true; video.srcObject = stream;
    await video.play().catch(() => {});
    const vw = video.videoWidth || 1280, vh = video.videoHeight || 720;
    const portrait = vh > vw;
    W = cv.width = portrait ? 720 : 1280; H = cv.height = portrait ? 1280 : 720; room = null;
    say(""); show("rec");
    ui.rec.focus();
  }
  function pickType() {
    const types = ["video/mp4;codecs=avc1,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];
    for (const t of types) if (MediaRecorder.isTypeSupported(t)) return t;
    return "";
  }
  function record() {
    audio(); if (ac.state === "suspended") ac.resume();
    keep();
    const pick = pq.value || Q[Math.floor(Math.random() * Q.length)] || "But did you say it to her face?";
    question = pick;
    state = "count"; cd = now() + 3; show(); out.hidden = true; say("");
    pill.hidden = false; pill.classList.remove("on"); pill.textContent = "Get ready…";
  }
  function begin() {
    const tracks = cv.captureStream(30).getVideoTracks().concat(dest.stream.getAudioTracks());
    const type = pickType();
    try { rec = new MediaRecorder(new MediaStream(tracks), type ? { mimeType: type, videoBitsPerSecond: 4e6 } : undefined); }
    catch (e) { rec = new MediaRecorder(new MediaStream(tracks)); }
    ext = /mp4/.test(rec.mimeType || type) ? "mp4" : "webm";
    chunks = []; rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
    rec.onstop = done;
    rec.start(500);
    state = "rec"; t0 = now(); punchAt = -9; tag = false; lastSec = -1;
    pill.classList.add("on"); show("shade", "stop");
    sting("open");
  }
  function shade() {
    if (state !== "rec" || tag) return;
    if (now() - punchAt < 1) return;
    punchAt = reduce ? -9 : now(); sting("shade");
  }
  function cut() {                                                      // Cut jumps to the producer's question
    if (state !== "rec" || tag) return;
    t0 = now() - TAKE;
  }
  function finish() {
    if (state !== "rec") return;
    state = "done"; pill.hidden = true;
    setTimeout(() => { if (rec && rec.state !== "inactive") rec.stop(); }, 150);
  }
  function done() {
    blob = new Blob(chunks, { type: (rec.mimeType || "video/webm").split(";")[0] });
    if (url) URL.revokeObjectURL(url);
    url = URL.createObjectURL(blob);
    out.src = url; out.hidden = false;
    const who = (nm.value.trim() || "my").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "my";
    ui.save.href = url; ui.save.download = `${who}-confessional.${ext}`;
    const file = new File([blob], ui.save.download, { type: blob.type });
    const canShare = navigator.canShare && navigator.canShare({ files: [file] });
    show("save", "again", ...(canShare ? ["share"] : []));
    ui.share.onclick = () => navigator.share({ files: [file], title: "My confessional" }).catch(() => {});
    say("That's a wrap. Watch it back, then save it or send it.");
    out.focus();
  }
  function again() { out.pause(); out.hidden = true; state = "live"; say(""); show("rec"); ui.rec.focus(); }

  ui.cam.addEventListener("click", camera);
  ui.rec.addEventListener("click", record);
  ui.shade.addEventListener("click", shade);
  ui.stop.addEventListener("click", cut);
  ui.again.addEventListener("click", again);
  document.addEventListener("keydown", e => {
    if (state !== "rec" || e.code !== "Space" || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
    e.preventDefault(); shade();
  });
  addEventListener("pagehide", () => { if (stream) stream.getTracks().forEach(t => t.stop()); if (ac) ac.close(); });
  frame();
})();

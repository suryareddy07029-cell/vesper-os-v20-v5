const canvas = document.getElementById('holoCanvas');
const ctx = canvas ? canvas.getContext('2d') : null;
const orbCanvas = document.getElementById('orbCanvas');
const orbCtx = orbCanvas ? orbCanvas.getContext('2d') : null;
const messagesEl = document.getElementById('messages');
const chatInput = document.getElementById('chatInput');
const brainSelect = document.getElementById('brainSelect');
const hudBadge = document.getElementById('hudBadge');
const safetyBanner = document.getElementById('safetyBanner');
const safetyText = document.getElementById('safetyText');
const statusDot = document.getElementById('statusDot');

let activeView = 'architect';
let archScene = null;
let galaxy = { nodes: [], edges: [] };
let rotY = 0.55, rotX = 0.35, zoom = 1.0, dragging = false, lastX = 0, lastY = 0;
let orbPulse = 0.35;
window.vesperJoints = { j1: 0, j2: 0, j3: 0 };

const PRESET_SCENES = {
  arm: {
    title: '6-DOF Robotic Arm Assembly',
    floors: 4, exploded: false, wireframe: true,
    elements: [
      { floor: 0, x: 0, y: 0, z: 0, w: 70, h: 18, d: 70, color: '#38bdf8', opacity: 0.7 },
      { floor: 1, x: 0, y: 18, z: 0, w: 34, h: 28, d: 34, color: '#a78bfa', opacity: 0.85 },
      { floor: 2, x: 16, y: 44, z: 0, w: 22, h: 78, d: 22, color: '#00e5ff', opacity: 0.78 },
      { floor: 3, x: 28, y: 120, z: 0, w: 26, h: 24, d: 26, color: '#ffb300', opacity: 0.88 },
      { floor: 3, x: 64, y: 126, z: 0, w: 74, h: 18, d: 18, color: '#00e5ff', opacity: 0.78 },
      { floor: 4, x: 108, y: 122, z: 0, w: 24, h: 26, d: 16, color: '#00e676', opacity: 0.9 }
    ]
  },
  humanoid: {
    title: 'VESPER Humanoid AI Robot',
    floors: 4, exploded: false, wireframe: false,
    elements: [
      { floor: 0, x: -20, y: 0, z: 0, w: 18, h: 64, d: 20, color: '#38bdf8', opacity: 0.75 },
      { floor: 0, x: 20, y: 0, z: 0, w: 18, h: 64, d: 20, color: '#38bdf8', opacity: 0.75 },
      { floor: 1, x: 0, y: 64, z: 0, w: 60, h: 18, d: 28, color: '#a78bfa', opacity: 0.82 },
      { floor: 2, x: 0, y: 82, z: 0, w: 72, h: 64, d: 34, color: '#00e5ff', opacity: 0.65 },
      { floor: 2, x: 0, y: 108, z: 14, w: 20, h: 20, d: 12, color: '#ffb300', opacity: 0.95 },
      { floor: 2, x: -48, y: 82, z: 0, w: 14, h: 62, d: 14, color: '#64ffda', opacity: 0.8 },
      { floor: 2, x: 48, y: 82, z: 0, w: 14, h: 62, d: 14, color: '#64ffda', opacity: 0.8 },
      { floor: 3, x: 0, y: 152, z: 0, w: 34, h: 34, d: 34, color: '#00e5ff', opacity: 0.78 },
      { floor: 4, x: 0, y: 164, z: 16, w: 28, h: 9, d: 8, color: '#00e676', opacity: 0.95 }
    ]
  },
  drone: {
    title: 'Autonomous Quadcopter UAV',
    floors: 2, exploded: false, wireframe: true,
    elements: [
      { floor: 1, x: 0, y: 30, z: 0, w: 64, h: 18, d: 80, color: '#00e5ff', opacity: 0.8 },
      { floor: 2, x: 0, y: 48, z: 0, w: 42, h: 14, d: 52, color: '#ffb300', opacity: 0.9 },
      { floor: 1, x: -58, y: 35, z: 46, w: 56, h: 6, d: 8, color: '#a78bfa', opacity: 0.85 },
      { floor: 1, x: 58, y: 35, z: 46, w: 56, h: 6, d: 8, color: '#a78bfa', opacity: 0.85 },
      { floor: 1, x: -58, y: 35, z: -46, w: 56, h: 6, d: 8, color: '#a78bfa', opacity: 0.85 },
      { floor: 1, x: 58, y: 35, z: -46, w: 56, h: 6, d: 8, color: '#a78bfa', opacity: 0.85 },
      { floor: 2, x: -84, y: 42, z: 48, w: 42, h: 4, d: 42, color: '#00e676', opacity: 0.6 },
      { floor: 2, x: 84, y: 42, z: 48, w: 42, h: 4, d: 42, color: '#00e676', opacity: 0.6 },
      { floor: 2, x: -84, y: 42, z: -48, w: 42, h: 4, d: 42, color: '#00e676', opacity: 0.6 },
      { floor: 2, x: 84, y: 42, z: -48, w: 42, h: 4, d: 42, color: '#00e676', opacity: 0.6 }
    ]
  },
  villa: {
    title: 'Solar Glass Villa + Rooftop Pool',
    floors: 3, exploded: false, wireframe: false,
    elements: [
      { floor: 0, x: 0, y: 0, z: 0, w: 180, h: 10, d: 140, color: '#1e3a5f', opacity: 0.88 },
      { floor: 1, x: 0, y: 10, z: 0, w: 150, h: 36, d: 112, color: '#00e5ff', opacity: 0.45 },
      { floor: 2, x: 0, y: 46, z: 0, w: 146, h: 36, d: 108, color: '#a78bfa', opacity: 0.45 },
      { floor: 3, x: 0, y: 82, z: 0, w: 156, h: 7, d: 118, color: '#64ffda', opacity: 0.8 },
      { floor: 3, x: 18, y: 89, z: 10, w: 66, h: 6, d: 40, color: '#00b0ff', opacity: 0.9 }
    ]
  }
};

function resizeCanvases() {
  if (canvas && ctx && canvas.clientWidth > 0 && canvas.clientHeight > 0) {
    canvas.width = canvas.clientWidth * devicePixelRatio;
    canvas.height = canvas.clientHeight * devicePixelRatio;
    ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
  }
  if (orbCanvas && orbCtx && orbCanvas.clientWidth > 0 && orbCanvas.clientHeight > 0) {
    orbCanvas.width = orbCanvas.clientWidth * devicePixelRatio;
    orbCanvas.height = orbCanvas.clientHeight * devicePixelRatio;
    orbCtx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
  }
}
window.addEventListener('resize', resizeCanvases);
resizeCanvases();

window.switchPane = function(paneId) {
  document.querySelectorAll('.pane').forEach((p) => p.classList.toggle('active', p.id === 'pane-' + paneId));
  document.querySelectorAll('[data-pane]').forEach((b) => b.classList.toggle('active', b.dataset.pane === paneId));
  setTimeout(() => { resizeCanvases(); if (window.VesperStudio3D) window.VesperStudio3D.resize(); if (window.VesperTrade) window.VesperTrade.resize(); }, 40);
};

if (canvas) {
  canvas.addEventListener('pointerdown', (e) => { dragging = true; lastX = e.clientX; lastY = e.clientY; });
  window.addEventListener('pointerup', () => { dragging = false; });
  window.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    rotY += (e.clientX - lastX) * 0.008;
    rotX += (e.clientY - lastY) * 0.008;
    lastX = e.clientX; lastY = e.clientY;
  });
  canvas.addEventListener('wheel', (e) => { zoom = Math.max(0.5, Math.min(2.2, zoom - e.deltaY * 0.001)); });
}

function project3D(x, y, z) {
  const cosY = Math.cos(rotY), sinY = Math.sin(rotY), cosX = Math.cos(rotX), sinX = Math.sin(rotX);
  let rx = x * cosY - z * sinY, rz = x * sinY + z * cosY;
  let ry = -y * cosX - rz * sinX; rz = -y * sinX + rz * cosX;
  const s = (420 * zoom) / (420 + rz + 230);
  return { x: canvas.clientWidth / 2 + rx * s, y: canvas.clientHeight / 2 + 58 + ry * s, s };
}

function drawBox(el, exploded, wireframe) {
  const jShift = el.floor >= 2 ? (window.vesperJoints.j1 || 0) * 0.25 : 0;
  const yOff = (exploded ? el.floor * 26 : 0) + (el.floor >= 3 ? (window.vesperJoints.j2 || 0) * 0.2 : 0);
  const x0 = el.x + jShift - el.w / 2, x1 = el.x + jShift + el.w / 2;
  const y0 = el.y + yOff, y1 = el.y + el.h + yOff;
  const z0 = el.z - el.d / 2, z1 = el.z + el.d / 2;
  const pts = [
    [x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1],
    [x0,y1,z0],[x1,y1,z0],[x1,y1,z1],[x0,y1,z1]
  ].map(([x,y,z]) => project3D(x,y,z));

  const faces = [[0,1,2,3],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]];
  ctx.strokeStyle = wireframe ? '#00e5ff' : el.color;
  ctx.lineWidth = wireframe ? 1.45 : 1.15;
  for (const f of faces) {
    ctx.beginPath();
    ctx.moveTo(pts[f[0]].x, pts[f[0]].y);
    for (let i = 1; i < 4; i++) ctx.lineTo(pts[f[i]].x, pts[f[i]].y);
    ctx.closePath();
    if (!wireframe) {
      ctx.globalAlpha = (el.opacity || 0.7) * 0.42;
      ctx.fillStyle = el.color;
      ctx.fill();
    }
    ctx.globalAlpha = 0.92;
    ctx.stroke();
  }
  ctx.globalAlpha = 1.0;
}

function drawOrbAndWave(t) {
  if (!orbCtx || !orbCanvas || orbCanvas.clientWidth === 0) return;
  const w = orbCanvas.clientWidth, h = orbCanvas.clientHeight;
  orbCtx.clearRect(0, 0, w, h);

  // Subtle grid
  orbCtx.strokeStyle = 'rgba(0, 229, 255, 0.07)';
  orbCtx.lineWidth = 1;
  for (let gx = 0; gx < w; gx += 24) { orbCtx.beginPath(); orbCtx.moveTo(gx, 0); orbCtx.lineTo(gx, h); orbCtx.stroke(); }
  for (let gy = 0; gy < h; gy += 24) { orbCtx.beginPath(); orbCtx.moveTo(0, gy); orbCtx.lineTo(w, gy); orbCtx.stroke(); }

  // Neural Core Orb
  const cx = w / 2, cy = h * 0.42, r = Math.min(w, h) * 0.24;
  const grad = orbCtx.createRadialGradient(cx, cy, 4, cx, cy, r * 1.45);
  grad.addColorStop(0, 'rgba(255, 255, 255, 0.9)');
  grad.addColorStop(0.28, 'rgba(0, 229, 255, 0.72)');
  grad.addColorStop(0.65, 'rgba(139, 92, 246, 0.32)');
  grad.addColorStop(1, 'rgba(0, 0, 0, 0)');
  orbCtx.fillStyle = grad;
  orbCtx.beginPath();
  orbCtx.arc(cx, cy, r * 1.45, 0, Math.PI * 2);
  orbCtx.fill();

  for (let k = 0; k < 3; k++) {
    orbCtx.save();
    orbCtx.translate(cx, cy);
    orbCtx.rotate(t * (0.45 + k * 0.2) * (k % 2 ? -1 : 1) + k);
    orbCtx.strokeStyle = k === 1 ? 'rgba(167, 139, 250, 0.78)' : 'rgba(0, 229, 255, 0.72)';
    orbCtx.lineWidth = 1.3;
    orbCtx.beginPath();
    orbCtx.ellipse(0, 0, r * (0.95 + k * 0.16), r * (0.42 + k * 0.1), 0, 0, Math.PI * 2);
    orbCtx.stroke();
    orbCtx.restore();
  }

  // Flowing layered audio waveforms
  const wy = h * 0.8;
  const waves = [
    { color: 'rgba(0, 229, 255, 0.88)', amp: 15 * orbPulse, freq: 0.032, spd: 3.1 },
    { color: 'rgba(167, 139, 250, 0.75)', amp: 11 * orbPulse, freq: 0.045, spd: -2.4 },
    { color: 'rgba(0, 230, 118, 0.45)', amp: 7 * orbPulse, freq: 0.06, spd: 4.2 }
  ];
  for (const wv of waves) {
    orbCtx.beginPath();
    orbCtx.strokeStyle = wv.color;
    orbCtx.lineWidth = 1.7;
    for (let x = 0; x <= w; x += 4) {
      const env = Math.sin((x / w) * Math.PI);
      const y = wy + Math.sin(x * wv.freq + t * wv.spd) * wv.amp * env;
      if (x === 0) orbCtx.moveTo(x, y); else orbCtx.lineTo(x, y);
    }
    orbCtx.stroke();
  }
  orbPulse += (0.55 - orbPulse) * 0.03;
}

function renderLoop(now) {
  const t = (now || 0) * 0.001;
  drawOrbAndWave(t);

  if (ctx && canvas && canvas.clientWidth > 0) {
    ctx.clearRect(0, 0, canvas.clientWidth, canvas.clientHeight);
    if (!dragging && !(window.VesperGestures && window.VesperGestures.active)) rotY += 0.003;
    if (activeView === 'architect' && archScene) {
      for (const el of archScene.elements) drawBox(el, archScene.exploded, archScene.wireframe);
    } else if (galaxy.nodes.length) {
      const proj = {};
      for (const n of galaxy.nodes) proj[n.id] = project3D(n.pos.x, n.pos.y, n.pos.z);
      ctx.strokeStyle = 'rgba(0,229,255,0.22)';
      for (const e of galaxy.edges) {
        const a = proj[e.source], b = proj[e.target];
        if (a && b) { ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
      }
      for (const n of galaxy.nodes) {
        const p = proj[n.id];
        ctx.beginPath(); ctx.arc(p.x, p.y, 5 * p.s, 0, Math.PI * 2); ctx.fillStyle = '#00e5ff'; ctx.fill();
        ctx.fillStyle = '#a8c6e0'; ctx.font = '11px Inter, sans-serif'; ctx.fillText(n.title, p.x + 8, p.y + 4);
      }
    }
  }
  requestAnimationFrame(renderLoop);
}
requestAnimationFrame(renderLoop);

window.loadPreset3D = function(key) {
  archScene = JSON.parse(JSON.stringify(PRESET_SCENES[key] || PRESET_SCENES.arm));
  setView('architect');
};
window.toggleExplodeLocal = function() {
  if (!archScene) return;
  archScene.exploded = !archScene.exploded;
  if (hudBadge) hudBadge.textContent = `🏛️ ${archScene.title} · Exploded: ${archScene.exploded ? 'ON' : 'OFF'}`;
};
window.toggleWireframeLocal = function() {
  if (!archScene) return;
  archScene.wireframe = !archScene.wireframe;
  if (hudBadge) hudBadge.textContent = `🏛️ ${archScene.title} · Blueprint: ${archScene.wireframe ? 'ON' : 'OFF'}`;
};

window.setView = function(v) {
  activeView = v;
  document.getElementById('viewArchBtn')?.classList.toggle('active', v === 'architect');
  document.getElementById('viewGalBtn')?.classList.toggle('active', v === 'galaxy');
  if (hudBadge) {
    hudBadge.textContent = v === 'architect' && archScene
      ? `🏛️ ${archScene.title} (${archScene.floors}F)`
      : `🌌 3D Second Brain · ${galaxy.nodes.length} notes`;
  }
};

window.exportFile = function(key) {
  if (archScene && archScene[key]) window.open(`/api/exports/${archScene[key]}`, '_blank');
  else alert('Connect a Windows/Termux Hub to download server-generated CAD exports.');
};

window.toggleGestures = async function() {
  if (!window.VesperGestures) return;
  const on = await window.VesperGestures.toggle(document.getElementById('gestureCam'), {
    onRotate: (dx, dy) => { rotY += dx; rotX = Math.max(-1.2, Math.min(1.2, rotX + dy)); },
    onPinchSpread: (d) => { if (archScene) archScene.exploded = d > 0.16; },
    onOpenPalm: () => { if ('speechSynthesis' in window) window.speechSynthesis.cancel(); if (hudBadge) hudBadge.textContent = '🖐️ Gesture: Speech Paused'; },
  });
  document.getElementById('gestureBtn')?.classList.toggle('active', on);
};

// Boot default 3D scene + optional Hub connection
loadPreset3D('arm');
if (location.protocol === 'http:' || location.protocol === 'https:') {
  fetch('/api/architect').then((r) => r.ok ? r.json() : null).then((d) => { if (d) { archScene = d; setView('architect'); } }).catch(() => {});
  fetch('/api/galaxy').then((r) => r.ok ? r.json() : null).then((d) => { if (d) galaxy = d; }).catch(() => {});
  try {
    const wsProto = location.protocol === 'https:' ? 'wss' : 'ws';
    const ws = new WebSocket(`${wsProto}://${location.host}/ws`);
    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data);
      if (msg.type === 'proactive_alert') appendMsg('bot', `🔔 Proactive Alert: ${msg.alert.title} — ${msg.alert.message}`);
    };
  } catch (_) {}
}

function appendMsg(role, text, meta = '') {
  if (!messagesEl) return;
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  div.textContent = text;
  div.innerHTML = div.innerHTML.replace(/\n/g, '<br/>') + (meta ? `<div class="meta">${meta}</div>` : '');
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

window.vesperSpeak = function(text, lang) {
  if (!text) return;
  if (window.VesperNative && typeof window.VesperNative.speak === 'function') {
    window.VesperNative.speak(String(text), String(lang || ''));
    return;
  }
  if (!('speechSynthesis' in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang || 'en-US';
    window.speechSynthesis.speak(u);
  } catch (_) {}
};

function speak(text, lang) {
  window.vesperSpeak(text, lang);
}

window.toggleWakeWord = function() {
  const btn = document.getElementById('wakeChipBtn');
  if (window.VesperNative && typeof window.VesperNative.setWakeWordEnabled === 'function') {
    const next = !window.VesperNative.isWakeWordEnabled();
    window.VesperNative.setWakeWordEnabled(next);
    if (btn) btn.textContent = next ? '🎙️ WAKE: ON' : '🔇 WAKE: OFF';
  } else if (btn) {
    btn.textContent = '🎙️ TAP MIC';
  }
};

window.__vesperVoiceEvent = function(type, payload) {
  const coreLine = document.getElementById('coreStatusLine');
  const wakeBtn = document.getElementById('wakeChipBtn');
  if (type === 'rms') {
    const lvl = parseFloat(payload) || 0;
    orbPulse = Math.max(orbPulse, 0.55 + Math.min(1.6, lvl * 0.16));
    return;
  }
  if (type === 'wake_state' && wakeBtn) {
    const on = payload === 'on';
    wakeBtn.textContent = on ? '🎙️ WAKE: ON' : '🔇 WAKE: OFF';
    wakeBtn.style.borderColor = on ? 'rgba(0,230,118,0.55)' : 'rgba(255,179,0,0.45)';
    wakeBtn.style.color = on ? '#00e676' : '#ffb300';
    return;
  }
  if (type === 'status' && coreLine) {
    coreLine.textContent = payload;
    return;
  }
  if (type === 'partial') {
    orbPulse = 1.35;
    if (coreLine) coreLine.textContent = '🎙️ ' + payload;
    return;
  }
  if (type === 'wake') {
    orbPulse = 1.9;
    switchPane('core');
    if (coreLine) coreLine.textContent = '⚡ VESPER AWAKE — LISTENING...';
    return;
  }
  if (type === 'listening') {
    orbPulse = 1.65;
    if (coreLine) coreLine.textContent = '🎙️ LISTENING... SPEAK NOW';
    return;
  }
  if (type === 'bg_reply' && payload) {
    try {
      const obj = JSON.parse(payload);
      if (obj.user) appendMsg('user', obj.user);
      if (obj.reply) appendMsg('bot', obj.reply, 'ALWAYS-ON ANDROID AGENT');
    } catch (_) {}
    return;
  }
  if (type === 'command' && payload && payload.trim()) {
    orbPulse = 1.7;
    switchPane('core');
    window.sendMessage(payload.trim());
  }
};

window.sendMessage = async function(text) {
  if (!text || !text.trim()) return;
  orbPulse = 1.45;
  appendMsg('user', text);
  if (chatInput) chatInput.value = '';
  const res = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: text }) });
  const data = await res.json();
  if (data.architect_scene) { archScene = data.architect_scene; setView('architect'); }
  if (data.state) {
    if (brainSelect) brainSelect.value = data.state.brain;
    statusDot?.classList.toggle('sleeping', Boolean(data.state.sleep_mode));
  }
  if (data.pending_confirmation) {
    if (safetyText) safetyText.textContent = `⚠️ Confirm: ${data.pending_confirmation.summary}`;
    safetyBanner?.classList.add('show');
  } else {
    safetyBanner?.classList.remove('show');
  }
  appendMsg('bot', data.reply, data.route ? `${data.route.tier.toUpperCase()} · ${data.route.action}` : (data.provider || ''));
  speak(data.reply, data.state?.lang_code);
};

document.getElementById('sendBtn')?.addEventListener('click', () => sendMessage(chatInput.value));
chatInput?.addEventListener('keydown', (e) => { if (e.key === 'Enter') sendMessage(chatInput.value); });
brainSelect?.addEventListener('change', () => {
  if (location.protocol.startsWith('http')) {
    fetch('/api/state', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ brain: brainSelect.value }) }).catch(() => {});
  }
});
document.getElementById('voiceBtn')?.addEventListener('click', () => {
  orbPulse = 1.75;
  if (window.VesperNative && typeof window.VesperNative.startVoiceCommand === 'function') {
    window.VesperNative.startVoiceCommand();
    return;
  }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    appendMsg('bot', 'Browser voice recognition is unavailable here. Use the Android VESPER APK or Chrome desktop.', 'VOICE');
    return;
  }
  const rec = new SR();
  rec.onresult = (e) => sendMessage(e.results[0][0].transcript);
  rec.start();
});

window.updateJointRig = function(key, val) {
  window.vesperJoints[key] = Number(val);
  const lbl = document.getElementById(key + 'Val');
  if (lbl) lbl.textContent = val;
  if (hudBadge) hudBadge.textContent = `Live Rigging · J1:${window.vesperJoints.j1}° J2:${window.vesperJoints.j2}° J3:${window.vesperJoints.j3}°`;
};

window.exportScadWithJoints = async function() {
  if (!location.protocol.startsWith('http')) return alert('Connect your Windows/Termux Hub to export .SCAD files.');
  const res = await fetch('/api/cad/scad', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(window.vesperJoints) });
  const data = await res.json();
  if (data.scad_file) window.open('/api/exports/' + data.scad_file, '_blank');
};

window.runRagInspector = async function() {
  const q = document.getElementById('ragQueryInput')?.value.trim();
  const box = document.getElementById('ragResultsBox');
  if (!q || !box) return;
  if (!location.protocol.startsWith('http')) { box.textContent = 'Connect Hub for server RAG search.'; return; }
  const res = await fetch('/api/rag/search?q=' + encodeURIComponent(q));
  const data = await res.json();
  box.innerHTML = (data.results || []).length
    ? data.results.map(r => `<div><b>${r.file}</b> (L${r.lines}): ${r.snippet.slice(0, 90)}...</div>`).join('')
    : 'No matches yet. Tap Index Docs first.';
};

window.refreshClusterAndPairing = async function() {
  const out = document.getElementById('clusterPairingOut');
  if (!out) return;
  if (!location.protocol.startsWith('http')) { out.textContent = 'Standalone Android mode active. Tap "Set Hub IP" to pair a Windows/Termux hub.'; return; }
  const [cRes, pRes] = await Promise.all([fetch('/api/cluster/nodes'), fetch('/api/pairing')]);
  const cData = await cRes.json();
  const pData = await pRes.json();
  out.textContent = 'LAN Nodes:\n' + (cData.nodes || []).map(n => `- ${n.name} (${n.vram_gb}GB)`).join('\n')
    + '\n\nAndroid Pair URL: ' + (pData.ws_url || pData.url || 'LAN mDNS active');
};

window.runAgenticCoder = function() {
  const lang = document.getElementById('coderLangSelect')?.value || 'python';
  const obj = document.getElementById('coderObjInput')?.value.trim();
  if (!obj) return;
  switchPane('core');
  sendMessage(`build ${lang} project for ${obj}`);
};

window.switchPersonaUI = async function(persona) {
  if (location.protocol.startsWith('http')) await sendMessage('switch persona to ' + persona);
};

window.runLocalQuantum = function(preset) {
  const configs = {
    bell: { probs: [['|00⟩', 50], ['|11⟩', 50]], qasm: 'OPENQASM 2.0;\ninclude "qelib1.inc";\nqreg q[2];\ncreg c[2];\nh q[0];\ncx q[0],q[1];\nmeasure q -> c;' },
    super: { probs: [['|00⟩', 25], ['|01⟩', 25], ['|10⟩', 25], ['|11⟩', 25]], qasm: 'OPENQASM 2.0;\ninclude "qelib1.inc";\nqreg q[2];\ncreg c[2];\nh q[0];\nh q[1];\nmeasure q -> c;' },
    flip: { probs: [['|10⟩', 100]], qasm: 'OPENQASM 2.0;\ninclude "qelib1.inc";\nqreg q[2];\ncreg c[2];\nx q[0];\nmeasure q -> c;' }
  };
  const cfg = configs[preset] || configs.bell;
  const box = document.getElementById('qProbsBox');
  if (box) {
    box.innerHTML = cfg.probs.map(([k, p]) =>
      `<div class="meter"><div class="meter-lbl"><span>${k}</span><span>${p}%</span></div><div class="meter-track"><div class="meter-fill" style="width:${p}%"></div></div></div>`
    ).join('');
  }
  const qasm = document.getElementById('qasmOut');
  if (qasm) qasm.textContent = cfg.qasm;
};
runLocalQuantum('bell');

window.runMeshScamScan = function() {
  const s = document.getElementById('meshScamSender')?.value || 'Unknown';
  const b = document.getElementById('meshScamBody')?.value || '';
  const out = document.getElementById('meshScamOut');
  if (!out) return;
  if (window.VesperNative && window.VesperNative.scanScamOffline) {
    out.textContent = window.VesperNative.scanScamOffline(s, b);
  } else {
    const hit = /(otp|upi pin|cvv|kyc|account suspended|bit\.ly|tinyurl\.com)/i.test(b);
    out.textContent = hit ? '⚠️ HIGH_RISK: Do not click links or share OTP/PIN.' : '✅ SAFE: No high-risk scam indicators found.';
  }
};

window.nativeDeviceAction = function(act) {
  if (window.VesperNative && window.VesperNative.deviceAction) {
    const msg = window.VesperNative.deviceAction(act);
    appendMsg('bot', msg, 'ANDROID NATIVE');
  } else {
    appendMsg('bot', `Native Android action (${act}) runs when installed via the VESPER APK.`, 'ANDROID');
  }
};

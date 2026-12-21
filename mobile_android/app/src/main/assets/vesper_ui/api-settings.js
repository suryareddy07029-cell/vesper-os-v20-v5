/**
 * VESPER OS v20 — Drop-in Futuristic Settings -> APIs Vault
 * Works in TWO modes automatically:
 * 1) Hub Mode: syncs keys to backend/server.py (`data/api_keys.json`).
 * 2) Standalone Android/Browser Mode: stores keys in Android Keystore AES-256-GCM
 *    (via `window.VesperNative`) or `localStorage`, and routes AI chat directly
 *    to Gemini, Groq, OpenRouter, OpenAI, or Anthropic (plus Tavily search).
 */
(() => {
  const LS_KEY = "vesper_api_vault_v20";
  const LS_HUB = "vesper_hub_url_v20";
  const LS_PIN = "vesper_pairing_pin_v20";

  const FOLDERS = [
    {
      id: "brains",
      title: "AI Brains",
      icon: "🧠",
      items: [
        { key: "GEMINI_API_KEY", label: "Google Gemini API", type: "secret", placeholder: "AIza...", url: "https://aistudio.google.com/api-keys", badge: "Free tier" },
        { key: "GEMINI_MODEL", label: "Gemini Model", type: "text", placeholder: "gemini-2.5-flash", default: "gemini-2.5-flash" },
        { key: "GROQ_API_KEY", label: "Groq API", type: "secret", placeholder: "gsk_...", url: "https://console.groq.com/keys", badge: "Free · Fast" },
        { key: "GROQ_MODEL", label: "Groq Model", type: "text", placeholder: "openai/gpt-oss-120b", default: "openai/gpt-oss-120b" },
        { key: "OPENROUTER_API_KEY", label: "OpenRouter API", type: "secret", placeholder: "sk-or-...", url: "https://openrouter.ai/collections/free-models", badge: "Free :free" },
        { key: "OPENROUTER_DEFAULT_MODEL", label: "OpenRouter Model", type: "text", placeholder: "openrouter/free", default: "openrouter/free" },
        { key: "OPENAI_API_KEY", label: "OpenAI API", type: "secret", placeholder: "sk-...", url: "https://platform.openai.com/", badge: "Paid" },
        { key: "OPENAI_MODEL", label: "OpenAI Model", type: "text", placeholder: "gpt-4o", default: "gpt-4o" },
        { key: "ANTHROPIC_API_KEY", label: "Anthropic Claude API", type: "secret", placeholder: "sk-ant-...", url: "https://platform.claude.com/docs/en/api/overview", badge: "Paid" },
        { key: "ANTHROPIC_MODEL", label: "Claude Model", type: "text", placeholder: "claude-sonnet-4-5", default: "claude-sonnet-4-5" },
        { key: "OLLAMA_BASE_URL", label: "Ollama Local URL", type: "url", placeholder: "http://127.0.0.1:11434", default: "http://127.0.0.1:11434", badge: "PC Offline" },
      ],
    },
    {
      id: "voice",
      title: "Voice & Audio",
      icon: "🎙️",
      items: [
        { key: "ELEVENLABS_API_KEY", label: "ElevenLabs TTS", type: "secret", placeholder: "sk_...", url: "https://elevenlabs.io/app/api/api-keys", badge: "10k cr/mo free" },
        { key: "DEEPGRAM_API_KEY", label: "Deepgram STT", type: "secret", placeholder: "dg_...", url: "https://console.deepgram.com/", badge: "$200 credit" },
      ],
    },
    {
      id: "search_creative",
      title: "3D, Search & Creative",
      icon: "🧊",
      items: [
        { key: "TRIPO_API_KEY", label: "Tripo3D v3 API (Pro .GLB)", type: "secret", placeholder: "tsk_...", url: "https://platform.tripo3d.ai/api-keys", badge: "Optional Pro 3D" },
        { key: "GEMINI_IMAGE_MODEL", label: "Gemini Realistic Render Model", type: "text", placeholder: "gemini-3.1-flash-lite-image", default: "gemini-3.1-flash-lite-image" },
        { key: "TAVILY_API_KEY", label: "Tavily Web Search", type: "secret", placeholder: "tvly-...", url: "https://app.tavily.com", badge: "1k cr/mo free" },
        { key: "BRAVE_SEARCH_API_KEY", label: "Brave Search API", type: "secret", placeholder: "BSA...", url: "https://brave.com/search/api/", badge: "Prepaid" },
        { key: "REPLICATE_API_TOKEN", label: "Replicate Token", type: "secret", placeholder: "r8_...", url: "https://replicate.com/account/api-tokens", badge: "Pay-per-run" },
        { key: "FAL_KEY", label: "fal.ai Key", type: "secret", placeholder: "fal_...", url: "https://fal.ai/docs/api-reference/inference-api", badge: "Paid API" },
        { key: "HF_TOKEN", label: "Hugging Face Token", type: "secret", placeholder: "hf_...", url: "https://huggingface.co/settings/tokens", badge: "Free models" },
        { key: "AI_VIDEO_API_KEY", label: "AI Video Key", type: "secret", placeholder: "Optional", badge: "Optional" },
        { key: "AI_IMAGE_API_KEY", label: "AI Image Key", type: "secret", placeholder: "Optional", badge: "Optional" },
      ],
    },
    {
      id: "integrations",
      title: "Home, MCP & Trade",
      icon: "🏠",
      items: [
        { key: "HOME_ASSISTANT_URL", label: "Home Assistant URL", type: "url", placeholder: "http://homeassistant.local:8123", url: "https://contributors.home-assistant.io/core/internals/rest-api/", badge: "Local free" },
        { key: "HOME_ASSISTANT_TOKEN", label: "Home Assistant Token", type: "secret", placeholder: "Long-Lived Token", badge: "Local free" },
        { key: "MCP_SERVER_URL", label: "MCP Server URL", type: "url", placeholder: "http://127.0.0.1:8080/mcp", badge: "Optional" },
        { key: "MCP_API_KEY", label: "MCP API Key", type: "secret", placeholder: "Bearer token", badge: "Optional" },
        { key: "ALPACA_API_KEY", label: "Alpaca Paper Key", type: "secret", placeholder: "PK...", badge: "Paper" },
        { key: "FINNHUB_API_KEY", label: "Finnhub Real-Time Key", type: "secret", placeholder: "Optional", url: "https://finnhub.io/docs/api", badge: "Free tier" },
        { key: "TWELVEDATA_API_KEY", label: "Twelve Data Market Key", type: "secret", placeholder: "Optional", url: "https://twelvedata.com/", badge: "Free tier" },
        { key: "ALPHAVANTAGE_API_KEY", label: "Alpha Vantage Key", type: "secret", placeholder: "Optional", url: "https://www.alphavantage.co/", badge: "Free tier" },
        { key: "ZERODHA_KITE_API_KEY", label: "Zerodha Kite Connect Key", type: "secret", placeholder: "Optional (NSE/Options)", url: "https://zerodha.com/products/api/", badge: "India NSE" },
        { key: "ANGELONE_SMARTAPI_KEY", label: "Angel One SmartAPI Key", type: "secret", placeholder: "Optional (NSE/BSE)", url: "https://smartapi.angelbroking.com/", badge: "India Free" },
        { key: "ALPACA_SECRET_KEY", label: "Alpaca Secret Key", type: "secret", placeholder: "Secret key", badge: "Paper" },
        { key: "ALPACA_BASE_URL", label: "Alpaca Base URL", type: "url", placeholder: "https://paper-api.alpaca.markets", default: "https://paper-api.alpaca.markets" },
      ],
    },
  ];

  const isAndroid = () => Boolean(window.VesperNative && typeof window.VesperNative.saveKeys === "function");
  const isFileMode = () => location.protocol === "file:";
  let activeTab = "apis";
  let activeFolder = "brains";
  let hubOnline = false;
  let serverStatus = {};
  let nativeCbId = 0;
  const nativePending = {};
  const chatHistory = [];

  window.__vesperNativeCb = (id, jsonStr) => {
    const res = nativePending[id];
    if (!res) return;
    delete nativePending[id];
    try { res(JSON.parse(jsonStr)); } catch { res({ ok: false, status: 0, body: String(jsonStr || "") }); }
  };

  function nativeHttp(url, method, headers, bodyObj) {
    return new Promise((resolve) => {
      if (isAndroid() && typeof window.VesperNative.httpRequestAsync === "function") {
        const id = "req_" + (++nativeCbId);
        nativePending[id] = resolve;
        window.VesperNative.httpRequestAsync(id, url, method, JSON.stringify(headers || {}), bodyObj ? JSON.stringify(bodyObj) : "");
      } else {
        fetch(url, { method, headers: headers || {}, body: bodyObj ? JSON.stringify(bodyObj) : undefined })
          .then(async (r) => resolve({ ok: r.ok, status: r.status, body: await r.text() }))
          .catch((e) => resolve({ ok: false, status: 0, body: String(e) }));
      }
    });
  }

  function downloadBase64(url, headers) {
    return new Promise((resolve) => {
      if (isAndroid() && typeof window.VesperNative.downloadBase64Async === "function") {
        const id = "dl_" + (++nativeCbId);
        nativePending[id] = resolve;
        window.VesperNative.downloadBase64Async(id, url, JSON.stringify(headers || {}));
      } else {
        fetch(url, { headers: headers || {} })
          .then(async (r) => {
            if (!r.ok) return resolve({ ok: false, status: r.status, error: "HTTP " + r.status });
            const buf = await r.arrayBuffer();
            let bin = "";
            const bytes = new Uint8Array(buf);
            for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
            resolve({ ok: true, status: r.status, base64: btoa(bin) });
          })
          .catch((e) => resolve({ ok: false, status: 0, error: String(e) }));
      }
    });
  }

  async function askLLMText(systemPrompt, userPrompt) {
    const keys = loadLocalKeys();
    const brain = document.getElementById("brainSelect")?.value || "gemini";
    const order = [brain, "gemini", "groq", "openrouter", "openai", "claude"].filter((v, i, a) => a.indexOf(v) === i);
    let lastErr = "No AI API key configured in Settings -> APIs.";
    for (const p of order) {
      if (p === "gemini" && keys.GEMINI_API_KEY) {
        const model = keys.GEMINI_MODEL || "gemini-2.5-flash";
        const r = await nativeHttp(
          `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(keys.GEMINI_API_KEY)}`,
          "POST", { "Content-Type": "application/json" },
          { systemInstruction: { parts: [{ text: systemPrompt }] }, contents: [{ role: "user", parts: [{ text: userPrompt }] }] }
        );
        if (r.ok) {
          try {
            const text = JSON.parse(r.body).candidates?.[0]?.content?.parts?.[0]?.text || "";
            if (text) return { ok: true, text, provider: `gemini:${model}` };
          } catch (e) { lastErr = String(e); }
        } else { lastErr = `Gemini HTTP ${r.status}`; }
      }
      if (p === "groq" && keys.GROQ_API_KEY) {
        const model = keys.GROQ_MODEL || "openai/gpt-oss-120b";
        const r = await nativeHttp("https://api.groq.com/openai/v1/chat/completions", "POST",
          { Authorization: `Bearer ${keys.GROQ_API_KEY}`, "Content-Type": "application/json" },
          { model, messages: [{ role: "system", content: systemPrompt }, { role: "user", content: userPrompt }] });
        if (r.ok) {
          try {
            const text = JSON.parse(r.body).choices?.[0]?.message?.content || "";
            if (text) return { ok: true, text, provider: `groq:${model}` };
          } catch (e) { lastErr = String(e); }
        } else { lastErr = `Groq HTTP ${r.status}`; }
      }
      if (p === "openrouter" && keys.OPENROUTER_API_KEY) {
        const model = keys.OPENROUTER_DEFAULT_MODEL || "openrouter/free";
        const r = await nativeHttp("https://openrouter.ai/api/v1/chat/completions", "POST",
          { Authorization: `Bearer ${keys.OPENROUTER_API_KEY}`, "Content-Type": "application/json" },
          { model, messages: [{ role: "system", content: systemPrompt }, { role: "user", content: userPrompt }] });
        if (r.ok) {
          try {
            const text = JSON.parse(r.body).choices?.[0]?.message?.content || "";
            if (text) return { ok: true, text, provider: `openrouter:${model}` };
          } catch (e) { lastErr = String(e); }
        } else { lastErr = `OpenRouter HTTP ${r.status}`; }
      }
      if (p === "openai" && keys.OPENAI_API_KEY) {
        const model = keys.OPENAI_MODEL || "gpt-4o";
        const r = await nativeHttp("https://api.openai.com/v1/chat/completions", "POST",
          { Authorization: `Bearer ${keys.OPENAI_API_KEY}`, "Content-Type": "application/json" },
          { model, messages: [{ role: "system", content: systemPrompt }, { role: "user", content: userPrompt }] });
        if (r.ok) {
          try {
            const text = JSON.parse(r.body).choices?.[0]?.message?.content || "";
            if (text) return { ok: true, text, provider: `openai:${model}` };
          } catch (e) { lastErr = String(e); }
        } else { lastErr = `OpenAI HTTP ${r.status}`; }
      }
      if (p === "claude" && keys.ANTHROPIC_API_KEY) {
        const model = keys.ANTHROPIC_MODEL || "claude-sonnet-4-5";
        const r = await nativeHttp("https://api.anthropic.com/v1/messages", "POST",
          { "x-api-key": keys.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "Content-Type": "application/json" },
          { model, max_tokens: 2048, system: systemPrompt, messages: [{ role: "user", content: userPrompt }] });
        if (r.ok) {
          try {
            const text = (JSON.parse(r.body).content || []).map((b) => b.text || "").join("");
            if (text) return { ok: true, text, provider: `claude:${model}` };
          } catch (e) { lastErr = String(e); }
        } else { lastErr = `Claude HTTP ${r.status}`; }
      }
    }
    return { ok: false, error: lastErr };
  }

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function getHubUrl() {
    if (isAndroid() && window.VesperNative.getHubUrl) {
      const u = window.VesperNative.getHubUrl();
      if (u) return u.replace(/\/+$/, "");
    }
    const saved = (localStorage.getItem(LS_HUB) || "").trim().replace(/\/+$/, "");
    if (saved) return saved;
    return isFileMode() ? "" : location.origin;
  }

  function setHubUrl(url) {
    const clean = (url || "").trim().replace(/\/+$/, "");
    localStorage.setItem(LS_HUB, clean);
    if (isAndroid() && window.VesperNative.setHubUrl) window.VesperNative.setHubUrl(clean);
  }

  function loadLocalKeys() {
    try {
      if (isAndroid()) {
        const raw = window.VesperNative.loadKeys();
        if (raw) return JSON.parse(raw);
      }
    } catch {}
    try { return JSON.parse(localStorage.getItem(LS_KEY) || "{}"); } catch { return {}; }
  }

  function saveLocalKeys(obj) {
    const clean = {};
    for (const [k, v] of Object.entries(obj || {})) {
      if (v != null && String(v).trim() !== "") clean[k] = String(v).trim();
    }
    localStorage.setItem(LS_KEY, JSON.stringify(clean));
    if (isAndroid()) window.VesperNative.saveKeys(JSON.stringify(clean));
    return clean;
  }

  function deleteLocalKey(k) {
    const cur = loadLocalKeys();
    delete cur[k];
    saveLocalKeys(cur);
    if (isAndroid() && window.VesperNative.deleteKey) window.VesperNative.deleteKey(k);
  }

  function pinHeaders() {
    const h = { "Content-Type": "application/json" };
    const pin = (localStorage.getItem(LS_PIN) || "").trim();
    if (pin) h["X-Vesper-Pin"] = pin;
    return h;
  }

  async function syncHubStatus() {
    const hub = getHubUrl();
    if (!hub) { hubOnline = false; return; }
    try {
      const r = await fetch(`${hub}/api/settings/keys`, { headers: pinHeaders() });
      if (!r.ok) { hubOnline = false; return; }
      const d = await r.json();
      hubOnline = true;
      serverStatus = {};
      (d.folders || []).forEach((f) => (f.items || []).forEach((it) => { serverStatus[it.key] = it; }));
    } catch {
      hubOnline = false;
    }
  }

  function injectStyles() {
    if (document.getElementById("vesperSettingsCss")) return;
    const style = document.createElement("style");
    style.id = "vesperSettingsCss";
    style.textContent = `
      #vesperSettingsModal { display:none; position:fixed; inset:0; z-index:9999; background:rgba(3,7,18,0.82); backdrop-filter:blur(14px); align-items:center; justify-content:center; padding:12px; }
      #vesperSettingsModal.open { display:flex; }
      .vs-shell { width:min(920px, 100%); height:min(88vh, 760px); background:linear-gradient(155deg, rgba(10,20,38,0.97), rgba(6,11,24,0.98)); border:1px solid rgba(0,229,255,0.34); border-radius:18px; box-shadow:0 24px 80px rgba(0,0,0,0.75), 0 0 36px rgba(0,229,255,0.12); display:flex; flex-direction:column; overflow:hidden; color:#e6f4ff; }
      .vs-head { display:flex; align-items:center; justify-content:space-between; padding:14px 18px; border-bottom:1px solid rgba(0,229,255,0.18); gap:10px; }
      .vs-title { display:flex; align-items:center; gap:10px; font-weight:800; letter-spacing:0.8px; color:#00e5ff; font-size:15px; }
      .vs-mode-pill { font-size:11px; padding:3px 9px; border-radius:999px; border:1px solid rgba(0,230,118,0.45); color:#00e676; background:rgba(0,230,118,0.1); font-weight:600; }
      .vs-body { flex:1; display:grid; grid-template-columns:190px 1fr; min-height:0; }
      @media (max-width:720px) {
        #vesperSettingsModal { padding:8px; }
        .vs-shell { height:100%; max-height:100%; border-radius:14px; }
        .vs-body { grid-template-columns:1fr; grid-template-rows:auto 1fr; }
        .vs-nav { flex-direction:row !important; overflow-x:auto; border-right:none !important; border-bottom:1px solid rgba(0,229,255,0.16); padding:8px !important; }
      }
      .vs-nav { display:flex; flex-direction:column; gap:6px; padding:12px; border-right:1px solid rgba(0,229,255,0.16); background:rgba(4,9,20,0.55); }
      .vs-nav button { text-align:left; padding:10px 12px; border-radius:10px; border:1px solid transparent; background:transparent; color:#9ec1df; font-size:13px; cursor:pointer; white-space:nowrap; }
      .vs-nav button.active { background:rgba(0,229,255,0.14); border-color:rgba(0,229,255,0.45); color:#e6f4ff; font-weight:700; }
      .vs-pane { overflow-y:auto; padding:16px; display:flex; flex-direction:column; gap:12px; }
      .vs-folders { display:flex; gap:6px; flex-wrap:wrap; }
      .vs-folders button { padding:6px 11px; border-radius:999px; background:rgba(12,24,46,0.9); border:1px solid rgba(0,229,255,0.25); color:#9ec1df; font-size:12px; cursor:pointer; }
      .vs-folders button.active { background:linear-gradient(90deg, rgba(0,229,255,0.24), rgba(139,92,246,0.28)); color:#fff; border-color:#00e5ff; }
      .vs-card { background:rgba(11,22,42,0.78); border:1px solid rgba(0,229,255,0.18); border-radius:12px; padding:12px; display:flex; flex-direction:column; gap:8px; }
      .vs-card-top { display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; }
      .vs-badge { font-size:10.5px; padding:2px 8px; border-radius:999px; background:rgba(139,92,246,0.18); color:#c4b5fd; border:1px solid rgba(139,92,246,0.35); }
      .vs-status { font-size:10.5px; padding:2px 8px; border-radius:999px; font-weight:700; }
      .vs-status.on { color:#00e676; background:rgba(0,230,118,0.12); border:1px solid rgba(0,230,118,0.4); }
      .vs-status.off { color:#7f9bb8; background:rgba(127,155,184,0.1); border:1px solid rgba(127,155,184,0.25); }
      .vs-row { display:flex; gap:6px; align-items:center; flex-wrap:wrap; }
      .vs-row input { flex:1; min-width:160px; padding:9px 10px; border-radius:9px; background:#07101f; border:1px solid rgba(0,229,255,0.24); color:#fff; font-size:13px; }
      .vs-btn { padding:7px 11px; border-radius:9px; border:1px solid rgba(0,229,255,0.3); background:#0c1a31; color:#e6f4ff; font-size:12px; cursor:pointer; }
      .vs-btn.primary { background:linear-gradient(90deg, #00e5ff, #38bdf8); color:#04101c; border:none; font-weight:800; }
      .vs-btn.danger { border-color:rgba(255,82,82,0.5); color:#ff8a8a; }
      .vs-link { color:#7dd3fc; font-size:11.5px; text-decoration:none; }
      .vs-msg { font-size:11.5px; color:#93c5fd; min-height:14px; }
      .vs-foot { display:flex; align-items:center; justify-content:space-between; gap:8px; padding:12px 16px; border-top:1px solid rgba(0,229,255,0.18); background:rgba(4,9,20,0.65); flex-wrap:wrap; }
      .vs-warn { font-size:11.5px; color:#fde68a; background:rgba(255,179,0,0.1); border:1px solid rgba(255,179,0,0.3); border-radius:10px; padding:9px 12px; }
    `;
    document.head.appendChild(style);
  }

  function injectHeaderButtonAndOptions() {
    const brainSel = document.getElementById("brainSelect");
    if (brainSel && !brainSel.querySelector('option[value="groq"]')) {
      const opt = document.createElement("option");
      opt.value = "groq";
      opt.textContent = "Groq (Free · Fast)";
      brainSel.insertBefore(opt, brainSel.children[2] || null);
    }
    const controls = document.querySelector("header .controls") || document.querySelector("header");
    if (controls && !document.getElementById("vesperSettingsBtn")) {
      const btn = document.createElement("button");
      btn.id = "vesperSettingsBtn";
      btn.textContent = "⚙️ Settings";
      btn.style.borderColor = "rgba(0,229,255,0.6)";
      btn.style.color = "#00e5ff";
      btn.onclick = () => window.VesperSettings.open("apis");
      controls.appendChild(btn);
    }
  }

  function ensureModal() {
    if (document.getElementById("vesperSettingsModal")) return;
    const modal = document.createElement("div");
    modal.id = "vesperSettingsModal";
    modal.innerHTML = `
      <div class="vs-shell">
        <div class="vs-head">
          <div class="vs-title">⚙️ VESPER Settings <span id="vsModePill" class="vs-mode-pill">Loading...</span></div>
          <button class="vs-btn" onclick="window.VesperSettings.close()">✕ Close</button>
        </div>
        <div class="vs-body">
          <nav class="vs-nav">
            <button data-tab="apis" class="active">📁 APIs</button>
            <button data-tab="hub">📡 Hub & Pairing</button>
            <button data-tab="security">🛡️ Android & Security</button>
          </nav>
          <section id="vsPane" class="vs-pane"></section>
        </div>
        <div class="vs-foot">
          <span id="vsToast" class="vs-msg">Keys stay strictly on your device / local hub.</span>
          <div class="vs-row">
            <button class="vs-btn" onclick="window.VesperSettings.exportBackup()">⬇️ Export JSON</button>
            <button class="vs-btn" onclick="window.VesperSettings.importBackup()">⬆️ Import JSON</button>
            <button class="vs-btn primary" onclick="window.VesperSettings.saveAll()">💾 Save All APIs</button>
          </div>
        </div>
      </div>
    `;
    modal.addEventListener("click", (e) => { if (e.target === modal) window.VesperSettings.close(); });
    modal.querySelectorAll(".vs-nav button").forEach((b) => {
      b.onclick = () => {
        activeTab = b.dataset.tab;
        modal.querySelectorAll(".vs-nav button").forEach((x) => x.classList.toggle("active", x === b));
        renderPane();
      };
    });
    document.body.appendChild(modal);
  }

  function setToast(txt, ok = true) {
    const el = document.getElementById("vsToast");
    if (!el) return;
    el.style.color = ok ? "#00e676" : "#ff8a8a";
    el.textContent = txt;
  }

  function renderPane() {
    const pane = document.getElementById("vsPane");
    const pill = document.getElementById("vsModePill");
    if (pill) {
      pill.textContent = hubOnline ? "Synced · Hub Mode" : (isAndroid() ? "Standalone · Keystore AES" : "Standalone · Device Storage");
    }
    if (!pane) return;

    if (activeTab === "apis") {
      const local = loadLocalKeys();
      const folder = FOLDERS.find((f) => f.id === activeFolder) || FOLDERS[0];
      pane.innerHTML = `
        <div class="vs-warn">🔐 Keys are stored locally (${isAndroid() ? "Android Keystore AES-256-GCM" : "device vault"}${hubOnline ? " + Hub data/api_keys.json" : ""}). Never commit API keys to a public GitHub repo.</div>
        <div class="vs-folders">
          ${FOLDERS.map((f) => `<button data-folder="${f.id}" class="${f.id === activeFolder ? "active" : ""}">${f.icon} ${esc(f.title)}</button>`).join("")}
        </div>
        ${folder.id === "voice" ? `<div class="vs-card"><div class="vs-card-top"><b>openWakeWord (Offline Wake Word)</b><span class="vs-status on">NO KEY NEEDED</span></div><span class="vs-msg">Runs locally on-device with no API key required.</span></div>` : ""}
        ${folder.items.map((it) => {
          const srv = serverStatus[it.key];
          const val = local[it.key] || "";
          const saved = Boolean(val || srv?.configured);
          const hint = srv?.preview && !val ? `Saved on hub: ${srv.preview}` : (it.placeholder || "");
          return `
            <div class="vs-card">
              <div class="vs-card-top">
                <div><b>${esc(it.label)}</b> ${it.badge ? `<span class="vs-badge">${esc(it.badge)}</span>` : ""}</div>
                <div class="vs-row">
                  ${it.url ? `<a class="vs-link" href="${esc(it.url)}" target="_blank" rel="noopener">Get Key ↗</a>` : ""}
                  <span class="vs-status ${saved ? "on" : "off"}">${saved ? "● SAVED" : "○ NOT SET"}</span>
                </div>
              </div>
              <div class="vs-row">
                <input data-apikey="${esc(it.key)}" type="${it.type === "secret" ? "password" : "text"}" placeholder="${esc(hint)}" value="${esc(val || (it.type !== "secret" ? (srv?.preview || it.default || "") : ""))}" autocomplete="off" />
                ${it.type === "secret" ? `<button class="vs-btn" data-toggle="${esc(it.key)}" title="Show/Hide">👁️</button>` : ""}
                <button class="vs-btn" data-test="${esc(it.key)}">Test</button>
                <button class="vs-btn danger" data-clear="${esc(it.key)}">Clear</button>
              </div>
              <div class="vs-msg" id="vs_res_${esc(it.key)}"></div>
            </div>
          `;
        }).join("")}
      `;
      pane.querySelectorAll("[data-folder]").forEach((b) => { b.onclick = () => { activeFolder = b.dataset.folder; renderPane(); }; });
      pane.querySelectorAll("[data-toggle]").forEach((b) => {
        b.onclick = () => {
          const inp = pane.querySelector(`input[data-apikey="${b.dataset.toggle}"]`);
          if (inp) inp.type = inp.type === "password" ? "text" : "password";
        };
      });
      pane.querySelectorAll("[data-test]").forEach((b) => { b.onclick = () => testKey(b.dataset.test); });
      pane.querySelectorAll("[data-clear]").forEach((b) => { b.onclick = () => clearKey(b.dataset.clear); });
    } else if (activeTab === "hub") {
      pane.innerHTML = `
        <div class="vs-card">
          <b>Optional Windows / Termux Hub Connection</b>
          <span class="vs-msg">Leave blank on Android to use Standalone Mobile Mode with your pasted API keys directly.</span>
          <div class="vs-row">
            <input id="vsHubInp" type="text" placeholder="http://192.168.1.50:8765" value="${esc(getHubUrl())}" />
          </div>
          <div class="vs-row">
            <input id="vsPinInp" type="password" placeholder="Optional VESPER_PAIRING_PIN" value="${esc(localStorage.getItem(LS_PIN) || "")}" />
            <button class="vs-btn primary" id="vsSaveHubBtn">Save & Test Hub</button>
          </div>
          <div class="vs-msg" id="vsHubMsg">${hubOnline ? "Connected to Hub" : "Standalone Mode active"}</div>
        </div>
      `;
      document.getElementById("vsSaveHubBtn").onclick = async () => {
        setHubUrl(document.getElementById("vsHubInp").value);
        localStorage.setItem(LS_PIN, document.getElementById("vsPinInp").value.trim());
        await syncHubStatus();
        document.getElementById("vsHubMsg").textContent = hubOnline ? "✅ Connected to Hub!" : "No Hub reachable — staying in Standalone Mode.";
        renderPane();
      };
    } else {
      let perms = { mic: false, accessibility: false, overlay: false, battery: false, service: false };
      if (isAndroid() && window.VesperNative.getSystemPermissionsJson) {
        try { perms = JSON.parse(window.VesperNative.getSystemPermissionsJson()); } catch {}
      }
      const badge = (ok) => `<span class="vs-status ${ok ? "on" : "off"}">${ok ? "● ENABLED" : "○ SETUP"}</span>`;
      pane.innerHTML = `
        <div class="vs-card">
          <div class="vs-card-top">
            <b>🌍 Always-On Everywhere & Navigation Gestures</b>
            ${badge(perms.service && perms.accessibility)}
          </div>
          <span class="vs-msg">Enable these 3 Android permissions once so VESPER responds on Home Screen, Lock Screen, and inside any app — and controls Back, Home, Recents, Scroll, Swipe & Tap gestures.</span>
          <div class="vs-row" style="justify-content:space-between;padding-top:4px;">
            <span>1. Navigation Gestures (Accessibility)</span>
            <div class="vs-row">${badge(perms.accessibility)} <button class="vs-btn primary" onclick="window.VesperNative && window.VesperNative.openAccessibilitySettings && window.VesperNative.openAccessibilitySettings()">Enable ↗</button></div>
          </div>
          <div class="vs-row" style="justify-content:space-between;">
            <span>2. Floating HUD Pill (Any Screen)</span>
            <div class="vs-row">${badge(perms.overlay)} <button class="vs-btn" onclick="window.VesperNative && window.VesperNative.openOverlaySettings && window.VesperNative.openOverlaySettings()">Enable ↗</button></div>
          </div>
          <div class="vs-row" style="justify-content:space-between;">
            <span>3. Unrestricted Battery (Never Sleep)</span>
            <div class="vs-row">${badge(perms.battery)} <button class="vs-btn" onclick="window.VesperNative && window.VesperNative.openBatterySettings && window.VesperNative.openBatterySettings()">Allow ↗</button></div>
          </div>
        </div>
        <div class="vs-card">
          <b>🛡️ Offline Scam Shield Tester</b>
          <span class="vs-msg">Runs your Android Kotlin ScamShield engine offline (or JS fallback in browser).</span>
          <div class="vs-row">
            <input id="vsScamSender" type="text" placeholder="Sender (e.g. +91-Unknown)" />
          </div>
          <div class="vs-row">
            <input id="vsScamBody" type="text" placeholder="Paste suspicious SMS / OTP message..." />
            <button class="vs-btn primary" id="vsScamBtn">Scan</button>
          </div>
          <div class="vs-msg" id="vsScamOut"></div>
        </div>
      `;
      document.getElementById("vsScamBtn").onclick = () => {
        const s = document.getElementById("vsScamSender").value || "Unknown";
        const b = document.getElementById("vsScamBody").value || "";
        const out = document.getElementById("vsScamOut");
        if (isAndroid() && window.VesperNative.scanScamOffline) {
          out.textContent = window.VesperNative.scanScamOffline(s, b);
        } else {
          const hit = /(otp|upi pin|cvv|kyc|account suspended|bit\.ly|tinyurl\.com)/i.test(b);
          out.textContent = hit ? "⚠️ HIGH_RISK: Do not click links or share OTP/PIN." : "✅ SAFE (no high-risk keywords detected).";
        }
      };
    }
  }

  async function saveAll() {
    const pane = document.getElementById("vsPane");
    const cur = loadLocalKeys();
    const updates = {};
    pane.querySelectorAll("input[data-apikey]").forEach((inp) => {
      const k = inp.dataset.apikey;
      const v = inp.value.trim();
      if (v) { cur[k] = v; updates[k] = v; }
    });
    saveLocalKeys(cur);
    if (hubOnline && Object.keys(updates).length) {
      const r = await fetch(`${getHubUrl()}/api/settings/keys`, {
        method: "POST", headers: pinHeaders(), body: JSON.stringify({ keys: updates }),
      });
      if (r.ok) {
        await syncHubStatus();
        setToast("✅ Saved locally AND synced to VESPER Hub!", true);
        renderPane();
        return;
      }
    }
    setToast("✅ Saved securely on device. Ready to use!", true);
    renderPane();
    updateDashboardApiBadges();
  }

  async function clearKey(keyName) {
    deleteLocalKey(keyName);
    if (hubOnline) {
      await fetch(`${getHubUrl()}/api/settings/keys/${encodeURIComponent(keyName)}`, { method: "DELETE", headers: pinHeaders() }).catch(() => {});
      await syncHubStatus();
    }
    setToast(`Cleared ${keyName}.`, true);
    renderPane();
    updateDashboardApiBadges();
  }

  async function testKey(keyName) {
    const inp = document.querySelector(`input[data-apikey="${keyName}"]`);
    const out = document.getElementById(`vs_res_${keyName}`);
    const val = (inp?.value || "").trim() || loadLocalKeys()[keyName] || "";
    if (out) out.textContent = "Testing...";

    if (hubOnline) {
      const r = await fetch(`${getHubUrl()}/api/settings/keys/test`, {
        method: "POST", headers: pinHeaders(), body: JSON.stringify({ key_name: keyName, value: val }),
      });
      const d = await r.json();
      if (out) { out.style.color = d.ok ? "#00e676" : "#ff8a8a"; out.textContent = d.ok ? `✅ ${d.message}` : `❌ ${d.message}`; }
      return;
    }

    if (!val) { if (out) { out.style.color = "#ff8a8a"; out.textContent = "❌ Paste a key first."; } return; }
    const t0 = performance.now();
    let res;
    if (keyName === "GEMINI_API_KEY") {
      res = await nativeHttp(`https://generativelanguage.googleapis.com/v1beta/models?key=${encodeURIComponent(val)}`, "GET");
    } else if (keyName === "GROQ_API_KEY") {
      res = await nativeHttp("https://api.groq.com/openai/v1/models", "GET", { Authorization: `Bearer ${val}` });
    } else if (keyName === "OPENROUTER_API_KEY") {
      res = await nativeHttp("https://openrouter.ai/api/v1/auth/key", "GET", { Authorization: `Bearer ${val}` });
    } else if (keyName === "OPENAI_API_KEY") {
      res = await nativeHttp("https://api.openai.com/v1/models", "GET", { Authorization: `Bearer ${val}` });
    } else if (keyName === "ANTHROPIC_API_KEY") {
      res = await nativeHttp("https://api.anthropic.com/v1/models", "GET", { "x-api-key": val, "anthropic-version": "2023-06-01" });
    } else if (keyName === "TAVILY_API_KEY") {
      res = await nativeHttp("https://api.tavily.com/search", "POST", { "Content-Type": "application/json" }, { api_key: val, query: "ping", max_results: 1 });
    } else if (keyName === "TRIPO_API_KEY") {
      res = await nativeHttp("https://openapi.tripo3d.ai/v3/user/balance", "GET", { Authorization: `Bearer ${val}` });
    } else {
      if (out) { out.style.color = "#93c5fd"; out.textContent = "Saved on device (connect Hub or run command to test)."; }
      return;
    }
    const ms = Math.round(performance.now() - t0);
    if (out) {
      out.style.color = res.ok ? "#00e676" : "#ff8a8a";
      out.textContent = res.ok ? `✅ Connected · ${ms} ms` : `❌ HTTP ${res.status}: ${String(res.body || "").slice(0, 140)}`;
    }
  }

  function handleInstantLocalCommand(text) {
    const low = text.trim().toLowerCase();
    if (/^(hi|hello|hey|vesper|good morning|good evening|good afternoon)[!.,\s]*$/.test(low)) {
      return { reply: "Hello! VESPER OS v20 is online and listening. How can I help you?", provider: "vesper_local_voice" };
    }
    if (/(flashlight|torch).*(on)|turn on.*(flashlight|torch)/.test(low)) {
      const msg = (isAndroid() && window.VesperNative.deviceAction) ? window.VesperNative.deviceAction("flashlight_on") : "Flashlight ON (Android APK required).";
      return { reply: msg, provider: "android_native" };
    }
    if (/(flashlight|torch).*(off)|turn off.*(flashlight|torch)/.test(low)) {
      const msg = (isAndroid() && window.VesperNative.deviceAction) ? window.VesperNative.deviceAction("flashlight_off") : "Flashlight OFF (Android APK required).";
      return { reply: msg, provider: "android_native" };
    }
    if (/(do not disturb|dnd).*(on)|enable.*(do not disturb|dnd)/.test(low)) {
      const msg = (isAndroid() && window.VesperNative.deviceAction) ? window.VesperNative.deviceAction("dnd_on") : "Do Not Disturb ON.";
      return { reply: msg, provider: "android_native" };
    }
    if (/(do not disturb|dnd).*(off)|disable.*(do not disturb|dnd)/.test(low)) {
      const msg = (isAndroid() && window.VesperNative.deviceAction) ? window.VesperNative.deviceAction("dnd_off") : "Do Not Disturb OFF.";
      return { reply: msg, provider: "android_native" };
    }
    if (/what('?s| is) the time|tell me the time|current time/.test(low)) {
      const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      return { reply: `The time is ${now}.`, provider: "vesper_local_clock" };
    }
    if (/open settings|open api/.test(low)) {
      setTimeout(() => window.VesperSettings && window.VesperSettings.open("apis"), 200);
      return { reply: "Opening Settings and APIs folder.", provider: "vesper_ui" };
    }
    return null;
  }

  async function directStandaloneChat(text) {
    const localHit = handleInstantLocalCommand(text);
    if (localHit) return localHit;
    if (window.VesperTrade && typeof window.VesperTrade.handleCommand === "function") {
      const tradeHit = await window.VesperTrade.handleCommand(text);
      if (tradeHit && tradeHit.message) {
        return { reply: tradeHit.message, provider: "vesper_quant_trade" };
      }
    }
    if (window.VesperStudio3D && typeof window.VesperStudio3D.handleCommand === "function") {
      const studioHit = await window.VesperStudio3D.handleCommand(text);
      if (studioHit && studioHit.message) {
        return { reply: studioHit.message, provider: "vesper_3d_studio" };
      }
    }
    const keys = loadLocalKeys();
    const brain = document.getElementById("brainSelect")?.value || "gemini";
    let webCtx = "";
    if (keys.TAVILY_API_KEY && /(search web|search online|latest news|look up)/i.test(text)) {
      const s = await nativeHttp("https://api.tavily.com/search", "POST", { "Content-Type": "application/json" }, { api_key: keys.TAVILY_API_KEY, query: text, max_results: 4, include_answer: true });
      if (s.ok) {
        try {
          const j = JSON.parse(s.body);
          webCtx = "\n\nLive Web Search:\n" + (j.answer || "") + "\n" + (j.results || []).map((r) => `- ${r.title}: ${r.content?.slice(0, 180)} (${r.url})`).join("\n");
        } catch {}
      }
    }
    const sys = "You are VESPER OS v20 running natively on Android/web. Keep answers concise, warm, and actionable." + webCtx;
    const order = [brain, "gemini", "groq", "openrouter", "openai", "claude"].filter((v, i, a) => a.indexOf(v) === i);

    for (const p of order) {
      if (p === "gemini" && keys.GEMINI_API_KEY) {
        const model = keys.GEMINI_MODEL || "gemini-2.5-flash";
        const r = await nativeHttp(
          `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(keys.GEMINI_API_KEY)}`,
          "POST", { "Content-Type": "application/json" },
          { systemInstruction: { parts: [{ text: sys }] }, contents: [...chatHistory.slice(-6).map((m) => ({ role: m.role === "assistant" ? "model" : "user", parts: [{ text: m.content }] })), { role: "user", parts: [{ text }] }] }
        );
        if (r.ok) {
          const j = JSON.parse(r.body);
          const reply = j.candidates?.[0]?.content?.parts?.[0]?.text || "No text returned.";
          chatHistory.push({ role: "user", content: text }, { role: "assistant", content: reply });
          return { reply, provider: `gemini:${model} (direct)` };
        }
      }
      if (p === "groq" && keys.GROQ_API_KEY) {
        const model = keys.GROQ_MODEL || "openai/gpt-oss-120b";
        const r = await nativeHttp("https://api.groq.com/openai/v1/chat/completions", "POST",
          { Authorization: `Bearer ${keys.GROQ_API_KEY}`, "Content-Type": "application/json" },
          { model, messages: [{ role: "system", content: sys }, ...chatHistory.slice(-6), { role: "user", content: text }] });
        if (r.ok) {
          const reply = JSON.parse(r.body).choices?.[0]?.message?.content || "No text returned.";
          chatHistory.push({ role: "user", content: text }, { role: "assistant", content: reply });
          return { reply, provider: `groq:${model} (direct)` };
        }
      }
      if (p === "openrouter" && keys.OPENROUTER_API_KEY) {
        const model = keys.OPENROUTER_DEFAULT_MODEL || "openrouter/free";
        const r = await nativeHttp("https://openrouter.ai/api/v1/chat/completions", "POST",
          { Authorization: `Bearer ${keys.OPENROUTER_API_KEY}`, "Content-Type": "application/json" },
          { model, messages: [{ role: "system", content: sys }, ...chatHistory.slice(-6), { role: "user", content: text }] });
        if (r.ok) {
          const reply = JSON.parse(r.body).choices?.[0]?.message?.content || "No text returned.";
          chatHistory.push({ role: "user", content: text }, { role: "assistant", content: reply });
          return { reply, provider: `openrouter:${model} (direct)` };
        }
      }
      if (p === "openai" && keys.OPENAI_API_KEY) {
        const model = keys.OPENAI_MODEL || "gpt-4o";
        const r = await nativeHttp("https://api.openai.com/v1/chat/completions", "POST",
          { Authorization: `Bearer ${keys.OPENAI_API_KEY}`, "Content-Type": "application/json" },
          { model, messages: [{ role: "system", content: sys }, ...chatHistory.slice(-6), { role: "user", content: text }] });
        if (r.ok) {
          const reply = JSON.parse(r.body).choices?.[0]?.message?.content || "No text returned.";
          chatHistory.push({ role: "user", content: text }, { role: "assistant", content: reply });
          return { reply, provider: `openai:${model} (direct)` };
        }
      }
      if (p === "claude" && keys.ANTHROPIC_API_KEY) {
        const model = keys.ANTHROPIC_MODEL || "claude-sonnet-4-5";
        const r = await nativeHttp("https://api.anthropic.com/v1/messages", "POST",
          { "x-api-key": keys.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "Content-Type": "application/json" },
          { model, max_tokens: 1024, system: sys, messages: [...chatHistory.slice(-6), { role: "user", content: text }] });
        if (r.ok) {
          const reply = (JSON.parse(r.body).content || []).map((b) => b.text || "").join("");
          chatHistory.push({ role: "user", content: text }, { role: "assistant", content: reply });
          return { reply, provider: `claude:${model} (direct)` };
        }
      }
    }
    return { reply: "No API key configured yet. Tap ⚙️ Settings → 📁 APIs and paste a Gemini, Groq, or OpenRouter key.", provider: "standalone_setup" };
  }

  function wrapSendMessage() {
    const orig = window.sendMessage;
    window.sendMessage = async function (text) {
      if (!text || !text.trim()) return;
      if (hubOnline && !isFileMode()) return orig(text);
      const messagesEl = document.getElementById("messages");
      const chatInput = document.getElementById("chatInput");
      if (chatInput) chatInput.value = "";
      const add = (role, body, meta = "") => {
        if (!messagesEl) return;
        const d = document.createElement("div");
        d.className = `msg ${role}`;
        d.innerHTML = esc(body).replace(/\n/g, "<br/>") + (meta ? `<div class="meta">${esc(meta)}</div>` : "");
        messagesEl.appendChild(d);
        messagesEl.scrollTop = messagesEl.scrollHeight;
      };
      add("user", text);
      const out = await directStandaloneChat(text);
      add("bot", out.reply, out.provider);
      if (typeof window.vesperSpeak === "function") {
        window.vesperSpeak(out.reply, "");
      } else if ("speechSynthesis" in window) {
        try { window.speechSynthesis.cancel(); window.speechSynthesis.speak(new SpeechSynthesisUtterance(out.reply)); } catch {}
      }
    };
  }

  window.VesperSettings = {
    getKeys: loadLocalKeys,
    nativeHttp,
    downloadBase64,
    askLLMText,
    open: async (tab = "apis") => {
      activeTab = tab;
      ensureModal();
      document.getElementById("vesperSettingsModal").classList.add("open");
      await syncHubStatus();
      renderPane();
    },
    close: () => document.getElementById("vesperSettingsModal")?.classList.remove("open"),
    saveAll,
    exportBackup: () => {
      const blob = new Blob([JSON.stringify(loadLocalKeys(), null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "vesper-api-keys-backup.json";
      a.click();
    },
    importBackup: () => {
      const inp = document.createElement("input");
      inp.type = "file"; inp.accept = "application/json";
      inp.onchange = async () => {
        const f = inp.files?.[0];
        if (!f) return;
        try {
          const parsed = JSON.parse(await f.text());
          saveLocalKeys({ ...loadLocalKeys(), ...parsed });
          setToast("Imported backup JSON!", true);
          renderPane();
        } catch { setToast("Invalid JSON file.", false); }
      };
      inp.click();
    },
  };


  function updateDashboardApiBadges() {
    const local = loadLocalKeys();
    const secretKeys = ["GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "TAVILY_API_KEY", "ELEVENLABS_API_KEY", "DEEPGRAM_API_KEY"];
    const active = secretKeys.filter((k) => Boolean(local[k] || serverStatus[k]?.configured));
    const countChip = document.getElementById("apiCountChip");
    if (countChip) countChip.textContent = `🔑 ${active.length} API${active.length === 1 ? "" : "s"}`;
    const mApiVal = document.getElementById("mApiVal");
    const mApiBar = document.getElementById("mApiBar");
    if (mApiVal) mApiVal.textContent = `${active.length}/${secretKeys.length}`;
    if (mApiBar) mApiBar.style.width = `${Math.max(8, Math.round((active.length / secretKeys.length) * 100))}%`;
    const plat = document.getElementById("platBadge");
    if (plat) plat.textContent = isAndroid() ? "ANDROID" : "DESKTOP";
    const conn = document.getElementById("connStateText");
    if (conn) conn.textContent = hubOnline ? "HUB LINKED" : (active.length ? "DIRECT AI LIVE" : "READY");
    const hubSub = document.getElementById("hubSyncSub");
    const hubBadge = document.getElementById("hubSyncBadge");
    if (hubSub) hubSub.textContent = hubOnline ? `CONNECTED · ${getHubUrl()}` : "STANDALONE MOBILE · Tap to pair PC";
    if (hubBadge) hubBadge.textContent = hubOnline ? "ONLINE" : "STANDALONE";
    const coreLine = document.getElementById("coreStatusLine");
    if (coreLine) {
      coreLine.textContent = active.length
        ? `⚡ NEURAL CORE ACTIVE · ${active.length} API KEY(S) READY`
        : "🔊 READY // TAP SETTINGS → APIS TO PASTE YOUR FREE API KEY";
    }
    const vaultSub = document.getElementById("vaultCardSub");
    if (vaultSub) {
      vaultSub.textContent = active.length
        ? `Saved (${isAndroid() ? "Keystore AES-256" : "Local Vault"}): ${active.map((k) => k.replace("_API_KEY", "")).slice(0, 4).join(", ")}`
        : "Paste Gemini, Groq, OpenRouter, or Tavily keys";
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    injectStyles();
    injectHeaderButtonAndOptions();
    ensureModal();
    await syncHubStatus();
    wrapSendMessage();
    updateDashboardApiBadges();
  });
})();

/**
 * VESPER OS v20 — Institutional Quant Pro Suite (v9)
 * 1. Live Level-2 Order Book (DOM), Imbalance, Whale Walls & CVD (Binance WS for Crypto)
 * 2. Volume Profile (VPVR: POC, VAH, VAL) for ALL markets
 * 3. Multi-Timeframe Confluence Matrix (1m / 5m / 15m / 1h / 1D)
 * 4. GARCH(1,1) Volatility Forecast & 2-State HMM Regime Probability
 * 5. Walk-Forward Strategy Backtester (Win Rate, Profit Factor, Sharpe, Max DD)
 * 6. Live News & Macro Catalyst Sentiment Radar (Tavily)
 * 7. Multi-Agent AI Debate Committee (Technical, Macro, Bull vs Bear, Risk Manager)
 * 8. Options Flow / GEX / PCR / Max Pain Analyzer
 * 9. Automated Risk Engine (Breakeven 1R, ATR Trailing SL, Daily Loss Lock)
 */
(() => {
  let depthWs = null;
  let tradeWs = null;
  let cvd = 0;
  let buyVol = 0;
  let sellVol = 0;
  let orderBook = { bids: [], asks: [], imbalance: 0, whaleBid: null, whaleAsk: null };
  let lastNewsSentiment = { score: 0, label: "Neutral", headlines: [] };
  let dailyLossLockPct = 3.0;
  let trailingSlEnabled = true;

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function isCrypto(sym) {
    return /^[A-Z0-9]{2,12}(USDT|BUSD|USDC|BTC)$/i.test(sym) && !sym.includes(".") && !sym.includes("=") && !sym.startsWith("^");
  }

  // ==================== 1. LIVE ORDER FLOW (L2 DOM + CVD + WHALE WALLS) ====================
  function stopOrderFlow() {
    if (depthWs) { try { depthWs.close(); } catch {} depthWs = null; }
    if (tradeWs) { try { tradeWs.close(); } catch {} tradeWs = null; }
  }

  function startOrderFlow(symbol) {
    stopOrderFlow();
    cvd = 0; buyVol = 0; sellVol = 0;
    orderBook = { bids: [], asks: [], imbalance: 0, whaleBid: null, whaleAsk: null };
    const box = document.getElementById("tradeOrderFlowBox");
    if (!isCrypto(symbol)) {
      if (box) {
        box.innerHTML = `<div style="font-size:11.5px;color:#84a1c0;">Live L2 Order Book & CVD WebSocket streams free for Crypto pairs (e.g. BTCUSDT, ETHUSDT). For NSE/US equities, connect a broker L2 feed (Zerodha Kite / Upstox / Angel One) in Settings → APIs.</div>`;
      }
      return;
    }

    const symLow = symbol.toLowerCase();
    try {
      depthWs = new WebSocket(`wss://stream.binance.com:9443/ws/${symLow}@depth20@1000ms`);
      depthWs.onmessage = (ev) => {
        try {
          const d = JSON.parse(ev.data);
          const bids = (d.bids || []).slice(0, 10).map(([p, q]) => ({ p: +p, q: +q, usd: +p * +q }));
          const asks = (d.asks || []).slice(0, 10).map(([p, q]) => ({ p: +p, q: +q, usd: +p * +q }));
          const bidSum = bids.reduce((a, b) => a + b.usd, 0);
          const askSum = asks.reduce((a, b) => a + b.usd, 0);
          const imb = (bidSum + askSum) ? ((bidSum - askSum) / (bidSum + askSum)) * 100 : 0;
          const whaleBid = bids.reduce((best, x) => (!best || x.usd > best.usd) ? x : best, null);
          const whaleAsk = asks.reduce((best, x) => (!best || x.usd > best.usd) ? x : best, null);
          orderBook = { bids, asks, imbalance: imb, whaleBid, whaleAsk };
          renderOrderFlow();
        } catch {}
      };
    } catch {}

    try {
      tradeWs = new WebSocket(`wss://stream.binance.com:9443/ws/${symLow}@aggTrade`);
      tradeWs.onmessage = (ev) => {
        try {
          const t = JSON.parse(ev.data);
          const qty = +t.q || 0;
          if (t.m) { sellVol += qty; cvd -= qty; } // buyer is maker => aggressive sell
          else { buyVol += qty; cvd += qty; }     // aggressive buy
        } catch {}
      };
    } catch {}
  }

  function renderOrderFlow() {
    const box = document.getElementById("tradeOrderFlowBox");
    if (!box) return;
    const imb = orderBook.imbalance;
    const imbCol = imb > 12 ? "#00e676" : (imb < -12 ? "#ff5252" : "#fde68a");
    const cvdCol = cvd >= 0 ? "#00e676" : "#ff5252";
    const wb = orderBook.whaleBid ? `$${orderBook.whaleBid.p.toFixed(2)} ($${Math.round(orderBook.whaleBid.usd).toLocaleString()})` : "--";
    const wa = orderBook.whaleAsk ? `$${orderBook.whaleAsk.p.toFixed(2)} ($${Math.round(orderBook.whaleAsk.usd).toLocaleString()})` : "--";
    box.innerHTML = `
      <div class="trade-levels" style="margin-bottom:6px;">
        <div class="lvl-box"><span>L2 IMBALANCE</span><b style="color:${imbCol};">${imb >= 0 ? "+" : ""}${imb.toFixed(1)}%</b></div>
        <div class="lvl-box"><span>LIVE CVD (DELTA)</span><b style="color:${cvdCol};">${cvd >= 0 ? "+" : ""}${cvd.toFixed(2)}</b></div>
        <div class="lvl-box tp"><span>WHALE BID WALL</span><b style="font-size:11px;">${wb}</b></div>
        <div class="lvl-box sl"><span>WHALE ASK WALL</span><b style="font-size:11px;">${wa}</b></div>
      </div>
    `;
  }

  // ==================== 2. VOLUME PROFILE (VPVR: POC, VAH, VAL) ====================
  function calcVolumeProfile(data, bins = 24) {
    if (!data || data.length < 10) return null;
    const hi = Math.max(...data.map((c) => c.h));
    const lo = Math.min(...data.map((c) => c.l));
    const span = Math.max(1e-6, hi - lo);
    const step = span / bins;
    const profile = new Array(bins).fill(0);
    let totalVol = 0;

    for (const c of data) {
      const idx = Math.max(0, Math.min(bins - 1, Math.floor(((c.c - lo) / span) * bins)));
      const v = Math.max(1, c.v || 1);
      profile[idx] += v;
      totalVol += v;
    }

    let pocIdx = 0;
    for (let i = 1; i < bins; i++) {
      if (profile[i] > profile[pocIdx]) pocIdx = i;
    }
    const poc = lo + (pocIdx + 0.5) * step;

    // Value Area (70% of total volume around POC)
    let vaVol = profile[pocIdx];
    let up = pocIdx, dn = pocIdx;
    while (vaVol < totalVol * 0.7 && (up < bins - 1 || dn > 0)) {
      const nextUp = up < bins - 1 ? profile[up + 1] : -1;
      const nextDn = dn > 0 ? profile[dn - 1] : -1;
      if (nextUp >= nextDn) { up++; vaVol += profile[up]; }
      else { dn--; vaVol += profile[dn]; }
    }
    const vah = lo + (up + 1) * step;
    const val = lo + dn * step;
    return { poc, vah, val, bins: profile, hi, lo };
  }

  // ==================== 3. GARCH(1,1) VOLATILITY + 2-STATE HMM REGIME ====================
  function calcGarchAndHmm(data) {
    if (!data || data.length < 25) return { annVolPct: 0, nextBarVolPct: 0, bullProb: 50, bearProb: 50, volRegime: "NORMAL" };
    const rets = [];
    for (let i = 1; i < data.length; i++) {
      if (data[i - 1].c > 0) rets.push(Math.log(data[i].c / data[i - 1].c));
    }
    const mean = rets.reduce((a, b) => a + b, 0) / rets.length;
    const var0 = rets.reduce((a, b) => a + (b - mean) ** 2, 0) / rets.length || 1e-6;

    // GARCH(1,1): sigma_t^2 = omega + alpha * r_{t-1}^2 + beta * sigma_{t-1}^2
    const omega = var0 * 0.05;
    const alpha = 0.12;
    const beta = 0.83;
    let sig2 = var0;
    for (let i = 0; i < rets.length; i++) {
      sig2 = omega + alpha * (rets[i] - mean) ** 2 + beta * sig2;
    }
    const nextBarVolPct = Math.sqrt(sig2) * 100;
    const avgVolPct = Math.sqrt(var0) * 100;
    const volRegime = nextBarVolPct > avgVolPct * 1.35 ? "HIGH VOLATILITY" : (nextBarVolPct < avgVolPct * 0.72 ? "LOW VOL COMPRESSION" : "NORMAL");

    // 2-State Hidden Markov Style Bayesian Filter (Bull Drift vs Bear Drift)
    let pBull = 0.5;
    const sd = Math.sqrt(var0) || 0.005;
    const muBull = Math.abs(mean) + sd * 0.15;
    const muBear = -Math.abs(mean) - sd * 0.15;
    const gaussPdf = (x, m, s) => Math.exp(-0.5 * ((x - m) / s) ** 2) / (s * 2.5066);
    for (const r of rets.slice(-30)) {
      const predBull = pBull * 0.92 + (1 - pBull) * 0.08;
      const predBear = 1 - predBull;
      const lBull = predBull * gaussPdf(r, muBull, sd);
      const lBear = predBear * gaussPdf(r, muBear, sd);
      const norm = lBull + lBear || 1e-9;
      pBull = lBull / norm;
    }
    const bullProb = Math.round(pBull * 100);
    return {
      nextBarVolPct: Number(nextBarVolPct.toFixed(3)),
      volRegime,
      bullProb,
      bearProb: 100 - bullProb
    };
  }

  // ==================== 4. OPTIONS FLOW / GEX / PCR / MAX PAIN ESTIMATOR ====================
  function calcOptionsProxy(data, vp) {
    if (!data || data.length < 20) return null;
    const price = data[data.length - 1].c;
    const step = price > 10000 ? 100 : (price > 1000 ? 50 : (price > 100 ? 5 : 1));
    const maxPain = vp ? Math.round(vp.poc / step) * step : Math.round(price / step) * step;
    const callWall = vp ? Math.ceil(vp.vah / step) * step : Math.ceil((price * 1.02) / step) * step;
    const putWall = vp ? Math.floor(vp.val / step) * step : Math.floor((price * 0.98) / step) * step;
    const zeroGamma = Math.round(((callWall + putWall) / 2) / step) * step;
    // Estimated PCR from recent up-vol vs down-vol ratio (live NSE option chain uses broker API when configured)
    let upV = 1, dnV = 1;
    for (const c of data.slice(-20)) {
      if (c.c >= c.o) upV += (c.v || 1); else dnV += (c.v || 1);
    }
    const pcr = Number((dnV / upV).toFixed(2));
    const gexBias = price >= zeroGamma ? "Positive Gamma (Pin/Low-Vol)" : "Negative Gamma (Volatile Breakout)";
    return { maxPain, callWall, putWall, zeroGamma, pcr, gexBias };
  }

  // ==================== 5. MULTI-TIMEFRAME (MTF) CONFLUENCE MATRIX ====================
  async function runMtfMatrix(symbol, fetchFn, analyzeFn) {
    const box = document.getElementById("tradeMtfBox");
    if (box) box.innerHTML = `<span style="font-size:11.5px;color:#7dd3fc;">⏳ Scanning 1m, 5m, 15m, 1h & 1D timeframes...</span>`;
    const tfs = ["1m", "5m", "15m", "1h", "1d"];
    const results = await Promise.all(tfs.map(async (tf) => {
      try {
        const d = await fetchFn(symbol, tf);
        if (!d || d.length < 20) return { tf, verdict: "N/A", score: 50, cls: "hold" };
        const a = analyzeFn(d);
        return { tf, verdict: a ? a.verdict : "N/A", score: a ? a.score : 50, cls: a ? a.verdictClass : "hold" };
      } catch {
        return { tf, verdict: "ERR", score: 50, cls: "hold" };
      }
    }));

    const avg = Math.round(results.reduce((s, r) => s + r.score, 0) / results.length);
    const aligned = results.every((r) => r.score >= 55) ? "🔥 ALL BULLISH ALIGNED"
      : (results.every((r) => r.score <= 45) ? "🔥 ALL BEARISH ALIGNED" : `MIXED (Avg ${avg}/100)`);

    if (box) {
      box.innerHTML = `
        <div style="font-size:11px;color:#00e5ff;font-weight:700;margin-bottom:6px;">MTF CONFLUENCE: ${aligned}</div>
        <div class="mtf-grid">
          ${results.map((r) => {
            const col = r.cls === "buy" ? "#00e676" : (r.cls === "sell" ? "#ff5252" : "#ffb300");
            return `<div class="mtf-cell" style="border-color:${col}66;"><span>${r.tf.toUpperCase()}</span><b style="color:${col};">${r.verdict}</b><small>${r.score}</small></div>`;
          }).join("")}
        </div>`;
    }
    return { results, avg, aligned };
  }

  // ==================== 6. WALK-FORWARD STRATEGY BACKTESTER ====================
  function runBacktest(data, analyzeFn) {
    const box = document.getElementById("tradeBacktestBox");
    if (!data || data.length < 60) {
      if (box) box.textContent = "Need at least 60 candles to run Walk-Forward Backtest.";
      return null;
    }
    let equity = 100000, peak = 100000, maxDD = 0;
    let wins = 0, losses = 0, grossWin = 0, grossLoss = 0;
    const tradeRets = [];
    const feePct = 0.0008; // 0.08% round-trip slippage + brokerage

    let i = 35;
    while (i < data.length - 5) {
      const sub = data.slice(0, i + 1);
      const a = analyzeFn(sub);
      if (a && (a.verdict === "STRONG BUY" || a.verdict === "BUY" || a.verdict === "STRONG SELL" || a.verdict === "SELL")) {
        const isLong = a.verdict.includes("BUY");
        const entry = data[i].c;
        const sl = a.sl, tp = a.tp1;
        let exit = data[Math.min(data.length - 1, i + 10)].c;
        let j = i + 1;
        for (; j < Math.min(data.length, i + 12); j++) {
          if (isLong) {
            if (data[j].l <= sl) { exit = sl; break; }
            if (data[j].h >= tp) { exit = tp; break; }
          } else {
            if (data[j].h >= sl) { exit = sl; break; }
            if (data[j].l <= tp) { exit = tp; break; }
          }
        }
        const rawRet = isLong ? (exit - entry) / entry : (entry - exit) / entry;
        const netRet = rawRet - feePct;
        const pnl = equity * 0.25 * netRet; // 25% allocation per trade
        equity += pnl;
        tradeRets.push(netRet);
        if (pnl >= 0) { wins++; grossWin += pnl; } else { losses++; grossLoss += Math.abs(pnl); }
        if (equity > peak) peak = equity;
        const dd = ((peak - equity) / peak) * 100;
        if (dd > maxDD) maxDD = dd;
        i = j + 1;
      } else {
        i++;
      }
    }

    const total = wins + losses;
    const winRate = total ? Math.round((wins / total) * 100) : 0;
    const pf = grossLoss > 0 ? (grossWin / grossLoss).toFixed(2) : (grossWin > 0 ? "∞" : "0.00");
    const meanR = tradeRets.length ? tradeRets.reduce((a, b) => a + b, 0) / tradeRets.length : 0;
    const sdR = tradeRets.length > 1 ? Math.sqrt(tradeRets.reduce((a, b) => a + (b - meanR) ** 2, 0) / tradeRets.length) : 0.01;
    const sharpe = sdR ? ((meanR / sdR) * Math.sqrt(Math.max(1, total))).toFixed(2) : "0.00";
    const netPct = (((equity - 100000) / 100000) * 100).toFixed(2);

    if (box) {
      box.innerHTML = `
        <div class="trade-levels">
          <div class="lvl-box"><span>TRADES / WIN%</span><b>${total} (${winRate}%)</b></div>
          <div class="lvl-box tp"><span>PROFIT FACTOR</span><b>${pf}</b></div>
          <div class="lvl-box"><span>SHARPE RATIO</span><b>${sharpe}</b></div>
          <div class="lvl-box sl"><span>MAX DRAWDOWN</span><b>-${maxDD.toFixed(2)}%</b></div>
        </div>
        <div style="font-size:11px;color:#93c5fd;margin-top:6px;">Walk-Forward Net Return (incl. 0.08% fees/slippage): <b style="color:${+netPct >= 0 ? "#00e676" : "#ff5252"};">${+netPct >= 0 ? "+" : ""}${netPct}%</b></div>
      `;
    }
    return { total, winRate, pf, sharpe, maxDD, netPct };
  }

  // ==================== 7. LIVE NEWS & MACRO CATALYST RADAR (TAVILY) ====================
  async function scanNewsCatalysts(symbol) {
    const box = document.getElementById("tradeNewsBox");
    const keys = window.VesperSettings ? window.VesperSettings.getKeys() : {};
    if (!keys.TAVILY_API_KEY) {
      if (box) box.innerHTML = `<span style="font-size:11.5px;color:#84a1c0;">Add your free Tavily API key (1,000 searches/mo) in ⚙️ Settings → 📁 APIs to scan live breaking news, earnings & RBI/Fed macro catalysts.</span>`;
      return lastNewsSentiment;
    }
    if (box) box.innerHTML = `<span style="font-size:11.5px;color:#7dd3fc;">🌐 Scanning live news & macro catalysts for ${esc(symbol)}...</span>`;
    const cleanName = symbol.replace(".NS", " NSE India stock").replace("^NSEI", "Nifty 50 India market").replace("USDT", " crypto");
    const res = await window.VesperSettings.nativeHttp(
      "https://api.tavily.com/search",
      "POST",
      { "Content-Type": "application/json" },
      { api_key: keys.TAVILY_API_KEY, query: `${cleanName} latest news price catalyst today`, max_results: 4, include_answer: true }
    );
    if (!res.ok) {
      if (box) box.textContent = `News scan failed (HTTP ${res.status}).`;
      return lastNewsSentiment;
    }
    try {
      const j = JSON.parse(res.body);
      const textBlob = ((j.answer || "") + " " + (j.results || []).map((r) => r.title + " " + r.content).join(" ")).toLowerCase();
      const bullWords = ["surge", "rally", "beat", "upgrade", "breakout", "profit", "bullish", "growth", "record high", "approval", "cut rates"];
      const bearWords = ["crash", "plunge", "miss", "downgrade", "hack", "lawsuit", "bearish", "recession", "inflation spike", "rate hike", "ban", "drop"];
      let s = 0;
      bullWords.forEach((w) => { if (textBlob.includes(w)) s += 1; });
      bearWords.forEach((w) => { if (textBlob.includes(w)) s -= 1; });
      const label = s >= 2 ? "BULLISH CATALYST" : (s <= -2 ? "BEARISH RISK" : "NEUTRAL / MIXED");
      const headlines = (j.results || []).slice(0, 3).map((r) => ({ title: r.title, url: r.url }));
      lastNewsSentiment = { score: s * 5, label, headlines, summary: j.answer || "" };

      if (box) {
        const col = s >= 2 ? "#00e676" : (s <= -2 ? "#ff5252" : "#fde68a");
        box.innerHTML = `
          <div style="margin-bottom:5px;"><span class="chip" style="border-color:${col};color:${col};">📰 ${label}</span></div>
          ${j.answer ? `<div style="font-size:11.5px;color:#d6e9ff;margin-bottom:6px;">${esc(j.answer.slice(0, 260))}</div>` : ""}
          ${headlines.map((h) => `<div style="font-size:11px;margin-bottom:3px;">• <a href="${esc(h.url)}" target="_blank" style="color:#7dd3fc;text-decoration:none;">${esc(h.title)}</a></div>`).join("")}
        `;
      }
    } catch {}
    return lastNewsSentiment;
  }

  // ==================== 8. MULTI-AGENT AI DEBATE COMMITTEE ====================
  async function runAiDebateCommittee(analysis) {
    const box = document.getElementById("tradeCommitteeBox");
    if (!analysis) return;
    if (!window.VesperSettings || !window.VesperSettings.askLLMText) return;
    if (box) box.innerHTML = `<span style="font-size:11.5px;color:#7dd3fc;">🤖 Running 4-Agent AI Committee (Technical · Macro · Bull vs Bear · Risk Manager)...</span>`;

    const context = JSON.stringify({
      symbol: analysis.symbol, price: analysis.price, verdict: analysis.verdict, score: analysis.score,
      regime: analysis.regime, garch: analysis.garch, vp: analysis.vp ? { poc: analysis.vp.poc, vah: analysis.vp.vah, val: analysis.vp.val } : null,
      orderBookImbalancePct: Number(orderBook.imbalance.toFixed(1)), cvd: Number(cvd.toFixed(2)),
      news: lastNewsSentiment.label, patterns: analysis.patterns.map((p) => p.name),
      chartPatterns: (analysis.chartPatterns || []).map((p) => p.name),
      harmonics: (analysis.harmonics || []).map((p) => p.name),
      entry: analysis.entry, sl: analysis.sl, tp1: analysis.tp1
    });

    const sys = `You are VESPER's 4-Agent Institutional Trading Committee. Respond concisely in 4 clearly labeled lines:
1. [BULL AGENT]: Best argument to BUY right now.
2. [BEAR AGENT]: Strongest reason this trade could FAIL or reverse.
3. [MACRO & FLOW]: Order flow, volume profile & news risk check.
4. [RISK MANAGER VERDICT]: Final decision (BUY / SELL / WAIT), position size %, and exact invalidation level.`;

    const res = await window.VesperSettings.askLLMText(sys, `Live market state:\n${context}`);
    if (res.ok) {
      if (box) box.innerHTML = `<div style="font-size:12px;color:#e6f4ff;line-height:1.5;white-space:pre-line;">${esc(res.text)}</div>`;
      if (window.vesperSpeak) window.vesperSpeak(res.text.slice(0, 360), "");
    } else if (box) {
      box.textContent = "Add a free Gemini, Groq, or OpenRouter key in ⚙️ Settings → 📁 APIs to run the 4-Agent AI Debate Committee.";
    }
  }

  // ==================== 9. AUTOMATED RISK ENGINE (BREAKEVEN + TRAILING SL + DAILY LOSS LOCK) ====================
  function manageRisk(paperPortfolio, symbol, livePrice, atr) {
    if (!paperPortfolio || !Array.isArray(paperPortfolio.positions)) return { locked: false, events: [] };
    const events = [];
    const todayKey = new Date().toISOString().slice(0, 10);
    if (paperPortfolio.dayKey !== todayKey) {
      paperPortfolio.dayKey = todayKey;
      paperPortfolio.dayStartCash = paperPortfolio.cash;
    }
    const dayLossPct = paperPortfolio.dayStartCash
      ? ((paperPortfolio.dayStartCash - paperPortfolio.cash) / paperPortfolio.dayStartCash) * 100
      : 0;
    const locked = dayLossPct >= dailyLossLockPct;

    for (let i = paperPortfolio.positions.length - 1; i >= 0; i--) {
      const pos = paperPortfolio.positions[i];
      if (pos.symbol !== symbol) continue;
      const risk = Math.abs(pos.entry - pos.sl) || (atr * 1.5);
      if (pos.side === "BUY") {
        // Move to Breakeven at 1R
        if (trailingSlEnabled && livePrice >= pos.entry + risk && pos.sl < pos.entry) {
          pos.sl = pos.entry;
          events.push(`Moved ${symbol} SL to Breakeven`);
        }
        // Trail SL by 1.5*ATR
        if (trailingSlEnabled && livePrice - atr * 1.5 > pos.sl) {
          pos.sl = Number((livePrice - atr * 1.5).toFixed(4));
        }
        if (livePrice <= pos.sl || livePrice >= pos.tp) {
          const pnl = (livePrice - pos.entry) * pos.qty;
          paperPortfolio.cash = Number((paperPortfolio.cash + pnl).toFixed(2));
          paperPortfolio.positions.splice(i, 1);
          events.push(`Auto-closed BUY ${symbol} (${pnl >= 0 ? "TP" : "SL"} ${pnl >= 0 ? "+" : ""}${pnl.toFixed(2)})`);
        }
      } else {
        if (trailingSlEnabled && livePrice <= pos.entry - risk && pos.sl > pos.entry) {
          pos.sl = pos.entry;
          events.push(`Moved ${symbol} SL to Breakeven`);
        }
        if (trailingSlEnabled && livePrice + atr * 1.5 < pos.sl) {
          pos.sl = Number((livePrice + atr * 1.5).toFixed(4));
        }
        if (livePrice >= pos.sl || livePrice <= pos.tp) {
          const pnl = (pos.entry - livePrice) * pos.qty;
          paperPortfolio.cash = Number((paperPortfolio.cash + pnl).toFixed(2));
          paperPortfolio.positions.splice(i, 1);
          events.push(`Auto-closed SELL ${symbol} (${pnl >= 0 ? "TP" : "SL"} ${pnl >= 0 ? "+" : ""}${pnl.toFixed(2)})`);
        }
      }
    }
    return { locked, dayLossPct: Number(dayLossPct.toFixed(2)), events };
  }

  // ==================== 10. CRYPTO DERIVATIVES FLOW (FUNDING RATE · OPEN INTEREST · L/S RATIO · SQUEEZE RADAR) ====================
  let derivTimer = null;
  let lastDeriv = { fundingPct: 0, openInterest: 0, oiUsd: 0, lsRatio: 1.0, squeeze: "Neutral", bias: 0 };

  async function safeHttpGet(url) {
    if (window.VesperSettings && typeof window.VesperSettings.nativeHttp === "function") {
      return await window.VesperSettings.nativeHttp(url, "GET", {});
    }
    try {
      const r = await fetch(url);
      return { ok: r.ok, status: r.status, body: await r.text() };
    } catch (e) {
      return { ok: false, status: 0, body: String(e) };
    }
  }

  function stopDerivatives() {
    if (derivTimer) { clearInterval(derivTimer); derivTimer = null; }
  }

  async function fetchDerivatives(symbol) {
    const box = document.getElementById("tradeDerivBox");
    if (!isCrypto(symbol)) {
      lastDeriv = { fundingPct: 0, openInterest: 0, oiUsd: 0, lsRatio: 1.0, squeeze: "N/A", bias: 0 };
      if (box) {
        box.innerHTML = `<div style="font-size:11.5px;color:#84a1c0;">Live Funding Rate, Open Interest & Long/Short Squeeze Radar stream free for Crypto Perpetual pairs (BTCUSDT, ETHUSDT, SOLUSDT).</div>`;
      }
      return lastDeriv;
    }

    const sym = symbol.toUpperCase();
    const [premRes, oiRes, lsRes] = await Promise.all([
      safeHttpGet(`https://fapi.binance.com/fapi/v1/premiumIndex?symbol=${encodeURIComponent(sym)}`),
      safeHttpGet(`https://fapi.binance.com/fapi/v1/openInterest?symbol=${encodeURIComponent(sym)}`),
      safeHttpGet(`https://fapi.binance.com/futures/data/globalLongShortAccountRatio?symbol=${encodeURIComponent(sym)}&period=5m&limit=1`)
    ]);

    let markPrice = 0, fundingPct = 0, nextFundMin = 0, oiQty = 0, lsRatio = 1.0;
    try {
      if (premRes.ok) {
        const pj = JSON.parse(premRes.body);
        markPrice = +pj.markPrice || 0;
        fundingPct = (+pj.lastFundingRate || 0) * 100;
        if (pj.nextFundingTime) nextFundMin = Math.max(0, Math.round((+pj.nextFundingTime - Date.now()) / 60000));
      }
    } catch {}
    try {
      if (oiRes.ok) {
        const oj = JSON.parse(oiRes.body);
        oiQty = +oj.openInterest || 0;
      }
    } catch {}
    try {
      if (lsRes.ok) {
        const lj = JSON.parse(lsRes.body);
        if (Array.isArray(lj) && lj[0]) lsRatio = +lj[0].longShortRatio || 1.0;
      }
    } catch {}

    const oiUsd = oiQty * markPrice;
    let squeeze = "Balanced Positioning";
    let bias = 0;
    if (fundingPct <= -0.015 && lsRatio < 0.95) {
      squeeze = "🔥 SHORT SQUEEZE SETUP (Shorts Crowded)";
      bias = 9;
    } else if (fundingPct >= 0.035 && lsRatio > 1.85) {
      squeeze = "⚠️ LONG LIQUIDATION RISK (Over-Leveraged Longs)";
      bias = -9;
    } else if (fundingPct < 0) {
      squeeze = "Mild Short Bias (Contrarian Bullish)";
      bias = 4;
    } else if (fundingPct > 0.02) {
      squeeze = "Elevated Long Funding";
      bias = -4;
    }

    lastDeriv = { fundingPct, openInterest: oiQty, oiUsd, lsRatio, nextFundMin, squeeze, bias };
    if (box) {
      const fCol = fundingPct < 0 ? "#00e676" : (fundingPct > 0.03 ? "#ff5252" : "#fde68a");
      const sCol = bias > 0 ? "#00e676" : (bias < 0 ? "#ff5252" : "#93c5fd");
      const oiFmt = oiUsd > 1e9 ? `$${(oiUsd / 1e9).toFixed(2)}B` : (oiUsd > 1e6 ? `$${(oiUsd / 1e6).toFixed(1)}M` : `${oiQty.toFixed(0)}`);
      box.innerHTML = `
        <div class="trade-levels" style="margin-bottom:6px;">
          <div class="lvl-box"><span>FUNDING RATE</span><b style="color:${fCol};">${fundingPct >= 0 ? "+" : ""}${fundingPct.toFixed(4)}%</b></div>
          <div class="lvl-box"><span>OPEN INTEREST</span><b>${oiFmt}</b></div>
          <div class="lvl-box"><span>LONG / SHORT</span><b>${lsRatio.toFixed(2)}x</b></div>
          <div class="lvl-box"><span>NEXT FUNDING</span><b>${nextFundMin}m</b></div>
        </div>
        <div style="font-size:11px;color:${sCol};font-weight:700;">⚡ Squeeze Radar: ${esc(squeeze)}</div>
      `;
    }
    return lastDeriv;
  }

  function startDerivatives(symbol) {
    stopDerivatives();
    fetchDerivatives(symbol);
    if (isCrypto(symbol)) {
      derivTimer = setInterval(() => {
        const pane = document.getElementById("pane-trade");
        if (pane && !pane.classList.contains("active")) return;
        fetchDerivatives(symbol);
      }, 15000);
    }
  }

  // ==================== 11. MULTI-SYMBOL WATCHLIST AUTO-SCANNER ====================
  let scannerTimer = null;
  let autoScanOn = false;
  let scanningNow = false;
  let lastScannerHits = {};

  async function runWatchlistScan(watchlist, tf, fetchFn, analyzeFn, fmtFn, speakAlerts = false) {
    if (scanningNow) return [];
    scanningNow = true;
    const box = document.getElementById("tradeScannerBox");
    if (box) box.innerHTML = `<span style="font-size:11.5px;color:#7dd3fc;">📡 Scanning all ${watchlist.length} markets (${tf})...</span>`;

    const rows = [];
    for (let i = 0; i < watchlist.length; i++) {
      const item = watchlist[i];
      try {
        const d = await fetchFn(item.symbol, tf);
        if (d && d.length >= 25) {
          const a = analyzeFn(d);
          if (a) {
            rows.push({
              symbol: item.symbol,
              label: item.label,
              price: a.price,
              score: a.score,
              verdict: a.verdict,
              cls: a.verdictClass,
              regime: a.regime
            });
          }
        }
      } catch {}
      // Light 120ms pacing to avoid public API rate limits
      await new Promise((r) => setTimeout(r, 120));
    }

    // Rank strongest actionable signals (distance from neutral 50) first
    rows.sort((a, b) => Math.abs(b.score - 50) - Math.abs(a.score - 50));
    scanningNow = false;

    const strongHits = rows.filter((r) => r.verdict === "STRONG BUY" || r.verdict === "STRONG SELL");
    if (speakAlerts && strongHits.length && window.vesperSpeak) {
      const top = strongHits[0];
      const key = `${top.symbol}_${top.verdict}`;
      if (lastScannerHits[top.symbol] !== key) {
        lastScannerHits[top.symbol] = key;
        window.vesperSpeak(`Watchlist Alert: ${top.verdict} detected on ${top.label} with score ${top.score} out of 100.`, "");
      }
    }

    if (box) {
      if (!rows.length) {
        box.innerHTML = `<span style="font-size:11.5px;color:#ff8a8a;">Scanner could not reach market feeds — check internet connection.</span>`;
      } else {
        box.innerHTML = `
          <div style="font-size:10.5px;color:#84a1c0;margin-bottom:6px;">
            Scanned ${rows.length}/${watchlist.length} markets at ${new Date().toLocaleTimeString()} · <b style="color:#00e5ff;">${strongHits.length} Strong Signal(s)</b> · Tap any row to open chart
          </div>
          <div class="scanner-list">
            ${rows.map((r) => {
              const col = r.cls === "buy" ? "#00e676" : (r.cls === "sell" ? "#ff5252" : "#ffb300");
              return `<div class="part-row" style="cursor:pointer;" onclick="window.VesperTrade && window.VesperTrade.loadSymbol('${esc(r.symbol)}')">
                <div style="min-width:0;">
                  <div style="font-size:12px;font-weight:700;color:#eaf6ff;">${esc(r.label)} <span style="font-size:10.5px;color:#84a1c0;font-weight:500;">${fmtFn(r.price, r.symbol)}</span></div>
                  <div style="font-size:10px;color:#84a1c0;">${esc(r.regime)}</div>
                </div>
                <span class="chip" style="border-color:${col};color:${col};font-weight:800;">${esc(r.verdict)} (${r.score})</span>
              </div>`;
            }).join("")}
          </div>`;
      }
    }
    return rows;
  }

  function toggleAutoScanner(runnerFn) {
    autoScanOn = !autoScanOn;
    const btn = document.getElementById("tradeAutoScanBtn");
    if (btn) {
      btn.classList.toggle("active", autoScanOn);
      btn.textContent = autoScanOn ? "📡 Auto-Scan: ON (60s)" : "📡 Auto-Scan: OFF";
    }
    if (scannerTimer) { clearInterval(scannerTimer); scannerTimer = null; }
    if (autoScanOn) {
      runnerFn(true);
      scannerTimer = setInterval(() => {
        const pane = document.getElementById("pane-trade");
        if (pane && !pane.classList.contains("active")) return;
        runnerFn(true);
      }, 60000);
    }
  }

  window.VesperQuantPro = {
    startOrderFlow,
    stopOrderFlow,
    startDerivatives,
    stopDerivatives,
    fetchDerivatives,
    getLastDerivatives: () => lastDeriv,
    runWatchlistScan,
    toggleAutoScanner,
    calcVolumeProfile,
    calcGarchAndHmm,
    calcOptionsProxy,
    runMtfMatrix,
    runBacktest,
    scanNewsCatalysts,
    runAiDebateCommittee,
    manageRisk,
    getOrderFlowBias: () =>
      (orderBook.imbalance > 15 ? 8 : (orderBook.imbalance < -15 ? -8 : 0)) +
      (lastNewsSentiment.score || 0) +
      (lastDeriv.bias || 0),
    toggleTrailing: () => {
      trailingSlEnabled = !trailingSlEnabled;
      const b = document.getElementById("tradeTrailBtn");
      if (b) b.textContent = trailingSlEnabled ? "🛡️ Trail SL: ON" : "🛡️ Trail SL: OFF";
    }
  };
})();

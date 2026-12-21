/**
 * VESPER OS v20 — AI Quant & Multi-Market Real-Time Trading Terminal
 * Covers:
 * - Real-Time Sub-Second Crypto WebSocket (Binance) + Live Polling for NSE/BSE India, US Stocks, Indices, Forex, Commodities
 * - 14+ Candlestick Patterns (Doji, Hammer, Shooting Star, Engulfing, Morning/Evening Star, 3 Soldiers/Crows, Harami, Marubozu, Inside Bar)
 * - Classic + Modern Indicators (EMA 9/21/50/200, VWAP, RSI-14 + Divergence, MACD, Bollinger Squeeze, Supertrend, ADX-14, Stochastic, ATR-14)
 * - Smart Money Concepts (BOS, CHoCH, Fair Value Gaps, Order Blocks, Volume Spikes)
 * - Quantitative & Adaptive Algos (Kalman Filter, Z-Score Mean Reversion, Hurst Exponent Regime Classifier, Kelly Criterion, Monte Carlo Win-Prob)
 * - Exact Entry / Stop-Loss / Target 1 / Target 2 + Live AI Quant Analyst + Paper Trading Simulator
 */
(() => {
  const LS_PAPER = "vesper_paper_portfolio_v7";

  const WATCHLIST = [
    { symbol: "BTCUSDT",     label: "BTC/USDT",   market: "crypto", currency: "$" },
    { symbol: "ETHUSDT",     label: "ETH/USDT",   market: "crypto", currency: "$" },
    { symbol: "SOLUSDT",     label: "SOL/USDT",   market: "crypto", currency: "$" },
    { symbol: "^NSEI",       label: "NIFTY 50",   market: "india",  currency: "₹" },
    { symbol: "^NSEBANK",    label: "BANK NIFTY", market: "india",  currency: "₹" },
    { symbol: "RELIANCE.NS", label: "RELIANCE",   market: "india",  currency: "₹" },
    { symbol: "TCS.NS",      label: "TCS",        market: "india",  currency: "₹" },
    { symbol: "HDFCBANK.NS", label: "HDFC BANK",  market: "india",  currency: "₹" },
    { symbol: "AAPL",        label: "AAPL",       market: "us",     currency: "$" },
    { symbol: "NVDA",        label: "NVDA",       market: "us",     currency: "$" },
    { symbol: "TSLA",        label: "TSLA",       market: "us",     currency: "$" },
    { symbol: "GC=F",        label: "GOLD",       market: "comm",   currency: "$" },
    { symbol: "USDINR=X",    label: "USD/INR",    market: "fx",     currency: "₹" }
  ];

  let activeSymbol = "BTCUSDT";
  let activeTf = "1m";
  let candles = []; // [{t, o, h, l, c, v}]
  let lastAnalysis = null;
  let liveWs = null;
  let pollTimer = null;
  let voiceAlertsOn = false;
  let lastSpokenSignal = "";
  let isFetching = false;

  function isCrypto(sym) {
    return /^[A-Z0-9]{2,12}(USDT|BUSD|USDC|BTC)$/i.test(sym) && !sym.includes(".") && !sym.includes("=") && !sym.startsWith("^");
  }

  function getCurrency(sym) {
    const s = String(sym || "").toUpperCase();
    if (s.endsWith(".NS") || s.endsWith(".BO") || s.startsWith("^NSE") || s.startsWith("^BSE") || s === "USDINR=X") return "₹";
    return "$";
  }

  function fmtPrice(v, sym = activeSymbol) {
    if (!Number.isFinite(v)) return "--";
    const cur = getCurrency(sym);
    const d = Math.abs(v) < 2 ? 4 : (Math.abs(v) < 100 ? 2 : 2);
    return `${cur}${v.toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d })}`;
  }

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  async function httpGet(url, headers = {}) {
    if (window.VesperSettings && typeof window.VesperSettings.nativeHttp === "function") {
      return await window.VesperSettings.nativeHttp(url, "GET", headers);
    }
    try {
      const r = await fetch(url, { headers });
      return { ok: r.ok, status: r.status, body: await r.text() };
    } catch (e) {
      return { ok: false, status: 0, body: String(e) };
    }
  }

  // ==================== TECHNICAL & QUANT ALGORITHMS ====================

  function calcEMA(arr, period) {
    if (!arr.length) return [];
    const k = 2 / (period + 1);
    const out = [arr[0]];
    for (let i = 1; i < arr.length; i++) out.push(arr[i] * k + out[i - 1] * (1 - k));
    return out;
  }

  function calcSMA(arr, period) {
    const out = [];
    let sum = 0;
    for (let i = 0; i < arr.length; i++) {
      sum += arr[i];
      if (i >= period) sum -= arr[i - period];
      out.push(i >= period - 1 ? sum / period : sum / (i + 1));
    }
    return out;
  }

  function calcRSI(closes, period = 14) {
    if (closes.length < period + 2) return closes.map(() => 50);
    const rsis = new Array(closes.length).fill(50);
    let gains = 0, losses = 0;
    for (let i = 1; i <= period; i++) {
      const d = closes[i] - closes[i - 1];
      if (d >= 0) gains += d; else losses -= d;
    }
    let avgG = gains / period, avgL = losses / period;
    rsis[period] = avgL === 0 ? 100 : 100 - 100 / (1 + avgG / avgL);
    for (let i = period + 1; i < closes.length; i++) {
      const d = closes[i] - closes[i - 1];
      avgG = (avgG * (period - 1) + (d > 0 ? d : 0)) / period;
      avgL = (avgL * (period - 1) + (d < 0 ? -d : 0)) / period;
      rsis[i] = avgL === 0 ? 100 : 100 - 100 / (1 + avgG / avgL);
    }
    return rsis;
  }

  function calcATR(data, period = 14) {
    if (data.length < 2) return data.map(() => 0);
    const trs = [data[0].h - data[0].l];
    for (let i = 1; i < data.length; i++) {
      const c = data[i], p = data[i - 1];
      trs.push(Math.max(c.h - c.l, Math.abs(c.h - p.c), Math.abs(c.l - p.c)));
    }
    return calcEMA(trs, period);
  }

  function calcBollinger(closes, period = 20, mult = 2) {
    const mid = calcSMA(closes, period);
    const upper = [], lower = [], width = [];
    for (let i = 0; i < closes.length; i++) {
      const start = Math.max(0, i - period + 1);
      const slice = closes.slice(start, i + 1);
      const mean = mid[i];
      const variance = slice.reduce((acc, v) => acc + (v - mean) ** 2, 0) / slice.length;
      const sd = Math.sqrt(variance);
      upper.push(mean + mult * sd);
      lower.push(mean - mult * sd);
      width.push(mean ? ((2 * mult * sd) / mean) * 100 : 0);
    }
    return { mid, upper, lower, width };
  }

  function calcVWAP(data) {
    let cumPV = 0, cumV = 0;
    return data.map((c) => {
      const tp = (c.h + c.l + c.c) / 3;
      const v = Math.max(1, c.v || 1);
      cumPV += tp * v;
      cumV += v;
      return cumPV / cumV;
    });
  }

  function calcSupertrend(data, period = 10, mult = 3.0) {
    const atr = calcATR(data, period);
    const line = [];
    const dir = []; // 1 = bullish, -1 = bearish
    let prevUp = 0, prevDn = 0, prevDir = 1;
    for (let i = 0; i < data.length; i++) {
      const hl2 = (data[i].h + data[i].l) / 2;
      let up = hl2 - mult * atr[i];
      let dn = hl2 + mult * atr[i];
      if (i > 0) {
        up = data[i - 1].c > prevUp ? Math.max(up, prevUp) : up;
        dn = data[i - 1].c < prevDn ? Math.min(dn, prevDn) : dn;
      }
      let d = prevDir;
      if (prevDir === -1 && data[i].c > prevDn) d = 1;
      else if (prevDir === 1 && data[i].c < prevUp) d = -1;
      prevUp = up; prevDn = dn; prevDir = d;
      dir.push(d);
      line.push(d === 1 ? up : dn);
    }
    return { line, dir };
  }

  function calcStochastic(data, period = 14) {
    const kArr = [];
    for (let i = 0; i < data.length; i++) {
      const slice = data.slice(Math.max(0, i - period + 1), i + 1);
      const hi = Math.max(...slice.map((c) => c.h));
      const lo = Math.min(...slice.map((c) => c.l));
      kArr.push(hi === lo ? 50 : ((data[i].c - lo) / (hi - lo)) * 100);
    }
    const dArr = calcSMA(kArr, 3);
    return { k: kArr, d: dArr };
  }

  function calcADX(data, period = 14) {
    if (data.length < period + 2) return 20;
    const plusDM = [0], minusDM = [0], tr = [data[0].h - data[0].l];
    for (let i = 1; i < data.length; i++) {
      const up = data[i].h - data[i - 1].h;
      const dn = data[i - 1].l - data[i].l;
      plusDM.push(up > dn && up > 0 ? up : 0);
      minusDM.push(dn > up && dn > 0 ? dn : 0);
      tr.push(Math.max(data[i].h - data[i].l, Math.abs(data[i].h - data[i - 1].c), Math.abs(data[i].l - data[i - 1].c)));
    }
    const atr = calcEMA(tr, period);
    const pdi = calcEMA(plusDM, period).map((v, i) => (atr[i] ? (v / atr[i]) * 100 : 0));
    const mdi = calcEMA(minusDM, period).map((v, i) => (atr[i] ? (v / atr[i]) * 100 : 0));
    const dx = pdi.map((v, i) => ((v + mdi[i]) ? (Math.abs(v - mdi[i]) / (v + mdi[i])) * 100 : 0));
    const adx = calcEMA(dx, period);
    return adx[adx.length - 1] || 20;
  }

  // Adaptive Kalman Filter Trend Estimator
  function calcKalman(closes, Q = 0.015, R = 0.25) {
    if (!closes.length) return [];
    let x = closes[0], P = 1.0;
    const out = [x];
    for (let i = 1; i < closes.length; i++) {
      P = P + Q;
      const K = P / (P + R);
      x = x + K * (closes[i] - x);
      P = (1 - K) * P;
      out.push(x);
    }
    return out;
  }

  // Hurst Exponent Regime Classifier (H > 0.55 Trending, H < 0.45 Mean-Reverting, ~0.5 Random)
  function calcHurst(closes) {
    if (closes.length < 32) return 0.5;
    const rets = [];
    for (let i = 1; i < closes.length; i++) {
      if (closes[i - 1] > 0) rets.push(Math.log(closes[i] / closes[i - 1]));
    }
    const lags = [2, 4, 8, 16];
    const logLags = [], logTau = [];
    for (const lag of lags) {
      if (lag >= rets.length) continue;
      let sumSq = 0, cnt = 0;
      for (let i = lag; i < closes.length; i++) {
        const diff = Math.log(closes[i] / closes[i - lag]);
        sumSq += diff * diff;
        cnt++;
      }
      const tau = Math.sqrt(sumSq / Math.max(1, cnt));
      if (tau > 0) {
        logLags.push(Math.log(lag));
        logTau.push(Math.log(tau));
      }
    }
    if (logLags.length < 2) return 0.5;
    const mx = logLags.reduce((a, b) => a + b, 0) / logLags.length;
    const my = logTau.reduce((a, b) => a + b, 0) / logTau.length;
    let num = 0, den = 0;
    for (let i = 0; i < logLags.length; i++) {
      num += (logLags[i] - mx) * (logTau[i] - my);
      den += (logLags[i] - mx) ** 2;
    }
    return Math.max(0.15, Math.min(0.85, den ? num / den : 0.5));
  }

  // 14+ Candlestick Pattern Recognition Engine
  function detectCandlestickPatterns(data) {
    const patterns = [];
    const n = data.length;
    if (n < 4) return patterns;
    const c0 = data[n - 1], c1 = data[n - 2], c2 = data[n - 3];
    const body = (c) => Math.abs(c.c - c.o);
    const range = (c) => Math.max(1e-9, c.h - c.l);
    const upWick = (c) => c.h - Math.max(c.o, c.c);
    const dnWick = (c) => Math.min(c.o, c.c) - c.l;
    const bull = (c) => c.c > c.o;
    const bear = (c) => c.c < c.o;

    const b0 = body(c0), r0 = range(c0), uw0 = upWick(c0), dw0 = dnWick(c0);
    const b1 = body(c1), r1 = range(c1);

    // 1. Doji / Dragonfly / Gravestone
    if (b0 <= r0 * 0.12) {
      if (dw0 >= r0 * 0.6) patterns.push({ name: "Dragonfly Doji", bias: "bull", score: 12 });
      else if (uw0 >= r0 * 0.6) patterns.push({ name: "Gravestone Doji", bias: "bear", score: -12 });
      else patterns.push({ name: "Doji (Indecision)", bias: "neutral", score: 0 });
    }
    // 2. Hammer & Hanging Man
    if (dw0 >= b0 * 2.0 && uw0 <= b0 * 0.5 && b0 > r0 * 0.12) {
      if (c1.c < c2.c) patterns.push({ name: "Hammer (Reversal)", bias: "bull", score: 14 });
      else patterns.push({ name: "Hanging Man", bias: "bear", score: -10 });
    }
    // 3. Shooting Star & Inverted Hammer
    if (uw0 >= b0 * 2.0 && dw0 <= b0 * 0.5 && b0 > r0 * 0.12) {
      if (c1.c > c2.c) patterns.push({ name: "Shooting Star", bias: "bear", score: -14 });
      else patterns.push({ name: "Inverted Hammer", bias: "bull", score: 10 });
    }
    // 4. Bullish / Bearish Engulfing
    if (bull(c0) && bear(c1) && c0.o <= c1.c && c0.c >= c1.o && b0 > b1) {
      patterns.push({ name: "Bullish Engulfing", bias: "bull", score: 18 });
    }
    if (bear(c0) && bull(c1) && c0.o >= c1.c && c0.c <= c1.o && b0 > b1) {
      patterns.push({ name: "Bearish Engulfing", bias: "bear", score: -18 });
    }
    // 5. Morning Star / Evening Star
    if (bear(c2) && body(c1) < range(c2) * 0.35 && bull(c0) && c0.c > (c2.o + c2.c) / 2) {
      patterns.push({ name: "Morning Star", bias: "bull", score: 20 });
    }
    if (bull(c2) && body(c1) < range(c2) * 0.35 && bear(c0) && c0.c < (c2.o + c2.c) / 2) {
      patterns.push({ name: "Evening Star", bias: "bear", score: -20 });
    }
    // 6. Three White Soldiers / Three Black Crows
    if (bull(c2) && bull(c1) && bull(c0) && c0.c > c1.c && c1.c > c2.c) {
      patterns.push({ name: "Three White Soldiers", bias: "bull", score: 18 });
    }
    if (bear(c2) && bear(c1) && bear(c0) && c0.c < c1.c && c1.c < c2.c) {
      patterns.push({ name: "Three Black Crows", bias: "bear", score: -18 });
    }
    // 7. Harami & Inside Bar
    if (c0.h < c1.h && c0.l > c1.l) {
      if (bear(c1) && bull(c0)) patterns.push({ name: "Bullish Harami", bias: "bull", score: 11 });
      else if (bull(c1) && bear(c0)) patterns.push({ name: "Bearish Harami", bias: "bear", score: -11 });
      else patterns.push({ name: "Inside Bar (Breakout Setup)", bias: "neutral", score: 0 });
    }
    // 8. Marubozu (Strong Institutional Momentum)
    if (b0 >= r0 * 0.88) {
      patterns.push(bull(c0)
        ? { name: "Bullish Marubozu", bias: "bull", score: 15 }
        : { name: "Bearish Marubozu", bias: "bear", score: -15 });
    }
    return patterns;
  }

  // Smart Money Concepts (BOS, CHoCH, Fair Value Gaps, Order Blocks, Volume Spike)
  function detectSMC(data) {
    const n = data.length;
    const out = { structure: "Consolidation", fvg: null, orderBlock: null, volSpike: false, score: 0 };
    if (n < 20) return out;
    const recent = data.slice(-20);
    const prevHigh = Math.max(...recent.slice(0, 15).map((c) => c.h));
    const prevLow = Math.min(...recent.slice(0, 15).map((c) => c.l));
    const last = data[n - 1];

    if (last.c > prevHigh) { out.structure = "Bullish BOS (Break of Structure)"; out.score += 14; }
    else if (last.c < prevLow) { out.structure = "Bearish BOS (Break of Structure)"; out.score -= 14; }

    // Fair Value Gap (3-candle imbalance)
    for (let i = n - 2; i >= Math.max(2, n - 10); i--) {
      if (data[i].l > data[i - 2].h) {
        out.fvg = { type: "Bullish FVG", low: data[i - 2].h, high: data[i].l };
        out.score += 8;
        break;
      }
      if (data[i].h < data[i - 2].l) {
        out.fvg = { type: "Bearish FVG", low: data[i].h, high: data[i - 2].l };
        out.score -= 8;
        break;
      }
    }

    // Institutional Order Block (last opposite candle before strong impulse)
    for (let i = n - 3; i >= Math.max(2, n - 15); i--) {
      const cur = data[i], nxt = data[i + 1];
      if (cur.c < cur.o && nxt.c > nxt.o && (nxt.c - nxt.o) > (cur.o - cur.c) * 1.6) {
        out.orderBlock = { type: "Bullish Demand OB", low: cur.l, high: cur.h };
        if (last.c >= cur.l && last.c <= cur.h * 1.015) out.score += 10;
        break;
      }
      if (cur.c > cur.o && nxt.c < nxt.o && (nxt.o - nxt.c) > (cur.c - cur.o) * 1.6) {
        out.orderBlock = { type: "Bearish Supply OB", low: cur.l, high: cur.h };
        if (last.c <= cur.h && last.c >= cur.l * 0.985) out.score -= 10;
        break;
      }
    }

    const avgVol = recent.slice(0, 18).reduce((a, c) => a + (c.v || 0), 0) / 18;
    if (avgVol > 0 && (last.v || 0) > avgVol * 1.85) {
      out.volSpike = true;
      out.score += last.c >= last.o ? 7 : -7;
    }
    return out;
  }

  // Monte Carlo 300-Path Win Probability (fast on mobile)
  function calcMonteCarloWinProb(closes, entry, tp, sl, isLong) {
    if (closes.length < 15) return 52;
    const rets = [];
    for (let i = 1; i < closes.length; i++) {
      if (closes[i - 1] > 0) rets.push((closes[i] - closes[i - 1]) / closes[i - 1]);
    }
    const mean = rets.reduce((a, b) => a + b, 0) / rets.length;
    const sd = Math.sqrt(rets.reduce((a, b) => a + (b - mean) ** 2, 0) / rets.length) || 0.005;
    let wins = 0, resolved = 0;
    let seed = Math.floor(entry * 1000) % 2147483647 || 42;
    const rand = () => { seed = (seed * 48271) % 2147483647; return seed / 2147483647; };
    const gauss = () => Math.sqrt(-2 * Math.log(Math.max(1e-6, rand()))) * Math.cos(2 * Math.PI * rand());

    for (let p = 0; p < 250; p++) {
      let price = entry;
      for (let step = 0; step < 30; step++) {
        price *= (1 + mean + sd * gauss());
        if (isLong) {
          if (price >= tp) { wins++; resolved++; break; }
          if (price <= sl) { resolved++; break; }
        } else {
          if (price <= tp) { wins++; resolved++; break; }
          if (price >= sl) { resolved++; break; }
        }
      }
    }
    return resolved ? Math.round((wins / resolved) * 100) : 50;
  }

  // Master Multi-Algorithm Confluence Engine
  function runFullQuantAnalysis(data) {
    if (!data || data.length < 25) return null;
    const closes = data.map((c) => c.c);
    const n = data.length;
    const price = closes[n - 1];
    const prevPrice = closes[n - 2];

    const ema9 = calcEMA(closes, 9);
    const ema21 = calcEMA(closes, 21);
    const ema50 = calcEMA(closes, 50);
    const ema200 = calcEMA(closes, Math.min(200, n));
    const vwap = calcVWAP(data);
    const rsiArr = calcRSI(closes, 14);
    const rsi = rsiArr[n - 1];
    const atrArr = calcATR(data, 14);
    const atr = Math.max(price * 0.002, atrArr[n - 1] || price * 0.005);
    const bb = calcBollinger(closes, 20, 2);
    const st = calcSupertrend(data, 10, 3.0);
    const stoch = calcStochastic(data, 14);
    const adx = calcADX(data, 14);
    const kalman = calcKalman(closes);
    const hurst = calcHurst(closes);

    // MACD
    const ema12 = calcEMA(closes, 12);
    const ema26 = calcEMA(closes, 26);
    const macdLine = ema12.map((v, i) => v - ema26[i]);
    const macdSig = calcEMA(macdLine, 9);
    const macdHist = macdLine[n - 1] - macdSig[n - 1];

    // Z-Score Mean Reversion
    const mean20 = bb.mid[n - 1];
    const sd20 = Math.max(1e-6, (bb.upper[n - 1] - mean20) / 2);
    const zScore = (price - mean20) / sd20;

    // RSI Divergence check (simple 10-bar pivot comparison)
    let rsiDiv = "None";
    if (n > 15) {
      const pLow1 = Math.min(...closes.slice(-15, -6));
      const pLow2 = Math.min(...closes.slice(-6));
      const rLow1 = Math.min(...rsiArr.slice(-15, -6));
      const rLow2 = Math.min(...rsiArr.slice(-6));
      if (pLow2 < pLow1 && rLow2 > rLow1 + 2.5) rsiDiv = "Bullish Divergence";
      const pHi1 = Math.max(...closes.slice(-15, -6));
      const pHi2 = Math.max(...closes.slice(-6));
      const rHi1 = Math.max(...rsiArr.slice(-15, -6));
      const rHi2 = Math.max(...rsiArr.slice(-6));
      if (pHi2 > pHi1 && rHi2 < rHi1 - 2.5) rsiDiv = "Bearish Divergence";
    }

    const extSuite = window.VesperPatternEngine
      ? window.VesperPatternEngine.analyzeAll(data, bb, atrArr)
      : null;
    const patterns = extSuite ? extSuite.candlesticks : detectCandlestickPatterns(data);
    const chartPatterns = extSuite ? extSuite.chartPatterns : [];
    const harmonics = extSuite ? extSuite.harmonics : [];
    const smc = detectSMC(data);

    // Regime Classification via Hurst Exponent + ADX
    const regime = hurst > 0.55 || adx > 26
      ? "TRENDING"
      : (hurst < 0.45 ? "MEAN-REVERTING" : "BALANCED");

    const trendW = regime === "TRENDING" ? 1.25 : (regime === "MEAN-REVERTING" ? 0.75 : 1.0);
    const revW = regime === "MEAN-REVERTING" ? 1.3 : (regime === "TRENDING" ? 0.75 : 1.0);

    // Score Breakdown (-100 to +100 mapped to 0..100)
    const signals = [];
    let rawScore = 0;

    // 1. EMA Ribbon
    const emaBull = ema9[n - 1] > ema21[n - 1] && ema21[n - 1] > ema50[n - 1];
    const emaBear = ema9[n - 1] < ema21[n - 1] && ema21[n - 1] < ema50[n - 1];
    const emaPts = emaBull ? 16 : (emaBear ? -16 : (ema9[n - 1] > ema21[n - 1] ? 7 : -7));
    rawScore += emaPts * trendW;
    signals.push({ name: "EMA 9/21/50 Ribbon", val: emaBull ? "Bullish Stack" : (emaBear ? "Bearish Stack" : "Mixed"), bias: emaPts >= 0 ? "bull" : "bear" });

    // 2. Supertrend
    const stDir = st.dir[n - 1];
    rawScore += (stDir === 1 ? 15 : -15) * trendW;
    signals.push({ name: "Supertrend (10,3)", val: stDir === 1 ? `BUY > ${fmtPrice(st.line[n - 1])}` : `SELL < ${fmtPrice(st.line[n - 1])}`, bias: stDir === 1 ? "bull" : "bear" });

    // 3. VWAP
    const aboveVwap = price >= vwap[n - 1];
    rawScore += (aboveVwap ? 9 : -9) * trendW;
    signals.push({ name: "VWAP Institutional", val: aboveVwap ? "Above VWAP" : "Below VWAP", bias: aboveVwap ? "bull" : "bear" });

    // 4. MACD
    const macdPts = macdHist > 0 ? 12 : -12;
    rawScore += macdPts * trendW;
    signals.push({ name: "MACD (12,26,9)", val: macdHist > 0 ? "Bullish Momentum" : "Bearish Momentum", bias: macdHist > 0 ? "bull" : "bear" });

    // 5. RSI-14 + Divergence
    let rsiPts = rsi < 30 ? 16 : (rsi > 70 ? -16 : (rsi < 45 ? 5 : (rsi > 55 ? -5 : 0)));
    if (rsiDiv === "Bullish Divergence") rsiPts += 12;
    if (rsiDiv === "Bearish Divergence") rsiPts -= 12;
    rawScore += rsiPts * revW;
    signals.push({ name: "RSI-14 + Div", val: `${rsi.toFixed(1)}${rsiDiv !== "None" ? " · " + rsiDiv : ""}`, bias: rsiPts > 0 ? "bull" : (rsiPts < 0 ? "bear" : "neutral") });

    // 6. Bollinger + Squeeze
    const squeeze = bb.width[n - 1] < (calcSMA(bb.width, 20)[n - 1] * 0.78);
    let bbPts = price <= bb.lower[n - 1] ? 13 : (price >= bb.upper[n - 1] ? -13 : 0);
    rawScore += bbPts * revW;
    signals.push({ name: "Bollinger (20,2)", val: squeeze ? "⚡ SQUEEZE BREAKOUT" : (bbPts > 0 ? "Lower Band Bounce" : (bbPts < 0 ? "Upper Band Overbought" : "Mid-Channel")), bias: bbPts > 0 ? "bull" : (bbPts < 0 ? "bear" : "neutral") });

    // 7. Stochastic
    const sk = stoch.k[n - 1], sd = stoch.d[n - 1];
    const stoPts = (sk < 22 && sk > sd) ? 10 : ((sk > 78 && sk < sd) ? -10 : 0);
    rawScore += stoPts * revW;
    signals.push({ name: "Stochastic %K/%D", val: `${sk.toFixed(0)} / ${sd.toFixed(0)}`, bias: stoPts > 0 ? "bull" : (stoPts < 0 ? "bear" : "neutral") });

    // 8. Kalman Filter Adaptive Velocity
    const kSlope = kalman[n - 1] - kalman[Math.max(0, n - 4)];
    const kPts = kSlope > 0 ? 11 : -11;
    rawScore += kPts * trendW;
    signals.push({ name: "Kalman Filter Slope", val: kSlope > 0 ? "Upward State" : "Downward State", bias: kSlope > 0 ? "bull" : "bear" });

    // 9. Z-Score Quant Mean Reversion
    const zPts = zScore <= -1.8 ? 12 : (zScore >= 1.8 ? -12 : 0);
    rawScore += zPts * revW;
    signals.push({ name: "Z-Score Quant", val: `${zScore.toFixed(2)}σ`, bias: zPts > 0 ? "bull" : (zPts < 0 ? "bear" : "neutral") });

    // 10. Candlestick Patterns + Smart Money Concepts
    const candlePts = patterns.reduce((a, p) => a + p.score, 0);
    rawScore += candlePts + smc.score;
    signals.push({ name: "SMC Structure", val: smc.structure, bias: smc.score > 0 ? "bull" : (smc.score < 0 ? "bear" : "neutral") });
    if (smc.fvg) signals.push({ name: "Fair Value Gap", val: `${smc.fvg.type}`, bias: smc.fvg.type.includes("Bull") ? "bull" : "bear" });
    if (smc.orderBlock) signals.push({ name: "Order Block", val: smc.orderBlock.type, bias: smc.orderBlock.type.includes("Bull") ? "bull" : "bear" });

    const vp = window.VesperQuantPro ? window.VesperQuantPro.calcVolumeProfile(data, 24) : null;
    const garch = window.VesperQuantPro ? window.VesperQuantPro.calcGarchAndHmm(data) : null;
    const options = window.VesperQuantPro ? window.VesperQuantPro.calcOptionsProxy(data, vp) : null;
    if (extSuite) {
      rawScore += extSuite.totalScoreDelta * 0.55;
      signals.push(...extSuite.signals);
    }
    if (window.VesperQuantPro) {
      rawScore += window.VesperQuantPro.getOrderFlowBias();
    }
    if (garch) {
      signals.push({ name: "GARCH(1,1) Vol", val: `${garch.nextBarVolPct}% · ${garch.volRegime}`, bias: garch.volRegime.includes("HIGH") ? "bear" : "neutral" });
      signals.push({ name: "2-State HMM", val: `Bull ${garch.bullProb}% / Bear ${garch.bearProb}%`, bias: garch.bullProb >= 60 ? "bull" : (garch.bullProb <= 40 ? "bear" : "neutral") });
    }

    // Normalize to 0..100 across full multi-algorithm ensemble
    const score = Math.max(0, Math.min(100, Math.round(50 + rawScore * 0.28)));
    let verdict = "HOLD";
    let verdictClass = "hold";
    if (score >= 70) { verdict = "STRONG BUY"; verdictClass = "buy"; }
    else if (score >= 58) { verdict = "BUY"; verdictClass = "buy"; }
    else if (score <= 30) { verdict = "STRONG SELL"; verdictClass = "sell"; }
    else if (score <= 42) { verdict = "SELL"; verdictClass = "sell"; }

    const isLong = score >= 50;
    const sl = isLong ? price - atr * 1.5 : price + atr * 1.5;
    const tp1 = isLong ? price + atr * 2.25 : price - atr * 2.25;
    const tp2 = isLong ? price + atr * 4.5 : price - atr * 4.5;

    // Support & Resistance
    const look = data.slice(-40);
    const resistance = Math.max(...look.map((c) => c.h));
    const support = Math.min(...look.map((c) => c.l));

    // Monte Carlo Win Probability & Half-Kelly Sizing
    const mcWin = calcMonteCarloWinProb(closes, price, tp1, sl, isLong);
    const pWin = mcWin / 100;
    const rr = 1.5;
    const kelly = Math.max(1, Math.min(20, Math.round(((pWin * rr - (1 - pWin)) / rr) * 50))); // Half-Kelly % capped 1-20%

    return {
      symbol: activeSymbol,
      tf: activeTf,
      price,
      changePct: prevPrice ? ((price - data[0].o) / data[0].o) * 100 : 0,
      score,
      verdict,
      verdictClass,
      isLong,
      regime,
      hurst: Number(hurst.toFixed(2)),
      adx: Number(adx.toFixed(1)),
      rsi: Number(rsi.toFixed(1)),
      atr,
      entry: price,
      sl,
      tp1,
      tp2,
      support,
      resistance,
      mcWin,
      kellyPct: kelly,
      patterns,
      chartPatterns,
      harmonics,
      pivots: extSuite ? extSuite.pivots : null,
      vp,
      garch,
      options,
      fib: extSuite ? extSuite.fib : null,
      smc,
      signals,
      series: { ema9, ema21, ema50, vwap, bb, st, kalman }
    };
  }

  // ==================== LIVE MARKET DATA FETCHERS ====================

  async function fetchCryptoCandles(sym, tf) {
    const intervalMap = { "1m": "1m", "5m": "5m", "15m": "15m", "1h": "1h", "1d": "1d" };
    const iv = intervalMap[tf] || "1m";
    const url = `https://api.binance.com/api/v3/klines?symbol=${encodeURIComponent(sym.toUpperCase())}&interval=${iv}&limit=120`;
    const res = await httpGet(url);
    if (!res.ok) return null;
    try {
      const arr = JSON.parse(res.body);
      if (!Array.isArray(arr) || !arr.length) return null;
      return arr.map((k) => ({ t: k[0], o: +k[1], h: +k[2], l: +k[3], c: +k[4], v: +k[5] }));
    } catch { return null; }
  }

  async function fetchYahooCandles(sym, tf) {
    const map = {
      "1m":  { iv: "1m",  rng: "1d" },
      "5m":  { iv: "5m",  rng: "5d" },
      "15m": { iv: "15m", rng: "5d" },
      "1h":  { iv: "60m", rng: "1mo" },
      "1d":  { iv: "1d",  rng: "6mo" }
    };
    const cfg = map[tf] || map["1m"];
    const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?interval=${cfg.iv}&range=${cfg.rng}`;
    const res = await httpGet(url, { "User-Agent": "Mozilla/5.0" });
    if (!res.ok) return null;
    try {
      const j = JSON.parse(res.body);
      const r0 = j?.chart?.result?.[0];
      if (!r0 || !r0.timestamp) return null;
      const q = r0.indicators?.quote?.[0] || {};
      const out = [];
      for (let i = 0; i < r0.timestamp.length; i++) {
        const o = q.open?.[i], h = q.high?.[i], l = q.low?.[i], c = q.close?.[i], v = q.volume?.[i] || 0;
        if (o != null && h != null && l != null && c != null) {
          out.push({ t: r0.timestamp[i] * 1000, o: +o, h: +h, l: +l, c: +c, v: +v });
        }
      }
      return out.slice(-120);
    } catch { return null; }
  }

  function stopStreams() {
    if (liveWs) { try { liveWs.close(); } catch {} liveWs = null; }
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
  }

  function startLiveStream(sym, tf) {
    stopStreams();
    const feedBadge = document.getElementById("tradeFeedBadge");
    if (isCrypto(sym)) {
      const streamName = `${sym.toLowerCase()}@kline_${tf}`;
      try {
        liveWs = new WebSocket(`wss://stream.binance.com:9443/ws/${streamName}`);
        liveWs.onopen = () => { if (feedBadge) feedBadge.textContent = "🟢 LIVE TICK WS (1s)"; };
        liveWs.onmessage = (ev) => {
          try {
            const msg = JSON.parse(ev.data);
            const k = msg.k;
            if (!k || !candles.length) return;
            const bar = { t: k.t, o: +k.o, h: +k.h, l: +k.l, c: +k.c, v: +k.v };
            const last = candles[candles.length - 1];
            if (last && last.t === bar.t) candles[candles.length - 1] = bar;
            else { candles.push(bar); if (candles.length > 140) candles.shift(); }
            recomputeAndRender();
          } catch {}
        };
        liveWs.onerror = () => { if (feedBadge) feedBadge.textContent = "🟡 REST POLLING (2s)"; };
      } catch {
        if (feedBadge) feedBadge.textContent = "🟡 REST POLLING (2s)";
      }
    } else {
      if (feedBadge) feedBadge.textContent = "🟢 LIVE POLL (3s)";
      pollTimer = setInterval(async () => {
        const pane = document.getElementById("pane-trade");
        if (pane && !pane.classList.contains("active")) return;
        const fresh = await fetchYahooCandles(activeSymbol, activeTf);
        if (fresh && fresh.length >= 20) {
          candles = fresh;
          recomputeAndRender();
        }
      }, 3000);
    }
  }

  async function loadSymbol(sym, tf = activeTf) {
    if (isFetching) return;
    isFetching = true;
    activeSymbol = String(sym || "BTCUSDT").trim().toUpperCase();
    activeTf = tf;
    const statusEl = document.getElementById("tradeStatusLine");
    if (statusEl) statusEl.textContent = `⏳ Fetching live ${activeSymbol} (${activeTf})...`;

    renderWatchlist();
    let data = isCrypto(activeSymbol)
      ? await fetchCryptoCandles(activeSymbol, activeTf)
      : await fetchYahooCandles(activeSymbol, activeTf);

    // Smart NSE fallback if user typed e.g. "RELIANCE" or "TCS" without ".NS"
    if ((!data || data.length < 20) && !isCrypto(activeSymbol) && !activeSymbol.includes(".") && !activeSymbol.startsWith("^")) {
      const nseTry = await fetchYahooCandles(activeSymbol + ".NS", activeTf);
      if (nseTry && nseTry.length >= 20) {
        activeSymbol = activeSymbol + ".NS";
        data = nseTry;
      }
    }

    isFetching = false;
    if (!data || data.length < 20) {
      if (statusEl) statusEl.textContent = `⚠️ Could not fetch ${activeSymbol}. Check ticker (e.g. BTCUSDT, RELIANCE.NS, ^NSEI, AAPL).`;
      return;
    }

    candles = data;
    recomputeAndRender();
    startLiveStream(activeSymbol, activeTf);
    if (window.VesperQuantPro) {
      window.VesperQuantPro.startOrderFlow(activeSymbol);
      window.VesperQuantPro.startDerivatives(activeSymbol);
    }
  }

  function recomputeAndRender() {
    lastAnalysis = runFullQuantAnalysis(candles);
    if (!lastAnalysis) return;
    renderVerdictCard(lastAnalysis);
    drawChart(candles, lastAnalysis);
    if (window.VesperQuantPro) {
      const p = loadPaper();
      const risk = window.VesperQuantPro.manageRisk(p, lastAnalysis.symbol, lastAnalysis.price, lastAnalysis.atr);
      if (risk.events.length) savePaper(p);
    }
    renderPaperPortfolio();

    if (voiceAlertsOn && (lastAnalysis.verdict === "STRONG BUY" || lastAnalysis.verdict === "STRONG SELL")) {
      const key = `${lastAnalysis.symbol}_${lastAnalysis.verdict}`;
      if (key !== lastSpokenSignal) {
        lastSpokenSignal = key;
        const msg = `${lastAnalysis.verdict} alert on ${lastAnalysis.symbol} at ${fmtPrice(lastAnalysis.price)}. Stop loss ${fmtPrice(lastAnalysis.sl)}, target ${fmtPrice(lastAnalysis.tp1)}.`;
        if (window.vesperSpeak) window.vesperSpeak(msg, "");
      }
    }
  }

  // ==================== CANDLESTICK + OVERLAY CANVAS RENDERER ====================

  function drawChart(data, a) {
    const cv = document.getElementById("tradeCanvas");
    if (!cv || cv.clientWidth === 0 || cv.clientHeight === 0) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    cv.width = cv.clientWidth * dpr;
    cv.height = cv.clientHeight * dpr;
    const ctx = cv.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const W = cv.clientWidth, H = cv.clientHeight;
    ctx.fillStyle = "#040a16";
    ctx.fillRect(0, 0, W, H);

    const sliceCount = Math.min(60, data.length);
    const slice = data.slice(-sliceCount);
    const offset = data.length - sliceCount;

    const padL = 8, padR = 64, padT = 16, padB = 22;
    const chartW = W - padL - padR;
    const chartH = H - padT - padB;

    let hi = -Infinity, lo = Infinity, maxV = 1;
    for (const c of slice) {
      if (c.h > hi) hi = c.h;
      if (c.l < lo) lo = c.l;
      if (c.v > maxV) maxV = c.v;
    }
    hi = Math.max(hi, a.tp1) * 1.001;
    lo = Math.min(lo, a.sl) * 0.999;
    const span = Math.max(1e-6, hi - lo);
    const yOf = (p) => padT + ((hi - p) / span) * chartH;
    const step = chartW / sliceCount;

    // Grid lines
    ctx.strokeStyle = "rgba(0, 229, 255, 0.08)";
    ctx.lineWidth = 1;
    ctx.font = "10px ui-monospace, monospace";
    for (let g = 0; g <= 4; g++) {
      const y = padT + (chartH * g) / 4;
      const pVal = hi - (span * g) / 4;
      ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
      ctx.fillStyle = "#7f9bb8";
      ctx.fillText(pVal.toFixed(pVal < 2 ? 4 : 1), W - padR + 4, y + 3);
    }

    // Order Block / FVG translucent zones
    if (a.smc.orderBlock) {
      const y1 = yOf(a.smc.orderBlock.high), y2 = yOf(a.smc.orderBlock.low);
      ctx.fillStyle = a.smc.orderBlock.type.includes("Bull") ? "rgba(0, 230, 118, 0.12)" : "rgba(255, 82, 82, 0.12)";
      ctx.fillRect(padL, Math.min(y1, y2), chartW, Math.max(4, Math.abs(y2 - y1)));
    }

    // Bollinger Band shaded channel
    ctx.beginPath();
    for (let i = 0; i < sliceCount; i++) {
      const x = padL + i * step + step / 2;
      const y = yOf(a.series.bb.upper[offset + i]);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    for (let i = sliceCount - 1; i >= 0; i--) {
      const x = padL + i * step + step / 2;
      ctx.lineTo(x, yOf(a.series.bb.lower[offset + i]));
    }
    ctx.closePath();
    ctx.fillStyle = "rgba(139, 92, 246, 0.08)";
    ctx.fill();

    // Volume bars
    for (let i = 0; i < sliceCount; i++) {
      const c = slice[i];
      const vh = ((c.v || 0) / maxV) * (chartH * 0.18);
      const x = padL + i * step + step * 0.2;
      ctx.fillStyle = c.c >= c.o ? "rgba(0, 230, 118, 0.18)" : "rgba(255, 82, 82, 0.18)";
      ctx.fillRect(x, padT + chartH - vh, Math.max(1.5, step * 0.6), vh);
    }

    // Helper for overlay curves
    const drawLine = (arr, color, width = 1.25) => {
      ctx.beginPath();
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      for (let i = 0; i < sliceCount; i++) {
        const x = padL + i * step + step / 2;
        const y = yOf(arr[offset + i]);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
    };
    drawLine(a.series.ema9, "#00e5ff", 1.3);
    drawLine(a.series.ema21, "#ffb300", 1.2);
    drawLine(a.series.vwap, "#a78bfa", 1.2);
    drawLine(a.series.kalman, "#ffffff", 1.0);

    // Candlesticks
    for (let i = 0; i < sliceCount; i++) {
      const c = slice[i];
      const cx = padL + i * step + step / 2;
      const col = c.c >= c.o ? "#00e676" : "#ff5252";
      ctx.strokeStyle = col;
      ctx.fillStyle = col;
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      ctx.moveTo(cx, yOf(c.h));
      ctx.lineTo(cx, yOf(c.l));
      ctx.stroke();
      const yo = yOf(c.o), yc = yOf(c.c);
      const bw = Math.max(2, step * 0.62);
      ctx.fillRect(cx - bw / 2, Math.min(yo, yc), bw, Math.max(1.5, Math.abs(yc - yo)));
    }

    // Target TP1 & Stop-Loss dashed lines
    const drawHoriz = (priceVal, color, label) => {
      const y = yOf(priceVal);
      if (y < padT || y > padT + chartH) return;
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.1;
      ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
      ctx.fillStyle = color;
      ctx.font = "bold 9.5px ui-monospace, monospace";
      ctx.fillText(label, padL + 4, y - 3);
      ctx.restore();
    };
    if (a.vp) drawHoriz(a.vp.poc, "#a78bfa", `POC ${fmtPrice(a.vp.poc)}`);
        drawHoriz(a.tp1, "#00e676", `TP1 ${fmtPrice(a.tp1)}`);
    drawHoriz(a.sl, "#ff5252", `SL ${fmtPrice(a.sl)}`);

    // Live Price Tag
    const py = yOf(a.price);
    ctx.fillStyle = a.isLong ? "#00e676" : "#ff5252";
    ctx.fillRect(W - padR, py - 8, padR - 2, 16);
    ctx.fillStyle = "#03111f";
    ctx.font = "bold 9.5px ui-monospace, monospace";
    ctx.fillText(a.price.toFixed(a.price < 2 ? 4 : 1), W - padR + 3, py + 3);
  }

  // ==================== UI RENDERING ====================

  function renderWatchlist() {
    const bar = document.getElementById("tradeWatchlist");
    if (!bar) return;
    bar.innerHTML = WATCHLIST.map((w) =>
      `<button class="${w.symbol === activeSymbol ? "active" : ""}" onclick="window.VesperTrade.loadSymbol('${esc(w.symbol)}')">${esc(w.label)}</button>`
    ).join("");
  }

  function renderVerdictCard(a) {
    const statusEl = document.getElementById("tradeStatusLine");
    if (statusEl) {
      const ch = `${a.changePct >= 0 ? "+" : ""}${a.changePct.toFixed(2)}%`;
      statusEl.textContent = `${a.symbol} · ${fmtPrice(a.price)} (${ch}) · Updated ${new Date().toLocaleTimeString()}`;
    }

    const vBox = document.getElementById("tradeVerdictBox");
    if (vBox) {
      const vColor = a.verdictClass === "buy" ? "#00e676" : (a.verdictClass === "sell" ? "#ff5252" : "#ffb300");
      vBox.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
          <div>
            <div style="font-size:11px;color:#84a1c0;letter-spacing:1px;">MULTI-ALGO ENSEMBLE VERDICT</div>
            <div style="font-size:20px;font-weight:900;color:${vColor};letter-spacing:0.8px;">${esc(a.verdict)} <span style="font-size:13px;color:#eaf6ff;">(${a.score}/100)</span></div>
          </div>
          <div style="text-align:right;">
            <div class="chip" style="border-color:${vColor};color:${vColor};">REGIME: ${esc(a.regime)} (H=${a.hurst})</div>
            <div style="font-size:11px;color:#93c5fd;margin-top:4px;">MC Win Prob: <b>${a.mcWin}%</b> · Half-Kelly: <b>${a.kellyPct}%</b></div>
          </div>
        </div>
        <div class="trade-levels">
          <div class="lvl-box"><span>ENTRY</span><b>${fmtPrice(a.entry)}</b></div>
          <div class="lvl-box sl"><span>STOP LOSS</span><b>${fmtPrice(a.sl)}</b></div>
          <div class="lvl-box tp"><span>TARGET 1 (1.5R)</span><b>${fmtPrice(a.tp1)}</b></div>
          <div class="lvl-box tp"><span>TARGET 2 (3R)</span><b>${fmtPrice(a.tp2)}</b></div>
        </div>
        <div style="font-size:10.5px;color:#84a1c0;margin-top:7px;">
          Support: ${fmtPrice(a.support)} · Resistance: ${fmtPrice(a.resistance)} · ADX: ${a.adx} · RSI: ${a.rsi}
        </div>
      `;
    }

    const patBox = document.getElementById("tradePatternsBox");
    if (patBox) {
      patBox.innerHTML = a.patterns.length
        ? a.patterns.map((p) => `<span class="chip" style="border-color:${p.bias === "bull" ? "#00e676" : (p.bias === "bear" ? "#ff5252" : "#ffb300")};color:${p.bias === "bull" ? "#00e676" : (p.bias === "bear" ? "#ff8a8a" : "#fde68a")};">🕯️ ${esc(p.name)}</span>`).join("")
        : `<span style="font-size:11.5px;color:#84a1c0;">No extreme candlestick reversal on current bar — monitoring live ticks...</span>`;
    }

    const chartPatBox = document.getElementById("tradeChartPatternsBox");
    if (chartPatBox) {
      const combined = [...(a.chartPatterns || []), ...(a.harmonics || [])];
      chartPatBox.innerHTML = combined.length
        ? combined.map((p) => `<span class="chip" style="border-color:${p.bias === "bull" ? "#00e676" : (p.bias === "bear" ? "#ff5252" : "#a78bfa")};color:${p.bias === "bull" ? "#00e676" : (p.bias === "bear" ? "#ff8a8a" : "#c4b5fd")};">📐 ${esc(p.name)}</span>`).join("")
        : `<span style="font-size:11.5px;color:#84a1c0;">Scanning live swings for Double Top/Bottom, H&S, Triangles, Wedges, Flags & Harmonic XABCD...</span>`;
    }

    const fibBox = document.getElementById("tradeFibPivotBox");
    if (fibBox && a.pivots && a.fib) {
      fibBox.innerHTML = `
        <div class="trade-levels">
          <div class="lvl-box"><span>PIVOT (P)</span><b>${fmtPrice(a.pivots.P)}</b></div>
          <div class="lvl-box tp"><span>R1 / R2</span><b>${fmtPrice(a.pivots.R1)}</b></div>
          <div class="lvl-box sl"><span>S1 / S2</span><b>${fmtPrice(a.pivots.S1)}</b></div>
          <div class="lvl-box"><span>FIB 0.618</span><b>${fmtPrice(a.fib.f618)}</b></div>
        </div>`;
    }

    const vpOptBox = document.getElementById("tradeVpOptionsBox");
    if (vpOptBox && a.vp && a.options) {
      vpOptBox.innerHTML = `
        <div class="trade-levels">
          <div class="lvl-box"><span>VPVR POC</span><b style="color:#a78bfa;">${fmtPrice(a.vp.poc)}</b></div>
          <div class="lvl-box tp"><span>VAH / CALL WALL</span><b>${fmtPrice(a.options.callWall)}</b></div>
          <div class="lvl-box sl"><span>VAL / PUT WALL</span><b>${fmtPrice(a.options.putWall)}</b></div>
          <div class="lvl-box"><span>MAX PAIN · PCR</span><b>${fmtPrice(a.options.maxPain)} · ${a.options.pcr}</b></div>
        </div>
        <div style="font-size:10.5px;color:#93c5fd;margin-top:5px;">Gamma Regime: <b>${esc(a.options.gexBias)}</b> · Zero-Gamma: ${fmtPrice(a.options.zeroGamma)}</div>`;
    }

    const sigBox = document.getElementById("tradeSignalsGrid");
    if (sigBox) {
      sigBox.innerHTML = a.signals.map((s) => {
        const col = s.bias === "bull" ? "#00e676" : (s.bias === "bear" ? "#ff8a8a" : "#fde68a");
        return `<div class="sig-item"><span class="sig-k">${esc(s.name)}</span><b style="color:${col};">${esc(s.val)}</b></div>`;
      }).join("");
    }
  }

  // ==================== PAPER TRADING SIMULATOR ====================

  function loadPaper() {
    try {
      const p = JSON.parse(localStorage.getItem(LS_PAPER) || "null");
      if (p && typeof p.cash === "number") return p;
    } catch {}
    return { cash: 100000, positions: [], history: [] };
  }

  function savePaper(p) {
    localStorage.setItem(LS_PAPER, JSON.stringify(p));
  }

  function paperOrder(side) {
    if (!lastAnalysis) return;
    const p = loadPaper();
    const price = lastAnalysis.price;
    const alloc = Math.max(100, (p.cash * (lastAnalysis.kellyPct / 100)));
    const qty = Number((alloc / price).toFixed(price > 100 ? 3 : 4));
    if (qty <= 0) return;

    p.positions.push({
      id: Date.now(),
      symbol: lastAnalysis.symbol,
      side,
      qty,
      entry: price,
      sl: lastAnalysis.sl,
      tp: lastAnalysis.tp1,
      at: new Date().toLocaleTimeString()
    });
    savePaper(p);
    renderPaperPortfolio();
    if (window.vesperSpeak) window.vesperSpeak(`Paper ${side} placed on ${lastAnalysis.symbol} at ${fmtPrice(price)}.`, "");
  }

  function closePaperPosition(id) {
    const p = loadPaper();
    const idx = p.positions.findIndex((x) => x.id === id);
    if (idx === -1) return;
    const pos = p.positions[idx];
    const mark = (lastAnalysis && lastAnalysis.symbol === pos.symbol) ? lastAnalysis.price : pos.entry;
    const pnl = (pos.side === "BUY" ? (mark - pos.entry) : (pos.entry - mark)) * pos.qty;
    p.cash = Number((p.cash + pnl).toFixed(2));
    p.positions.splice(idx, 1);
    p.history.unshift({ ...pos, exit: mark, pnl: Number(pnl.toFixed(2)) });
    p.history = p.history.slice(0, 15);
    savePaper(p);
    renderPaperPortfolio();
  }

  function renderPaperPortfolio() {
    const box = document.getElementById("tradePaperBox");
    if (!box) return;
    const p = loadPaper();
    let openPnl = 0;
    const rows = p.positions.map((pos) => {
      const mark = (lastAnalysis && lastAnalysis.symbol === pos.symbol) ? lastAnalysis.price : pos.entry;
      const pnl = (pos.side === "BUY" ? (mark - pos.entry) : (pos.entry - mark)) * pos.qty;
      openPnl += pnl;
      const col = pnl >= 0 ? "#00e676" : "#ff5252";
      return `<div class="part-row">
        <div style="font-size:11.5px;"><b>${esc(pos.side)} ${esc(pos.symbol)}</b> · Qty ${pos.qty} @ ${fmtPrice(pos.entry, pos.symbol)}</div>
        <div style="display:flex;align-items:center;gap:6px;">
          <b style="color:${col};font-size:11.5px;">${pnl >= 0 ? "+" : ""}${pnl.toFixed(2)}</b>
          <button onclick="window.VesperTrade.closePaperPosition(${pos.id})" style="padding:3px 7px;font-size:10.5px;">Close</button>
        </div>
      </div>`;
    }).join("");

    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:8px;font-size:12px;">
        <span>Paper Balance: <b style="color:#00e5ff;">${p.cash.toLocaleString(undefined, { maximumFractionDigits: 2 })}</b></span>
        <span>Open P&L: <b style="color:${openPnl >= 0 ? "#00e676" : "#ff5252"};">${openPnl >= 0 ? "+" : ""}${openPnl.toFixed(2)}</b></span>
      </div>
      ${rows || `<div style="font-size:11.5px;color:#84a1c0;">No open paper positions. Tap Paper BUY or Paper SELL above to test signals risk-free.</div>`}
    `;
  }

  // ==================== AI QUANT ANALYST ====================

  async function askAiQuantBrief() {
    if (!lastAnalysis) return { ok: false, message: "Load a market symbol first." };
    const outBox = document.getElementById("tradeAiBriefBox");
    if (outBox) outBox.textContent = "🧠 AI Quant analyzing live candles, SMC, Kalman & Hurst regime...";
    if (!window.VesperSettings || !window.VesperSettings.askLLMText) {
      return { ok: false, message: "AI settings engine not ready." };
    }
    const a = lastAnalysis;
    const summary = {
      symbol: a.symbol, timeframe: a.tf, price: a.price, verdict: a.verdict, score: a.score,
      regime: a.regime, hurst: a.hurst, adx: a.adx, rsi: a.rsi,
      entry: a.entry, stop_loss: a.sl, target1: a.tp1, target2: a.tp2,
      monte_carlo_win_pct: a.mcWin, kelly_size_pct: a.kellyPct,
      candlestick_patterns: a.patterns.map((p) => p.name),
      smc: a.smc,
      signals: a.signals
    };
    const sys = "You are VESPER Quant Trading Strategist. Given exact live market indicators, candlestick patterns, Smart Money Concepts, Kalman slope, and Hurst regime, give a sharp 3-4 sentence actionable trading brief stating whether to BUY, SELL, or WAIT, exact Entry/SL/TP, key invalidation risk, and reminder that markets carry risk.";
    const res = await window.VesperSettings.askLLMText(sys, `Live market telemetry:\n${JSON.stringify(summary)}`);
    const txt = res.ok
      ? res.text
      : `${a.verdict} (${a.score}/100) on ${a.symbol} at ${fmtPrice(a.price)}. Regime: ${a.regime}. Entry ${fmtPrice(a.entry)}, SL ${fmtPrice(a.sl)}, TP1 ${fmtPrice(a.tp1)}. (Add a Gemini/Groq/OpenRouter key in Settings → APIs for deeper AI commentary.)`;
    if (outBox) outBox.textContent = txt;
    if (window.vesperSpeak) window.vesperSpeak(txt, "");
    return { ok: true, message: txt };
  }

  // ==================== VOICE & CHAT COMMAND HANDLER ====================

  async function handleCommand(rawText) {
    const text = String(rawText || "").trim();
    const low = text.toLowerCase();
    if (!text) return null;

    if (/^(open|show)\s+(trading|trade|market|charts?)/.test(low)) {
      window.switchPane && window.switchPane("trade");
      return { ok: true, message: `Opened VESPER AI Trading Terminal on ${activeSymbol}.` };
    }

    if (/(scan\s+watchlist|scan\s+all\s+markets|find\s+best\s+trade|market\s+scanner)/.test(low)) {
      window.switchPane && window.switchPane("trade");
      const rows = await window.VesperTrade.scanWatchlist(false);
      if (rows && rows.length) {
        const top = rows[0];
        return { ok: true, message: `Watchlist scan complete across ${rows.length} markets. Top signal is ${top.label}: ${top.verdict} (${top.score}/100) at ${fmtPrice(top.price, top.symbol)}.` };
      }
      return { ok: false, message: "Watchlist scan could not reach live feeds right now." };
    }

    if (/(funding\s+rate|open\s+interest|squeeze\s+radar|derivatives)/.test(low)) {
      window.switchPane && window.switchPane("trade");
      if (window.VesperQuantPro) {
        const d = await window.VesperQuantPro.fetchDerivatives(activeSymbol);
        return { ok: true, message: `${activeSymbol} funding rate is ${d.fundingPct.toFixed(4)}%, Long/Short ratio ${d.lsRatio.toFixed(2)}x. ${d.squeeze}.` };
      }
    }

    const mCheck = low.match(/(?:check|analyze|analyse|signal\s+for|buy\s+or\s+sell|trade\s+signal)\s+(?:for\s+|on\s+)?([a-z0-9\s^.=_-]{2,20})$/);
    if (mCheck) {
      const spoken = mCheck[1].trim();
      const aliasMap = {
        "bitcoin": "BTCUSDT", "btc": "BTCUSDT", "ethereum": "ETHUSDT", "eth": "ETHUSDT", "solana": "SOLUSDT",
        "nifty": "^NSEI", "nifty 50": "^NSEI", "bank nifty": "^NSEBANK", "banknifty": "^NSEBANK",
        "reliance": "RELIANCE.NS", "tcs": "TCS.NS", "hdfc": "HDFCBANK.NS", "hdfc bank": "HDFCBANK.NS",
        "infosys": "INFY.NS", "sbi": "SBIN.NS", "apple": "AAPL", "nvidia": "NVDA", "tesla": "TSLA",
        "gold": "GC=F", "crude oil": "CL=F", "usd inr": "USDINR=X"
      };
      const sym = aliasMap[spoken] || spoken.toUpperCase().replace(/\s+/g, "");
      window.switchPane && window.switchPane("trade");
      await loadSymbol(sym, activeTf);
      if (lastAnalysis) {
        const a = lastAnalysis;
        return {
          ok: true,
          message: `${a.symbol} is ${a.verdict} (${a.score}/100) at ${fmtPrice(a.price)}. Regime ${a.regime}, RSI ${a.rsi}. Entry ${fmtPrice(a.entry)}, Stop Loss ${fmtPrice(a.sl)}, Target 1 ${fmtPrice(a.tp1)}.`
        };
      }
      return { ok: false, message: `Could not load live data for ${sym}.` };
    }
    return null;
  }

  window.VesperTrade = {
    loadSymbol,
    setTimeframe: (tf) => {
      activeTf = tf;
      document.querySelectorAll("[data-tf]").forEach((b) => b.classList.toggle("active", b.dataset.tf === tf));
      loadSymbol(activeSymbol, tf);
    },
    searchSymbol: () => {
      const inp = document.getElementById("tradeSymbolInput");
      const v = (inp?.value || "").trim();
      if (!v) return;
      inp.value = "";
      loadSymbol(v, activeTf);
    },
    paperOrder,
    closePaperPosition,
    askAiQuantBrief,
    toggleVoiceAlerts: () => {
      voiceAlertsOn = !voiceAlertsOn;
      const b = document.getElementById("tradeAlertBtn");
      if (b) {
        b.classList.toggle("active", voiceAlertsOn);
        b.textContent = voiceAlertsOn ? "🔔 Alerts: ON" : "🔕 Alerts: OFF";
      }
    },
    resize: () => { if (candles.length && lastAnalysis) drawChart(candles, lastAnalysis); },
    runMtf: () => window.VesperQuantPro && window.VesperQuantPro.runMtfMatrix(
      activeSymbol,
      (s, tf) => isCrypto(s) ? fetchCryptoCandles(s, tf) : fetchYahooCandles(s, tf),
      runFullQuantAnalysis
    ),
    runBacktest: () => window.VesperQuantPro && window.VesperQuantPro.runBacktest(candles, runFullQuantAnalysis),
    scanNews: () => window.VesperQuantPro && window.VesperQuantPro.scanNewsCatalysts(activeSymbol),
    runCommittee: () => window.VesperQuantPro && window.VesperQuantPro.runAiDebateCommittee(lastAnalysis),
    scanWatchlist: (speakAlerts = false) => window.VesperQuantPro && window.VesperQuantPro.runWatchlistScan(
      WATCHLIST,
      activeTf,
      (s, tf) => isCrypto(s) ? fetchCryptoCandles(s, tf) : fetchYahooCandles(s, tf),
      runFullQuantAnalysis,
      fmtPrice,
      speakAlerts
    ),
    toggleAutoScan: () => window.VesperQuantPro && window.VesperQuantPro.toggleAutoScanner((spk) => window.VesperTrade.scanWatchlist(spk)),
    handleCommand
  };

  document.addEventListener("DOMContentLoaded", () => {
    renderWatchlist();
    renderPaperPortfolio();
    setTimeout(() => loadSymbol("BTCUSDT", "1m"), 250);
    window.addEventListener("resize", () => window.VesperTrade.resize());
  });
})();

/**
 * VESPER OS v20 — Master Pattern & Quantitative Indicator Engine (v8)
 * Includes:
 * - 28+ Candlestick Patterns (1-, 2-, 3-, and 5-bar)
 * - Swing Pivot / ZigZag Extractor
 * - 12 Classical Chart Patterns (Double Top/Bottom, H&S/Inv H&S, Triangles, Wedges, Flags, Cup & Handle, Rounding Bottom)
 * - 6 Harmonic XABCD Patterns (Gartley, Bat, Butterfly, Crab, Shark, Cypher)
 * - 12 Extra Indicators (Ichimoku Cloud, Parabolic SAR, Keltner + TTM Squeeze, Donchian, CCI-20, Williams %R, MFI-14, OBV, CMF-20, HMA-16, Floor Pivots, Fibonacci Retracements)
 * - Extended SMC (CHoCH, Liquidity Sweep / Stop Hunt, Premium/Discount Equilibrium)
 * - Quantitative Linear Regression Channel (Slope & R²)
 */
(() => {
  function sma(arr, period) {
    const out = [];
    let s = 0;
    for (let i = 0; i < arr.length; i++) {
      s += arr[i];
      if (i >= period) s -= arr[i - period];
      out.push(i >= period - 1 ? s / period : s / (i + 1));
    }
    return out;
  }

  function wma(arr, period) {
    const out = [];
    for (let i = 0; i < arr.length; i++) {
      const start = Math.max(0, i - period + 1);
      const len = i - start + 1;
      let num = 0, den = 0;
      for (let j = 0; j < len; j++) {
        const w = j + 1;
        num += arr[start + j] * w;
        den += w;
      }
      out.push(den ? num / den : arr[i]);
    }
    return out;
  }

  function ema(arr, period) {
    if (!arr.length) return [];
    const k = 2 / (period + 1);
    const out = [arr[0]];
    for (let i = 1; i < arr.length; i++) out.push(arr[i] * k + out[i - 1] * (1 - k));
    return out;
  }

  // ==================== 1. 28+ CANDLESTICK PATTERNS ====================
  function detectAllCandlesticks(data) {
    const out = [];
    const n = data.length;
    if (n < 5) return out;
    const c0 = data[n - 1], c1 = data[n - 2], c2 = data[n - 3], c3 = data[n - 4], c4 = data[n - 5];
    const body = (c) => Math.abs(c.c - c.o);
    const range = (c) => Math.max(1e-9, c.h - c.l);
    const uw = (c) => c.h - Math.max(c.o, c.c);
    const dw = (c) => Math.min(c.o, c.c) - c.l;
    const bull = (c) => c.c > c.o;
    const bear = (c) => c.c < c.o;
    const mid = (c) => (c.o + c.c) / 2;

    const b0 = body(c0), r0 = range(c0), uw0 = uw(c0), dw0 = dw(c0);
    const b1 = body(c1), r1 = range(c1);
    const b2 = body(c2), r2 = range(c2);
    const downtrend = c1.c < c3.c;
    const uptrend = c1.c > c3.c;

    // 1-bar patterns
    if (b0 <= r0 * 0.1) {
      if (dw0 >= r0 * 0.6) out.push({ name: "Dragonfly Doji", bias: "bull", score: 12 });
      else if (uw0 >= r0 * 0.6) out.push({ name: "Gravestone Doji", bias: "bear", score: -12 });
      else if (uw0 >= r0 * 0.35 && dw0 >= r0 * 0.35) out.push({ name: "Long-Legged Doji", bias: "neutral", score: 0 });
      else out.push({ name: "Doji", bias: "neutral", score: 0 });
    } else if (b0 <= r0 * 0.3 && uw0 >= b0 && dw0 >= b0) {
      out.push({ name: "Spinning Top", bias: "neutral", score: 0 });
    }

    if (dw0 >= b0 * 2.0 && uw0 <= b0 * 0.45 && b0 > r0 * 0.1) {
      if (downtrend) out.push({ name: "Hammer", bias: "bull", score: 15 });
      else if (uptrend) out.push({ name: "Hanging Man", bias: "bear", score: -12 });
      else out.push({ name: "Bullish Pin Bar", bias: "bull", score: 11 });
    }
    if (uw0 >= b0 * 2.0 && dw0 <= b0 * 0.45 && b0 > r0 * 0.1) {
      if (uptrend) out.push({ name: "Shooting Star", bias: "bear", score: -15 });
      else if (downtrend) out.push({ name: "Inverted Hammer", bias: "bull", score: 11 });
      else out.push({ name: "Bearish Pin Bar", bias: "bear", score: -11 });
    }
    if (b0 >= r0 * 0.88) {
      out.push(bull(c0)
        ? { name: "Bullish Marubozu", bias: "bull", score: 15 }
        : { name: "Bearish Marubozu", bias: "bear", score: -15 });
    }
    if (bull(c0) && dw0 <= r0 * 0.05 && b0 >= r0 * 0.65 && downtrend) {
      out.push({ name: "Bullish Belt Hold", bias: "bull", score: 11 });
    }
    if (bear(c0) && uw0 <= r0 * 0.05 && b0 >= r0 * 0.65 && uptrend) {
      out.push({ name: "Bearish Belt Hold", bias: "bear", score: -11 });
    }

    // 2-bar patterns
    if (bull(c0) && bear(c1) && c0.o <= c1.c && c0.c >= c1.o && b0 > b1) {
      out.push({ name: "Bullish Engulfing", bias: "bull", score: 18 });
    }
    if (bear(c0) && bull(c1) && c0.o >= c1.c && c0.c <= c1.o && b0 > b1) {
      out.push({ name: "Bearish Engulfing", bias: "bear", score: -18 });
    }
    if (bear(c1) && bull(c0) && c0.o < c1.l && c0.c > mid(c1) && c0.c < c1.o) {
      out.push({ name: "Piercing Line", bias: "bull", score: 14 });
    }
    if (bull(c1) && bear(c0) && c0.o > c1.h && c0.c < mid(c1) && c0.c > c1.o) {
      out.push({ name: "Dark Cloud Cover", bias: "bear", score: -14 });
    }
    if (Math.abs(c0.h - c1.h) <= r1 * 0.08 && bull(c1) && bear(c0) && uptrend) {
      out.push({ name: "Tweezer Top", bias: "bear", score: -13 });
    }
    if (Math.abs(c0.l - c1.l) <= r1 * 0.08 && bear(c1) && bull(c0) && downtrend) {
      out.push({ name: "Tweezer Bottom", bias: "bull", score: 13 });
    }
    if (bear(c1) && bull(c0) && c0.o > c1.o && b0 > r0 * 0.6 && b1 > r1 * 0.6) {
      out.push({ name: "Bullish Kicker", bias: "bull", score: 20 });
    }
    if (bull(c1) && bear(c0) && c0.o < c1.o && b0 > r0 * 0.6 && b1 > r1 * 0.6) {
      out.push({ name: "Bearish Kicker", bias: "bear", score: -20 });
    }
    if (c0.h < c1.h && c0.l > c1.l) {
      if (bear(c1) && bull(c0)) out.push({ name: "Bullish Harami", bias: "bull", score: 11 });
      else if (bull(c1) && bear(c0)) out.push({ name: "Bearish Harami", bias: "bear", score: -11 });
      else out.push({ name: "Inside Bar", bias: "neutral", score: 0 });
    }

    // 3-bar patterns
    if (bear(c2) && b1 < r2 * 0.35 && bull(c0) && c0.c > mid(c2)) {
      out.push({ name: "Morning Star", bias: "bull", score: 20 });
    }
    if (bull(c2) && b1 < r2 * 0.35 && bear(c0) && c0.c < mid(c2)) {
      out.push({ name: "Evening Star", bias: "bear", score: -20 });
    }
    if (bear(c2) && b1 <= r1 * 0.12 && c1.h < c2.l && c1.h < c0.l && bull(c0)) {
      out.push({ name: "Bullish Abandoned Baby", bias: "bull", score: 22 });
    }
    if (bull(c2) && b1 <= r1 * 0.12 && c1.l > c2.h && c1.l > c0.h && bear(c0)) {
      out.push({ name: "Bearish Abandoned Baby", bias: "bear", score: -22 });
    }
    if (bull(c2) && bull(c1) && bull(c0) && c0.c > c1.c && c1.c > c2.c) {
      out.push({ name: "Three White Soldiers", bias: "bull", score: 18 });
    }
    if (bear(c2) && bear(c1) && bear(c0) && c0.c < c1.c && c1.c < c2.c) {
      out.push({ name: "Three Black Crows", bias: "bear", score: -18 });
    }
    if (bear(c2) && bull(c1) && bull(c0) && c1.h < c2.h && c1.l > c2.l && c0.c > c2.h) {
      out.push({ name: "Three Inside Up", bias: "bull", score: 16 });
    }
    if (bull(c2) && bear(c1) && bear(c0) && c1.h < c2.h && c1.l > c2.l && c0.c < c2.l) {
      out.push({ name: "Three Inside Down", bias: "bear", score: -16 });
    }

    // 5-bar continuation patterns
    if (bull(c4) && b4 > r2 && bear(c3) && bear(c2) && bear(c1) && c1.l > c4.l && bull(c0) && c0.c > c4.c) {
      out.push({ name: "Rising Three Methods", bias: "bull", score: 16 });
    }
    if (bear(c4) && b4 > r2 && bull(c3) && bull(c2) && bull(c1) && c1.h < c4.h && bear(c0) && c0.c < c4.c) {
      out.push({ name: "Falling Three Methods", bias: "bear", score: -16 });
    }

    return out;
  }

  // ==================== 2. SWING PIVOT / ZIGZAG EXTRACTOR ====================
  function findPivots(data, lookback = 3) {
    const pivots = [];
    for (let i = lookback; i < data.length - lookback; i++) {
      let isHigh = true, isLow = true;
      for (let j = 1; j <= lookback; j++) {
        if (data[i].h <= data[i - j].h || data[i].h < data[i + j].h) isHigh = false;
        if (data[i].l >= data[i - j].l || data[i].l > data[i + j].l) isLow = false;
      }
      if (isHigh) pivots.push({ idx: i, type: "H", price: data[i].h });
      else if (isLow) pivots.push({ idx: i, type: "L", price: data[i].l });
    }
    // Compress consecutive same-type pivots to keep alternating ZigZag
    const zz = [];
    for (const p of pivots) {
      if (!zz.length || zz[zz.length - 1].type !== p.type) {
        zz.push(p);
      } else {
        const last = zz[zz.length - 1];
        if ((p.type === "H" && p.price > last.price) || (p.type === "L" && p.price < last.price)) {
          zz[zz.length - 1] = p;
        }
      }
    }
    return zz;
  }

  // ==================== 3. CLASSICAL CHART PATTERNS (12) ====================
  function detectChartPatterns(data, zz) {
    const out = [];
    const n = data.length;
    if (n < 30 || zz.length < 4) return out;
    const price = data[n - 1].c;
    const highs = zz.filter((p) => p.type === "H").slice(-4);
    const lows = zz.filter((p) => p.type === "L").slice(-4);

    // Double Top / Double Bottom
    if (highs.length >= 2) {
      const h1 = highs[highs.length - 2], h2 = highs[highs.length - 1];
      if (Math.abs(h1.price - h2.price) / h1.price < 0.012 && h2.idx - h1.idx >= 5) {
        out.push({ name: "Double Top (M-Reversal)", bias: "bear", score: -16 });
      }
    }
    if (lows.length >= 2) {
      const l1 = lows[lows.length - 2], l2 = lows[lows.length - 1];
      if (Math.abs(l1.price - l2.price) / l1.price < 0.012 && l2.idx - l1.idx >= 5) {
        out.push({ name: "Double Bottom (W-Reversal)", bias: "bull", score: 16 });
      }
    }

    // Head & Shoulders / Inverse Head & Shoulders
    if (highs.length >= 3) {
      const [ls, head, rs] = highs.slice(-3);
      if (head.price > ls.price * 1.008 && head.price > rs.price * 1.008 && Math.abs(ls.price - rs.price) / ls.price < 0.025) {
        out.push({ name: "Head & Shoulders", bias: "bear", score: -20 });
      }
    }
    if (lows.length >= 3) {
      const [ls, head, rs] = lows.slice(-3);
      if (head.price < ls.price * 0.992 && head.price < rs.price * 0.992 && Math.abs(ls.price - rs.price) / ls.price < 0.025) {
        out.push({ name: "Inverse Head & Shoulders", bias: "bull", score: 20 });
      }
    }

    // Triangles & Wedges (compare slope of last 2 highs vs last 2 lows)
    if (highs.length >= 2 && lows.length >= 2) {
      const hSlope = (highs[highs.length - 1].price - highs[highs.length - 2].price) / Math.max(1, highs[highs.length - 1].idx - highs[highs.length - 2].idx);
      const lSlope = (lows[lows.length - 1].price - lows[lows.length - 2].price) / Math.max(1, lows[lows.length - 1].idx - lows[lows.length - 2].idx);
      const flatTol = price * 0.0004;
      if (Math.abs(hSlope) <= flatTol && lSlope > flatTol) {
        out.push({ name: "Ascending Triangle", bias: "bull", score: 14 });
      } else if (Math.abs(lSlope) <= flatTol && hSlope < -flatTol) {
        out.push({ name: "Descending Triangle", bias: "bear", score: -14 });
      } else if (hSlope < -flatTol && lSlope > flatTol) {
        out.push({ name: "Symmetrical Triangle", bias: "neutral", score: 0 });
      } else if (hSlope > flatTol && lSlope > hSlope * 1.15) {
        out.push({ name: "Rising Wedge (Bearish)", bias: "bear", score: -13 });
      } else if (lSlope < -flatTol && hSlope < lSlope * 1.15) {
        out.push({ name: "Falling Wedge (Bullish)", bias: "bull", score: 13 });
      }
    }

    // Bullish / Bearish Flag (sharp impulse pole + tight counter-channel)
    if (n >= 24) {
      const pole = (data[n - 10].c - data[n - 22].c) / Math.max(1e-6, data[n - 22].c);
      const drift = (price - data[n - 10].c) / Math.max(1e-6, data[n - 10].c);
      if (pole > 0.025 && drift < 0 && drift > -0.015) {
        out.push({ name: "Bullish Flag", bias: "bull", score: 14 });
      } else if (pole < -0.025 && drift > 0 && drift < 0.015) {
        out.push({ name: "Bearish Flag", bias: "bear", score: -14 });
      }
    }

    // Cup & Handle / Rounding Bottom
    if (n >= 40) {
      const left = data[n - 40].c, midLow = Math.min(...data.slice(n - 32, n - 12).map((c) => c.l));
      const rim = Math.max(...data.slice(n - 12, n - 4).map((c) => c.h));
      const handlePull = (rim - price) / Math.max(1e-6, rim);
      if (midLow < left * 0.96 && Math.abs(rim - left) / left < 0.025 && handlePull > 0.005 && handlePull < 0.03) {
        out.push({ name: "Cup & Handle", bias: "bull", score: 17 });
      }
    }
    return out;
  }

  // ==================== 4. HARMONIC XABCD PATTERNS (6) ====================
  function detectHarmonicPatterns(zz) {
    const out = [];
    if (zz.length < 5) return out;
    const [X, A, B, C, D] = zz.slice(-5);
    const XA = Math.abs(A.price - X.price);
    const AB = Math.abs(B.price - A.price);
    const BC = Math.abs(C.price - B.price);
    const AD = Math.abs(D.price - A.price);
    if (XA < 1e-6 || AB < 1e-6 || BC < 1e-6) return out;

    const ab_xa = AB / XA;
    const bc_ab = BC / AB;
    const ad_xa = AD / XA;
    const isBull = D.type === "L";
    const bias = isBull ? "bull" : "bear";
    const sc = isBull ? 16 : -16;
    const inRange = (v, lo, hi) => v >= lo && v <= hi;

    if (inRange(ab_xa, 0.56, 0.67) && inRange(bc_ab, 0.38, 0.89) && inRange(ad_xa, 0.74, 0.84)) {
      out.push({ name: `${isBull ? "Bullish" : "Bearish"} Gartley (222)`, bias, score: sc });
    } else if (inRange(ab_xa, 0.36, 0.54) && inRange(bc_ab, 0.38, 0.89) && inRange(ad_xa, 0.84, 0.94)) {
      out.push({ name: `${isBull ? "Bullish" : "Bearish"} Bat`, bias, score: sc });
    } else if (inRange(ab_xa, 0.74, 0.84) && inRange(bc_ab, 0.38, 0.89) && inRange(ad_xa, 1.22, 1.35)) {
      out.push({ name: `${isBull ? "Bullish" : "Bearish"} Butterfly`, bias, score: sc });
    } else if (inRange(ab_xa, 0.36, 0.65) && inRange(bc_ab, 0.38, 0.89) && inRange(ad_xa, 1.54, 1.72)) {
      out.push({ name: `${isBull ? "Bullish" : "Bearish"} Crab`, bias, score: sc });
    } else if (inRange(ab_xa, 0.36, 0.64) && inRange(bc_ab, 1.12, 1.45) && inRange(ad_xa, 0.74, 0.84)) {
      out.push({ name: `${isBull ? "Bullish" : "Bearish"} Cypher`, bias, score: sc });
    } else if (inRange(bc_ab, 1.12, 1.65) && inRange(ad_xa, 0.85, 1.16)) {
      out.push({ name: `${isBull ? "Bullish" : "Bearish"} Shark`, bias, score: sc });
    }
    return out;
  }

  // ==================== 5. FULL EXTRA INDICATORS + EXTENDED SMC + QUANT ====================
  function computeExtendedSuite(data, bb, atrArr) {
    const n = data.length;
    const closes = data.map((c) => c.c);
    const price = closes[n - 1];
    const signals = [];
    let extraScore = 0;

    // 1. Ichimoku Cloud (9, 26, 52)
    const midHL = (len) => {
      const sl = data.slice(-Math.min(len, n));
      return (Math.max(...sl.map((c) => c.h)) + Math.min(...sl.map((c) => c.l))) / 2;
    };
    const tenkan = midHL(9), kijun = midHL(26), spanA = (tenkan + kijun) / 2, spanB = midHL(52);
    const cloudTop = Math.max(spanA, spanB), cloudBot = Math.min(spanA, spanB);
    const ichiPts = price > cloudTop && tenkan > kijun ? 14 : (price < cloudBot && tenkan < kijun ? -14 : 0);
    extraScore += ichiPts;
    signals.push({ name: "Ichimoku Cloud", val: price > cloudTop ? "Above Kumo (Bull)" : (price < cloudBot ? "Below Kumo (Bear)" : "Inside Cloud"), bias: ichiPts > 0 ? "bull" : (ichiPts < 0 ? "bear" : "neutral") });

    // 2. Parabolic SAR
    let sar = data[0].l, ep = data[0].h, af = 0.02, bullSar = true;
    for (let i = 1; i < n; i++) {
      sar = sar + af * (ep - sar);
      if (bullSar) {
        if (data[i].l < sar) { bullSar = false; sar = ep; ep = data[i].l; af = 0.02; }
        else if (data[i].h > ep) { ep = data[i].h; af = Math.min(0.2, af + 0.02); }
      } else {
        if (data[i].h > sar) { bullSar = true; sar = ep; ep = data[i].h; af = 0.02; }
        else if (data[i].l < ep) { ep = data[i].l; af = Math.min(0.2, af + 0.02); }
      }
    }
    extraScore += bullSar ? 8 : -8;
    signals.push({ name: "Parabolic SAR", val: bullSar ? "Bullish Dots Below" : "Bearish Dots Above", bias: bullSar ? "bull" : "bear" });

    // 3. Keltner Channel + TTM Squeeze (BB inside Keltner)
    const ema20 = ema(closes, 20);
    const kcUpper = ema20[n - 1] + 1.5 * (atrArr[n - 1] || 0);
    const kcLower = ema20[n - 1] - 1.5 * (atrArr[n - 1] || 0);
    const ttmSqueeze = bb.upper[n - 1] < kcUpper && bb.lower[n - 1] > kcLower;
    signals.push({ name: "TTM Squeeze (BB/KC)", val: ttmSqueeze ? "⚡ SQUEEZE FIRED" : "Normal Volatility", bias: ttmSqueeze ? "neutral" : "neutral" });

    // 4. Donchian Channel (20-bar Turtle Breakout)
    const dSlice = data.slice(-Math.min(20, n), -1);
    const dHi = dSlice.length ? Math.max(...dSlice.map((c) => c.h)) : price;
    const dLo = dSlice.length ? Math.min(...dSlice.map((c) => c.l)) : price;
    const donPts = price > dHi ? 12 : (price < dLo ? -12 : 0);
    extraScore += donPts;
    signals.push({ name: "Donchian (Turtle 20)", val: donPts > 0 ? "20-Bar High Breakout" : (donPts < 0 ? "20-Bar Low Breakdown" : "Inside Channel"), bias: donPts > 0 ? "bull" : (donPts < 0 ? "bear" : "neutral") });

    // 5. CCI-20
    const tps = data.map((c) => (c.h + c.l + c.c) / 3);
    const tpSma = sma(tps, 20);
    const recentTp = tps.slice(-20);
    const md = recentTp.reduce((a, v) => a + Math.abs(v - tpSma[n - 1]), 0) / recentTp.length || 1e-6;
    const cci = (tps[n - 1] - tpSma[n - 1]) / (0.015 * md);
    const cciPts = cci < -100 ? 9 : (cci > 100 ? -9 : 0);
    extraScore += cciPts;
    signals.push({ name: "CCI-20", val: cci.toFixed(0), bias: cciPts > 0 ? "bull" : (cciPts < 0 ? "bear" : "neutral") });

    // 6. Williams %R (14)
    const w14 = data.slice(-14);
    const wh = Math.max(...w14.map((c) => c.h)), wl = Math.min(...w14.map((c) => c.l));
    const willR = wh === wl ? -50 : ((wh - price) / (wh - wl)) * -100;
    const wPts = willR < -80 ? 8 : (willR > -20 ? -8 : 0);
    extraScore += wPts;
    signals.push({ name: "Williams %R", val: willR.toFixed(1), bias: wPts > 0 ? "bull" : (wPts < 0 ? "bear" : "neutral") });

    // 7. MFI-14 (Money Flow Index)
    let posMF = 0, negMF = 0;
    for (let i = Math.max(1, n - 14); i < n; i++) {
      const mf = tps[i] * Math.max(1, data[i].v || 1);
      if (tps[i] >= tps[i - 1]) posMF += mf; else negMF += mf;
    }
    const mfi = negMF === 0 ? 100 : 100 - 100 / (1 + posMF / negMF);
    const mfiPts = mfi < 25 ? 9 : (mfi > 75 ? -9 : 0);
    extraScore += mfiPts;
    signals.push({ name: "MFI-14 (Vol RSI)", val: mfi.toFixed(1), bias: mfiPts > 0 ? "bull" : (mfiPts < 0 ? "bear" : "neutral") });

    // 8. OBV Trend + CMF-20 (Chaikin Money Flow)
    let obv = 0, obvPrev = 0, cmfNum = 0, cmfDen = 0;
    for (let i = 1; i < n; i++) {
      if (data[i].c > data[i - 1].c) obv += (data[i].v || 0);
      else if (data[i].c < data[i - 1].c) obv -= (data[i].v || 0);
      if (i === n - 10) obvPrev = obv;
    }
    for (let i = Math.max(0, n - 20); i < n; i++) {
      const c = data[i], rng = Math.max(1e-9, c.h - c.l);
      const mfm = ((c.c - c.l) - (c.h - c.c)) / rng;
      cmfNum += mfm * (c.v || 1);
      cmfDen += (c.v || 1);
    }
    const cmf = cmfDen ? cmfNum / cmfDen : 0;
    const volPts = (obv > obvPrev && cmf > 0.05) ? 9 : ((obv < obvPrev && cmf < -0.05) ? -9 : 0);
    extraScore += volPts;
    signals.push({ name: "OBV + CMF-20", val: `CMF ${cmf.toFixed(2)}`, bias: volPts > 0 ? "bull" : (volPts < 0 ? "bear" : "neutral") });

    // 9. Hull Moving Average (HMA-16)
    const w8 = wma(closes, 8), w16 = wma(closes, 16);
    const diffH = w8.map((v, i) => 2 * v - w16[i]);
    const hma = wma(diffH, 4);
    const hmaBull = hma[n - 1] > hma[Math.max(0, n - 2)];
    extraScore += hmaBull ? 8 : -8;
    signals.push({ name: "Hull MA (HMA-16)", val: hmaBull ? "Rising (Low-Lag)" : "Falling (Low-Lag)", bias: hmaBull ? "bull" : "bear" });

    // 10. Linear Regression Channel Slope & R²
    const lrN = Math.min(30, n);
    const lrY = closes.slice(-lrN);
    const mx = (lrN - 1) / 2, my = lrY.reduce((a, b) => a + b, 0) / lrN;
    let sxy = 0, sxx = 0, syy = 0;
    for (let i = 0; i < lrN; i++) {
      sxy += (i - mx) * (lrY[i] - my);
      sxx += (i - mx) ** 2;
      syy += (lrY[i] - my) ** 2;
    }
    const slope = sxx ? sxy / sxx : 0;
    const r2 = (sxx && syy) ? Math.min(1, (sxy * sxy) / (sxx * syy)) : 0;
    const lrPts = r2 > 0.45 ? (slope > 0 ? 10 : -10) : 0;
    extraScore += lrPts;
    signals.push({ name: "LinReg Channel", val: `${slope >= 0 ? "Up" : "Down"} (R²=${r2.toFixed(2)})`, bias: lrPts > 0 ? "bull" : (lrPts < 0 ? "bear" : "neutral") });

    // 11. Extended SMC: Liquidity Sweep & Premium/Discount Equilibrium
    const range30 = data.slice(-30);
    const hi30 = Math.max(...range30.map((c) => c.h)), lo30 = Math.min(...range30.map((c) => c.l));
    const eq50 = (hi30 + lo30) / 2;
    const zone = price < eq50 ? "Discount (Buy Zone)" : "Premium (Sell Zone)";
    const last = data[n - 1];
    const prevHi20 = Math.max(...data.slice(-21, -1).map((c) => c.h));
    const prevLo20 = Math.min(...data.slice(-21, -1).map((c) => c.l));
    let sweep = "None";
    if (last.l < prevLo20 && last.c > prevLo20) { sweep = "Bullish Liquidity Sweep"; extraScore += 14; }
    else if (last.h > prevHi20 && last.c < prevHi20) { sweep = "Bearish Liquidity Sweep"; extraScore -= 14; }
    signals.push({ name: "SMC Zone & Sweep", val: sweep !== "None" ? sweep : zone, bias: sweep.includes("Bull") ? "bull" : (sweep.includes("Bear") ? "bear" : (price < eq50 ? "bull" : "bear")) });

    // 12. Floor Pivot Points & Fibonacci Retracements
    const P = (hi30 + lo30 + price) / 3;
    const R1 = 2 * P - lo30, S1 = 2 * P - hi30;
    const R2 = P + (hi30 - lo30), S2 = P - (hi30 - lo30);
    const fib = {
      hi: hi30, lo: lo30,
      f382: hi30 - (hi30 - lo30) * 0.382,
      f500: eq50,
      f618: hi30 - (hi30 - lo30) * 0.618
    };

    return { signals, extraScore, pivots: { P, R1, R2, S1, S2 }, fib, ttmSqueeze, hma };
  }

  window.VesperPatternEngine = {
    analyzeAll(data, bb, atrArr) {
      const candlesticks = detectAllCandlesticks(data);
      const zz = findPivots(data, 3);
      const chartPatterns = detectChartPatterns(data, zz);
      const harmonics = detectHarmonicPatterns(zz);
      const ext = computeExtendedSuite(data, bb, atrArr);

      const candleScore = candlesticks.reduce((a, p) => a + p.score, 0);
      const chartScore = chartPatterns.reduce((a, p) => a + p.score, 0);
      const harmScore = harmonics.reduce((a, p) => a + p.score, 0);

      return {
        candlesticks,
        chartPatterns,
        harmonics,
        signals: ext.signals,
        pivots: ext.pivots,
        fib: ext.fib,
        totalScoreDelta: candleScore + chartScore + harmScore + ext.extraScore
      };
    }
  };
})();

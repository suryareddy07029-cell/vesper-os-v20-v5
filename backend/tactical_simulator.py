"""VESPER OS v13 — Tactical Monte Carlo & Game-Theory Strategy Simulator (100% Offline)."""

from __future__ import annotations

import random
import statistics
from typing import Any, Dict, List


class TacticalSimulator:
    """Runs offline Monte Carlo outcome simulations and minimax strategic comparisons."""

    def simulate_options(
        self,
        scenario: str,
        options: List[Dict[str, Any]] | None = None,
        trials: int = 1000,
    ) -> Dict[str, Any]:
        opts = options or [
            {"name": "Conservative Path", "mean_return": 12.0, "volatility": 5.0, "cost": 2.0},
            {"name": "Balanced Growth", "mean_return": 24.0, "volatility": 14.0, "cost": 4.0},
            {"name": "Aggressive Moonshot", "mean_return": 42.0, "volatility": 35.0, "cost": 8.0},
        ]
        trials = max(100, min(5000, int(trials)))
        rng = random.Random(42)
        results: List[Dict[str, Any]] = []

        for opt in opts:
            mu = float(opt.get("mean_return", 15.0))
            sigma = max(0.1, float(opt.get("volatility", 10.0)))
            cost = float(opt.get("cost", 0.0))
            samples = sorted(rng.gauss(mu, sigma) - cost for _ in range(trials))
            p5 = samples[int(trials * 0.05)]
            p50 = statistics.median(samples)
            p95 = samples[int(trials * 0.95)]
            win_prob = sum(1 for x in samples if x > 0) / trials
            # Risk-adjusted score (Sharpe-like)
            score = (p50 / (sigma + 1.0)) + (win_prob * 10.0)
            results.append({
                "option": opt.get("name", "Option"),
                "expected_median": round(p50, 2),
                "worst_case_p5": round(p5, 2),
                "best_case_p95": round(p95, 2),
                "success_probability_pct": round(win_prob * 100.0, 1),
                "risk_adjusted_score": round(score, 2),
            })

        ranked = sorted(results, key=lambda r: r["risk_adjusted_score"], reverse=True)
        return {
            "scenario": scenario,
            "trials": trials,
            "recommended_move": ranked[0]["option"],
            "analysis": ranked,
        }

"""Multi-Agent Swarm Orchestrator: Parallel Specialist Agents (Architect, Coder, Researcher, Analyst)."""

import asyncio
from typing import Any, Dict, List

from backend.brain_providers import BrainEngine


SPECIALISTS = {
    "architect": "You are Vesper's Systems & 3D Architect specialist. Output concise structural design specs.",
    "coder": "You are Vesper's Principal Engineer specialist. Output clean implementation steps and key code patterns.",
    "researcher": "You are Vesper's Deep Research specialist. Highlight trade-offs, benchmarks, and best practices.",
    "analyst": "You are Vesper's Risk & Strategy Analyst. Flag costs, edge cases, and security risks.",
}


class SwarmOrchestrator:
    def __init__(self, brain_engine: BrainEngine):
        self.brain_engine = brain_engine

    async def run_swarm(self, objective: str, brain: str, agents: List[str] | None = None) -> Dict[str, Any]:
        selected = agents or ["architect", "coder", "analyst"]

        async def _invoke(role: str) -> Dict[str, str]:
            sys_p = SPECIALISTS.get(role, f"You are Vesper's {role} specialist.")
            res = await self.brain_engine.generate(
                brain=brain,
                user_message=f"Objective: {objective}\nGive a sharp 2-3 bullet brief from your specialist role.",
                system_prompt=sys_p,
                history=[],
            )
            return {"role": role, "status": res["status"], "output": res["reply"]}

        results = await asyncio.gather(*(_invoke(r) for r in selected))
        combined = "\n\n".join(f"[{r['role'].upper()}] {r['output']}" for r in results)
        return {"objective": objective, "agents": results, "summary": combined}

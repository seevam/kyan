"""
Judge agent for post-debate analysis.
"""

import json
from typing import Any, Dict, List, Optional


class JudgeAgent:

    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    def analyze(
        self,
        transcript: str,
        agents: list,
        consensus_score: float,
        key_agreements: List[str],
        rounds: list,
    ) -> Dict[str, Any]:
        if self.llm_client:
            result = self._analyze_with_llm(transcript)
            if result:
                return result
        return self._analyze_heuristically(agents, consensus_score, key_agreements, rounds)

    def _analyze_with_llm(self, transcript: str) -> Optional[Dict[str, Any]]:
        prompt = (
            "Analyze this debate transcript and respond with a JSON object containing exactly these keys:\n"
            "- convergenceTrend (float 0-1): did agents move toward agreement?\n"
            "- genuineConcessions (int): count of substantive position changes\n"
            "- mostEmpathetic (string): name of agent showing most cognitive empathy\n"
            "- keyTurningPointRound (int): round number of key shift, or 0 if none\n"
            "- summary (string): one sentence describing the debate outcome\n\n"
            f"TRANSCRIPT:\n{transcript[:4000]}"
        )
        try:
            raw = self.llm_client.generate(
                prompt=prompt,
                system="You are an objective debate analyst. Respond with valid JSON only. No markdown."
            )
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            return json.loads(raw.strip())
        except Exception:
            return None

    def _analyze_heuristically(
        self,
        agents: list,
        consensus_score: float,
        key_agreements: List[str],
        rounds: list,
    ) -> Dict[str, Any]:
        convergence = round(min(1.0, consensus_score * 1.2), 4)
        concessions = len(key_agreements)
        most_empathetic = max(agents, key=lambda a: a.memory.empathy_reservoir).name
        turning_point = len(rounds) // 2 if rounds else 0
        outcome = (
            "Consensus reached" if consensus_score >= 0.7
            else "Partial convergence" if consensus_score >= 0.4
            else "Deadlock — fundamental positions remained incompatible"
        )
        return {
            "convergenceTrend": convergence,
            "genuineConcessions": concessions,
            "mostEmpathetic": most_empathetic,
            "keyTurningPointRound": turning_point,
            "summary": outcome,
        }

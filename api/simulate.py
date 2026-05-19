import json
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents import HitlerAgent, GandhiAgent, JinnahAgent
from debates import DebateSimulator
from utils.ollama_client import OllamaClient

_AGENTS = {
    "hitler": HitlerAgent,
    "gandhi": GandhiAgent,
    "jinnah": JinnahAgent,
}


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))

        agent_names = body.get("agents", [])
        topic = body.get("topic", "")
        rounds = int(body.get("rounds", 12))
        summary_only = bool(body.get("summaryOnly", True))
        use_ollama = bool(body.get("useOllama", False))
        model = body.get("model")
        base_url = body.get("baseUrl")

        if len(agent_names) < 2:
            self._json(400, {"error": "Select at least two agents"})
            return
        if not topic:
            self._json(400, {"error": "Topic is required"})
            return

        ollama_client = OllamaClient(base_url=base_url, model=model) if use_ollama else None
        agents = [
            _AGENTS[n.lower()](llm_client=ollama_client)
            for n in agent_names
            if n.lower() in _AGENTS
        ]

        simulator = DebateSimulator(max_rounds=rounds, consensus_threshold=0.7, llm_client=ollama_client)
        result = simulator.debate(
            agents=agents,
            topic=topic,
            initial_context={
                "historical_period": "1940s",
                "context": "High-stakes political negotiation",
                "stakes": "Critical - involves national interests and survival",
                "use_llm": ollama_client is not None,
            },
        )

        payload = {
            "agents": agent_names,
            "topic": topic,
            "status": result.status.value,
            "consensusScore": round(result.consensus_score, 4),
            "rounds": len(result.rounds),
            "durationMinutes": round(result.duration_minutes, 2),
            "agreements": result.key_agreements,
            "disagreements": result.key_disagreements,
            "usedOllama": ollama_client is not None,
            "model": model or os.environ.get("OLLAMA_MODEL"),
            "empathyScores": result.empathy_scores,
            "judgeAnalysis": result.judge_analysis,
        }
        if not summary_only:
            payload["transcript"] = simulator.get_debate_transcript()

        self._json(200, payload)

    def _json(self, status: int, data: dict):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

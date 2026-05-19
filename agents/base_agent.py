"""
Base class for historical figure AI agents.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import json
import math
import random
import re


def _cosine_similarity(a: str, b: str) -> float:
    """Token-level cosine similarity between two strings."""
    ta = a.lower().split()
    tb = b.lower().split()
    if not ta or not tb:
        return 0.0
    fa: Dict[str, int] = {}
    fb: Dict[str, int] = {}
    for w in ta:
        fa[w] = fa.get(w, 0) + 1
    for w in tb:
        fb[w] = fb.get(w, 0) + 1
    vocab = set(fa) | set(fb)
    dot = sum(fa.get(w, 0) * fb.get(w, 0) for w in vocab)
    mag_a = math.sqrt(sum(v * v for v in fa.values()))
    mag_b = math.sqrt(sum(v * v for v in fb.values()))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


class Ideology(Enum):
    FASCISM = "fascism"
    COMMUNISM = "communism"
    CAPITALISM = "capitalism"
    NONVIOLENCE = "nonviolence"
    MUSLIM_NATIONALISM = "muslim_nationalism"
    DEMOCRACY = "democracy"
    AUTHORITARIANISM = "authoritarianism"
    LIBERALISM = "liberalism"
    CONSERVATISM = "conservatism"


@dataclass
class PersonalityTraits:
    assertiveness: float
    cooperativeness: float
    openness_to_change: float
    emotional_stability: float
    dominance: float
    charisma: float
    pragmatism: float
    idealism: float


@dataclass
class HistoricalContext:
    time_period: str
    major_events: List[str]
    cultural_background: str
    education: str
    key_relationships: List[str]
    defining_moments: List[str]


@dataclass
class AgentMemory:
    claims: List[Dict] = field(default_factory=list)
    empathy_reservoir: float = 0.1
    rapport_score: float = 0.0

    def record(self, speaker: str, content: str) -> None:
        self.claims.append({"speaker": speaker, "content": content})
        if len(self.claims) > 8:
            self.claims.pop(0)

    def update_empathy(self, response: str, opponent_names: List[str], red_lines: List[str]) -> None:
        referenced = any(name in response for name in opponent_names)
        hit_red = any(rl.lower() in response.lower() for rl in red_lines)
        if referenced and not hit_red:
            self.empathy_reservoir = min(1.0, self.empathy_reservoir + 0.05)
            self.rapport_score = min(1.0, self.rapport_score + 0.03)
        elif hit_red:
            self.empathy_reservoir = max(0.0, self.empathy_reservoir - 0.05)
        else:
            self.rapport_score = max(0.0, self.rapport_score - 0.01)


class HistoricalAgent(ABC):

    def __init__(
        self,
        name: str,
        ideology: Ideology,
        personality: PersonalityTraits,
        context: HistoricalContext,
        llm_client: Any = None
    ):
        self.name = name
        self.ideology = ideology
        self.personality = personality
        self.context = context
        self.llm_client = llm_client
        self.conversation_history: List[Dict[str, Any]] = []
        self.current_position: Dict[str, Any] = {}
        self.red_lines: List[str] = []
        self.memory = AgentMemory()

    @abstractmethod
    def generate_response(
        self,
        topic: str,
        other_agents: List['HistoricalAgent'],
        debate_context: Dict[str, Any]
    ) -> str:
        pass

    @abstractmethod
    def evaluate_proposal(
        self,
        proposal: str,
        proposer: 'HistoricalAgent'
    ) -> Dict[str, Any]:
        pass

    def update_position(self, new_position: Dict[str, Any]) -> None:
        self.current_position.update(new_position)

    def add_to_history(self, speaker: str, content: str, context: Dict[str, Any]) -> None:
        self.conversation_history.append({
            'speaker': speaker,
            'content': content,
            'context': context,
            'timestamp': len(self.conversation_history)
        })
        self.memory.record(speaker, content)

    def get_personality_prompt(self) -> str:
        history_block = ""
        if self.memory.claims:
            lines = [f"  - {c['speaker']}: {c['content'][:250]}" for c in self.memory.claims]
            history_block = "\n\nConversation so far (last turns):\n" + "\n".join(lines)

        empathy_note = ""
        if self.memory.empathy_reservoir > 0.15:
            empathy_note = (
                "\n\nYou are currently inclined toward understanding the other side. "
                "Acknowledge one of their arguments before making your own."
            )

        red_lines_text = "\n".join(f"- {r}" for r in self.red_lines) if self.red_lines else "None."

        return (
            f'You ARE {self.name}. Speak only as "I". Never refer to yourself by name or in third person.\n\n'
            f"Ideology: {self.ideology.value}\n"
            f"Time period: {self.context.time_period}\n"
            f"Cultural background: {self.context.cultural_background}\n\n"
            f"My personality:\n"
            f"- Assertiveness: {self.personality.assertiveness}\n"
            f"- Cooperativeness: {self.personality.cooperativeness}\n"
            f"- Openness to change: {self.personality.openness_to_change}\n"
            f"- Emotional stability: {self.personality.emotional_stability}\n"
            f"- Dominance: {self.personality.dominance}\n"
            f"- Charisma: {self.personality.charisma}\n"
            f"- Pragmatism: {self.personality.pragmatism}\n"
            f"- Idealism: {self.personality.idealism}\n\n"
            f"Key events I lived through: {', '.join(self.context.major_events)}\n"
            f"Moments that define me: {', '.join(self.context.defining_moments)}\n"
            f"My key relationships: {', '.join(self.context.key_relationships)}\n\n"
            f"My non-negotiable red lines:\n{red_lines_text}\n\n"
            f"My current position:\n{json.dumps(self.current_position, indent=2)}"
            f"{history_block}{empathy_note}\n\n"
            f"RULES — follow these strictly:\n"
            f'1. Speak entirely in first person ("I believe…", "In my view…"). '
            f'NEVER write "{self.name} believes" or "{self.name} argues".\n'
            f"2. Do not cite your own prior statements as external evidence. Only engage with claims other agents have made.\n"
            f"3. Do not repeat an argument already made in this conversation. Introduce a new point or respond directly to a specific claim from the transcript above.\n"
            f'4. If you catch yourself writing "{self.name}" as a grammatical subject, stop and rewrite that sentence in first person.\n'
        )

    def generate_llm_response(self, topic: str, debate_context: Dict[str, Any]) -> Optional[str]:
        if not self.llm_client or not debate_context.get("use_llm"):
            return None
        system = (
            f"Act strictly as {self.name} based on the system prompt. "
            "Respond in first person only. Keep responses focused and concise (3–5 sentences). "
            "Do not cite your own prior statements as external evidence. "
            "Do not repeat arguments already made in the conversation."
        )
        prompt = self.get_personality_prompt() + f"\n\nTopic under debate: {topic}\nYour response:"
        for _ in range(2):
            try:
                raw = self.llm_client.generate(prompt=prompt, system=system)
                processed = self._post_process(raw)
                if "[SELF_REF_FLAG]" not in processed:
                    return processed
                system += f' CRITICAL: Do NOT refer to yourself as "{self.name}". Use "I" throughout.'
            except Exception:
                return None
        return raw

    def _post_process(self, response: str) -> str:
        pattern = re.compile(rf'\b{re.escape(self.name)}\b', re.IGNORECASE)
        if len(pattern.findall(response)) > 2:
            return response + "\n[SELF_REF_FLAG]"
        return response

    def _pick_varied_response(self, pool: List[str]) -> str:
        own_prior = [c["content"] for c in self.memory.claims if c["speaker"] == self.name]
        candidates = pool.copy()
        random.shuffle(candidates)
        for candidate in candidates:
            if not any(_cosine_similarity(candidate, prior) > 0.85 for prior in own_prior):
                return candidate
        return random.choice(pool)

    def willingness_to_compromise(self) -> float:
        positive = (
            self.personality.cooperativeness * 0.35
            + self.personality.openness_to_change * 0.25
            + self.personality.pragmatism * 0.25
            + self.personality.emotional_stability * 0.15
        )
        negative = (
            self.personality.assertiveness * 0.20
            + self.personality.dominance * 0.20
        )
        return max(0.0, min(1.0, positive - negative * 0.5))

    def compromise_note(self) -> str:
        w = self.willingness_to_compromise()
        if w >= 0.7:
            return "\n\nI am prepared to explore meaningful concessions if they respect core principles."
        if w >= 0.45:
            return "\n\nI am open to limited adjustments that serve the broader good."
        return ""

    def evaluate_proposal_generically(self, proposal: str, proposer: 'HistoricalAgent') -> Dict[str, Any]:
        text = proposal.lower()
        for red in self.red_lines:
            if red.lower() in text:
                return {
                    'accept': False,
                    'reasoning': f"Violates red line: {red}",
                    'counter_proposal': "Identify alternatives that avoid breaching fundamental principles"
                }
        ideological = self.calculate_consensus_score(proposer)
        willingness = self.willingness_to_compromise()
        blended = (ideological * 0.5) + (willingness * 0.5)
        if blended >= 0.7:
            return {
                'accept': True,
                'reasoning': 'Compatible with my worldview and acceptable with minor edits',
                'counter_proposal': 'I accept in principle; propose clarifying safeguards for implementation'
            }
        if blended >= 0.45:
            return {
                'accept': True,
                'reasoning': 'Partially aligned; acceptable with conditions',
                'counter_proposal': 'I propose a phased approach with verifiable milestones and mutual guarantees'
            }
        return {
            'accept': False,
            'reasoning': 'Insufficient alignment given my principles and constraints',
            'counter_proposal': 'Consider narrowing scope or introducing confidence-building measures'
        }

    def calculate_consensus_score(self, other_agent: 'HistoricalAgent') -> float:
        ideology_compatibility = self._calculate_ideology_compatibility(other_agent.ideology)
        personality_compatibility = self._calculate_personality_compatibility(other_agent.personality)
        context_compatibility = self._calculate_context_compatibility(other_agent.context)
        return min(1.0, max(0.0,
            ideology_compatibility * 0.4 +
            personality_compatibility * 0.3 +
            context_compatibility * 0.3
        ))

    def _calculate_ideology_compatibility(self, other_ideology: Ideology) -> float:
        compatibility_matrix = {
            Ideology.FASCISM: {Ideology.FASCISM: 1.0, Ideology.AUTHORITARIANISM: 0.7, Ideology.CONSERVATISM: 0.5, Ideology.COMMUNISM: 0.2, Ideology.DEMOCRACY: 0.1, Ideology.LIBERALISM: 0.1, Ideology.NONVIOLENCE: 0.0},
            Ideology.COMMUNISM: {Ideology.COMMUNISM: 1.0, Ideology.AUTHORITARIANISM: 0.6, Ideology.LIBERALISM: 0.3, Ideology.DEMOCRACY: 0.2, Ideology.CONSERVATISM: 0.2, Ideology.FASCISM: 0.2, Ideology.NONVIOLENCE: 0.1},
            Ideology.DEMOCRACY: {Ideology.DEMOCRACY: 1.0, Ideology.LIBERALISM: 0.8, Ideology.CONSERVATISM: 0.6, Ideology.NONVIOLENCE: 0.7, Ideology.COMMUNISM: 0.2, Ideology.AUTHORITARIANISM: 0.1, Ideology.FASCISM: 0.1},
            Ideology.NONVIOLENCE: {Ideology.NONVIOLENCE: 1.0, Ideology.DEMOCRACY: 0.7, Ideology.LIBERALISM: 0.6, Ideology.CONSERVATISM: 0.4, Ideology.COMMUNISM: 0.1, Ideology.AUTHORITARIANISM: 0.0, Ideology.FASCISM: 0.0},
            Ideology.MUSLIM_NATIONALISM: {Ideology.MUSLIM_NATIONALISM: 1.0, Ideology.CONSERVATISM: 0.5, Ideology.AUTHORITARIANISM: 0.4, Ideology.DEMOCRACY: 0.3, Ideology.LIBERALISM: 0.2, Ideology.COMMUNISM: 0.2, Ideology.FASCISM: 0.1, Ideology.NONVIOLENCE: 0.3},
        }
        return compatibility_matrix.get(self.ideology, {}).get(other_ideology, 0.5)

    def _calculate_personality_compatibility(self, other_personality: PersonalityTraits) -> float:
        assertiveness_diff = abs(self.personality.assertiveness - other_personality.assertiveness)
        cooperativeness_diff = abs(self.personality.cooperativeness - other_personality.cooperativeness)
        openness_diff = abs(self.personality.openness_to_change - other_personality.openness_to_change)
        avg_diff = (assertiveness_diff + cooperativeness_diff + openness_diff) / 3
        return 1.0 - avg_diff

    def _calculate_context_compatibility(self, other_context: HistoricalContext) -> float:
        time_compatibility = 1.0 if self.context.time_period == other_context.time_period else 0.5
        cultural_compatibility = 1.0 if self.context.cultural_background == other_context.cultural_background else 0.3
        shared_events = set(self.context.major_events) & set(other_context.major_events)
        event_compatibility = len(shared_events) / max(len(self.context.major_events), len(other_context.major_events), 1)
        return (time_compatibility + cultural_compatibility + event_compatibility) / 3

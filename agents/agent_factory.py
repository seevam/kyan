"""
Factory system for creating custom political agents.
"""

from typing import Dict, List, Any, Optional
from .base_agent import HistoricalAgent, PersonalityTraits, HistoricalContext, Ideology


_DEFAULT_ARGS = [
    "My position on this matter is rooted in the specific historical and ideological context I come from — I am not simply restating principle, I am applying it to the concrete situation before us.",
    "I want to respond to what has actually been said in this debate, not to a caricature of it. What I heard was a genuine concern about [the topic], and I take that seriously even where I disagree with the conclusion.",
    "The argument I find most compelling from the other side is the one about consequences. Let me engage with that directly before restating my own position.",
    "I notice that we are talking past each other because we are using the same words to mean different things. Let me be precise about what I mean when I invoke my core principles here.",
    "My ideology does not give me a simple answer to this question. What it gives me is a framework for asking the right questions — and the right question here is not who is right, but what outcome serves the people most affected.",
    "I am prepared to move on this if the other side can demonstrate that their approach actually achieves the stated goal. Ideology is a tool, not a religion — I use it where it works.",
]


class GenericAgent(HistoricalAgent):
    """
    A generic agent implementation that can be configured for any historical figure.
    Allows dynamic creation of new political agents.
    """
    
    def __init__(
        self,
        name: str,
        ideology: Ideology,
        personality: PersonalityTraits,
        context: HistoricalContext,
        speaking_style: str = "formal",
        response_templates: Optional[Dict[str, str]] = None,
        red_lines: Optional[List[str]] = None,
        llm_client: Any = None
    ):
        super().__init__(name, ideology, personality, context, llm_client)
        self.speaking_style = speaking_style
        self.response_templates = response_templates or {}
        self.red_lines = red_lines or []
        
    def generate_response(self, topic, other_agents, debate_context) -> str:
        llm = self.generate_llm_response(topic, debate_context)
        if llm:
            return llm
        opponent_names = [agent.name for agent in other_agents if agent.name != self.name]
        opponents_str = ", ".join(opponent_names) if opponent_names else "my colleagues"
        if topic in self.response_templates:
            return self.response_templates[topic].format(opponents=opponents_str, name=self.name)
        return self._generate_default_response(topic, opponents_str)
    
    def evaluate_proposal(self, proposal: str, proposer: HistoricalAgent) -> Dict[str, Any]:
        """Evaluate a proposal from another agent."""
        
        # Check red lines first
        for red_line in self.red_lines:
            if red_line.lower() in proposal.lower():
                return {
                    'accept': False,
                    'reasoning': f'This proposal violates my fundamental principle: {red_line}',
                    'counter_proposal': f'I cannot accept this as it conflicts with my non-negotiable position on {red_line}'
                }
        
        # Check ideology compatibility
        compatibility = self.calculate_consensus_score(proposer)
        
        if compatibility >= 0.6:
            return {
                'accept': True,
                'reasoning': 'The proposal aligns with my worldview and ideology',
                'counter_proposal': 'Let me enhance this proposal by adding my perspective'
            }
        elif compatibility >= 0.3:
            return {
                'accept': True,
                'reasoning': 'The proposal has merit, though it differs from my preferred approach',
                'counter_proposal': 'I could accept this with some modifications'
            }
        else:
            return {
                'accept': False,
                'reasoning': 'The proposal is incompatible with my fundamental beliefs',
                'counter_proposal': 'I propose a fundamentally different approach'
            }
    
    def _generate_default_response(self, topic: str, opponents: str) -> str:
        return self._pick_varied_response(_DEFAULT_ARGS)


def create_agent(
    name: str,
    ideology: str,
    personality_traits: Dict[str, float],
    time_period: str,
    major_events: List[str],
    cultural_background: str,
    education: str = "",
    key_relationships: List[str] = None,
    defining_moments: List[str] = None,
    red_lines: List[str] = None,
    speaking_style: str = "formal",
    response_templates: Dict[str, str] = None
) -> HistoricalAgent:
    """
    Factory function to create a new political agent.
    
    Args:
        name: Name of the historical figure
        ideology: Political ideology (fascism, communism, democracy, etc.)
        personality_traits: Dictionary of personality trait scores (0.0-1.0)
        time_period: Historical time period
        major_events: List of major historical events
        cultural_background: Cultural and ethnic background
        education: Educational background
        key_relationships: Important relationships
        defining_moments: Key defining moments in their life
        red_lines: Non-negotiable positions
        speaking_style: Communication style (formal, informal, etc.)
        response_templates: Custom response templates for specific topics
    
    Returns:
        A configured HistoricalAgent instance
    
    Example:
        >>> agent = create_agent(
        ...     name="Winston Churchill",
        ...     ideology="democracy",
        ...     personality_traits={
        ...         "assertiveness": 0.85,
        ...         "cooperativeness": 0.5,
        ...         "openness_to_change": 0.4,
        ...         "emotional_stability": 0.7,
        ...         "dominance": 0.8,
        ...         "charisma": 0.9,
        ...         "pragmatism": 0.8,
        ...         "idealism": 0.7
        ...     },
        ...     time_period="1940s",
        ...     major_events=["World War II", "Battle of Britain", "Nazi Germany"],
        ...     cultural_background="British, aristocratic"
        ... )
    """
    
    # Convert ideology string to enum
    ideology_map = {
        "fascism": Ideology.FASCISM,
        "communism": Ideology.COMMUNISM,
        "capitalism": Ideology.CAPITALISM,
        "nonviolence": Ideology.NONVIOLENCE,
        "muslim_nationalism": Ideology.MUSLIM_NATIONALISM,
        "democracy": Ideology.DEMOCRACY,
        "authoritarianism": Ideology.AUTHORITARIANISM,
        "liberalism": Ideology.LIBERALISM,
        "conservatism": Ideology.CONSERVATISM
    }
    
    ideology_enum = ideology_map.get(ideology.lower(), Ideology.DEMOCRACY)
    
    # Create personality traits
    personality = PersonalityTraits(
        assertiveness=personality_traits.get("assertiveness", 0.5),
        cooperativeness=personality_traits.get("cooperativeness", 0.5),
        openness_to_change=personality_traits.get("openness_to_change", 0.5),
        emotional_stability=personality_traits.get("emotional_stability", 0.5),
        dominance=personality_traits.get("dominance", 0.5),
        charisma=personality_traits.get("charisma", 0.5),
        pragmatism=personality_traits.get("pragmatism", 0.5),
        idealism=personality_traits.get("idealism", 0.5)
    )
    
    # Create historical context
    context = HistoricalContext(
        time_period=time_period,
        major_events=major_events or [],
        cultural_background=cultural_background,
        education=education,
        key_relationships=key_relationships or [],
        defining_moments=defining_moments or []
    )
    
    # Create and return the agent
    agent = GenericAgent(
        name=name,
        ideology=ideology_enum,
        personality=personality,
        context=context,
        speaking_style=speaking_style,
        response_templates=response_templates,
        red_lines=red_lines,
        llm_client=None
    )
    
    return agent


def load_agent_from_config(config: Dict[str, Any]) -> HistoricalAgent:
    """
    Load an agent from a configuration dictionary.
    
    Args:
        config: Dictionary containing agent configuration
    
    Returns:
        A configured HistoricalAgent instance
    
    Example:
        >>> config = {
        ...     "name": "Winston Churchill",
        ...     "ideology": "democracy",
        ...     "personality": {"assertiveness": 0.85, ...},
        ...     "context": {"time_period": "1940s", ...}
        ... }
        >>> agent = load_agent_from_config(config)
    """
    
    return create_agent(
        name=config.get("name", "Unknown"),
        ideology=config.get("ideology", "democracy"),
        personality_traits=config.get("personality", {}),
        time_period=config.get("context", {}).get("time_period", ""),
        major_events=config.get("context", {}).get("major_events", []),
        cultural_background=config.get("context", {}).get("cultural_background", ""),
        education=config.get("context", {}).get("education", ""),
        key_relationships=config.get("context", {}).get("key_relationships", []),
        defining_moments=config.get("context", {}).get("defining_moments", []),
        red_lines=config.get("red_lines", []),
        speaking_style=config.get("speaking_style", "formal"),
        response_templates=config.get("response_templates", {})
    )

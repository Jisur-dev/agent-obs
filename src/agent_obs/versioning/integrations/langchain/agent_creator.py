"""LangChain agent creation."""

from types import SimpleNamespace

from langchain.agents import create_agent

from .adapter import LangChainConfigurationAdapter


class AgentCreator:
    """Create LangChain agents and version their configurations."""

    def __init__(self, persistence):
        self.persistence = persistence
       

    def create(
        self,
        model,
        tools=None,
        system_prompt=None,
        **kwargs,
    ):
        """Create a LangChain agent and save its configuration version."""

        tools = list(tools) if tools is not None else []

        agent_source = SimpleNamespace(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
        )
        agent_configuration = LangChainConfigurationAdapter().to_agent_configuration(agent_source)

        agent = create_agent(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
            **kwargs,
        )
        self.persistence.save(agent_configuration)

        return agent
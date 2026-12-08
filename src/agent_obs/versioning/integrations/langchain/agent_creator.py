"""LangChain agent creation."""

from langchain.agents import create_agent

from agent_obs.versioning.artifact import (
    AgentConfiguration,
    PromptArtifact,
)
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

        configuration = LangChainConfigurationAdapter.extract(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
        )

        prompt = PromptArtifact(
            system_prompt=configuration["system_prompt"],
            examples=configuration["examples"],
            tools=configuration["tools"],
            model=configuration["model"],
            model_parameters=configuration["model_parameters"],
        )

        agent_configuration = AgentConfiguration(prompt=prompt)

        agent = create_agent(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
            **kwargs,
        )
        self.persistence.save(agent_configuration)

        return agent

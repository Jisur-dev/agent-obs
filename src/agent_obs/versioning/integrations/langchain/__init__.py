from .agent_creator import AgentCreator
from .adapter import LangChainConfigurationAdapter
from ...persistence import create_default_persistence


def create_agent_obs(model, tools=None, system_prompt=None, **kwargs):
    persistence = create_default_persistence()

    try:
        creator = AgentCreator(persistence)

        return creator.create(
            model=model,
            tools=tools,
            system_prompt=system_prompt,
            **kwargs,
        )
    finally:
        persistence.close()


__all__ = [
    "create_agent_obs",
    "AgentCreator",
    "LangChainConfigurationAdapter",
]

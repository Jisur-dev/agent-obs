
"""Public factory and wrapper for Agent-Obs LangChain integration."""

from typing import Any

from langchain.agents import create_agent
from agent_obs.tracing.trace_graph.enums import NodeType
from .extractors import extract_agent_input, extract_agent_output
from agent_obs.tracing.run_context import tracing_scope
from agent_obs.tracing.tracer import Tracer

from .middleware import AgentObsMiddleware


class AgentObsAgent:
    """Wrap a LangChain agent with optional execution tracing."""

    def __init__(self, agent: Any, tracer: Tracer) -> None:
        self._agent = agent
        self.tracer = tracer

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        """Run the agent normally, without Agent-Obs tracing."""
        return self._agent.invoke(*args, **kwargs)

    def invoke_agent_obs(self, *args: Any, **kwargs: Any) -> Any:
        """Run the agent with Agent-Obs execution tracing enabled."""

        with tracing_scope():
            input_data = extract_agent_input(args[0]) if args else None

            with self.tracer.span(
                NodeType.AGENT,
                input_data=input_data,
            ) as node:
                response = self._agent.invoke(*args, **kwargs)
                node.set_output(extract_agent_output(response))
                return response


def create_agent_obs(
    model: Any,
    tools: Any = None,
    system_prompt: Any = None,
    *,
    tracer: Tracer | None = None,
    **agent_kwargs: Any,
) -> AgentObsAgent:
    """Create a LangChain agent instrumented with Agent-Obs middleware."""
    
    if "middleware" in agent_kwargs:
        raise ValueError(
            "Agent-Obs manages middleware internally. "
            "Do not pass middleware to create_agent_obs()."
    )

    tracer = tracer or Tracer()
    middleware = AgentObsMiddleware(tracer=tracer)

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
        middleware=[middleware],
        **agent_kwargs,
    )

    return AgentObsAgent(agent, tracer)

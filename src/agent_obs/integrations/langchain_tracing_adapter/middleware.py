"""LangChain middleware adapter: maps LangChain agent hooks to Agent-Obs spans.

Uses the ContextVar-backed run state from ``agent_obs.tracing.run_context``
so a single middleware instance can be reused safely across concurrent runs.
"""

from __future__ import annotations

from typing import Any
from langchain.agents.middleware import AgentMiddleware
from agent_obs.tracing.run_context import is_tracing_enabled
from agent_obs.tracing.trace_graph.enums import NodeType
from agent_obs.tracing.tracer import Tracer
from contextvars import ContextVar


from .extractors import (
    extract_agent_input,
    extract_agent_output,
    extract_model_config,
    extract_prompt,
    extract_prompt_hash,
    extract_tool_data,
)




class AgentObsMiddleware(AgentMiddleware):
 
    def __init__(self, tracer: Tracer | None = None) -> None:
        super().__init__()
        self.tracer = tracer or Tracer()

        self._agent_handles: ContextVar[tuple[Any, ...]] = ContextVar(
            f"agent_obs_agent_handles_{id(self)}",
            default=(),
        )

    # -- AGENT lifecycle (split across two hooks) ---------------------------

    def before_agent(self, state: Any, runtime: Any) -> None:
        pass
        
    def after_agent(self, state: Any, runtime: Any) -> None:
        pass
        
    # -- LLM calls ----------------------------------------------------------

    
    def wrap_model_call(self, request: Any, handler: Any) -> Any:

        if not is_tracing_enabled():
            return handler(request)

        config = extract_model_config(request)
        prompt = extract_prompt(request)

        with self.tracer.span(
            NodeType.LLM_CALL,
            input_data={"messages": prompt},
            prompt_hash=extract_prompt_hash(request),
            model=config.get("model"),
            temperature=config.get("temperature"),
            seed=config.get("seed"),
        ) as node:

            response = handler(request)

            node.set_output(response)

            return response


    # -- TOOL calls (catch → record → re-raise) -----------------------------

    def wrap_tool_call(self, request: Any, handler: Any) -> Any:
        if not is_tracing_enabled():
            return handler(request)

        tool_data = extract_tool_data(request)

        with self.tracer.span(
            NodeType.TOOL_CALL,
            input_data={
                "tool_call": getattr(request, "tool_call", None),
            },
            tool_parameters=tool_data,
            ) as node:  
            result = handler(request)
            node.set_output(result)
            node.tool_result = result
            
  

            return result
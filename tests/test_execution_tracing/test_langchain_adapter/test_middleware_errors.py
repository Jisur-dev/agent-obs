
import pytest

from agent_obs.tracing.tracer import Tracer
from agent_obs.tracing.trace_graph.enums import NodeType
from agent_obs.tracing.run_context import tracing_scope
from agent_obs.integrations.langchain_tracing_adapter.middleware import (
    AgentObsMiddleware,
)
from .test_extractors import MockToolRequest


def test_tool_error_is_recorded_and_raised():
    tracer = Tracer()
    middleware = AgentObsMiddleware(tracer)

    class MockState:
        messages = []

    def failing_tool(request):
        raise ValueError("Calculator broke!")

    tool_req = MockToolRequest("calc", {})

    with tracing_scope():
        # Start agent
        middleware.before_agent(MockState(), None)

        # Verify the exception is re-raised
        with pytest.raises(ValueError, match="Calculator broke!"):
            middleware.wrap_tool_call(tool_req, failing_tool)

        # Finish agent
        middleware.after_agent(MockState(), None)

        # Verify the exception was recorded
        graph = list(tracer.tracing_repository.graphs.values())[0]

        tool_node = next(
            n for n in graph.nodes.values()
            if n.node_type == NodeType.TOOL_CALL
        )

        assert tool_node.exception is not None
        assert "Calculator broke!" in str(tool_node.exception)

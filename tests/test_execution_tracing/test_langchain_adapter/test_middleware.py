
from agent_obs.tracing.tracer import Tracer
from agent_obs.tracing.trace_graph.enums import NodeType
from agent_obs.tracing import run_context
from agent_obs.tracing.run_context import tracing_scope

from agent_obs.tracing.trace_graph.enums import NodeType

from agent_obs.integrations.langchain_tracing_adapter.middleware import (
    AgentObsMiddleware,
)

from .test_extractors import (
    MockModelRequest,
    MockMessage,
    MockToolRequest,
    MockTool,
)


def test_middleware_creates_correct_tree():
    tracer = Tracer()
    middleware = AgentObsMiddleware(tracer)

    class MockState:
        messages = [MockMessage("human", "Do math")]

    with tracing_scope():
    # The factory wrapper owns the AGENT span.
        with tracer.span(
            NodeType.AGENT,
            input_data={"message": "Do math"},
        ):

            # Simulate LLM call
            req = MockModelRequest(
                messages=MockState.messages,
                tools=[MockTool("calc")],
            )

            def mock_llm_handler(request):
                return "I will use the calculator."

            middleware.wrap_model_call(req, mock_llm_handler)

            # Simulate tool call
            tool_req = MockToolRequest("calc", {"x": 1})

            def mock_tool_handler(request):
                return "2"

            middleware.wrap_tool_call(tool_req, mock_tool_handler)

    # Assertions
    assert run_context.get_current() is None
    assert len(tracer.tracing_repository.graphs) == 1

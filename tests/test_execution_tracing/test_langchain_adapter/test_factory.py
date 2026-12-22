
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from agent_obs.integrations.langchain_tracing_adapter import create_agent_obs
from agent_obs.tracing.trace_graph.enums import NodeType


class BindableFakeListChatModel(FakeListChatModel):
    """Fake model that supports LangChain's tool-binding interface."""

    def bind_tools(self, tools, **kwargs):
        return self


def test_factory_creates_agent_and_traces_execution():
    model = BindableFakeListChatModel(
        responses=["Hello from the fake model!"]
    )

    agent = create_agent_obs(
        model=model,
        tools=[],
        system_prompt="You are a helpful assistant.",
    )

    user_input = {
        "messages": [
            {"role": "user", "content": "Hello"}
        ]
    }

    # 1. Normal invocation must NOT create a trace.
    normal_response = agent.invoke(user_input)

    assert normal_response is not None
    assert agent.tracer.get_graph() is None

    # 2. Invocation with Agent-Obs must create a trace.
    traced_response = agent.invoke_agent_obs(user_input)

    assert traced_response is not None

    graph = agent.tracer.get_graph()

    assert graph is not None
    assert graph.validate_consistency()

    # 3. Check the recorded node types.
    node_types = [
        node.node_type
        for node in graph.nodes.values()
    ]

    assert NodeType.AGENT in node_types
    assert NodeType.LLM_CALL in node_types

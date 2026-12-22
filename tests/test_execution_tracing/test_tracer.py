
import sys
from pathlib import Path

import pytest

# Ensure project root is in Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_obs.tracing.trace_graph.enums import NodeType, EdgeType
from agent_obs.tracing.tracer import Tracer
from agent_obs.tracing.helpers.trace_edge_helper import TraceEdgeHelper


@pytest.fixture
def tracer_instance():
    """Provides a Tracer using the real in-memory repository."""
    return Tracer()


def test_trace_agent_execution_flow(tracer_instance):
    """Test that an agent trace creates a root node."""

    with tracer_instance.trace("run_agent", NodeType.AGENT) as node:
        result = "Processed: Test Query"
        node.set_output(result)

    assert result == "Processed: Test Query"

    graph = tracer_instance.get_graph()

    assert len(graph.nodes) == 1

    saved_node = next(iter(graph.nodes.values()))

    assert saved_node.node_type == NodeType.AGENT
    assert saved_node.parent_id is None
    assert saved_node.latency_ms >= 0
    assert "run_agent" in saved_node.tags

    assert saved_node.node_id in graph.nodes
    assert graph.root_node_id == saved_node.node_id


def test_trace_tool_call_metadata(tracer_instance):
    """Test tool parameters, result, output, and node type."""

    with tracer_instance.span(
        NodeType.TOOL_CALL,
        tool_parameters={"a": 5, "b": 3},
    ) as node:
        result = 5 * 3
        node.tool_result = result
        node.set_output(result)

    graph = tracer_instance.get_graph()

    assert len(graph.nodes) == 1

    saved_node = next(iter(graph.nodes.values()))

    assert saved_node.node_type == NodeType.TOOL_CALL
    assert saved_node.tool_parameters == {"a": 5, "b": 3}
    assert saved_node.tool_result == 15
    assert saved_node.output_data == 15
    assert saved_node.latency_ms >= 0


def test_trace_llm_call_metadata_extraction(tracer_instance):
    """Test LLM model and temperature metadata."""

    with tracer_instance.span(
        NodeType.LLM_CALL,
        model="gpt-4o-mini",
        temperature=0.2,
    ) as node:
        result = "Generated response"
        node.set_output(result)

    graph = tracer_instance.get_graph()

    assert len(graph.nodes) == 1

    saved_node = next(iter(graph.nodes.values()))

    assert saved_node.node_type == NodeType.LLM_CALL
    assert saved_node.model == "gpt-4o-mini"
    assert saved_node.temperature == 0.2
    assert saved_node.output_data == "Generated response"
    assert saved_node.latency_ms >= 0


def test_nested_execution_tree(tracer_instance):
    """Test automatic parent-child relationships."""

    with tracer_instance.span(NodeType.AGENT) as agent_node:

        with tracer_instance.span(
            NodeType.TOOL_CALL,
            tool_parameters={"item_id": "123"},
        ) as tool_node:
            data = "Item 123"
            tool_node.tool_result = data
            tool_node.set_output(data)

        with tracer_instance.span(
            NodeType.LLM_CALL,
            model="gpt-4o-mini",
        ) as llm_node:
            summary = f"Summary of {data}"
            llm_node.set_output(summary)

    assert summary == "Summary of Item 123"

    graph = tracer_instance.get_graph()

    assert len(graph.nodes) == 3

    assert agent_node.parent_id is None
    assert tool_node.parent_id == agent_node.node_id
    assert llm_node.parent_id == agent_node.node_id

    assert graph.root_node_id == agent_node.node_id

    children = graph.children(agent_node.node_id)
    child_ids = {node.node_id for node in children}

    assert tool_node.node_id in child_ids
    assert llm_node.node_id in child_ids

    assert graph.validate_consistency()


def test_exception_handling(tracer_instance):
    """Test that exceptions are recorded and re-raised."""

    with pytest.raises(
        ValueError,
        match="Database connection failed",
    ):
        with tracer_instance.span(NodeType.TOOL_CALL):
            raise ValueError("Database connection failed")

    graph = tracer_instance.get_graph()

    assert len(graph.nodes) == 1

    saved_node = next(iter(graph.nodes.values()))

    assert saved_node.exception is not None
    assert "ValueError" in saved_node.exception
    assert "Database connection failed" in saved_node.exception
    assert saved_node.latency_ms >= 0


def test_tool_exception_is_not_swallowed(tracer_instance):
    """Test that the original exception reaches the caller."""

    with pytest.raises(ZeroDivisionError):
        with tracer_instance.span(NodeType.TOOL_CALL):
            10 / 0

    graph = tracer_instance.get_graph()

    assert len(graph.nodes) == 1

    saved_node = next(iter(graph.nodes.values()))

    assert saved_node.exception is not None
    assert "ZeroDivisionError" in saved_node.exception


def test_llm_runtime_parameters(tracer_instance):
    """Test that LLM runtime metadata is recorded."""

    with tracer_instance.span(
        NodeType.LLM_CALL,
        model="test-model",
        temperature=0.3,
        seed=123,
    ) as node:
        node.set_output("response")

    graph = tracer_instance.get_graph()

    saved_node = next(iter(graph.nodes.values()))

    assert saved_node.node_type == NodeType.LLM_CALL
    assert saved_node.model == "test-model"
    assert saved_node.temperature == 0.3
    assert saved_node.seed == 123
    assert saved_node.output_data == "response"


def test_edge_serialization(tracer_instance):
    """Test serialization and restoration of a parent-child edge."""

    with tracer_instance.span(NodeType.AGENT):
        with tracer_instance.span(NodeType.TOOL_CALL):
            pass

    graph = tracer_instance.get_graph()

    assert len(graph.nodes) == 2
    assert len(graph.edges) == 1

    edge = graph.edges[0]

    data = TraceEdgeHelper.to_dict(edge)

    assert data["source_id"] == edge.source_id
    assert data["target_id"] == edge.target_id
    assert data["edge_type"] == EdgeType.PARENT_CHILD.value

    restored_edge = TraceEdgeHelper.from_dict(data)

    assert restored_edge.source_id == edge.source_id
    assert restored_edge.target_id == edge.target_id
    assert restored_edge.edge_type == EdgeType.PARENT_CHILD


def test_multiple_independent_executions(tracer_instance):
    """Test that separate executions create independent run graphs."""

    with tracer_instance.span(NodeType.TOOL_CALL) as first_node:
        first_node.set_output(10)

    first_graph = tracer_instance.get_graph()

    with tracer_instance.span(NodeType.TOOL_CALL) as second_node:
        second_node.set_output(20)

    second_graph = tracer_instance.get_graph()

    assert first_graph.run_id != second_graph.run_id

    assert len(first_graph.nodes) == 1
    assert len(second_graph.nodes) == 1

    assert first_node.parent_id is None
    assert second_node.parent_id is None

    assert first_graph.validate_consistency()
    assert second_graph.validate_consistency()

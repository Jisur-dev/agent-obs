"""Proves the ContextVar-based run state handles parallel tool calls correctly."""

import asyncio

from agent_obs.tracing.run_context import get_current
from agent_obs.tracing.trace_graph.enums import NodeType
from agent_obs.tracing.tracer import Tracer
import sys
import os
# Add the 'src' directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../src')))

from agent_obs.tracing.run_context import get_current
# ... rest of your imports


async def simulate_tool_call(tracer: Tracer, name: str, delay: float) -> str:
    with tracer.span(NodeType.TOOL_CALL, input_data={"name": name}) as node:
        await asyncio.sleep(delay)
        node.set_output(f"result-of-{name}")
    return name


async def run_agent(tracer: Tracer) -> None:
    with tracer.span(NodeType.AGENT, input_data={"task": "fanout"}) as agent_node:
        await asyncio.gather(
            simulate_tool_call(tracer, "tool-a", 0.02),
            simulate_tool_call(tracer, "tool-b", 0.01),
            simulate_tool_call(tracer, "tool-c", 0.03),
        )
        agent_node.set_output("done")


def main() -> None:
    tracer = Tracer()
    asyncio.run(run_agent(tracer))

    assert len(tracer.tracing_repository.graphs) == 1
    run_id, graph = next(iter(tracer.tracing_repository.graphs.items()))

    root = graph.get_node(graph.root_node_id)
    assert root.node_type == NodeType.AGENT

    children = graph.children(root.node_id)
    assert len(children) == 3
    assert all(c.node_type == NodeType.TOOL_CALL for c in children)
    assert all(c.parent_id == root.node_id for c in children)
    assert graph.validate_consistency() is True
    assert get_current() is None

    print("OK — parallel tool calls produced a well-formed tree.")
    print(f"  run_id: {run_id}")
    print(f"  root:   {root.node_type.value} ({root.node_id[:8]}…)")
    for c in children:
        print(f"  child:  {c.node_type.value} ({c.node_id[:8]}…)  parent={c.parent_id[:8]}…")


if __name__ == "__main__":
    main()
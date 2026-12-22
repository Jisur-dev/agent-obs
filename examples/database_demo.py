from agent_obs.tracing.persistence.database import create_tables, get_session
from agent_obs.tracing.persistence.repository import SQLAlchemyTracingRepository
from agent_obs.tracing.trace_graph.execution_graph import ExecutionTree
from agent_obs.tracing.trace_graph.trace_node import TraceNode
from agent_obs.tracing.trace_graph.enums import NodeType


def main() -> None:
    # 1. Create database tables
    create_tables()
    print("Database tables created.")

    # 2. Create fake execution data
    graph = ExecutionTree()

    agent_node = TraceNode(
        node_type=NodeType.AGENT,
        input_data={"message": "Hello, can you help me?"},
        output_data={"status": "started"},
        tags=["demo", "agent"],
    )
    graph.add_node(agent_node)

    llm_node = TraceNode(
        node_type=NodeType.LLM_CALL,
        parent_id=agent_node.node_id,
        model="demo-model",
        temperature=0.2,
        input_data={"prompt": "Say hello"},
        output_data={"response": "Hello!"},
        latency_ms=120.5,
        cost_usd=0.001,
        tags=["demo", "llm"],
    )
    graph.add_node(llm_node)

    tool_node = TraceNode(
        node_type=NodeType.TOOL_CALL,
        parent_id=llm_node.node_id,
        input_data={"query": "weather in Tunis"},
        tool_parameters={"query": "weather in Tunis"},
        tool_result={"result": "Sunny (fake data)"},
        output_data={"status": "success"},
        latency_ms=35.0,
        tags=["demo", "tool"],
    )
    graph.add_node(tool_node)

    # 3. Display data before saving
    print("\n--- Graph before saving ---")
    print("Run ID:", graph.run_id)
    print("Nodes:", len(graph.nodes))
    print("Edges:", len(graph.edges))
    print("Consistency:", graph.validate_consistency())

    # 4. Save and retrieve the graph
    session = get_session()
    try:
        repository = SQLAlchemyTracingRepository(session)

        repository.save(graph)
        print("\nGraph saved successfully.")

        loaded_graph = repository.get(graph.run_id)

        if loaded_graph is None:
            print("ERROR: Graph not found.")
            return

        print("\n--- Graph retrieved from database ---")
        print("Run ID:", loaded_graph.run_id)
        print("Nodes:", len(loaded_graph.nodes))
        print("Edges:", len(loaded_graph.edges))

        for node in loaded_graph.nodes.values():
            print(
                f"Node type: {node.node_type.value} | "
                f"Node ID: {node.node_id} | "
                f"Output: {node.output_data}"
            )

        print("Consistency:", loaded_graph.validate_consistency())

    finally:
        session.close()


if __name__ == "__main__":
    main()

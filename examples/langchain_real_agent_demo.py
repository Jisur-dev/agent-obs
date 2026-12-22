
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool

from agent_obs.integrations.langchain_tracing_adapter import create_agent_obs


@tool
def calculator(expression: str) -> str:
    """Evaluate a basic mathematical expression.

    Use this tool whenever the user asks for a calculation.
    """
    allowed = set("0123456789+-*/(). ")
    if not expression or not set(expression) <= allowed:
        raise ValueError("Invalid mathematical expression")

    result = eval(expression, {"__builtins__": {}}, {})
    return str(result)


def main():
    
    if not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError("Please set the GOOGLE_API_KEY environment variable.")
    
    
    # 1. Create a real Gemini model.
    model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        temperature=0,
    )

    # 2. Create the Agent-Obs agent.
    agent = create_agent_obs(
        model=model,
        tools=[calculator],
        system_prompt=(
            "You are a mathematical assistant. "
            "You MUST use the calculator tool for calculations. "
            "After receiving the result, explain"
        ),
    )

    # 3. Execute a real request with tracing enabled.
    question = "Calculate (1847 * 39) + 256. Use the calculator tool."

    print("\nUSER:", question)

    response = agent.invoke_agent_obs({
        "messages": [{"role": "user", "content": question}]
    })

    print("\nAGENT RESPONSE:")
    print(response["messages"][-1].content)

    # 4. Retrieve the execution graph.
    graph = agent.tracer.get_graph()

    print("\n" + "=" * 55)
    print("AGENT-OBS EXECUTION TRACE")
    print("=" * 55)

    if graph is None:
        print("No execution graph was generated.")
        return

    for node in graph.nodes.values():
        node_type = getattr(node.node_type, "value", node.node_type)

        print(f"\nNode: {node_type}")
        print(f"ID: {node.node_id}")
        print(f"Parent: {node.parent_id}")
        print(f"Latency: {node.latency_ms} ms")

        if node.model:
            print(f"Model: {node.model}")

        if node.prompt_hash:
            print(f"Prompt hash: {node.prompt_hash}")

        if node.tool_parameters:
            print(f"Tool parameters: {node.tool_parameters}")

        if node.tool_result is not None:
            print(f"Tool result: {node.tool_result}")

        if node.exception:
            print(f"Exception: {node.exception}")

    print("\n" + "=" * 55)
    print("GRAPH VALID:", graph.validate_consistency())
    print("TOTAL NODES:", len(graph.nodes))
    print("\n===== EXECUTION TRACE DETAILS =====")

    for node in graph.nodes.values():
        print(f"\nNode type: {node.node_type}")

        if str(node.node_type).upper().endswith("LLM_CALL"):
            print("ACTUAL PROMPT:")
            print(node.input_data)

            print("PROMPT HASH:")
            print(node.prompt_hash)

            print("LLM OUTPUT:")
            print(node.output_data)
        
    print("=" * 55)


if __name__ == "__main__":
    main()

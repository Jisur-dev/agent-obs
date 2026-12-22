from langchain.agents import create_agent
from langchain_core.tools import tool

from agent_obs.tracing import Tracer
from agent_obs.integrations.langchain_tracing_adapter import AgentObsMiddleware


@tool
def search_web(query: str) -> str:
    """Search the web for information."""
    return "The capital of France is Paris."

# --- User initializes the Tracer and Middleware ---
tracer = Tracer()
obs_middleware = AgentObsMiddleware(tracer=tracer)

# --- User creates their agent, passing in the middleware ---
agent = create_agent(
    model="gpt-4o",
    tools=[search_web],
    middleware=[obs_middleware] # <--- ONE LINE OF INTEGRATION
)

# --- User runs the agent ---
response = agent.invoke({"messages": [("user", "What is the capital of France?")]})

# The middleware automatically saved the run when the agent finished.
# The developer can get the last run_id from the tracer.
run_id = list(tracer.tracing_repository.graphs.keys())[0]
graph = tracer.tracing_repository.get(run_id)

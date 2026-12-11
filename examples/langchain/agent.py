
from langchain.agents import create_agent
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from tools import TOOLS

from copy import deepcopy

from agent_obs.versioning.integrations.langchain import create_agent_obs
from agent_obs.versioning.integrations.langchain.adapter import (
    LangChainConfigurationAdapter,
)
from agent_obs.versioning.artifact import (
    AgentConfiguration,
    PromptArtifact,
)
from agent_obs.versioning.fingerprint import FingerprintComputer
load_dotenv()

model = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0.2,        # Lower for deterministic tool selection
    max_tokens=2048,        # Max output tokens (also supports max_output_tokens)
    top_p=0.9,              # Nucleus sampling
    top_k=40,               # Top-k sampling
    timeout=60,             # Request timeout in seconds
    max_retries=2,          # Automatic retries on transient errors
)

tools = TOOLS

system_prompt = """
TOOL SELECTION RULES:

1. Use scientific_calculator for mathematical expressions
   and numerical calculations.

2. Use integral_calculator when the user asks to
   calculate an indefinite or definite integral.

3. Use unit_converter when the user asks to convert
   between measurement units.

4. Use web_search when the user asks for:
   - Current information
   - Recent events or news
   - Information about websites or online resources
   - Facts that require internet research
   -Trending Topics
   -Country politics

5. Do not use web search for simple mathematical
   calculations or unit conversions.

6. Never invent search results or claim you searched
   if you did not call the web_search tool.

7. Explain which tool you used and present its result
   clearly.
"""


# =========================================================
# 1. CREATE AGENT WITH JISUR
# =========================================================

agent = create_agent_obs(
    model=model,
    tools=tools,
    system_prompt=system_prompt,
)

print("\n========== AGENT CREATED ==========")
print(type(agent).__name__)


# =========================================================
# 2. TEST CONFIGURATION EXTRACTION
# =========================================================

configuration = LangChainConfigurationAdapter.extract(
    model=model,
    tools=tools,
    system_prompt=system_prompt,
)

print("\n========== EXTRACTED CONFIGURATION ==========")
print("System prompt:")
print(configuration["system_prompt"])

print("\nModel:")
print(configuration["model"])

print("Model parameters:")
print(configuration["model_parameters"])

print("\nTools:")
for tool_config in configuration["tools"]:
    print(f"- {tool_config['name']}: {tool_config['description']}")





from types import SimpleNamespace

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from tools import TOOLS
from agent_obs.versioning.artifact import AgentConfiguration, PromptArtifact
from agent_obs.versioning.integrations.langchain import create_agent_obs
from agent_obs.versioning.integrations.langchain.adapter import (
    LangChainConfigurationAdapter,
)
from agent_obs.versioning.fingerprint import FingerprintComputer


load_dotenv()


def export_configuration(configuration: AgentConfiguration) -> Path:
    """Export the complete agent configuration to output.md."""

    output_path = Path(__file__).parent / "output.md"

    full_configuration = json.dumps(
        configuration.to_dict(),
        indent=4,
        ensure_ascii=False,
        default=str,
    )

    markdown = f"""# Full Agent Configuration

## Complete Configuration

```json
{full_configuration}
```
"""

    output_path.write_text(markdown, encoding="utf-8")

    return output_path


def main() -> None:
    # =====================================================
    # 1. CONFIGURE LANGCHAIN
    # =====================================================

    model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        temperature=0.2,
        max_tokens=2048,
        top_p=0.9,
        top_k=40,
        timeout=60,
        max_retries=2,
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

4. Use web_search for current information, recent events,
   websites, online resources, trending topics, and politics.

5. Do not use web search for simple mathematical
   calculations or unit conversions.

6. Never invent search results or claim you searched
   if you did not call the web_search tool.

7. Explain which tool you used and present its result clearly.
"""

    # =====================================================
    # 2. CREATE AGENT
    # =====================================================

    agent = create_agent_obs(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
    )

    print("\n========== AGENT CREATED ==========")
    print(type(agent).__name__)

    # =====================================================
    # 3. EXTRACT CONFIGURATION
    # =====================================================

    agent_source = SimpleNamespace(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
    )

    adapter = LangChainConfigurationAdapter()
    configuration = adapter.to_agent_configuration(agent_source)

    prompt = configuration.prompt

    print("\n========== AGENT CONFIGURATION ==========")

    print("\nSystem prompt:")
    print(prompt.system_prompt)

    print("\nModel:")
    print(prompt.model)

    print("\nModel parameters:")
    for name, value in prompt.model_parameters.items():
        print(f"- {name}: {value}")

    print("\nTools:")
    for tool in prompt.tools:
        print(
            f"- {tool.get('name', 'Unknown')}: "
            f"{tool.get('description', '')}"
        )

    print("\nExamples:")
    print(list(prompt.examples))

    print("\n========== FULL CONFIGURATION ==========")
    print(configuration.to_dict())

    # =====================================================
    # 4. COMPUTE FINGERPRINT
    # =====================================================

    fingerprint_computer = FingerprintComputer()

    fingerprint = fingerprint_computer.compute(configuration)

    print("\n========== CONFIGURATION FINGERPRINT ==========")
    print(fingerprint)

    # =====================================================
    # 5. TEST FINGERPRINT DETERMINISM
    # =====================================================

    fingerprint_again = fingerprint_computer.compute(configuration)

    assert fingerprint == fingerprint_again, (
        "Identical configurations should produce identical fingerprints."
    )

    print("\nPASS: Identical configurations produce identical fingerprints.")

    # =====================================================
    # 6. TEST FINGERPRINT SENSITIVITY
    # =====================================================

    modified_prompt = PromptArtifact(
        system_prompt=configuration.prompt.system_prompt + "\nBe concise.",
        examples=configuration.prompt.examples,
        tools=configuration.prompt.tools,
        model=configuration.prompt.model,
        model_parameters=configuration.prompt.model_parameters,
        response_schema=configuration.prompt.response_schema,
        safety_instructions=configuration.prompt.safety_instructions,
        memory_template=configuration.prompt.memory_template,
        retrieval_template=configuration.prompt.retrieval_template,
    )

    modified_configuration = AgentConfiguration(
        prompt=modified_prompt,
        tool_versions=configuration.tool_versions,
        retrieval_strategy=configuration.retrieval_strategy,
        memory_configuration=configuration.memory_configuration,
        guardrails=configuration.guardrails,
        retry_policy=configuration.retry_policy,
        planner_configuration=configuration.planner_configuration,
    )

    modified_fingerprint = fingerprint_computer.compute(
        modified_configuration
    )

    assert fingerprint != modified_fingerprint, (
        "Changing the system prompt should change the fingerprint."
    )

    print("\nPASS: Changing the system prompt changes the fingerprint.")

    print("\n========== FINAL RESULTS ==========")
    print(f"Original fingerprint : {fingerprint}")
    print(f"Modified fingerprint : {modified_fingerprint}")
    print("Determinism test     : PASS")
    print("Sensitivity test     : PASS")


if __name__ == "__main__":
    main()

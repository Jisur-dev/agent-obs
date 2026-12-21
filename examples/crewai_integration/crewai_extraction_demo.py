"""Demo: extract a real CrewAI agent into an AgentConfiguration and version it.

Run from the repo root:  uv run python examples/crewai_extraction_demo.py
No network call is made: the agent is built but never executed.
"""

import difflib
import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

# CrewAI needs some API key to build an LLM object; this one is never used.
os.environ.setdefault("OPENAI_API_KEY", "demo-key-never-used")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from crewai import LLM  
from crewai.tools import tool  

from agent_obs.versioning.artifact import AgentConfiguration  
from agent_obs.versioning.fingerprint import FingerprintComputer  
from agent_obs.versioning.integrations.crewai import (  
    AgentCreator,
    CrewAIAdapter,
)
from agent_obs.versioning.repository import VersionRepository  
from agent_obs.versioning.service import VersioningService  


@tool("Web search")
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web and return the top results for a query."""
    return f"results for {query}"


@tool("Read URL")
def read_url(url: str) -> str:
    """Download a web page and return its text."""
    return f"content of {url}"


def no_empty_answer(output: object) -> tuple[bool, object]:
    """Reject empty answers (a CrewAI function guardrail).

    Args:
        output (object): The agent's answer.

    Returns:
        tuple[bool, object]: ``(is_valid, output)`` as CrewAI expects.
    """
    return bool(str(output).strip()), output


def make_skill_folder() -> str:
    """Create a temporary folder holding one real CrewAI skill.

    Returns:
        str: Path of the folder CrewAI should search for skills.
    """
    root = Path(tempfile.mkdtemp(prefix="demo_skills_"))
    skill = root / "source-checking"
    skill.mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: source-checking\n"
        "description: Verify every claim against two independent sources.\n"
        "---\nAlways cite the sources you used.\n",
        encoding="utf-8",
    )
    return str(root)


def show(title: str) -> None:
    """Print a section header.

    Args:
        title (str): The text of the header.

    Returns:
        None
    """
    print(f"\n{'=' * 8} {title} {'=' * 8}")


def as_json(configuration: AgentConfiguration) -> str:
    """Turn a configuration into readable JSON.

    Args:
        configuration (AgentConfiguration): The configuration to print.

    Returns:
        str: Indented JSON text.
    """
    return json.dumps(asdict(configuration), indent=2, ensure_ascii=False)


def show_versions(service: VersioningService) -> None:
    """Print every saved version with its parent and short fingerprint.

    Args:
        service (VersioningService): The service whose repository to list.

    Returns:
        None
    """
    for number, version in enumerate(service.repository.list_versions(), start=1):
        parent = version.parent_version_id
        print(
            f"  v{number}  id={version.version_id[:8]}  "
            f"fingerprint={version.fingerprint[:12]}  "
            f"parent={'none' if parent is None else parent[:8]}  "
            f"message={version.message!r}"
        )


def main() -> None:
    """Build a real CrewAI agent, extract it, and show how versioning reacts."""
    service = VersioningService(VersionRepository(agent_id="research-agent"))
    skills_folder = make_skill_folder()

    agent_kwargs = {
        "role": "Senior Research Analyst",
        "goal": "Find accurate, well-sourced facts about a topic",
        "backstory": "A careful analyst who never states a claim without a source.",
        "llm": LLM(model="gpt-4o-mini", temperature=0.2, max_tokens=800),
        "tools": [web_search, read_url],
        "guardrail": no_empty_answer,
        "skills": [skills_folder],
        "system_template": "{{ .System }}",
        "inject_date": True,
    }

    show("1. Build a real CrewAI agent (through AgentCreator.create_agent)")
    agent = AgentCreator.create_agent(
        service, author="Anas", message="Initial agent", **agent_kwargs
    )
    print(f"  type returned : {type(agent).__module__}.{type(agent).__name__}")
    print(f"  role          : {agent.role}")
    print(f"  llm object    : {type(agent.llm).__name__} (model={agent.llm.model})")
    print(f"  tools         : {[t.name for t in agent.tools]}")
    print(f"  skills        : {[s.name for s in agent.skills]}")

    show("2. Extracted AgentConfiguration (plain, JSON-safe data)")
    configuration = CrewAIAdapter.to_agent_configuration(agent)
    print(as_json(configuration))

    show("3. Fingerprint (SHA-256 of that configuration)")
    print(" ", FingerprintComputer.compute(configuration))

    show("4. Same agent created again -> no new version")
    AgentCreator.create_agent(
        service, author="Anas", message="Same agent again", **agent_kwargs
    )
    show_versions(service)

    show("5. Change the goal -> new version")
    old_prompt = configuration.prompt.system_prompt
    AgentCreator.create_agent(
        service,
        author="Anas",
        message="More precise goal",
        **{**agent_kwargs, "goal": "Find accurate facts and cite two sources each"},
    )
    show_versions(service)
    new_prompt = service.repository.get_latest().configuration.prompt.system_prompt
    print("\n  What changed in the system prompt:")
    for line in difflib.unified_diff(
        old_prompt.splitlines(), new_prompt.splitlines(), "v1", "v2", lineterm="", n=0
    ):
        print("   ", line)

    show("6. Change the temperature -> another new version")
    AgentCreator.create_agent(
        service,
        author="Anas",
        message="Lower temperature",
        **{
            **agent_kwargs,
            "goal": "Find accurate facts and cite two sources each",
            "llm": LLM(model="gpt-4o-mini", temperature=0.0, max_tokens=800),
        },
    )
    show_versions(service)
    versions = service.repository.list_versions()
    print(
        "\n  model_parameters v2 -> v3:",
        versions[1].configuration.prompt.model_parameters,
        "->",
        versions[2].configuration.prompt.model_parameters,
    )


if __name__ == "__main__":
    main()

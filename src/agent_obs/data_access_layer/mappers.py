
from __future__ import annotations

from typing import TYPE_CHECKING

from agent_obs.versioning.artifact import AgentConfiguration
from agent_obs.versioning.models import ConfigurationRow, VersionRow

if TYPE_CHECKING:
    from agent_obs.versioning.repository import Version


def configuration_to_row(
    configuration: AgentConfiguration,
) -> ConfigurationRow:
    """Convert an AgentConfiguration into a database configuration row."""

    prompt = configuration.prompt

    return ConfigurationRow(
        tool_versions=configuration.tool_versions,
        retrieval_strategy=configuration.retrieval_strategy,
        memory_configuration=configuration.memory_configuration,
        guardrails=configuration.guardrails,
        retry_policy=configuration.retry_policy,
        planner_configuration=configuration.planner_configuration,
        prompt_system_prompt=prompt.system_prompt,
        prompt_examples=list(prompt.examples),
        prompt_tools=list(prompt.tools),
        prompt_model=prompt.model,
        prompt_model_parameters=prompt.model_parameters,
        prompt_response_schema=prompt.response_schema,
        prompt_safety_instructions=prompt.safety_instructions,
        prompt_memory_template=prompt.memory_template,
        prompt_retrieval_template=prompt.retrieval_template,
    )


def configuration_to_domain(row: ConfigurationRow) -> AgentConfiguration:
    """Convert a database configuration row into a domain object."""

    return AgentConfiguration.from_dict(
        {
            "tool_versions": row.tool_versions,
            "retrieval_strategy": row.retrieval_strategy,
            "memory_configuration": row.memory_configuration,
            "guardrails": row.guardrails,
            "retry_policy": row.retry_policy,
            "planner_configuration": row.planner_configuration,
            "prompt": {
                "system_prompt": row.prompt_system_prompt,
                "examples": row.prompt_examples,
                "tools": row.prompt_tools,
                "model": row.prompt_model,
                "model_parameters": row.prompt_model_parameters,
                "response_schema": row.prompt_response_schema,
                "safety_instructions": row.prompt_safety_instructions,
                "memory_template": row.prompt_memory_template,
                "retrieval_template": row.prompt_retrieval_template,
            },
        }
    )


def version_to_row(
    agent_id: str,
    version: Version,
    configuration_id: int,
) -> VersionRow:
    """Convert a domain Version into a database row."""

    return VersionRow(
        version_id=version.version_id,
        agent_id=agent_id,
        parent_version_id=version.parent_version_id,
        configuration_id=configuration_id,
        author=version.author,
        message=version.message,
        created_at=version.created_at,
        fingerprint=version.fingerprint,
    )


def version_to_domain(row: VersionRow) -> Version:
    """Convert a database row into a domain Version."""
    from agent_obs.versioning.repository import Version
    return Version(
        version_id=row.version_id,
        parent_version_id=row.parent_version_id,
        configuration=configuration_to_domain(row.configuration),
        author=row.author,
        message=row.message,
        created_at=row.created_at,
        fingerprint=row.fingerprint,
    )

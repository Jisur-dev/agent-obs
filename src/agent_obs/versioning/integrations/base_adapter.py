
from abc import ABC, abstractmethod
from typing import Any

from versioning.artifact import AgentConfiguration


class BaseConfigurationAdapter(ABC):
    """Base adapter for extracting agent configurations."""

    @abstractmethod
    def extract_model(self, model: object) -> tuple[str, dict[str, Any]]:
        """Extract model name and parameters."""

    @abstractmethod
    def extract_tools(self, tools: list[Any]) -> list[dict[str, Any]]:
        """Extract serializable tool metadata."""

    @abstractmethod
    def extract_system_prompt(self, agent: object) -> str:
        """Extract the agent's system prompt."""

    @abstractmethod
    def to_agent_configuration(
        self, agent: object
    ) -> AgentConfiguration:
        """Convert a framework agent into shared configuration."""

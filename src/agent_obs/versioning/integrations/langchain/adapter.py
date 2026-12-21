
from typing import Any

from agent_obs.versioning.artifact import AgentConfiguration, PromptArtifact
from agent_obs.versioning.integrations.base_adapter import (
    BaseConfigurationAdapter,
)


class LangChainConfigurationAdapter(BaseConfigurationAdapter):
    """Adapt LangChain objects to Jisur's configuration schema."""

    def extract_model(self, model: object) -> tuple[str, dict[str, Any]]:
        """Extract serializable model information."""

        if model is None:
            return "", {}

        if isinstance(model, str):
            return model, {}

        model_name = (
            getattr(model, "model_name", None)
            or getattr(model, "model", None)
            or getattr(model, "model_id", None)
            or type(model).__name__
        )

        parameter_names = (
            "temperature",
            "max_tokens",
            "top_p",
            "frequency_penalty",
            "presence_penalty",
            "seed",
        )

        model_parameters = {}

        for name in parameter_names:
            value = getattr(model, name, None)

            if isinstance(value, (str, int, float, bool, list, dict)):
                if value is not None:
                    model_parameters[name] = value

        return str(model_name), model_parameters

    def extract_tools(self, tools: list[Any]) -> list[dict[str, Any]]:
        """Extract serializable metadata from LangChain tools."""

        extracted_tools = []

        for tool in tools or []:
            if isinstance(tool, dict):
                extracted_tools.append(tool)
                continue

            to_dict = getattr(tool, "to_dict", None)

            if callable(to_dict):
                extracted_tools.append(to_dict())
                continue

            extracted_tools.append({
                "name": getattr(tool, "name", type(tool).__name__),
                "description": getattr(tool, "description", ""),
                "args": getattr(tool, "args", {}),
            })

        return extracted_tools

    def extract_system_prompt(self, agent: object) -> str:
        """Extract the system prompt."""

        return getattr(agent, "system_prompt", "") or ""

    def to_agent_configuration(self, agent: object) -> AgentConfiguration:
        """Convert LangChain configuration into Jisur's schema."""

        model_name, model_parameters = self.extract_model(
            getattr(agent, "model", None)
        )

        prompt = PromptArtifact(
            system_prompt=self.extract_system_prompt(agent),
            examples=[],
            tools=self.extract_tools(getattr(agent, "tools", []) or []),
            model=model_name,
            model_parameters=model_parameters,
        )

        return AgentConfiguration(prompt=prompt)

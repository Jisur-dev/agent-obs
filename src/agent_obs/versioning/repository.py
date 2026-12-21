from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from ..data_access_layer.db import session_scope
from .artifact import AgentConfiguration
from ..data_access_layer.dao import ConfigurationDAO, VersionDAO
from ..data_access_layer.mappers import (
    configuration_to_row,
    version_to_row,
    version_to_domain,
)


@dataclass(frozen=True)
class Version:
    """A single committed snapshot of an agent configuration."""

    version_id: str
    parent_version_id: str | None
    configuration: AgentConfiguration
    author: str
    message: str
    created_at: float
    fingerprint: str


@dataclass
class ConfigurationDiff:
    """The set of field-level changes between two configuration versions."""

    version_a: str
    version_b: str
    changed_fields: dict[str, tuple[object, object]]


class VersionStore(Protocol):
    """Interface for persistent version repositories."""

    agent_id: str

    def save(self, version: Version) -> None: ...

    def get(self, version_id: str) -> Version: ...

    def list_versions(self) -> list[Version]: ...

    def get_latest(self) -> Version | None: ...

    def check_version(self, version: Version) -> bool: ...


class VersionRepository(VersionStore):
    """Repository for persistent agent configuration versions."""

    def __init__(self, agent_id: str, session_factory):
        self.agent_id = agent_id
        self.session_factory = session_factory
        self.configuration_dao = ConfigurationDAO(session_factory)
        self.version_dao = VersionDAO(session_factory)

    def save(self, version: Version) -> None:
        """Save a version, rejecting duplicate IDs and unknown parents."""

        if not self.check_version(version):
            raise ValueError(
                f"Version '{version.version_id}' already exists"
            )

        if version.parent_version_id is not None:
            parent = self.version_dao.get(
                self.agent_id,
                version.parent_version_id,
            )

            if parent is None:
                raise ValueError(
                    f"Parent version '{version.parent_version_id}' "
                    "does not exist"
                )

        with session_scope(self.session_factory) as session:
            configuration_row = configuration_to_row(version.configuration)

            configuration_id = self.configuration_dao.create(
                configuration_row,
                session,
            )

            version_row = version_to_row(
                self.agent_id,
                version,
                configuration_id,
            )

            self.version_dao.create(version_row, session)

    def get(self, version_id: str) -> Version:
        """Retrieve a version belonging to this agent."""

        row = self.version_dao.get(self.agent_id, version_id)

        if row is None:
            raise KeyError(version_id)
    
        return version_to_domain(row)

    def list_versions(self) -> list[Version]:
        """Return this agent's versions in save order."""

        rows = self.version_dao.list_by_agent(self.agent_id)
        return [version_to_domain(row) for row in rows]

    def get_latest(self) -> Version | None:
        """Return this agent's latest saved version, or None."""

        row = self.version_dao.get_latest(self.agent_id)
        return version_to_domain(row) if row is not None else None

    def check_version(self, version: Version) -> bool:
        """Return whether this version ID is available for this agent."""

        return not self.version_dao.exists(
            self.agent_id,
            version.version_id,
        )

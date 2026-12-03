"""Persistence adapter for agent configuration versioning."""

from uuid import uuid4

from .db import init_db, make_engine, make_session_factory
from .repository import SqliteVersionRepository
from .service import VersioningService


class VersioningPersistence:
    """Persist agent configuration versions using SQLite."""

    def __init__(self, agent_id: str | None = None):
        self.engine = make_engine()
        init_db(self.engine)

        session_factory = make_session_factory(self.engine)

        self.repository = SqliteVersionRepository(
            agent_id=agent_id or str(uuid4()),
            session_factory=session_factory,
        )

        self.service = VersioningService(self.repository)

    def save(self, configuration):
        """Save a new configuration version."""
        return self.service.commit(
            configuration=configuration,
            author="unknown",
            message="Automatic configuration snapshot",
        )

    def close(self):
        """Release database resources."""
        self.engine.dispose()


def create_default_persistence(agent_id: str | None = None):
    """Create the default SQLite persistence component."""
    return VersioningPersistence(agent_id=agent_id)

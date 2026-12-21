
from __future__ import annotations

import hashlib
import time
import uuid

from sqlalchemy import func, inspect, select

from agent_obs.data_access_layer.db import (
    init_db,
    make_engine,
    make_session_factory,
)
from agent_obs.versioning.models import (
    ConfigurationRow,
    VersionRow,
)
from agent_obs.data_access_layer.dao import (
    ConfigurationDAO,
    VersionDAO,
)


def create_sample_configuration(name: str) -> ConfigurationRow:
    """Create a realistic sample configuration."""

    return ConfigurationRow(
        tool_versions={
            "search": "1.0.0",
            "calculator": "1.0.0",
        },
        retrieval_strategy={
            "type": "semantic",
            "top_k": 5,
        },
        memory_configuration={
            "enabled": True,
            "type": "short_term",
        },
        guardrails=[
            "No harmful content",
            "Validate tool outputs",
        ],
        retry_policy={
            "max_retries": 3,
            "backoff": "exponential",
        },
        planner_configuration={
            "strategy": "react",
        },
        prompt_system_prompt=f"You are a helpful AI agent: {name}",
        prompt_examples=[
            {
                "input": "What is 2 + 2?",
                "output": "4",
            }
        ],
        prompt_tools=[
            {
                "name": "search",
                "description": "Search for information",
            }
        ],
        prompt_model="gpt-4o-mini",
        prompt_model_parameters={
            "temperature": 0.7,
            "max_tokens": 1000,
        },
        prompt_response_schema={
            "type": "object",
            "properties": {
                "answer": {"type": "string"}
            },
        },
        prompt_safety_instructions="Follow safety guidelines.",
        prompt_memory_template=None,
        prompt_retrieval_template=None,
    )


def create_sample_version(
    agent_id: str,
    version_id: str,
    configuration_id: int,
    parent_version_id: str | None,
    message: str,
) -> VersionRow:
    """Create a sample version linked to a configuration."""

    fingerprint = hashlib.sha256(
        f"{version_id}-{configuration_id}-{message}".encode()
    ).hexdigest()

    return VersionRow(
        version_id=version_id,
        agent_id=agent_id,
        parent_version_id=parent_version_id,
        configuration_id=configuration_id,
        author="database-demo",
        message=message,
        created_at=time.time(),
        fingerprint=fingerprint,
    )


def main() -> None:
    print("\n" + "=" * 55)
    print("             SQLITE DATABASE DEMO")
    print("=" * 55)

    # 1. Create the database engine
    print("\n[1] Initializing database...")

    engine = make_engine(echo=False)

    try:
        if engine.dialect.name != "sqlite":
            raise RuntimeError("This demo requires a SQLite database.")

        database_path = engine.url.database

        if not database_path or database_path == ":memory:":
            raise RuntimeError(
                "Please configure a file-based SQLite DATABASE_URL."
            )

        # 2. Initialize database and tables
        init_db(engine)

        print("    SUCCESS: Database initialized.")
        print(f"    Database location: {database_path}")

        inspector = inspect(engine)
        tables = inspector.get_table_names()

        print("\n[2] Checking database tables...")

        for table in ("configurations", "versions"):
            if table not in tables:
                raise RuntimeError(f"Missing database table: {table}")

            print(f"    SUCCESS: {table} table exists.")

        # 3. Initialize DAOs
        factory = make_session_factory(engine)

        configuration_dao = ConfigurationDAO(factory)
        version_dao = VersionDAO(factory)

        run_id = uuid.uuid4().hex[:12]
        agent_id = f"demo-agent-{run_id}"

        # 4. Insert configurations
        print("\n[3] Inserting configurations...")

        config_1 = create_sample_configuration("Research Agent")
        config_2 = create_sample_configuration("Assistant Agent")

        config_1_id = configuration_dao.create(config_1)
        config_2_id = configuration_dao.create(config_2)

        print(f"    SUCCESS: Configuration ID {config_1_id}")
        print(f"    SUCCESS: Configuration ID {config_2_id}")

        # 5. Insert versions
        print("\n[4] Inserting versions...")

        version_1_id = f"demo-{run_id}-v1"
        version_2_id = f"demo-{run_id}-v2"

        version_1 = create_sample_version(
            agent_id=agent_id,
            version_id=version_1_id,
            configuration_id=config_1_id,
            parent_version_id=None,
            message="Initial agent version",
        )

        version_2 = create_sample_version(
            agent_id=agent_id,
            version_id=version_2_id,
            configuration_id=config_2_id,
            parent_version_id=version_1_id,
            message="Updated agent configuration",
        )

        version_1_seq = version_dao.create(version_1)
        version_2_seq = version_dao.create(version_2)

        print(f"    SUCCESS: Version ID {version_1_id}")
        print(f"    SUCCESS: Version ID {version_2_id}")
        
        # 6. Retrieve actual database records
        print("\n[5] Retrieving stored configurations...")

        for config_id in (config_1_id, config_2_id):
            config = configuration_dao.get(config_id)

            if config is None:
                raise RuntimeError("Configuration retrieval failed.")

            print(f"\n    Configuration sequence: {config.seq}")
            print(f"    Model: {config.prompt_model}")
            print(f"    System prompt: {config.prompt_system_prompt}")

        print("\n[6] Retrieving stored versions...")

        versions = version_dao.list_by_agent(agent_id)

        for version in versions:
            print(f"\n    Version: {version.version_id}")
            print(f"    Agent: {version.agent_id}")
            print(f"    Configuration FK: {version.configuration_id}")
            print(f"    Parent: {version.parent_version_id}")
            print(f"    Message: {version.message}")

        # 7. Verify relationships
        print("\n[7] Verifying foreign-key relationships...")

        for version_id, expected_config_id in (
            (version_1_id, config_1_id),
            (version_2_id, config_2_id),
        ):
            version = version_dao.get(agent_id, version_id)

            if version is None:
                raise RuntimeError("Version retrieval failed.")

            if version.configuration_id != expected_config_id:
                raise RuntimeError("Incorrect configuration relationship.")

            if version.configuration is None:
                raise RuntimeError("Configuration relationship not loaded.")

            print(
                f"    SUCCESS: {version_id} -> "
                f"configuration {version.configuration.seq}"
            )

        # 8. Verify actual SQL table contents
        print("\n[8] Checking actual SQLite table contents...")

        with engine.connect() as connection:
            config_count = connection.execute(
                select(func.count()).select_from(ConfigurationRow)
            ).scalar_one()

            version_count = connection.execute(
                select(func.count()).select_from(VersionRow)
            ).scalar_one()

        print(f"    Total configurations in database: {config_count}")
        print(f"    Total versions in database: {version_count}")

        print("\n" + "=" * 55)
        print("       DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 55 + "\n")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

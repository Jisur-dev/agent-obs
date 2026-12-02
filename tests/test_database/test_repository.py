
from sqlalchemy import create_engine ,select

from sqlalchemy.orm import Session

from agent_obs.tracing.persistence.base import Base
from agent_obs.tracing.persistence.repository import SQLAlchemyTracingRepository
from agent_obs.tracing.trace_graph.enums import NodeType
from agent_obs.tracing.tracer import Tracer
from agent_obs.tracing.persistence.models import Run
from agent_obs.tracing.trace_graph.execution_graph import ExecutionTree

import pytest


def test_sqlalchemy_repository_save_and_get():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = SQLAlchemyTracingRepository(session)
        tracer = Tracer(tracing_repository=repository)

        with tracer.span(NodeType.AGENT) as node:
            node.tags = ["database-test"]

        restored_graph = repository.get(tracer.graph.run_id)

        assert restored_graph is not None
        assert restored_graph.run_id == tracer.graph.run_id
        assert len(restored_graph.nodes) == 1

        restored_node = restored_graph.get_node(node.node_id)
        assert restored_node.node_type == NodeType.AGENT
        assert restored_node.tags == ["database-test"]


def test_sqlalchemy_repository_returns_none_for_unknown_run():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = SQLAlchemyTracingRepository(session)

        assert repository.get("unknown-run") is None


def test_repository_commits_after_save(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = SQLAlchemyTracingRepository(session)
        tracer = Tracer(tracing_repository=repository)

        commit_called = False
        original_commit = session.commit

        def track_commit():
            nonlocal commit_called
            commit_called = True
            original_commit()

        monkeypatch.setattr(session, "commit", track_commit)

        with tracer.span(NodeType.AGENT):
            pass

        assert commit_called

def test_repository_rollbacks_when_save_fails(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = SQLAlchemyTracingRepository(session)
        graph = ExecutionTree()

        original_save = repository.dao.save

        def fail_after_save(graph):
            original_save(graph)
            raise RuntimeError("Simulated database error")

        monkeypatch.setattr(repository.dao, "save", fail_after_save)

        with pytest.raises(RuntimeError, match="Simulated database error"):
            repository.save(graph)

        assert session.scalar(select(Run)) is None

"""Tracing API: span lifecycle over the ContextVar-backed run store."""

from __future__ import annotations

import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from . import run_context
from .trace_graph.enums import NodeType
from .trace_graph.execution_graph import ExecutionTree
from .trace_graph.trace_node import TraceNode
from .tracing_repository import (
    InMemoryTracingRepository,
    TracingRepository,
)


_UNSET = object()


@dataclass
class SpanHandle:
    node: TraceNode
    start_time: float
    finished: bool = False


class Tracer:
    """Stateless tracing API using the shared run context."""

    def __init__(
        self,
        tracing_repository: TracingRepository | None = None,
    ) -> None:
        self.tracing_repository = (
            tracing_repository
            if tracing_repository is not None
            else InMemoryTracingRepository()
        )

        self._last_graph: ContextVar[ExecutionTree | None] = ContextVar(
            f"tracer_last_graph_{id(self)}",
            default=None,
        )

        self.context = TracerContextFacade()

    def start_span(
        self,
        node_type: NodeType,
        **metadata: Any,
    ) -> SpanHandle:
        """Create and push a new trace node."""

        node = TraceNode(node_type=node_type)

        for key, value in metadata.items():
            if hasattr(node, key):
                setattr(node, key, value)

        ctx = run_context.push(node)

        try:
            ctx.run.graph.add_node(node)
        except Exception:
            run_context.pop()
            raise

        return SpanHandle(
            node=node,
            start_time=time.perf_counter(),
        )

    def finish_span(
        self,
        handle: SpanHandle,
        output_data: Any = _UNSET,
        exception: BaseException | None = None,
    ) -> str | None:
        """Finish a span and persist the graph when the run is complete."""

        if handle.finished:
            raise RuntimeError("This span has already been finished.")

        ctx = run_context.get_current()

        if ctx is None or not ctx.stack:
            raise RuntimeError("No active run when finishing span.")

        if ctx.stack[-1] is not handle.node:
            raise RuntimeError(
                "Spans must be finished in reverse order of their start."
            )

        run = ctx.run
        completed_run_id: str | None = None

        try:
            if exception is not None:
                handle.node.set_exception(exception)
            elif output_data is not _UNSET:
                handle.node.set_output(output_data)

            latency_ms = (
                time.perf_counter() - handle.start_time
            ) * 1000

            handle.node.set_latency(latency_ms=latency_ms)

        finally:
            run_context.pop()
            handle.finished = True

            if run.ref_count <= 0:
                completed_run_id = run.run_id

                try:
                    self.tracing_repository.save(run.graph)
                    self._last_graph.set(run.graph)
                finally:
                    run_context.clear()

        return completed_run_id

    @contextmanager
    def span(self, node_type: NodeType, **metadata: Any):
        """Context manager for a trace span."""

        handle = self.start_span(node_type, **metadata)

        try:
            yield handle.node

        except BaseException as exc:
            self.finish_span(handle, exception=exc)
            raise

        else:
            self.finish_span(handle)

    @contextmanager
    def trace(
        self,
        name: str,
        node_type: NodeType = NodeType.AGENT,
        **metadata: Any,
    ):
        """Create a named trace span."""

        with self.span(node_type, **metadata) as node:
            if name and hasattr(node, "tags"):
                node.tags.append(name)

            yield node

    @property
    def graph(self) -> ExecutionTree | None:
        """Return the active graph or the last completed graph."""

        ctx = run_context.get_current()

        if ctx is not None:
            return ctx.run.graph

        return self._last_graph.get()

    def get_graph(self) -> ExecutionTree | None:
        """Return the active graph or the last completed graph."""

        return self.graph


class TracerContextFacade:
    """Compatibility layer for the previous Tracer.context API."""

    def get_current_node(self) -> TraceNode | None:
        ctx = run_context.get_current()

        if ctx is None or not ctx.stack:
            return None

        return ctx.stack[-1]

    def push_node(self, node: TraceNode) -> None:
        ctx = run_context.push(node)
        ctx.run.graph.add_node(node)

    def pop_node(self) -> TraceNode | None:
        node = run_context.pop()

        ctx = run_context.get_current()

        if (
            ctx is not None
            and not ctx.stack
            and ctx.run.ref_count <= 0
        ):
            run_context.clear()

        return node

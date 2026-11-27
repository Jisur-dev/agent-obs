"""Tracing API: span lifecycle over the ContextVar-backed run store.

``Tracer`` is stateless: the active run is resolved from the module-level
ContextVar on every start/finish call, so a single Tracer / middleware
instance can be reused safely across concurrent agent invocations.
"""

from __future__ import annotations

import functools
import inspect
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Callable

from . import run_context
from .trace_graph.enums import NodeType
from .trace_graph.trace_node import TraceNode
from .tracing_repository import InMemoryTracingRepository


_UNSET = object()


@dataclass
class SpanHandle:
    node: TraceNode
    start_time: float
    finished: bool = False


class Tracer:
    def __init__(self, tracing_repository: InMemoryTracingRepository | None = None):
        self.tracing_repository = (
            tracing_repository
            if tracing_repository is not None
            else InMemoryTracingRepository()
        )

    # -- span lifecycle -----------------------------------------------------

    def start_span(self, node_type: NodeType, **metadata: Any) -> SpanHandle:
        """Create and push a new trace node onto the active run."""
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

        return SpanHandle(node=node, start_time=time.perf_counter())

    def finish_span(
        self,
        handle: SpanHandle,
        output_data: Any = _UNSET,
        exception: BaseException | None = None,
    ) -> str | None:
        """Finish a span; if it closed the run, persist the graph.

        Returns the ``run_id`` when this span was the outermost one that
        closed the run, else ``None``. The run_id is handy for Phase 2 when
        the adapter needs to attach post-run metadata.
        """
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

            latency_ms = (time.perf_counter() - handle.start_time) * 1000
            handle.node.set_latency(latency_ms=latency_ms)
        finally:
            run_context.pop()
            handle.finished = True

            if run.ref_count <= 0:
                completed_run_id = run.run_id
                try:
                    self.tracing_repository.save(run.graph)
                finally:
                    run_context.clear()

        return completed_run_id

    # -- context managers ---------------------------------------------------

    @contextmanager
    def span(self, node_type: NodeType, **metadata: Any):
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
        with self.span(node_type, **metadata) as node:
            if name and hasattr(node, "tags"):
                node.tags.append(name)
            yield node

    # -- decorators (kept for plain functions outside LangChain) -----------

    def trace_tool_call(self, func: Callable | None = None, **metadata: Any) -> Callable:
        def decorator(f: Callable) -> Callable:
            @functools.wraps(f)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                span_meta = {**metadata, "input_data": {"args": args, "kwargs": kwargs}}
                with self.span(NodeType.TOOL_CALL, **span_meta) as node:
                    try:
                        signature = inspect.signature(f)
                        bound = signature.bind_partial(*args, **kwargs)
                        bound.apply_defaults()
                        node.tool_parameters = dict(bound.arguments)
                    except (TypeError, ValueError):
                        node.tool_parameters = {"args": args, "kwargs": kwargs}

                    result = f(*args, **kwargs)
                    node.tool_result = result
                    node.set_output(result)
                    return result
            return wrapper

        return decorator if func is None else decorator(func)

    def trace_agent(self, func: Callable | None = None, **metadata: Any) -> Callable:
        def decorator(f: Callable) -> Callable:
            @functools.wraps(f)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                span_meta = {**metadata, "input_data": {"args": args, "kwargs": kwargs}}
                with self.span(NodeType.AGENT, **span_meta) as node:
                    result = f(*args, **kwargs)
                    node.set_output(result)
                    return result
            return wrapper

        return decorator if func is None else decorator(func)

    def trace_llm_call(self, func: Callable | None = None, **metadata: Any) -> Callable:
        def decorator(f: Callable) -> Callable:
            @functools.wraps(f)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                span_meta = {
                    **metadata,
                    "input_data": {"args": args, "kwargs": kwargs},
                    "model": metadata.get("model", kwargs.get("model")),
                    "temperature": metadata.get("temperature", kwargs.get("temperature")),
                    "seed": metadata.get("seed", kwargs.get("seed")),
                    "retry_count": metadata.get("retry_count", 0),
                }
                with self.span(NodeType.LLM_CALL, **span_meta) as node:
                    result = f(*args, **kwargs)
                    node.set_output(result)
                    return result
            return wrapper

        return decorator if func is None else decorator(func)

    # -- inspection ---------------------------------------------------------

    def get_graph(self):
        """Return the graph of the *active* run, or None if no run is in flight.

        After a run completes, retrieve it via ``tracing_repository.get(run_id)``.
        The ``run_id`` is returned by ``finish_span`` when the run closes.
        """
        ctx = run_context.get_current()
        return ctx.run.graph if ctx else None
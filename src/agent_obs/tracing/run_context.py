"""Run-scoped state management via a single module-level ContextVar.

The active run is resolved from context, not from instance attributes, so a
single Tracer / middleware instance can be reused safely across concurrent
agent invocations. ``RunState`` is shared across asyncio task copies, while
the node stack is replaced on every push/pop so parallel branches see
independent ancestor chains.
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any
from contextlib import contextmanager
from typing import Iterator

from .trace_graph.execution_graph import ExecutionTree
from .trace_graph.trace_node import TraceNode


@dataclass
class RunState:
    """Mutable state shared across all asyncio task copies of one run."""

    run_id: str
    graph: ExecutionTree
    metadata: dict[str, Any] = field(default_factory=dict)
    ref_count: int = 0
    extras: dict[str, Any] = field(default_factory=dict)  # adapter scratch space (Phase 2)


@dataclass(frozen=True)
class RunContext:
    """Context-local view of the active run.

    ``run`` is shared with sibling tasks (mutable, single source of truth).
    ``stack`` is replaced on each push/pop, so parallel branches evolve
    independent ancestor chains.
    """

    run: RunState
    stack: tuple[TraceNode, ...] = ()


_current_run_ctx: ContextVar[RunContext | None] = ContextVar(
    "agent_obs_run_ctx",
    default=None,
)


def get_current() -> RunContext | None:
    return _current_run_ctx.get()


def ensure() -> RunContext:
    """Return the current RunContext, creating a fresh run if none is active."""
    ctx = _current_run_ctx.get()
    if ctx is None:
        run_id = str(uuid.uuid4())

        run = RunState(
        run_id=run_id,
        graph=ExecutionTree(run_id=run_id),
)
        ctx = RunContext(run=run)
        _current_run_ctx.set(ctx)
    return ctx


def push(node: TraceNode) -> RunContext:
    """Push a node onto the current context's stack and increment ref_count."""
    ctx = ensure()

    if node.parent_id is None and ctx.stack:
        node.parent_id = ctx.stack[-1].node_id

    new_ctx = RunContext(run=ctx.run, stack=ctx.stack + (node,))
    _current_run_ctx.set(new_ctx)

    ctx.run.ref_count += 1
    return new_ctx


def pop() -> TraceNode | None:
    """Pop the top of stack from the current context and decrement ref_count."""
    ctx = _current_run_ctx.get()
    if ctx is None or not ctx.stack:
        return None

    node = ctx.stack[-1]
    new_ctx = RunContext(run=ctx.run, stack=ctx.stack[:-1])
    _current_run_ctx.set(new_ctx)

    ctx.run.ref_count -= 1
    return node


def clear() -> None:
    _current_run_ctx.set(None)
    


_tracing_enabled: ContextVar[bool] = ContextVar(
    "agent_obs_tracing_enabled",
    default=False,
)


def is_tracing_enabled() -> bool:
    """Return whether tracing is enabled in the current execution context."""
    return _tracing_enabled.get()


@contextmanager
def tracing_scope() -> Iterator[None]:
    """Temporarily enable tracing in the current execution context."""
    token = _tracing_enabled.set(True)
    try:
        yield
    finally:
        _tracing_enabled.reset(token)
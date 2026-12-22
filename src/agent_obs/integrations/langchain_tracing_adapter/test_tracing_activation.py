from agent_obs.tracing.run_context import (
    is_tracing_enabled,
    tracing_scope,
)

print(is_tracing_enabled())  # False

with tracing_scope():
    print(is_tracing_enabled())  # True

print(is_tracing_enabled())  # False
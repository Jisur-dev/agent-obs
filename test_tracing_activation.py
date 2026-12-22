from agent_obs.tracing.run_context import (
    is_tracing_enabled,
    tracing_scope,
)

print("Before:", is_tracing_enabled())

with tracing_scope():
    print("Inside:", is_tracing_enabled())

print("After:", is_tracing_enabled())
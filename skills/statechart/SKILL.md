---
name: statechart
description: Model a feature as a statechart, test every transition, or render TLA+ and Lean 4 results. Use for /statechart.
disable-model-invocation: true
---

# Statechart

Use the workflow that matches the input.

- For a feature or flow, define the model, render it in Mermaid, and replay its transitions against the implementation.
- For a TLA+ model or Lean 4 proof, follow the [formal model and proof workflow](references/formal-models.md). It uses the bundled checker and renderer.

## Model the feature

1. Name the system boundary, the source of each event, and the state that owns each decision. For existing behaviour, trace the public entry points, persisted state, and asynchronous callbacks. Mark intended changes separately.
2. Define the initial state, terminal states, and context values. Give each transition an ID, source, event and payload, guard, target, and expected effects. Include eventless, timed, and completion transitions. Define ignored events and what happens when no guard passes.
3. Keep guards pure. Specify precedence for multiple guards on the same event. Distinguish transition actions from entry and exit actions. Model asynchronous effects with completion, failure, timeout, and cancellation events where relevant. Specify how the implementation handles late or duplicate results.
4. Use nested states for shared behaviour. Use parallel regions when several regions are active at once. Define how shared events reach the regions and when the parent completes. Use shallow history to restore an immediate child or deep history to restore active descendants. Define the first-entry fallback.
5. Save one source model as XState v5-compatible JSON or SCXML. Keep transition IDs in the transition list when the format has no ID field. Render the model with Mermaid `stateDiagram-v2`. Keep transition IDs and guard labels aligned. Use notes for history and execution order where needed. See [Feature model example](references/feature-model.md).

## Test every transition

1. List every transition and guard branch. Include self-transitions, no-target actions, initial entry, parent exits, and history fallback when present.
2. Find a reachable event sequence for each transition. In XState v5, use `xstate/graph` for candidate paths. A shortest path to each state can omit edges that reach the same state. Fill those gaps from the transition list. Supply guard-relevant inputs and bound loops and parallel combinations.
3. Replay each path through the actual implementation. Derive the expected result from the agreed behaviour. Use a reducer or service test for deterministic logic and a browser or integration test for meaningful boundaries. Control timers and async completions. Assert observable state, outputs, and side effects after each step. For rejected events, assert that state and effects stay as specified.
4. Check guard precedence, timeout and cancellation, parallel interleavings, and shallow or deep history as applicable. Exercise the default and restored history paths. Compare the observed trace with the model after each event.
5. Record transition IDs, tests, and observed results. Document any transition you can show is unreachable. Resolve each other gap or report it as untested. Update the model and tests together when behaviour changes.

For system-wide invariants across several actors or transactions, use `/formal-verification`.

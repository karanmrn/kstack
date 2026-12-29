---
name: empirical-research
description: Use when a proposed change or causal claim needs a comparison, a counterexample or a small experiment before a decision.
disable-model-invocation: true
---

# Test a claim

State the choice, the project constraint and the outcome that matters. Pick the smallest observation that could change the decision. If a hard rule excludes the proposal, report the conflict before running anything. For a factual lookup, use the primary source and stop.

For a new idea, state which project principle applies and what user outcome should change. Reuse existing evidence or try a small reversible experiment before a large build. An inconclusive result is a valid reason to defer a decision.

1. Before testing, predict what would happen if the proposed explanation were wrong. Name a competing explanation and the result that would favour it. Set a stopping point and preserve any existing acceptance limits.
2. Inspect the original inputs and outputs. Separate reported results from local observations. If existing evidence settles the question, reuse it. If it cannot, run the smallest authorised comparison or describe the missing check. Advice alone grants no authority to change the project.
3. Hold inputs and environment constant. Vary one factor where possible. For noisy timings, alternate the order and report spread. Count failed, skipped and empty results. Check that both versions completed the same work.
4. For a correction, replay the missed case. When a fix is authorised, move the check to the earliest reliable boundary. Use the same check to show the original failure and the corrected result. A broken setup proves neither.

Say whether the evidence supports the claim, refutes it or leaves it open. Distinguish measurements, cited results and inferences. Recommend one action and explain how to repeat the check. State what the result cannot establish and what would reverse it.

Example: a cache looks faster but serves fewer records. Check identical requests and compare record IDs before crediting the cache. If the IDs differ, the timing cannot establish a speedup for equivalent work.

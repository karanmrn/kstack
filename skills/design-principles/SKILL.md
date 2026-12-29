---
name: design-principles
description: Use when a recurring tradeoff needs a project rule, an exception, or a decision between two plausible choices.
disable-model-invocation: true
---

# Decide a tradeoff

Start with a choice someone actually faces. Use the current request, project rules and relevant decisions. Follow the repository instructions to the source of each rule. If sources conflict, use their stated precedence or report the unresolved choice. A past implementation can show what happened. Only an authorised decision establishes what should happen.

When deriving a principle from history, reserve unseen decisions before reading examples. Compare accepted and rejected changes with the owner's reasons. Cite the decisions and look for a counterexample. Keep proposed principles separate until the owner confirms them. Exclude examples used to draft or revise the rule from the next evaluation. Matching past decisions gives no additional authority.

1. Name the two choices and who pays the cost of each. Identify any hard constraint that rules one out. If the deciding fact is unknown, name the observation that would settle it.
2. State the narrowest rule that changes the choice. Give the condition, preferred action, cost accepted, exception and source. Mark inferred preferences as proposals. One exception grants no general permission.
3. Try the rule on the original case and a nearby case that should go the other way. Revise it if it cannot distinguish them. For example, delay background work during a checkout, but let an expiring payment authorisation finish.
4. Separate judgement from enforcement. For a mechanical constraint, identify the earliest place that can reject a violation. If a fix is in scope, demonstrate rejection and acceptance there. Leave genuine tradeoffs with their existing owner.

Give the decision first. Say what would reverse it. For advice, keep the result in the reply. When asked to change project guidance, edit the authoritative rule in place. Preserve the reason and the exception. To evaluate a new rule, replay a past decision with and without it. Hide the original verdict until scoring. A tie shows no improvement.

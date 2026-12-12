---
feature: "{{feature-id}}"
view: user
checked: "{{commit}}"
area: "{{Area}}"
---
# {{Feature name, as a user goal}}

<!-- fill: One paragraph: what a user can do with this feature and which actors use it (link each to ../../actors.md#<actor-id>). No paths, classes, tables or config keys anywhere in this file. Ends with one tag. -->
{{What a user can do, and who uses it.}} {{[tag]}}

Other views: [flows and dependencies](flows.md) · [internals](internals.md)

## Sub-features

<!-- fill: One bullet per sub-feature, eight at most. Every id here needs a row in internals.md "Entry points". Traced claims are a bare [Traced] in this file. -->
- `{{sub-id}}` {{one line on the behaviour a user sees}}. {{[tag]}}

## How to get to it (user POV)

<!-- fill: Every way in, each with the actor who uses it: button, key, URL, CLI command, API call, queue message. -->
- {{Entry point, in the user's terms}} ({{actor}}). {{[tag]}}

## Driving it with <harness>

<!-- fill: Replace <harness> with the verify skill's driver name once one exists. Each recipe: label, user action, exact command, observable result, tag. With no harness yet, keep the baseline preconditions and write a "None:" line instead of recipes. -->
Preconditions:

- {{State the app and data must be in before these recipes run.}}

- **{{Label}}.** {{User action.}} Run `{{exact harness command}}`. {{Observable result.}} {{[tag]}}

## Gotchas

<!-- fill: Traps that waste or invalidate a run; harness gaps (unmet precondition + run id); what the app really does where a user-facing doc says otherwise. -->
- {{Gotcha.}} {{[tag]}}

---
feature: "{{feature-id}}"
view: flows
checked: "{{commit}}"
---
# {{Feature name}}: flows and dependencies

## Usage flows

<!-- fill: One H3 per flow. One or two sentences on who runs it and why, then the flow block. Format: docs/research/usage-flow-notation.md in featureMap. Every step has code: and evidence:. Run scripts/render_flows.py afterwards; it writes the diagram under the block. Never edit the diagram by hand. -->

### {{Flow title}}

{{Who runs this flow, and why.}}

```yaml
flow: "{{flow-id}}"
summary: "{{one line}}"
consumers: ["{{actor}}"]
service: "{{service}}"
checked: "{{commit}}"
requires:
  - "{{entity in a state, from Dependencies below}}"
inputs:
  "{{name}}": "{{type}} required"
steps:
  - id: "{{step-id}}"
    call: "{{METHOD /path}}"
    code: "{{path#Symbol}}"
    with:
      "{{body.field}}": "{{$inputs.name}}"
    expect: ["$statusCode == {{status}}"]
    outputs:
      "{{name}}": "{{$response.body#/pointer}}"
    evidence: "{{Verified | Traced | Inferred | Unknown}}"
```

## Dependencies

### Data that must exist first

<!-- fill: Each entity this feature needs, linked to ../../entities.md#<entity-id>, the state it must be in, and the feature that puts it there. Flow requires: entries name items from this list. -->
- [{{Entity}}](../../entities.md#{{entity-id}}) in state `{{state}}`, created by [{{feature}}](../{{feature-id}}/README.md). {{[tag]}}

### Features

<!-- fill: Other features this one relies on, beyond the order already given by flow depends_on, and what is relied on. -->
- [{{Feature}}](../{{feature-id}}/README.md): {{what this feature relies on it for}}. {{[tag]}}

### Services

<!-- fill: Each external system called, linked to ../../systems.md#<system-id>. How to fake it stays in systems.md. -->
- [{{System}}](../../systems.md#{{system-id}}): {{what this feature uses it for}}. {{[tag]}}

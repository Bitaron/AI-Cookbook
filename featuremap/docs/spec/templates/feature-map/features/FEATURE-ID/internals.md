---
feature: "{{feature-id}}"
view: internals
checked: "{{commit}}"
---
# {{Feature name}}: internals

## Entry points

<!-- fill: One row per sub-feature and way in. Every sub-feature id in README.md has at least one row; put the HTML anchor on its first row. Handler is the row's tag. Pinned by is a test that asserts the behaviour, or none. -->
| Sub-feature | Way in | Handler | Pinned by |
|---|---|---|---|
| <a id="{{sub-id}}"></a>`{{sub-id}}` | `{{route, CLI command, UI component or topic}}` | [Traced: {{path#Symbol}}] | `{{path#test name}}` or none |

## Code path

<!-- fill: Numbered steps from entry point through handlers and services to data access. Nest branches that matter. -->
1. {{Step.}} [Traced: {{path#Symbol}}]

## Effect sketch

<!-- fill: Everything the feature changes or produces, traced forward from each entry point. Kind: return | argument | global | persistence | I/O | event. Add the db: anchor for persistence. -->
| Effect | Kind | Where | Evidence |
|---|---|---|---|
| {{What changes or is produced}} | {{kind}} | `{{path#Symbol}}` | {{[tag]}} |

## Interception and pinch points

<!-- fill: Kind: interception (observe behaviour here) | pinch (narrow point covering several effects). Covers: sub-feature ids or effects visible there. -->
| Point | Kind | Where | What you can observe there | Covers |
|---|---|---|---|---|
| {{Name}} | {{kind}} | [Traced: {{path#Symbol}}] | {{observable}} | `{{sub-id}}` |

## Seams

<!-- fill: Only seams that belong to this feature. Seam: config | dependency injection | interface | link | preprocessing. System-wide seams stay in systems.md; link them in the line under the table. -->
| Dependency | Seam | Where | How to fake it |
|---|---|---|---|
| {{Clock, id generator, feature-local interface…}} | {{seam kind}} | [Traced: {{path#Symbol}}] | {{how}} |

System seams used here: [{{System}}](../../systems.md#{{system-id}}).

## Config and flags

<!-- fill: Keys in anchor form (path#key.path or env:NAME). Say which sub-feature a flag hides, if any. -->
| Key | What it changes here | Default | Evidence |
|---|---|---|---|
| `{{path#key.path or env:NAME}}` | {{effect on this feature}} | `{{default}}` | {{[tag]}} |

## Change risks

<!-- fill: Facts someone changing this feature should know first, never a verdict on the code: shared mutable state (link the other features), unobservable effects, unpinned sub-features, wide shared code, refactorings filed as Q<n> with kind refactoring. -->
- {{Risk, as a fact.}} {{[tag]}}

## Docs that disagree with the code

<!-- fill: Only where a doc states something specific the code contradicts. The code column is a tagged claim; the doc column is never tagged. Rules: docs/spec/evidence.md in featureMap. -->
| Behaviour | The code does | The doc says | Doc |
|---|---|---|---|
| {{Behaviour}} | {{what the code does}} {{[tag]}} | {{what the doc says}} | `{{path#section or URL}}` |

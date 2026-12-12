# Research: usage-flow notation (Arazzo-inspired)

Arazzo 1.1 read for its call-order model, and a proposed lightweight notation for the feature map's **usage flow** section. Researched 2026-12-12 (beads fm-188.4).

**Decided 2026-12-12 (user):** adopt Arazzo-lite (section 4). The user added one requirement: **a visual presentation must be buildable from the notation**. Section 4 shows how a flow renders; the renderer itself is a follow-up bead.

**Source key.** `[spec]` means read this session, verbatim, in the Arazzo 1.1.0 spec (https://spec.openapis.org/arazzo/v1.1.0.html, dated 17 May 2026). `[spec-summary]` means the same page, but only its tail (runtime-expression section 5.9, Request Body, Payload Replacement, Selector, Appendix A) was read as a model-made summary, so treat it as unconfirmed against the raw text. `[memory]` means not checked this session. `[proposal]` is our design, not something a source says.

---

## 1. What a usage flow has to say

From `AGENTS.md`: the order of calls, the inputs each step needs and which earlier outputs feed it, and success criteria. The earlier research adds:

- **Beat the baseline.** `featuring` has only a prose `**Workflow:**` line: no call order as data, no per-step inputs or outputs, no consumers (`oaustegard-code-intelligence.md`, Flows).
- **Cache only what is expensive to find.** Call order, data hand-offs and success conditions are not visible from one grep. Request schemas are, when an OpenAPI file exists (`writing-for-agents-and-perfect-docs.md`, point 1). So a flow should name fields that are *passed between steps*, not restate whole request bodies.
- **Every claim has an evidence tag** (Verified, Traced, Inferred, Unknown) and a checked commit.
- **Drift check.** Steps should name a code anchor so a `check.py`-style resolver covers flows too (open question in the oaustegard note).
- **Kept apart from the user-POV part.** The pstack feature file (Sub-features, How to get to it, Driving it with, Gotchas) must stay implementation-free (fm-xl0.6). The usage flow is one of the extra views that live elsewhere.

## 2. Arazzo 1.1 in brief

### Document `[spec]`

Root fields: `arazzo` (spec version, required), `$self` (optional base URI), `info` (`title`, `version` required), `sourceDescriptions` (≥1 required; `name`, `url`, `type` of `openapi` | `asyncapi` | `arazzo`), `workflows` (≥1 required), `components` (reusable `inputs`, `parameters`, `successActions`, `failureActions`).

### Workflow `[spec]`

`workflowId` (required), `summary`, `description`, `inputs` (a JSON Schema 2020-12 object), `dependsOn` (workflowIds), `steps` (required, ordered), `successActions`, `failureActions`, `outputs` (name → expression), `parameters` (applied to every step).

### Step `[spec]`

- `stepId` (required, unique in the workflow).
- **Exactly one target:** `operationId`, `operationPath` (a JSON Pointer into the source description, e.g. `'{$sourceDescriptions.petStore.url}#/paths/~1pet~1findByStatus/get'`), `channelPath` (AsyncAPI), or `workflowId` (a sub-workflow).
- `parameters`: `name`, `in` (`path`, `query`, `querystring`, `header`, `cookie`), `value`.
- `requestBody`: `contentType`, `payload`, `replacements` (JSON Pointer / JSONPath / XPath `target` + `value`) `[spec-summary]`.
- `successCriteria`: a list of Criterion Objects, all ANDed.
- `onSuccess` (default: next step) and `onFailure` (default: stop the workflow).
- `outputs`: name → runtime expression.
- AsyncAPI only: `action` (`send` | `receive`) and `correlationId`. Plus `timeout` (ms) and step-level `dependsOn`.

**Ordering** `[spec]`. Steps run in list order. A `$steps.<id>.outputs.<name>` reference is an *implicit* dependency. Tools must respect it, and validators should flag forward references. `dependsOn` only coordinates (it does not trigger the referenced step).

### Runtime expressions

The coupling mechanism, and the part worth copying exactly:

| Expression | Meaning | Source |
|---|---|---|
| `$inputs.email` | workflow input | `[spec]` |
| `$steps.login.outputs.token` | an earlier step's output | `[spec]` |
| `$response.body#/0/id` | response body plus a JSON Pointer (RFC 6901) | `[spec]` |
| `$response.header.X-Expires-After` | response header | `[spec]` |
| `$statusCode`, `$url`, `$method` | the call itself | `[spec-summary]` |
| `$message.payload.orderId` | AsyncAPI message | `[spec]` |
| `$workflows.<id>.outputs.<name>` | another workflow's output | `[spec-summary]` |
| `'{$inputs.base}/x'` | embed an expression in a string with `{}` | `[spec]` |

### Criterion `[spec]`

`condition` (required), `type` (`simple` by default, or `regex`, `jsonpath` (RFC 9535), `xpath`), and `context` (required for the non-simple types). Simple conditions use `== != < <= > >= ! && || () [] .`. Literals are `true`, `false`, `null`, numbers and `'single-quoted'` strings. String comparison is case-insensitive. An evaluation error counts as a failure. Example: `$statusCode == 200`, or `type: jsonpath` with `condition: $[?count(@.pets) > 0]`.

### Actions `[spec]`

Success: `type` `end` | `goto` (to a `stepId` or `workflowId`), with optional `criteria`. Failure: `end` | `goto` | `retry` (`retryAfter` seconds, `retryLimit`, default one retry). When several actions match, the first runs.

### What 1.1 adds

The page has no changelog. These are present in 1.1.0 and are believed new since 1.0: AsyncAPI steps (`channelPath`, `action`, `correlationId`), `timeout`, step `dependsOn`, `querystring`, `xpath` criteria, `$self`, and the Selector and Expression Type objects `[spec]` for presence, `[memory]` for "new in 1.1". The 1.0 → 1.1 diff in `OAI/Arazzo-Specification` (`versions/1.1.0.md`) was not read.

### Tooling `[memory]`

These are not mentioned in the spec, so check them before relying on them: Redocly CLI can lint Arazzo and run it as tests ("Respect"), Spectral has an Arazzo ruleset, and Speakeasy and others generate SDK flows or tests from it.

## 3. Options

| | Option | For | Against |
|---|---|---|---|
| A | **Prose numbered list** (featuring's baseline) | Easiest to read and write | Not checkable. Hand-offs between steps stay implicit. Drift is invisible |
| B | **Full Arazzo YAML** per feature | A standard; tools can run it | Needs `sourceDescriptions`, i.e. an OpenAPI file. Legacy repos often have none, and Spring apps generate theirs only at runtime. Verbose: `parameters` need `in`, bodies need `requestBody.payload`. No place for evidence, consumers or code anchors except `x-` fields. Pulls the map toward restating request schemas |
| C | **Arazzo-lite YAML** in the map (recommended) | Same model and same expression grammar, so it maps field by field. Short. Has fields for featureMap's extras | A dialect we have to document and lint. Export is a separate step |
| D | **Markdown table** (step, call, needs, gives, expect) | Readable on GitHub | Breaks on branching, retries and multi-field outputs. Hard to parse reliably |

## 4. Recommendation: Arazzo-lite `[proposal]`

### Rules

1. **Expressions are Arazzo runtime expressions, verbatim.** This includes `$inputs.*`, `$steps.<id>.outputs.*`, `$response.body#/ptr`, `$response.header.*`, `$statusCode`, `$message.payload.*` and `{}` embedding. Agents already know the grammar, and export needs no rewriting.
2. **Field names are shorter, but each maps 1:1** onto an Arazzo field (table below). Nothing in the subset has semantics Arazzo lacks, except the featureMap extensions. Those export as `x-featuremap-*`.
3. **Pass only what flows between steps.** The `with` field lists the values a step takes from inputs, earlier outputs, or constants that matter. The full request shape is linked (OpenAPI operation, DTO anchor), not restated.
4. **Simple criteria by default.** `regex` and `jsonpath` are allowed with `type:`. XPath, Selector objects, payload replacements, components and `timeout` are left out of v1.
5. **Every step has a code anchor and an evidence tag,** so one flow can be partly Verified and partly Traced.
6. **One flow = one Arazzo workflow.** A feature can have several flows (happy path, cancel, retry). Flows reference each other with `flow:` (= `workflowId` step) and `depends_on`.

### Shape

A fenced block tagged `yaml` whose first key is `flow:`. It sits in the feature's usage-flow section; the file is the feature's `flows.md` ([../spec/map-layout.md](../spec/map-layout.md#feature-folders), fm-xl0.1) and the section comes from fm-xl0.2. One or two prose sentences above it say what the flow achieves and for whom.

```yaml
flow: create-and-share-note          # workflowId
summary: An API client creates a note and shares it with another user.
consumers: [web app, mobile app]     # x-featuremap-consumers
checked: 1a2b3c4                     # commit the flow was last checked against
requires:                            # data that must exist first; link to the dependency section
  - a registered user (see accounts)
  - the recipient exists (see accounts)
inputs:                              # shorthand: name: type [required]. Full JSON Schema only on export
  email: string required
  password: string required
  recipient: string required
steps:
  - id: login                        # stepId
    call: POST /api/auth/login       # METHOD path -> operationPath (or op: <operationId>)
    code: src/auth/AuthController.java#AuthController.login
    with:                            # parameters + requestBody, keyed by where the value goes
      body.email: $inputs.email
      body.password: $inputs.password
    expect: [$statusCode == 200]     # successCriteria
    outputs:
      token: $response.body#/accessToken
    evidence: Verified               # Verified | Traced | Inferred | Unknown

  - id: create
    call: POST /api/notes
    code: src/notes/NoteController.java#NoteController.create
    with:
      header.Authorization: 'Bearer {$steps.login.outputs.token}'
      body.title: "Release checklist"
    expect:
      - $statusCode == 201
      - $response.body#/id != null
    outputs:
      noteId: $response.body#/id
    evidence: Traced

  - id: share
    call: POST /api/notes/{id}/shares
    service: notes                   # optional: which service receives the call (default: the feature's own)
    code: src/notes/ShareController.java#ShareController.share
    with:
      path.id: $steps.create.outputs.noteId
      header.Authorization: 'Bearer {$steps.login.outputs.token}'
      body.username: $inputs.recipient
    expect: [$statusCode == 204]
    on_failure:                      # onFailure; first match wins
      - when: $statusCode == 404     # criteria
        end: recipient does not exist  # type: end; the text is a human note (x-featuremap-reason)
      - when: $statusCode == 409
        retry: {after: 1, limit: 3}  # type: retry, retryAfter, retryLimit
    evidence: Inferred
outputs:
  noteId: $steps.create.outputs.noteId
```

Event-driven steps use `send:` or `receive:` with a channel (e.g. `receive: note.shared`) in place of `call:`, and `$message.payload.*` in place of `$response.*`. This matches Arazzo's `channelPath` + `action` and is included so the notation does not assume HTTP. Its details wait until we have an event-driven test repo (fm-188.6 left that open).

### Field map

| Arazzo-lite | Arazzo 1.1 |
|---|---|
| `flow` | `workflowId` |
| `summary` | `summary` |
| `inputs` (`name: type [required]`) | `inputs` (JSON Schema object, `required` list) |
| `outputs` | `outputs` |
| `depends_on` | `dependsOn` |
| `steps[].id` | `stepId` |
| `service` | the `sourceDescriptions` entry the operation belongs to |
| `call: METHOD /path` | `operationPath: '{$sourceDescriptions.<api>.url}#/paths/<escaped path>/<method>'` |
| `op: name` | `operationId` |
| `flow: other` (in a step) | `workflowId` |
| `send:` / `receive: <channel>` | `channelPath` + `action` |
| `with: {path.x, query.x, header.x, cookie.x: …}` | `parameters[{name, in, value}]` |
| `with: {body.<field>: …}` | `requestBody.payload`, or `replacements` with a JSON Pointer target |
| `expect` (string, or `{type, context, condition}`) | `successCriteria` |
| `on_success` / `on_failure` (`when`, `end`, `goto`, `retry`) | `onSuccess` / `onFailure` (`criteria`, `type`, `stepId`, `retryAfter`, `retryLimit`) |
| `code`, `evidence`, `consumers`, `requires`, `checked` | `x-featuremap-*` extensions |

### Visual presentation

A flow is data, so its picture is **generated, never hand-drawn**. The YAML stays the one home for the fact, and the diagram is a render of it, rebuilt whenever the flow changes. The default view is a Mermaid `sequenceDiagram`, because it renders on GitHub, in most Markdown viewers and in any HTML page, and Mermaid is already the map's diagram format (`AGENTS.md`).

| Flow element | Rendered as |
|---|---|
| `consumers` | the left-hand actor (the first consumer, or one lane per consumer if they drive different steps) |
| `service` (default: the feature's own service) | one participant lane per service |
| step `call:` / `op:` | a request arrow `->>` labelled `id · METHOD path` |
| `with` values taken from `$steps.X.outputs.Y` | on the arrow as `field ← X.Y`, which makes the data hand-off visible. Constants and `$inputs` are left off to keep labels short |
| `expect` + `outputs` | the reply arrow `-->>` labelled with the expected status and the named outputs |
| `on_failure` / `on_success` with `when` | `alt` / `else` blocks; `retry` reads `retry ≤limit after Ns`, `goto` reads `→ step` |
| `send:` / `receive:` | async arrows `-)` |
| step `flow:` (sub-flow) | a note `↪ flow <id>` linking to that flow's diagram |
| `evidence` | a coloured band per step (`rect`) **and** a text tag (`[Verified]`), so it reads without colour too: Verified green, Traced blue, Inferred amber, Unknown grey |

The example flow renders as:

```mermaid
sequenceDiagram
    actor C as web app
    participant A as auth
    participant N as notes
    rect rgb(220, 245, 220)
    C->>A: login · POST /api/auth/login [Verified]
    A-->>C: 200 · token
    end
    rect rgb(220, 232, 250)
    C->>N: create · POST /api/notes (Authorization ← login.token) [Traced]
    N-->>C: 201 · noteId
    end
    rect rgb(252, 238, 210)
    C->>N: share · POST /api/notes/{id}/shares (id ← create.noteId) [Inferred]
    alt 204
        N-->>C: 204 shared
    else 404
        N-->>C: end · recipient does not exist
    else 409
        N-->>C: retry ≤3 after 1s
    end
    end
```

Here `login` gets lane `auth` from a `service: auth` that the YAML above leaves out for brevity. The renderer needs only the fields above. It is `scripts/render_flows.py`; [../flow-renderer.md](../flow-renderer.md) documents it. Two more views come from the same data, for the map index rather than one feature:
- a **flow graph** (Mermaid `flowchart`) of flows linked by `depends_on`, sub-flow steps and `requires`;
- a **coverage view** that colours each flow by its weakest step's evidence.

A slide deck or HTML page is then a layout of these Mermaid blocks plus the prose above each flow, not a new source of facts.

### Checks this enables

A future linter, so the flow is checked rather than trusted (`perfect-docs`' "what is our compiler" question):

- Step ids are unique. Every `$steps.X` reference points to an *earlier* step or a `depends_on`, which is Arazzo's own forward-reference rule.
- Every `$inputs.X` is declared. Every `call:` matches a route the discover skill found, and every `code:` anchor resolves (the same resolver as the drift check).
- `evidence: Verified` requires a live run at the `checked` commit. The verify skill can drive a flow step by step, because each step already says what to send and what to expect.

### Export to full Arazzo: optional, later

The export is mechanical:
- Add `arazzo: 1.1.0`, `info`, and one `sourceDescriptions` entry pointing at the target's OpenAPI document (a file, or a URL served by the running app).
- Rewrite `call:` into `operationPath`, expand `with:` and `inputs`.
- Carry the extras as `x-featuremap-*`.

Make it a later command, not part of v1. It pays off only when the target has an OpenAPI document and someone wants to run flows in an Arazzo tool. Nothing in v1 needs it. Track it as a new bead under Phase 3.

## 5. Answers to questions left by earlier research

- **Should steps name their code anchor?** Yes: `code:` on every step, in the same anchor format as the rest of the map ([../spec/map-layout.md](../spec/map-layout.md#code-anchors), fm-xl0.1) (oaustegard open question).
- **Per-step evidence?** Yes: `evidence:` on every step. A flow-level claim is no stronger than its weakest step.
- **Constraints and invariants as success criteria?** Only those that can be observed in a response or message become `expect`. Invariants about stored state ("one active application per applicant") stay in the feature's list, because Arazzo criteria can see only the call, not the database.
- **What is our compiler for call sequences?** The lint above is always required. Live verify of the flow is required for a `Verified` tag. Arazzo-tool execution is a bonus once export exists.

## 6. Open questions

1. **Overlap with pstack's "Driving it with" section.** For an API-only product, Driving becomes HTTP calls too. Proposal: Driving stays the harness recipe and the proof (user POV, harness commands). The usage flow is the integrator's contract (what feeds what). Driving bullets may name a flow step id instead of repeating it. Confirm when writing templates (fm-xl0.2).
2. **Shorthand `inputs` vs JSON Schema.** Is `name: type required` enough, or do we allow an inline JSON Schema when an input has an enum or format?
3. ~~**Mermaid.**~~ Resolved: diagrams are generated from the YAML (see Visual presentation). Generated diagrams are **committed** next to the YAML, and `render_flows.py --check` flags any diagram older than its flow (fm-2hr.7, see [../flow-renderer.md](../flow-renderer.md)).
4. **Fenced block vs sidecar file.** A fenced `yaml` block keeps one home per feature. A `<feature>.flow.yaml` sidecar is easier for tools to read. Decided in fm-xl0.1: the fenced block, in the feature's `flows.md`.
5. **Confirm the 1.0 → 1.1 diff and the tooling claims** before any export work starts.

---

## Sources

- Arazzo Specification 1.1.0, https://spec.openapis.org/arazzo/v1.1.0.html, read 2026-12-12. The body through the Criterion and Action objects was read verbatim; the tail only as a summary (see the source key).
- pstack `create-verification-skill/SKILL.md` and `references/feature-map-example/create-note.md`, from the local snapshot (see `bd memories sources`).
- This repo: `AGENTS.md`, `docs/research/oaustegard-code-intelligence.md`, `docs/research/writing-for-agents-and-perfect-docs.md`, beads fm-xl0.6.

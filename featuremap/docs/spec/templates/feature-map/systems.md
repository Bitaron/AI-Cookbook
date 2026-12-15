---
checked: "{{commit}}"
---
# Systems

External systems the code calls, and the seam where each can be faked.

<!-- fill: One H2 per external system (database, queue, third-party API, mail, file store). Seam gives its kind (config, dependency injection, interface, link, preprocessing), where it is, and how a verify run fakes or isolates it. Delete this comment and the example entry. -->
## {{System name}}

- **What it is:** {{product or service, and version if the code pins one}}. {{[tag]}}
- **Used for:** {{what the code uses it for}}. {{[tag]}}
- **Used by:** [{{Feature name}}](features/{{feature-id}}/README.md). {{[tag]}}
- **Called from:** `{{path#Symbol}}`. {{[tag]}}
- **Seam:** {{seam kind}} at `{{path#key.path, path#Symbol or env:NAME}}`; fake it in a run by {{how}}. {{[tag]}}

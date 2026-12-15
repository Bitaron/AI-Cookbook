---
checked: "{{commit}}"
---
# Actors

Who uses the system: people by role, and services or apps that call it.

<!-- fill: One H2 per actor; the heading's anchor (actors.md#<actor-id>) is what feature files and flow `consumers` link to. Kind is person or system. Uses lists every feature the actor reaches, each with its way in. Delete this comment and the example entry. -->
## {{Actor name}}

- **Kind:** {{person or system}}. {{[tag]}}
- **Who:** {{role, or calling service}}. {{[tag]}}
- **Uses:** [{{Feature name}}](features/{{feature-id}}/README.md) through {{way in}}. {{[tag]}}
- **Reaches it through:** {{UI, API, CLI or queue}}. {{[tag]}}

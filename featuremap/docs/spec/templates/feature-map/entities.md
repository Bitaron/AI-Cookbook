---
checked: "{{commit}}"
---
# Entities

The data features create and read, and the state each must be in before another feature can run.

<!-- fill: One H2 per entity. Lifecycle names a feature for each of create, read, change and delete (a "None:" line where no feature does one). States lists each state and the feature that moves it there. Delete this comment and the example entry. -->
## {{Entity name}}

- **Stored in:** `{{db:table or file}}`. {{[tag]}}
- **Defined in:** `{{path#Symbol}}`. {{[tag]}}
- **Lifecycle:**
  - Created by [{{feature-id}}](features/{{feature-id}}/README.md). {{[tag]}}
  - Read by [{{feature-id}}](features/{{feature-id}}/README.md). {{[tag]}}
  - Changed by [{{feature-id}}](features/{{feature-id}}/README.md). {{[tag]}}
  - Deleted by [{{feature-id}}](features/{{feature-id}}/README.md). {{[tag]}}
- **States:**
  - `{{state}}`, set by [{{feature-id}}](features/{{feature-id}}/README.md). {{[tag]}}

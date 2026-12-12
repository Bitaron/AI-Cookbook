# Archive

```yaml
flow: archive-shared-note
summary: The owner archives a shared note; recipients get an event.
consumers: [web app]
service: notes
depends_on: [create-and-share-note]
requires: [a registered user (see accounts)]
inputs:
  noteId: string required
steps:
  - id: auth
    flow: login-only
    evidence: Traced
  - id: archive
    op: archiveNote
    with:
      header.Authorization: 'Bearer {$steps.auth.outputs.token}'
      path.id: $inputs.noteId
    expect: [$statusCode < 300]
    on_success:
      - when: $response.body#/alreadyArchived == true
        end: nothing to do
    evidence: Inferred
  - id: notify
    receive: note.archived
    service: events
    outputs:
      archivedAt: $message.payload.archivedAt
```

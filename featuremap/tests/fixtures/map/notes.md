# Notes

## Usage flow

An API client creates a note and shares it with another user.

```yaml
flow: create-and-share-note
summary: An API client creates a note and shares it with another user.
consumers: [web app, mobile app]
service: notes
checked: 1a2b3c4
requires:
  - a registered user (see accounts)
  - the recipient exists (see accounts)
inputs:
  email: string required
  password: string required
  recipient: string required
steps:
  - id: login
    call: POST /api/auth/login
    service: auth
    code: src/auth/AuthController.java#AuthController.login
    with:
      body.email: $inputs.email
      body.password: $inputs.password
    expect: [$statusCode == 200]
    outputs:
      token: $response.body#/accessToken
    evidence: Verified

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
    code: src/notes/ShareController.java#ShareController.share
    with:
      path.id: $steps.create.outputs.noteId
      header.Authorization: 'Bearer {$steps.login.outputs.token}'
      body.username: $inputs.recipient
    expect: [$statusCode == 204]
    on_failure:
      - when: $statusCode == 404
        end: recipient does not exist
      - when: $statusCode == 409
        retry: {after: 1, limit: 3}
    evidence: Inferred
outputs:
  noteId: $steps.create.outputs.noteId
```

## Notes on the notation

A quoted example is not a flow (it sits inside a longer fence):

````markdown
```yaml
flow: not-a-real-flow
steps: []
```
````

# PROTOTYPE: surveyor app (throwaway)

**What it tests:** what does it feel like to start a greenfield project with `/surveyor enterprise todo app` in an empty folder, and which borrowed concepts earn their place?

```bash
node surveyor/prototypes/surveyor-app/server.mjs   # then open http://localhost:4317
```

- **Three designs, one session.** The top switcher changes the view without restarting:
  - **Terminal + viewer:** the CLI with a side viewer.
  - **Map:** a wayfinder-style map with a destination, floors, fog and a frontier.
  - **Pages:** read and answer at your own pace.
- **Every ticket** has five tabs: Decide, Diagram, Animation, Ask and Research.
  - With the server running, Ask and Research call `claude -p` from an empty scratch folder. Research can use WebSearch and WebFetch.
  - Without it, they show prepared answers.
- **Concepts** turns each borrowed idea on or off. All off is plain wayfinder.
- **Judge** shows the cost, which appears only there. It runs the session headlessly for your concept set, all-on and all-off, and compares human minutes per decision, waste and model dollars. It also shows what each concept is worth on its own.

## Files

| File | Contents |
|---|---|
| `content.js` | The example project: tickets, options, canned answers and sources |
| `engine.js` | The pure state machine and cost model; `node` can test it |
| `diagrams.js` | The SVG diagrams and the step-by-step animation player |
| `app.js` | The three views, drawers and wiring |
| `server.mjs` | Static file server plus the `/api/claude` endpoint |

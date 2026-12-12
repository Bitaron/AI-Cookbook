# Research: *Refactoring* and *Working Effectively with Legacy Code*

How two books shape featureMap. Researched 2026-12-09.

- **Refactoring: Improving the Design of Existing Code**, Martin Fowler, 2nd ed. (2018, JavaScript examples).
- **Working Effectively with Legacy Code** (WELC), Michael Feathers (2004).

**Source key.** `[web]` means confirmed this session from a source in the list at the end. `[book]` means from general knowledge of the book, not re-checked here. Before quoting a `[book]` point as fact, check it against the text. The O'Reilly WELC glossary returned 403. Fowler's *Workflows of Refactoring* deck did not render. Neither was read.

---

## 1. Working Effectively with Legacy Code (Feathers)

### Core ideas

| Idea | What it says | Source |
|---|---|---|
| Legacy code | "Code without tests." Not "old code": code you cannot change with confidence. | `[book]` |
| Legacy Code Change Algorithm | 1. Identify change points. 2. Find test points. 3. Break dependencies. 4. Write tests. 5. Make changes and refactor. | `[book]` |
| Seam | A place where you can alter behaviour without editing in that place. Each seam has an *enabling point* where you choose which behaviour is used. | `[book]` |
| Sensing vs separation (ch. 3) | We break dependencies to *sense* effects we can't observe, and to *separate* code so it runs in a harness. | `[book]` |
| Characterization test (ch. 13) | "A test that characterizes the *actual* behavior of a piece of code." It pins down what the code *does*, not what it should do. Feathers coined the term. | `[web]` |
| Characterization heuristic | Put the code in a harness. Write an assertion you know will fail. Let the failure tell you the real behaviour. Change the test to expect it. Repeat. | `[book]` |
| Effect sketch (ch. 11) | Bubbles and arrows from "what can change" to "what gets changed as a side effect". Effects travel through return values, mutated arguments, and global or static data. | `[web]` |
| Reasoning forward (ch. 11) | Start from the change and ask "what breaks if we change this wrong?" | `[web]` |
| Interception point (ch. 12) | A place where you can detect the effects of a change. Keep it as close to the change point as you can. | `[web]` |
| Pinch point (ch. 12) | A narrow spot in an effect sketch where tests on a few methods detect changes in many. It is a natural place for higher-level tests, and it also helps judge the design. | `[book]` (the chapter title "Judging Design with Pinch Points" is `[web]`) |
| Feature sketch (ch. 20) | "Effect sketches where the arrows go the other direction": methods point to the fields they use. Clusters show hidden responsibilities. | `[web]` |
| Sprout / Wrap (ch. 6) | Add new behaviour in new, tested code: a sprouted method or class, or a wrapper around old code. Avoid editing the untested middle. | `[web]` for sprout, `[book]` for wrap |
| Skin and Wrap the API (ch. 15) | Put third-party or API calls behind your own interface. One version calls the real API and the other uses fakes. | `[web]` |

### Ch. 16, "I Don't Understand the Code Well Enough to Change It"

These are discovery techniques: what a human does when nobody is left to ask.

- **Notes and sketching.** Draw what you learn as you read. `[web]`
- **Listing markup.** Print the code and mark it up. Separate responsibilities with colours, bracket blocks to see method structure, and circle code to extract or to check for effects. `[web]` `[book]`
- **Scratch refactoring.** Refactor freely to learn the design: "Forget correctness. Look for design." Then "Throw all your scratch changes out!" `[web]`
- **Delete unused code.** Dead code makes the code harder to understand. `[book]`

### Ch. 17, "My Application Has No Structure"

- **Telling the story of the system.** One person asks "What is the architecture?", then keeps asking "Is that all?" Each answer adds detail, and the story becomes a roadmap. `[web]`
- **Naked CRC.** Blank index cards, one per *instance*, laid out and overlapped while someone explains the system. `[web]`
- **Conversation scrutiny.** Listen to how people describe the system. When the words and the code differ, look closer. A phrase that has no matching code may be a missing concept. `[web]`

---

## 2. Refactoring (Fowler, 2nd ed.)

### Core ideas

| Idea | What it says | Source |
|---|---|---|
| Definition (noun) | "a change made to the internal structure of software to make it easier to understand and cheaper to modify without changing its observable behavior." | `[web]` |
| Definition (verb) | "to restructure software by applying a series of refactorings without changing its observable behavior." | `[web]` |
| Two hats | You either add function or refactor, never both at once. | `[book]` (named in the workflows deck `[web]`) |
| Workflows | TDD, Litter-Pickup, Comprehension, Preparatory, Planned, and Long-Term refactoring. | `[web]` (names only) |
| Comprehension refactoring | Refactor to understand code, which puts your understanding *into the code* so the next reader doesn't have to rebuild it. | `[book]`, secondary `[web]` |
| Preparatory refactoring | "Make the change easy, then make the easy change" (Kent Beck's line, which Fowler quotes). | `[web]` article, `[book]` quote |
| Litter-pickup | Fix small problems nearby if it's cheap. If not, note them. | secondary `[web]` |
| Self-testing code (ch. 4) | Refactoring needs fast, automatic tests. Rewritten for JS in the 2nd edition. | `[web]` |
| Catalog | The "heart of the book": 66 entries at refactoring.com, 15 of them new in the 2nd edition (e.g. Split Phase, Remove Dead Code, Replace Loop with Pipeline). | `[web]` |

### Code smells (ch. 3, 2nd ed.) `[book]`

Mysterious Name, Duplicated Code, Long Function, Long Parameter List, **Global Data**, **Mutable Data**, **Divergent Change**, **Shotgun Surgery**, Feature Envy, Data Clumps, Primitive Obsession, Repeated Switches, Loops, Lazy Element, Speculative Generality, Temporary Field, Message Chains, Middle Man, Insider Trading, Large Class, Alternative Classes with Different Interfaces, Data Class, Refused Bequest, Comments.

The smells in bold are the ones about how **features map to code**:
- **Shotgun Surgery:** one change touches many modules.
- **Divergent Change:** one module changes for many unrelated reasons.
- **Global Data and Mutable Data:** shared state that couples features.

---

## 3. What this means for featureMap

Each point is a design input. The beads issue it feeds is in brackets.

1. **The map documents observable behaviour, which is exactly what refactoring must preserve.** Fowler's definition makes each feature entry the *contract* for safe change. Position the map as a refactoring safety net, not just docs. *[format spec]*
2. *(Superseded 2026-12-12: the user decided the source code is the source of truth, so the map records only what the code does. See [../spec/evidence.md](../spec/evidence.md#source-code-is-the-source-of-truth).)* **Keep actual and intended behaviour apart.** A characterization test records what the code *does*. Docs, tests and names record what was *meant*. Each feature entry needs both, plus a "divergence" note when they differ. Never "fix" the map to match intent. *[evidence/confidence model]*
3. **Verified claims should rest on a characterization recipe.** "Verified" means we put the feature in a harness and observed the result, following Feathers's heuristic. A recipe is a call sequence plus its observed output, so it can become a real characterization test later. *[evidence model, maintain skill]*
4. **The technical deep dive is an effect sketch.** For each feature, trace forward from its entry point and list effects through return values, mutated arguments, global or static data, and persistence and I/O. This is the "critical data and side effects" section. *[feature templates]*
5. **Record interception points and pinch points for each feature.** Where can you *observe* this feature, and what is the narrowest point covering most of its behaviour? Verification recipes and future tests should hook in there. *[feature templates, discover skill]*
6. **Record seams for each external dependency.** Note where a dependency (DB, queue, third-party API) can be swapped or faked: config, DI, an interface, or a link seam. Both live verification and agents changing the code need this. *[feature templates]*
7. **Discovery should follow ch. 16 and 17.**
   - Discovery writes the *system story* iteratively: a short architecture paragraph, then "Is that all?" passes until no new feature or way in appears. That stopping rule also gives a measure of how complete discovery is.
   - Listing markup becomes agent annotations of responsibilities.
   - Scratch refactoring is allowed only in a throwaway worktree and is always discarded. Use it to understand tangled code, never to ship.
   - Use feature sketches (method-to-field clusters) to find features hidden inside god classes.

   *[discover skill]*
8. **Use conversation scrutiny for the glossary and mismatch flags.** Compare the words in docs, UI text, API names and commit messages with names in the code. Disagreement points to a hidden concept or a misnamed one, so record it as an open question. *[glossary, discover skill]*
9. **Compute a feature-to-module matrix.** Once features map to code, Shotgun Surgery (one feature touches many modules) and Divergent Change (one module serves many features) fall out as derived insights. Mark Global and Mutable Data shared across features as coupling risks. Humans get the "where it hurts" view for almost nothing. *[new issue: feature-to-code matrix]*
10. **Comprehension refactoring, done safely.** featureMap never edits product code by default (pstack's edit-scope rule). It *records* what it understood in the map and files suggested renames or extractions as follow-up issues. Applying them is a separate, opt-in step with characterization tests first. *[maintain skill / open decision]*
11. **Preparatory use in greenfield.** Before changing a feature, an agent reads its map entry to find change points, effects and pinch points: "make the change easy." After the change, it updates the entry. The update and hook skills follow this loop. *[update skill, drift hook]*
12. **Every claim needs a confidence level.** Because "legacy code is code without tests", a feature with no tests or recipes can't be fully trusted. Coverage by characterization tests or recipes is a direct confidence signal for each feature. *[evidence model]*

---

## Sources

- Feathers WELC notes, ch. 11/15/17/20 (Jeremy W. Sherman): https://gist.github.com/jeremy-w/6986692
- WELC book page: https://oreilly.com/library/view/-/0131177052
- Characterization test: https://en.wikipedia.org/wiki/Characterization_test, https://www.infoq.com/news/2007/03/characterization-testing
- Mark Seemann, *Empirical characterization testing* (2025): https://blog.ploeh.dk/2025/11/03/empirical-characterization-testing/
- Fowler, *Definition of Refactoring*: https://martinfowler.com/bliki/DefinitionOfRefactoring.html
- Fowler, *Workflows of Refactoring* (section names only): https://martinfowler.com/articles/workflowsOfRefactoring/
- Fowler, *Changes for the 2nd Edition*: https://www.martinfowler.com/articles/refactoring-2nd-changes.html
- Fowler, *An example of preparatory refactoring*: https://www.martinfowler.com/articles/preparatory-refactoring-example.html
- Refactoring catalog: https://refactoring.com/catalog/

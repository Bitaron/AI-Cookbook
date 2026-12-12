# Contexts level: boundaries and relationships

Quotes are from Eric Evans, *Domain-Driven Design Reference* (2015), © Eric Evans, licensed CC BY 4.0. The bounded context questions paraphrase the DDD Crew Bounded Context Canvas.

## Bounded context questions

Evans: "Explicitly define the context within which a model applies." For each candidate context, the frontier draws from these, in this order (name and purpose first; the rest as they become askable):

1. **Name**: what does the business call this area?
2. **Purpose**: in business words, why does it exist and what does it do for whom?
3. **Class**: core, supporting or generic (STRATEGIC.md). Its *depth* sizes the rest of this list.
4. **Role**: does it mainly decide and enforce a workflow, analyse and recommend, or hold reference data for others?
5. **Inbound**: which commands, queries and events arrive, and from which context or actor?
6. **Outbound**: which commands, queries and events leave, and to whom?
7. **Language it owns**: the terms that mean something specific inside it (they go to its `GLOSSARY.md`).
8. **Business decisions**: the rules and policies it is the authority on.
9. **Assumptions**: what the design takes for granted that could prove false.
10. **Open questions**: what is still unknown; many open questions mean the boundary is still uncertain.

A generic context gets 1–3 and the buy, borrow or build question only.

## Boundary signals

Recommend a boundary when any of these shows up:

- **The same word means different things**: "loan" for a librarian versus for accounting. Two meanings → two contexts, each with its own glossary entry.
- **A different team owns it**, or would.
- **A different rate of change**: one part changes weekly with policy, another is stable for years.
- **A different class**: a core part fused with a generic part (see segregated core in STRATEGIC.md).

One word with one meaning across the whole topic is a signal for staying a single context.

## Context map

For each relationship between two contexts, name exactly **one** pattern and give the direction (which side is upstream, whose changes affect the other). Evans's own summaries:

| Pattern | Evans, *DDD Reference* | Direction |
|---|---|---|
| Partnership | "Where development failure in either of two contexts would result in delivery failure for both, forge a partnership between the teams in charge of the two contexts." | Mutual |
| Shared Kernel | "Designate with an explicit boundary some subset of the domain model that the teams agree to share. Keep this kernel small." | Mutual |
| Customer/Supplier | "Establish a clear customer/supplier relationship between the two teams, meaning downstream priorities factor into upstream planning." | Supplier upstream |
| Conformist | "Eliminate the complexity of translation between bounded contexts by slavishly adhering to the model of the upstream team." | Conformist downstream |
| Anticorruption Layer | "As a downstream client, create an isolating layer to provide your system with functionality of the upstream system in terms of your own domain model." | ACL downstream |
| Open Host Service | "Define a protocol that gives access to your subsystem as a set of services. Open the protocol so that all who need to integrate with you can use it." | Host upstream |
| Published Language | "Use a well-documented shared language that can express the necessary domain information as a common medium of communication, translating as necessary into and out of that language." | Often paired with Open Host Service |
| Separate Ways | "Declare a bounded context to have no connection to the others at all, allowing developers to find simple, specialized solutions within this small scope." | None |
| Big Ball of Mud | "Draw a boundary around the entire mess and designate it a big ball of mud. Do not try to apply sophisticated modeling within this context." | Usually upstream legacy |

Recommending a pattern:

- Downstream is core and upstream is legacy or a third party → Anticorruption Layer, so the core's language stays its own.
- Downstream is generic or supporting and the upstream model is fine → Conformist is cheap and honest.
- Both sides one team, released together → Partnership, or Shared Kernel for a small shared model.
- Many consumers → Open Host Service, usually with a Published Language.

## Extending `GLOSSARY-MAP.md`

Keep upstream's two sections, `## Contexts` and `## Relationships`, and their line shapes. Add two things only:

- a class tag on each context line;
- the pattern and direction on each relationship line. When one pair of contexts relates in two ways (an event flowing back, a second integration), give each its own line and its own pattern.

```md
# Glossary Map

{Optional domain vision statement: one paragraph, see STRATEGIC.md.}

## Contexts

- [Lending](./src/lending/GLOSSARY.md) (core): lends items to members and enforces lending rules
- [Catalogue](./src/catalogue/GLOSSARY.md) (supporting): describes the titles the library holds
- [Identity](./src/identity/GLOSSARY.md) (generic): signs members in

## Relationships

- **Catalogue → Lending** (Customer/Supplier; Lending downstream): Catalogue publishes `TitleAdded`; Lending makes copies of it lendable
- **Identity → Lending** (Conformist; Lending downstream): Lending uses Identity's `MemberId` as is
```

The vision statement is the only new section.

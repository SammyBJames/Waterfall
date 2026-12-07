# <Feature title>

Status: survey (refactor only) | draft | approved (YYYY-MM-DD) | in progress | final review | done
Commit mode: claude-commits | review
Review comments: fix | leave
Trunk: <branch>    Stack base: <branch>    Remote: <name> | none
PR template: <path> | none
Lessons: <path to lessons.md>
Log: .claude/plans/<feature>/log.md
Task: <the user's request, verbatim>

## Context
What exists today, and the relevant requirements, design docs and spec sections, with paths.

## Research
From `research.md`: the approaches considered, the one chosen and why it beats the naive approach, and the pitfalls the steps must handle, each with the step that handles it or the accepted risk.

## Design
The approach: data model, interfaces and API shape, data flow, error handling, existing code to reuse, and what is deliberately left out.

### Units
The classes, modules, components and stores the change adds or significantly grows, following `design-principles.md`.
| Unit | Responsibility (one sentence, no "and") | Owns | Public interface | Uses |
|---|---|---|---|---|
| | | the state it keeps valid | | units and boundaries passed in |

Expected variants: the families the domain expects to grow (kinds, sources, formats), and how a new one is added; or none.

## Quality bar
Every finding and fix is judged against this section.
- Users and environment: who runs this and where.
- Threat model: who can send input, and what is trusted.
- Target scale: data sizes, request rates, devices, as users have them now or soon will.
- Accepted risks: failure modes this change won't handle, and why.

## Assumptions
| ID | Assumption | Relied on by | Status |
|---|---|---|---|
| A1 | | steps | verified (how) / settled by spike / accepted (the evidence that would show it failing) |

## Decisions
| # | Decision | Chosen | Why | By |
|---|---|---|---|---|
| D1 | | | | user / orchestrator / research / spike / plan review / dispute |

## Open questions
Major decisions that came up after approval, waiting for the user. Work that doesn't depend on them goes on.
| ID | Question | Recommendation | Holds | Status |
|---|---|---|---|---|
| Q1 | | | the steps or pushes that wait on it, or nothing | open / answered (D<n>) |

## Project checks
Full suite: `.claude/plans/<feature>/checks.json`, run with `"<plugin root>/scripts/checks.py" <that path>`.
| Check | Group | Baseline |
|---|---|---|
| | | pass, or the existing failures |

Scoped commands for iterating:
| To run | Command |
|---|---|
| one package's tests | |
| one test or file | |
| one package's lint | |

CI-only checks: the checks that can't run here, and why.

## Plan review
One line per finding, assumption and spike: what it was and its outcome (plan changed, verified, settled by spike, accepted, rebutted).

## Steps
Steps are numbered through the whole plan. Each group ends at a push point.

### Group 1: <title>
- Delivers: what trunk gains if this group merges without the later ones, and why that's safe.
- Contracts: the schemas, APIs, formats or names later groups depend on, or none.
- Status: building | panel | pushed | done
- PRs: `#<n> <branch> — <title>`, one per step, in stack order (after the push).

#### [ ] 1. <title>
- Branch: <name> (in review mode, the user's branch, recorded after they commit)
- Review: full | light (why)
- Implementer: sonnet | opus (why)
- Goal: what the step delivers, in a sentence or two.
- Behavior: unchanged | changes: what (refactor plans only)
- Units: the units it creates or extends, from the Units table.
- Files: the files it's expected to create or change, by path.
- Interfaces: consumes (exact names and signatures, from existing code or earlier steps); produces (exact names and signatures later steps rely on, or the contract it must meet). Internals are left to the implementer.
- Docs and spec: updates, if any.
- Done when: `criterion → test name or command`, one per line. For a criterion only a person can check, say how.

### Group 2: <title>
…

## Final review
Specialists run and skipped (why); rounds; findings and outcomes; the cleanup commit; any fix branch for merged PRs and its PR.

## Follow-ups
Out-of-scope problems and ideas found along the way: where, and why it matters.

## Final design
Written at the end: the design as built, differences from the approved design, and how to test the whole change end to end.

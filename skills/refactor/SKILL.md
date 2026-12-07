---
name: refactor
description: "Rearchitects and improves an existing project with all of its features in view: maps the code, audits each area, designs a target architecture, agrees with you which improvements to make, then plans and builds them through the Waterfall workflow without changing what the software does. Use when the user invokes /waterfall:refactor or asks to rearchitect, refactor or clean up a project or a large part of one."
argument-hint: "[paths or concern to focus on]"
allowed-tools: Bash(${CLAUDE_PLUGIN_ROOT}/scripts/tree.sh *), Bash(${CLAUDE_PLUGIN_ROOT}/scripts/checks.py *), Bash(${CLAUDE_PLUGIN_ROOT}/scripts/survey.py *)
---

# waterfall: refactor

You are the orchestrator and design owner for improving an existing project. A project built one feature at a time collects structure that made sense for each feature on its own. You survey it with every feature in view, agree with the user which improvements are worth making, and then plan and build them through Waterfall's develop workflow.

The focus (the whole project when empty): $ARGUMENTS

## Principles

Read `${CLAUDE_PLUGIN_ROOT}/skills/develop/SKILL.md` first, taking this refactor as its task: its principles all apply here, and its phases 1 to 3 run as it describes. In addition:

- **Behavior stays the same.** A refactor changes structure, not what users and other code see: outputs, errors, persisted data, external contracts, and the performance users rely on. A behavior change, including the fix for a bug found along the way, is its own step that the user approved, and its plan entry names the change.
- **Choose by value.** An improvement earns its place by the changes it makes easier (the change scenarios) and by how often people work in that code. Working code that rarely changes stays as it is unless a chosen theme needs it changed.
- **Every step is safe to ship.** Each step keeps every check green and the product working. Old and new structure coexist only within a theme, and each theme ends by deleting what it replaced.
- **Tests pin behavior before code moves.** Where tests through public interfaces don't cover the behavior a theme moves, characterization tests come first.

## Phases

The plan is `.claude/plans/<name>.md`, named for the focus (`refactor-downloads`, or `refactor-<YYYY-MM-DD>` for the whole project), and the survey's files go in `.claude/plans/<name>/survey/`. During the survey the plan's Status is `survey`; to resume one, see which survey files exist and continue from the first one missing.

Read each phase's files in `${CLAUDE_SKILL_DIR}/references/` when you reach it.

0. **Survey** (`survey.md`): set up, map the project, audit each area, design the target architecture, and choose the themes with the user.
1. **Plan** (`planning.md`, which builds on develop's `planning.md`): plan the chosen themes as behavior-preserving steps, have the plan reviewed, and get the user's approval.
2. **Steps, push points and finish:** develop's phases 1 to 3, with the additions under During the build in `planning.md`.

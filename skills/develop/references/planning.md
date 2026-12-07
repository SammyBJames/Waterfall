# Phase 0: setup and plan

## Setup

1. **Repo state.** Run `git status --porcelain`, `git branch --show-current` and `git log --oneline -5`. If the tree isn't clean, ask the user whether to commit, stash or include the changes; never stash or discard them yourself.
2. **Trunk.** `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`, or `git symbolic-ref --short refs/remotes/origin/HEAD`. If the user is on another branch, ask whether to stack on it or on trunk.
3. **Hide plans.** Make sure `.claude/plans/` is in `$(git rev-parse --git-common-dir)/info/exclude`. Don't edit `.gitignore`.
4. **Lessons.** Run `"${CLAUDE_PLUGIN_ROOT}/scripts/tree.sh" shared` and read `lessons.md` in the directory it prints, if it exists. Apply it throughout, and record its path in the plan.
5. **Checks.** Find the build, typecheck, lint, format-check and test commands, preferring what CI runs (`.github/workflows/`), then `CLAUDE.md`, `CONTRIBUTING.md`, the build files and the lessons file. Write them to `.claude/plans/<feature>/checks.json` (the header of `checks.py` documents the format):
   - Use quiet forms that print failures but not passes (`cargo test -q`, `pytest -q`, `vitest run --reporter=dot`).
   - Put checks that share a toolchain or build directory in one **group**, in the order they should run. Separate groups run in parallel.
   - Include checks that need Docker or devices only if they can run here, and say in the plan which ones only CI runs.
   - The checks run on uncommitted work, so a check that compares against the index or `HEAD` (regenerate a file, then `git diff --exit-code`) fails on correct changes. Rewrite it to compare fresh output with the working-tree file (generate to a temporary file and `diff` the two), and note the rewrite in the plan.
   - Record **scoped commands** for iterating: one package's tests, one test file or filter, one package's lint.
6. **Baseline.** Run `"${CLAUDE_PLUGIN_ROOT}/scripts/checks.py" .claude/plans/<feature>/checks.json` (again while it exits 3) and record the failures that already exist.
7. **Tools.** If commit mode is possible, check that `gh stack --version` works.
8. **PRs.** Find the GitHub remote (`git remote -v`) and check `gh auth status`. Without either, tell the user that PR titles and descriptions will be written to files instead of pushed. Note the repo's PR template if it has one (`.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/`, `docs/pull_request_template.md`).

## Study and research

Read what the task touches: requirements, design docs, API spec, the relevant modules and tests, and recent history on those paths. Use Explore agents for wide searches and keep only their conclusions.

You study the codebase; the `waterfall:researcher` studies the outside world: how other companies build comparable systems, the industry's best practices, the algorithms literature, and fields that solved the same shape of problem, so the design can start from the best known approach, or a new combination of them, instead of the obvious one. It doesn't read the repo, so tell it what it needs to know. As soon as you can state the problem, launch it once, with:

- the problem in a few sentences, and the sub-problems that are genuinely hard (concurrency, ordering, sync, scale, search, ranking, migrations), not the glue;
- the **requirements** a solution must meet, especially the ones that make it hard or rule out the usual approach (offline use, multi-device sync, the target scale, latency, the devices it runs on);
- the constraints from the codebase: language, frameworks, storage, existing dependencies and anything already decided, and a rough Quality bar;
- how deep to go: `quick` when the problem is well trodden and the industry standard will clearly do, `standard` by default, `broad` when the requirements rule out the usual approaches or the problem is central to the product;
- the report file `.claude/plans/<feature>/research.md`.

Keep studying while it runs. When it returns, read its summary and the report sections you need. Each real alternative it found becomes an option in your questions to the user, with its cost. A synthesized approach is a proposal: what it leaves unproven goes to the plan's Assumptions, usually for a spike. If you choose against its recommendation, log why in Decisions.

## Ask, up front

Settle every decision you can now, so the run never waits on one. Ask with AskUserQuestion in as few calls as possible, recommend an option, and give each option's cost. Decide conventional defaults yourself and log them.

- **While the researcher runs,** ask what doesn't depend on its findings: the Quality bar, scope, commit mode, branch names and review comments.
- **After it returns,** ask about each decision with a real trade-off that the code, requirements and research don't settle: approach, data model, API shape, dependency or custom code, migrations, UX.

The questions always include:

- **Quality bar.** Draft it and ask about anything the project doesn't settle. Reviewers judge every finding against it, so describe the real users, threats and environment. Target scale is what users have now and can be expected to reach soon; a local single-user tool needs a local single-user tool's defenses.
- **Commit mode:** Claude commits each step on its own `gh stack` branch, or the user reviews, commits and creates branches. In commit mode, propose branch names that follow the repo's pattern (`git branch -a`), or `<feature>/<nn>-<step-slug>`.
- **Review comments** on the draft PRs: Waterfall fixes the clear, in-scope ones as new commits and lists the rest for the user (`fix`, recommended), or leaves them all to the user (`leave`). Either way it never replies on GitHub.

## Write the plan

Write `.claude/plans/<feature>.md` from `plan-template.md`, where `<feature>` is a short slug. The plan states what each step delivers and the contracts between steps, and leaves internals to the implementer.

**Units.** Read `design-principles.md`, then design the structure before the steps: the Design section's Units table lists each class, module, component or store the change adds or significantly grows, its one responsibility, the state it owns and its public interface, and which existing units it uses. This is where the code's shape is decided: a concern with its own state or rules gets its own unit here, rather than landing in whatever existing unit is nearest, and an existing unit that would take on a second job is split as part of the step that first touches it. Name the families of variants the domain expects to grow, so their extension point is planned, and plan no others.

Each **step**:

- is reviewable in about 10 minutes and makes sense as one PR in a stack;
- leaves every check green without depending on a later step;
- builds on the previous one, foundations first (schema and core logic, then API, then UI);
- includes its own tests, docs and spec updates;
- names the units it creates or extends, the files it creates or changes, and the interfaces it consumes and produces: exact names and signatures where earlier steps or existing code fix them, and the contract it must meet where they don't;
- has done-criteria that each name the test (by the behavior it checks) or command that proves it;
- has a **review tier**. Light is for steps with no new or changed logic: docs, comments, config values, renames and moves, behavior-preserving mechanical refactors, test-only changes, generated code. Full is for everything else, and always for security, persistence, concurrency, migrations and public APIs. When unsure, choose full, and keep light work in its own steps where that's natural;
- has an **implementer model**: Sonnet, unless the step is genuinely hard to get right (subtle concurrency or state, an intricate algorithm, a cross-module refactor), which names Opus and says why. Most steps are Sonnet; the step loop escalates when a Sonnet attempt fails.

**Push points.** Group consecutive steps into groups of about 3–6, each ending at a **push point** where its PRs go out as drafts for CI and for the user's collaborators to review, a few at a time. Put a push point where everything below it is safe to merge on its own: every check green, nothing half-built that users can reach (keep it unwired or behind a flag), and migrations that later steps only add to. A group that lands contracts later groups build on (schemas, public APIs, data formats, config and flag names) shapes them for those later needs, because once its PRs are under review, changing them means rework in reviewed code. A small change can be one group.

**Walking skeleton.** When the change spans layers or components that haven't worked together before (storage, API and UI, for example), make the first group the thinnest real end-to-end path through every layer, kept unwired from users or behind a flag, so every contract is exercised before later steps build on it. When the only question is whether the layers can connect at all, a prototyper's throwaway spike answers it more cheaply.

**Assumptions.** List the plan's load-bearing assumptions: what the steps take for granted that, if wrong, would change a contract, the design or several steps. Ignore what the code already guarantees.

## Review once

Launch `waterfall:plan-reviewer` with the plan path, the research report path and the report file `.claude/plans/<feature>/plan-review.md`. While it runs, nothing else waits on it.

1. **Spikes.** Give each assumption it marks `spike` to a `waterfall:prototyper`, with the plan path, the assumption's ID and question, and the report file `.claude/plans/<feature>/spikes.md`. Independent spikes can run in parallel. Accept the rest with a note of the evidence that would show them failing.
2. **Questions.** Decide minor `ask` assumptions yourself, and ask the user the major ones together.
3. **Revise.** Change the plan for each blocking finding and spike result, or rebut the finding with evidence. Take a suggestion only if it makes the plan clearer or better structured without adding scope.
4. **Re-review only if needed.** If the revisions changed contracts, push points or several steps, append your answers under `## Orchestrator response (round 1)` in the report file and SendMessage the reviewer the round, or start a fresh one if its context is large. That is the last round: settle anything still open yourself and log it in Decisions.

Log the review and spikes in the plan's Plan review section.

## Approve

Summarize the plan in a few lines: the groups and their steps, the approach chosen from the research and what was rejected, what the plan review and spikes changed, and the assumptions accepted. Show the user the summary and the file path, and revise until they explicitly approve. Then set `Status: approved (<date>)`, and set it to `in progress` when Phase 1 starts.

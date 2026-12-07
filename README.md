# Waterfall

A Claude Code plugin for plan-first development with skeptical, proportionate review.

1. **Plan.** `/waterfall:develop <task>` studies the project and its **lessons file** (what earlier Waterfall runs in this repo learned), and a `researcher` searches the web for how other companies build similar systems, the industry's best practices and the algorithms research, including fields that solved the same shape of problem, so the design starts from the best known approach, or a new combination of them, rather than the obvious one. Claude asks every design decision up front and writes a plan to `.claude/plans/<feature>.md`, which is excluded from git. The plan has the design, a **Quality bar** (users, threat model, target scale, accepted risks) that every finding and fix is judged against, and small steps that each keep the build green, each with a review tier, the interfaces it consumes and produces, and done-criteria that name the test or command proving them. Steps are grouped into **push points** of a few steps each, where everything below is safe to merge. A `plan-reviewer` checks the plan once, and a `prototyper` settles any assumption only running code can answer. Nothing is built until you approve the plan.
2. **The run.** After approval, Claude runs to the end without stopping. Minor decisions it makes and logs; a major one (design, scope, Quality bar, dependencies, your decisions, anything destructive) goes on an Open questions list while work that doesn't depend on it carries on. The step list is fixed: ideas and findings that need new work become follow-ups, never new steps.
3. **Each step.** The `implementer` (Sonnet, or Opus for steps the plan marks hard or after a failed attempt) builds the step to Waterfall's design principles, test-first where it makes sense, and runs the full checks once. The `reviewer` checks it for bugs, security, reliability, performance, design, maintainability and conformance to the plan, mutation-checks new tests, and reports only findings worth their fix. Light-tier steps (no logic changes) get a lighter, cheaper review. A finding blocks only if it passes one of five gates (failing checks, unmet contract, proven defect, in-model threat, design that makes the code substantially harder to change). Blocking findings that are traced but not proven go to an independent `validator` before anyone fixes them. The rest are argued out with evidence for at most 3 rounds. In commit mode, each step is committed on its own `gh stack` branch; in review mode, you get a `change-summary` and commit it yourself.
4. **Push points.** At the end of each group, a lean panel (correctness and maintainability, plus tests, reliability, security, performance or design when the group touches their area) looks for blocking problems only, and Claude pushes the group as **draft PRs** and keeps building. Your collaborators review a few PRs at a time, and CI runs as you go.
5. **Between steps,** Claude looks once at the open PRs' CI and review comments, without ever waiting on them. It fixes CI failures, and clear, in-scope review comments if you chose that, as new commits on the PR's branch, and lists everything else for you. It never replies on GitHub.
6. **Final review.** At the last push point, specialists review the whole change. Correctness and maintainability always run; the others run when the change touches their area. Blocking fixes go on the branch that introduced the problem, and the minor findings worth keeping go into one cleanup commit. Then the last group is pushed, and you get an overview: the final design, the decisions Claude made, the open questions waiting for you, and the PRs.

Claude only opens and updates draft PRs. It never marks one ready, requests reviewers, merges, or amends a pushed commit, and rebased branches go out only through `gh stack push` and `gh stack sync`, whose lease checks refuse to overwrite work it hasn't seen.

Waterfall is opinionated about structure (`skills/develop/references/design-principles.md`): code should be simple, extensible and easy to work with. Each unit has one responsibility and owns its state, each piece of data has one source of truth, dependencies point toward the core and those on the network, storage and clock are passed in, extension points exist only where the domain expects change, and tests check behavior through public interfaces. The plan designs the units before any step is built, the implementer builds to the principles, and the step reviewer and the `maintainability-reviewer` hold the code to them.

## Refactoring

`/waterfall:refactor [focus]` improves a project that grew one feature at a time, with every feature in view. The focus can be paths or a concern, such as "state management"; without one, it covers the whole project.

1. **Map.** `scripts/survey.py` measures the code from git history: size by directory, **hotspots** (large files that change often, where structure costs the most), and **change coupling** (files that keep changing together, often one concept spread across modules).
2. **Audit.** An `auditor` per area maps how the area is built and finds what makes it harder to work with: units with several jobs, scattered or duplicated state, unnecessary complexity, seams where features were bolted together, unclear code and bad practices. It weighs each finding by how often that code changes.
3. **Architecture.** An `architect` inventories every feature and the contracts it must keep, finds what crosses areas (one concept modeled several ways, one mechanism built several times), and designs the target architecture. It writes **change scenarios**, likely future changes with what each touches now and in the target, and groups the work into **themes** that can each be merged on their own, each with its value, cost, risk and migration strategy.
4. **You choose** the themes to deliver, and which defects found along the way to fix.
5. **Plan and build** through the develop workflow. Each theme adds characterization tests where behavior isn't pinned, builds the new structure, moves callers, and deletes the old code. Steps are marked `Behavior: unchanged`, and reviewers block any behavior change. The final review measures the result against the change scenarios.

## Reviewing collaborators' PRs

`/waterfall:review-pr <pr>` reviews someone else's PR, or the whole stack it belongs to:

1. **Architecture first.** An `architecture-reviewer` summarizes the stack's architectural decisions and judges whether they're the best fit for what the author is trying to do. If a better architecture exists, Claude shows you the case and asks whether to suggest it to the author before anyone reviews the code line by line.
2. **Each PR.** A `pr-reviewer` per PR checks it across every dimension and writes each finding as a review comment: the problem, why it's a problem when that isn't obvious, and a fix, often as a GitHub suggestion. A `validator` confirms every finding before it becomes a comment.
3. **The stack.** A specialist panel reviews the whole stack for what only shows across PRs.
4. **You submit.** The comments go into your **pending review** on each PR, where only you can see them. You edit or delete any of them, then submit each review yourself.

`/waterfall:rereview-pr <pr>` follows up after the author pushes changes. It fetches the latest stack, checks each thread you started, and resolves the threads whose problem is fixed. For threads that aren't fixed, or where the author replied, it drafts follow-up replies. It also reviews the new changes, adding any new problems as draft comments. Resolving threads is the only thing it does that others see straight away; it lists any thread the author resolved without fixing, for you to reopen.

Review state lives in `.claude/reviews/pr-<bottom PR>/`, which is excluded from git.

## Commands

| Command | What it does |
|---|---|
| `/waterfall:develop <task>` | Runs the full workflow. Rerun it in a new session to resume from the plan file. |
| `/waterfall:review [base-ref] [--panel]` | Reviews the working tree or a branch, with one reviewer or the seven-specialist panel. |
| `/waterfall:refactor [focus]` | Surveys the project, designs a target architecture, and builds the improvements you choose without changing behavior. |
| `/waterfall:review-pr <pr>` | Reviews a collaborator's PR or stack, and leaves draft comments in your pending reviews. |
| `/waterfall:rereview-pr <pr>` | Checks whether your earlier comments were fixed, resolves those that were, drafts follow-ups, and reviews the new changes. |
| `/waterfall:comment-cleanup [base-ref \| files]` | Doc comment on every function, sparing inline comments, no history in comments. |
| `/waterfall:change-summary [base-ref \| base...head]` | How it works, PR title and description, and commit message. |

## Install

Requirements:

- macOS or Linux (on Windows, use WSL). The hook and helper scripts are shell and Python scripts.
- `git` 2.31 or later and `bash`, for the snapshot helpers.
- `python3`, for the check runner and the hook that keeps reviewers out of your working tree.
- For draft PRs: the GitHub CLI, signed in (`gh auth login`), and a GitHub remote. Without them, PR titles and descriptions are written to files instead.
- For `review-pr` and `rereview-pr`: the GitHub CLI, signed in, run from a checkout of the PR's repository.
- For commit mode: the [`gh stack`](https://gh.io/stacks) extension (`gh extension install github/gh-stack`).

```bash
# Straight from GitHub
claude plugin marketplace add SammyBJames/Waterfall
# Or from a local clone, to edit it (changes apply after /reload-plugins)
git clone https://github.com/SammyBJames/Waterfall.git
claude plugin marketplace add ./Waterfall

claude plugin install waterfall@waterfall
```

To update: `claude plugin marketplace update waterfall && claude plugin update waterfall@waterfall`, or `git pull` in a local clone.

## Layout

- `skills/develop/`: the orchestrator. `SKILL.md` gives the overview, and `references/` holds the design principles, planning, the plan template, lessons, the step loop, push points and PRs, the final review and git.
- `skills/review-standards/`: rules every reviewer loads (evidence levels, weighing findings against the Quality bar, blocking gates, calibration examples, snapshot worktree, report format), plus one checklist per review dimension in `references/`, each with what not to report; the tests checklist holds the mutation-testing procedure.
- `skills/refactor/`: the refactor workflow's survey and planning; it runs the build through `skills/develop/`.
- `skills/review-pr/`, `skills/rereview-pr/`: review and re-review a collaborator's PR stack. The comment style is in `skills/review-standards/references/pr-comments.md`.
- `skills/comment-cleanup/`, `skills/change-summary/`: run in a forked Sonnet subagent.
- `agents/`: the `researcher`, `plan-reviewer` and `prototyper` for planning; the `implementer`, the step `reviewer` and the `validator`; seven `*-reviewer` specialists for the push-point and final panels; the `auditor` and `architect` for refactors; and the `architecture-reviewer` and `pr-reviewer` for reviewing collaborators' PRs.
- `scripts/tree.sh`: working-tree fingerprint, snapshot commit, snapshot worktrees (under `~/.cache/waterfall/tmp`, or `$WATERFALL_CACHE`), and the repo's shared directory for the lessons file, all without touching your index.
- `scripts/survey.py`: maps a repository's size, hotspots and change coupling from git history for a refactor.
- `scripts/gh-review.py`: finds and fetches a PR stack, lists the review threads you started, adds comments and replies to your pending reviews, and resolves threads. It never submits a review.
- `scripts/checks.py`: runs a plan's check suite once per working tree and caches the result in `~/.cache/waterfall/<repo>/checks/`.
- `hooks/hooks.json` and `scripts/guard-review-writes.py`: block every Waterfall agent except the implementer from editing anything outside its snapshot worktree and report files.

Models: the researcher, plan reviewer, architect and architecture reviewer run on Opus at `high` effort; the reviewers (including the PR reviewer), the auditor, validator and prototyper on Opus at `medium`; and the implementer and the `comment-cleanup` and `change-summary` skills on Sonnet at `medium`. The orchestrator runs on your session's model; Opus is plenty. It does all the coordinating itself, because the main session's prompt cache lasts an hour while a subagent's lasts five minutes: a subagent that waits on other agents or on checks pays to re-cache its whole context every time.

## Tuning

Each step's **Record** in the plan's log (`.claude/plans/<feature>/log.md`) has its review tier, rounds, blocking findings by gate and outcome, if-minor findings applied and skipped, mutation results, escalations and escapes. Compare those across real tasks when you change the prompts:

- **Precision:** many findings rejected by the validator, rebutted or deferred mean the reviewers are too noisy.
- **Recall:** escapes (problems a later review found in an earlier step) mean the reviews are too lax, or the step's tier was too low.
- **Rounds:** many review rounds per step mean the implementer needs a stronger model or clearer steps.
- **Rework:** fixes to pushed PRs from panels, CI or review comments show what the step reviews and local checks are missing.

Run `claude plugin validate .` after you make changes.

## License

[GPL-3.0-or-later](LICENSE). You may use, modify and share Waterfall; if you distribute a modified version, you must release its source under the same license.

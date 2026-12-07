# Draft PRs: push points, CI and review comments

The user's collaborators review the change a few PRs at a time while it is built, and CI runs on each group as soon as it's pushed. Nothing ever waits for CI or for a reviewer: you check on them between steps and keep building.

PRs are drafts, opened and updated only. Never mark one ready (`gh stack submit --open` does: never pass it), request reviewers, merge, or reply to, react to or resolve a comment or review. In review mode the user commits the branches, and you still open their draft PRs.

## At a push point

Set the group's Status to `panel`. The scope is the group's branches: `<branch below the group>...<group's top branch>`.

At the **last** push point, run the final review (`final-review.md`) in place of the lean panel below, then come back for steps 3–6.

### 1. Lean panel

Choose specialists by what the group touches:

| Specialist | Run it when the group… |
|---|---|
| `waterfall:correctness-reviewer` | always |
| `waterfall:maintainability-reviewer` | always: structure is cheapest to fix before the PRs go out |
| `waterfall:tests-reviewer` | has behavior that only works when several of its steps work together, or tests added after the step reviews |
| `waterfall:reliability-reviewer` | writes persistent state, runs concurrent or background work, uses the network or IPC, or adds migrations |
| `waterfall:security-reviewer` | handles outside input, auth, sessions or secrets; builds paths, shell commands, queries or URLs; or crosses a sandbox or plugin boundary |
| `waterfall:performance-reviewer` | touches queries, loops over growing data, hot request or render paths, or large payloads, at a scale the Quality bar makes matter |
| `waterfall:design-reviewer` | lands contracts that later groups build on (the group's Contracts line) |

The whole-change design review waits for the final review. Log skipped specialists and why in the log.

Take a tree fingerprint, then launch the chosen ones in parallel, in one message, each with the plan path, the scope, each step's branch and commit (to tag findings), the Follow-ups list (known issues, not to be re-reported), the words `lean panel: report blocking findings in full and if-minor ones in one line each`, and a report file `.claude/plans/<feature>/group-<g>-<specialist>.md`. Check the fingerprint when they finish.

Then:

1. Merge findings that share a root cause. Send `traced` blocking findings to validators, one per report with its finding numbers, all in one message.
2. Rule on each remaining blocking finding: valid, invalid (rebut with evidence) or deferred (why, against the Quality bar). Every if-minor finding goes to the log for the final review to triage; none is fixed now.
3. Fix the valid ones on the branch that introduced each, lowest first: the group's own branches as in `git.md` (Fixing an earlier branch), an earlier group's pushed branch as below (Fixing a pushed branch), yourself when small, or with a fresh `waterfall:implementer` given the plan path, the report paths and finding numbers. Every bug fix gets a regression test. Confirm `checks.py` on the top branch.
4. Append `## Orchestrator response (round 1)` to each report with open findings (`F<n>: fixed (commit) | rebutted (evidence) | deferred (why)`) and send those specialists the round. Fresh specialists are fine: everything they need is in the file. That is the last round; settle anything still open, and log it.

A finding that needs a major decision is an open question. If its PR can't safely go out without the answer, hold the push for that branch and the ones above it, and keep building; otherwise push and note the question in the PR body.

### 2. Docs

The steps updated their own docs and specs. Fix any the panel found stale on the step's branch.

### 3. Sync

Run `git fetch <remote>`, then the pushed-branch check (below). If trunk moved or a PR of this stack was merged, run `gh stack sync`: it rebases the stack onto trunk, skips merged branches and pushes with lease checks. If it reports a conflict or divergence, it restores the branches and pushes nothing: resolve the conflict with `gh stack rebase` when both sides' intent is clear, and otherwise add an open question, hold the push and keep building. Confirm `checks.py` on the top branch after any rebase, and record the SHAs it pushed in the log.

### 4. Write each PR

For each new branch, run `change-summary` with the range `<parent>...<branch>`, where the parent is the branch below it in the stack (the stack base for the first branch). From its output:

- **Title:** its PR title.
- **Body:** its PR description. If the plan names a PR template, fill the template's sections from that description instead, and leave any checklist the author must tick unticked. End the body with one line placing the PR in the change: `Part <k> of <n>: <feature title>, group <g> (<group title>).` Don't link to the plan; it isn't in git.

Save each body to `.claude/plans/<feature>/pr-<step>.md`.

### 5. Push and create

- **With `gh stack`** (commit mode, or review mode when `gh stack view` shows the user's branches): from the group's top branch, run `gh stack submit --auto`. It pushes the stack atomically and creates each new PR as a draft. Then set each new PR's text: `gh pr edit <branch> --title "<title>" --body-file .claude/plans/<feature>/pr-<step>.md`.
- **Without it:** for each new branch, lowest first, `git push -u <remote> <branch>` (never with force; if the push is rejected, stop pushing and add an open question), then `gh pr create --draft --base <parent> --head <branch> --title "<title>" --body-file .claude/plans/<feature>/pr-<step>.md`.

Without a GitHub remote or `gh` auth, skip steps 3, 5 and 6, and give the user the PR files' paths at Finish.

### 6. Verify and record

For each new branch, `gh pr view <branch> --json number,url,isDraft,baseRefName,title`: it must be a draft on the right base, with the title you wrote. Put the PRs in the group's PRs line, set its Status to `pushed`, and record each pushed branch's SHA (`git rev-parse <branch>`) in the log. Tell the user in two lines which PRs went out, and go on with the next step at once: CI results come later.

## Between steps: CI and review comments

Before each step, while the tree is clean, check every open PR of this stack once. This is one look, never a wait: don't use `--watch`, `sleep` or a polling loop, and move on whatever is still pending.

```bash
gh pr checks <branch> --json name,bucket,link
gh pr view <branch> --json state,isDraft,reviewDecision,reviews,comments
gh api "repos/{owner}/{repo}/pulls/<number>/comments" --jq '.[] | {id, path, line, body, user: .user.login, created_at}'
```

**CI.** `pending`: move on. `fail`: read the failure (`gh run view <run-id> --log-failed | tail -n 80`).

- A check the lessons file or the log already knows as flaky, or a failure clearly outside the change (a runner or network error): rerun it once with `gh run rerun <run-id> --failed`, and log it.
- A real failure: fix it on that PR's branch (below). If the same failure comes back after a fix, or the fix would be a major change, add an open question and stop working on it.
- A CI-only check failing in a way the local checks could have caught: add the lesson.

**Review comments** (with `Review comments: fix` in the plan). Read only comments and reviews newer than the ones the log records as handled. For each:

- A clear, in-scope request (a bug, a missing test, a naming or clarity fix, a small simplification): fix it on that PR's branch.
- A question, a design or scope change, a disagreement, or anything you're unsure of: add it to Open questions with the PR and a link, for the user to answer.
- Record the comment's ID and what you did in the log, so it's handled once. Never reply on GitHub; the user does, and the final overview lists what you fixed for each comment so they can.

With `Review comments: leave`, only list new comments in the final overview.

**Merged PRs.** Note them in the log. The next push point's sync rebases the stack past them; a fix for a merged PR goes on a new branch (below).

## Fixing a pushed branch

1. Do the pushed-branch check (below).
2. With a clean tree, `git checkout <branch>`. Make the fix yourself when small, or with a fresh `waterfall:implementer` given the plan path, the step, and the failure log or comment. Every bug fix gets a regression test. Run `checks.py`.
3. Commit it as a **new commit** with a one-line message. Never amend, squash or reorder commits that are pushed: reviewers read what changed since they looked.
4. `gh stack rebase --upstack`, resolving conflicts as in `git.md`, then `gh stack push` (lease-checked, atomic). Record the new pushed SHAs in the log.
5. `gh stack top`, confirm `checks.py`, and go on.

In review mode, hand the fix to the user as `git.md` describes instead of steps 2–4, and record the SHAs after they push.

A fix for a PR that is already merged goes on a new branch on top of the stack, named in the repo's pattern or `<feature>/<nn>-fixes`, with its own draft PR at the next push point; its body says which merged PR each fix belongs to.

## The pushed-branch check

Before anything that pushes, after `git fetch <remote>`: for every pushed, unmerged branch, `git rev-parse <remote>/<branch>` must equal the SHA the log last recorded for it. If one differs, someone else pushed to it: don't push. Add an open question naming the branch and the commits (`git log <recorded>..<remote>/<branch>`), and keep building on the unpushed steps.

# Final review

The final review runs at the last push point, before its push. Earlier groups' PRs may already be in review or merged, so every fix to them is a new commit on their branch, or a new branch for merged ones (`prs.md`, Fixing a pushed branch).

Set the plan's status to `final review`. The scope is `<stack-base>...HEAD`, from the top of the stack. Take a tree fingerprint (`"${CLAUDE_PLUGIN_ROOT}/scripts/tree.sh" fingerprint`).

## 1. Launch the panel

Choose specialists by what the whole change touches; when in doubt, include one.

| Specialist | Run it when the change… |
|---|---|
| `waterfall:correctness-reviewer` | always |
| `waterfall:maintainability-reviewer` | always |
| `waterfall:design-reviewer` | adds modules, layers or public APIs, or departs from the plan's design |
| `waterfall:tests-reviewer` | has behavior that only works when several steps or groups work together, or tests added after the step reviews |
| `waterfall:security-reviewer` | handles outside input, auth, sessions or secrets; builds paths, shell commands, queries or URLs; or crosses a sandbox or plugin boundary |
| `waterfall:reliability-reviewer` | writes persistent state, runs concurrent or background work, uses the network or IPC, or adds migrations |
| `waterfall:performance-reviewer` | touches queries, loops over growing data, hot request or render paths, or large payloads, at a scale the Quality bar makes matter |

Log skipped specialists and why in the plan's Final review section. Launch the chosen ones in parallel, in one message, each with:

- the plan path and the scope;
- each step's group, branch and commit, to tag findings;
- the Follow-ups list and the push-point panels' reports (`.claude/plans/<feature>/group-*-<specialist>.md`), whose blocking findings are settled and not to be re-reported;
- what to look hardest at: the last group, which no lean panel has seen, and what only shows across groups: units that grew a step at a time, requirements met only end to end, contracts used inconsistently, drift from the design, logic and helpers duplicated across steps;
- a report file, `.claude/plans/<feature>/final-<specialist>.md`.

Keep their IDs, and check the fingerprint when they finish.

## 2. Validate

1. Merge findings that share a root cause, noting every specialist that raised them.
2. Send `traced` blocking findings to validators, one per report with its finding numbers, all in one message. Rejected ones close; downgraded ones become if-minor or accepted risks.
3. Rule on each remaining blocking finding: valid, invalid (rebut with evidence) or deferred (say why). Check proven and confirmed findings' evidence rather than re-deriving it.
4. Triage every if-minor finding, this panel's and the lean panels' from the log, at once. Keep one only if its fix is small and leaves the code clearer or better structured; drop the rest with a line each in the log.
5. Log each valid blocking finding as an escape in the Record of the step that introduced it, noting whether it was within that step's tier.
6. Decide which Follow-ups belong in this change: only those that fix something already in it. Anything else stays a follow-up; one that changes the plan is an open question.

## 3. Fix

**Blocking findings:** put each fix on the branch that introduced the problem, lowest first: unpushed branches as in `git.md` (Fixing an earlier branch), pushed ones as a new commit (`prs.md`, Fixing a pushed branch), merged ones on a new fix branch on top. Make small fixes yourself, and give larger ones to a fresh `waterfall:implementer` as a fix task: the plan path and each report path with its finding numbers, with `model: "opus"` when a fix spans several steps or modules. Every bug fix gets a regression test.

**Kept if-minor findings:** one fresh `waterfall:implementer` makes them all, as one cleanup commit on the top branch (one per branch if they belong to unpushed branches), with the plan path and the list of report paths and finding numbers. Check its diff yourself; it doesn't go back to the reviewers.

Run `checks.py` on each branch you touch and on the top branch.

## 4. Re-review

For each specialist with open blocking findings, append your answers to its report file under `## Orchestrator response (round <k>)` as `F<n>: fixed (branch and commit) | rebutted (evidence) | deferred (why)`, then send it the round (resume it, or start a fresh one from the report file if its context is large). Don't message specialists with nothing open. Repeat validate → fix → re-review for at most 3 rounds, counted from those sections in the report files. Settle a finding as soon as a round passes with no new evidence, settle the rest after round 3, and log each settled dispute in the plan's Decisions and the final overview.

## 5. Docs and specs

Bring the README, design docs, requirements status and API spec in line with what was built, each update on the branch whose step introduced the behavior, unless that PR is merged.

Then record the review in the plan's Final review section, and finish the push point (`prs.md`, steps 3–6), pushing the last group, the fixes to earlier branches and any fix branch together.

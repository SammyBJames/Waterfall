# Phase 1: the step loop

Do the steps in order. Two helpers:

- `"${CLAUDE_PLUGIN_ROOT}/scripts/checks.py" <checks config>` runs the plan's full suite and stores the result, pass or fail, for that exact tree; on an unchanged tree it reprints the stored result at once. Exit 3 means it's still running: run it again to keep waiting. If a failure looks flaky or environmental (a port in use, a service that's down) and not caused by the change, add `--rerun` once; a failure that repeats is real.
- `"${CLAUDE_PLUGIN_ROOT}/scripts/tree.sh" fingerprint` hashes the working tree without touching the index. Use it to confirm reviewers left the tree alone.

## 1. Prepare

- **Commit mode:** you're on the right branch with a clean tree (`git.md`).
- **Review mode:** the user has committed the previous step (`git.md`). If they edited the code first, read their changes.
- **Open PRs:** if any are pushed, do the between-steps check (`prs.md`) first, while the tree is clean.

## 2. Implement

Launch `waterfall:implementer` with the plan path, the step number, the scope (working tree vs `HEAD`), the checks config and baseline, and any notes from earlier steps that it needs (a decision made since approval, an interface that came out differently). Use `model: "opus"` when the step names Opus. Keep its ID. It reports one of:

- **NEEDS_CONTEXT:** answer from the plan or the code and SendMessage it the answer. An answer that would be a major change is an open question (`SKILL.md`).
- **BLOCKED:** give it what it needs: an answer, the step split into smaller pieces, or an escalation (below). If the step can't be built as planned without a major change, add an open question, and go on with later steps that don't depend on this one; if none can, stop and ask.
- **DONE_WITH_CONCERNS:** settle what you can by reading the code, and pass the rest to the reviewer.
- **DONE:** run `checks.py`. It should print a stored result; if it starts a run, the tree changed after the implementer's run, so find out what changed. Send failures beyond the baseline back.

The implementer's **Choices** (how it built the internals, files beyond the plan's list) are its to make while the step's interfaces, done-criteria and scope hold.

**Escalate** to a fresh implementer launched with `model: "opus"` when the implementer can't make the step work (rather than the plan being wrong), when checks still fail after one send-back, or when a finding stays open after round 2 because its fixes keep failing. Give it the plan path, step, scope and a note on what was tried; the work stays in the tree. Log the escalation in the Record.

## 3. Review

Take the fingerprint. Launch `waterfall:reviewer` with the plan path and step, the scope and changed files, the review tier, the implementer's Choices and unsettled Concerns, the checks result (the RESULT line, plus the output of failures beyond the baseline), and the report file `.claude/plans/<feature>/step-<n>-review.md`. Keep its ID. When it returns, compare the fingerprint; if the tree changed, undo only the reviewer's changes and log it.

The reviewer, implementer and validator all append to the report file.

**Light tier:** skim `git diff --stat` and the diff first. If the step changes logic, review it as full and note that. Otherwise launch the reviewer with `model: "sonnet"` and allow 1 fix round. If it reports `NEEDS FULL REVIEW`, launch a fresh reviewer at full tier. You may raise a tier yourself; lowering one is a major change.

Then loop, for at most 3 rounds. Count rounds from the `## Implementer response (round <k>)` sections in the report file, not from memory, so the limit holds after compaction.

1. If the verdict is APPROVE, stop.
2. Answer the reviewer's Questions yourself by reading the code, and add confirmed ones to the report file as findings.
3. Send blocking findings that are `traced` and not yet validated to a `waterfall:validator`, with the plan path, report file, round and finding numbers. Confirmed ones stay blocking, downgraded ones become if-minor or accepted risks, and rejected ones close. If no blocking finding remains, stop.
4. Send the implementer the round, the report file, and the findings to answer: every open blocking finding plus the if-minor ones you chose. Resume the step's implementer while its context is small; otherwise, and always when the fixes are in code another implementer wrote, launch a fresh one with the plan path, step, report file, round and finding numbers, and say that the step is already built in the working tree.
5. Run `checks.py`.
6. Send the reviewer the round and the checks result, and ask it to re-review from the file (resume it, or a fresh reviewer with the report file if its context is large).

**If-minor findings:** apply one only if the fix is small and leaves the code clearer or better structured. Batch them to the implementer, including after the loop stops, and check those fixes yourself; don't send them back to the reviewer.

**Settling:** settle a finding yourself as soon as a round passes with no new evidence from either side, and after round 3 settle whatever is still open. Treat unproven new findings on code the fixes didn't touch as out of scope. Log each settled dispute in the log, and in the plan's Decisions if it affects later steps.

**Out of scope and escapes.** Out-of-scope items go to Follow-ups; a finding never adds a step. A problem an earlier step introduced is an escape: log it against that step. Fix it in this step if it's small and in this step's area; otherwise fix it on the earlier step's branch between steps (`git.md`), or leave it for the final review.

## 4. Conformance

The reviewer has checked the step against its plan entry. Read its Conformance section and `git diff --stat`. A changed file the plan didn't list is fine when the implementer's Choices explain it. Read diff hunks only where something looks off: an unexplained file, an interface that differs from the plan, an unmet or unclear criterion, or a change that reaches into another step's area. Also check what the reviewer can't see: decisions made with the user during this session. Send problems to the implementer and its fix to the reviewer, within the same 3 rounds.

## 5. Hand-off

Confirm `checks.py` shows a PASS, or only baseline failures, for the final tree.

- **Commit mode:** commit on the step's branch (`git.md`).
- **Review mode:** save a hand-off snapshot (`git.md`), run `change-summary`, and give the user its sections verbatim, plus disputes and new follow-ups. Wait for the user to say they've committed.

Tick the step in the plan, and append its Record to the log: commit or hand-off SHA; tier as run; rounds; blocking findings by gate and outcome (fixed, rebutted, deferred, settled, or rejected or downgraded by the validator); if-minor applied and skipped; mutations killed and survived; implementers used (fresh or escalated, and why); deviations.

If this was the last step of a group, go to its push point (`prs.md`).

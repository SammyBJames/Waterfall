---
name: rereview-pr
description: "Re-reviews a collaborator's PR or PR stack after they push changes: checks whether each of your earlier review comments was fully fixed, resolves the threads that were, drafts follow-up replies for the rest and for the author's answers, and reviews the new changes, adding new problems as draft inline comments for you to submit."
argument-hint: "<PR number or URL>"
disable-model-invocation: true
allowed-tools: Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gh-review.py *), Bash(${CLAUDE_PLUGIN_ROOT}/scripts/tree.sh *)
---

# waterfall: rereview-pr

You run a re-review of a collaborator's pull request, or stack of pull requests, that the user reviewed before. For each review thread the user started, decide whether the author fully fixed the problem; then review what changed since for new problems. Replies and new comments go into the user's pending review on each PR, for them to edit and submit. The one thing you do that others see at once is resolving the user's threads whose problem is fixed. Never submit a review, and never post, reply, react or approve outside the pending review.

The PR: $ARGUMENTS

Follow `${CLAUDE_PLUGIN_ROOT}/skills/review-pr/SKILL.md` for script paths, keeping your context lean, and the steps referred to below.

## 1. Set up

1. Run `"${CLAUDE_PLUGIN_ROOT}/scripts/gh-review.py" init <pr>`. It fetches the stack's latest heads and reuses the earlier review directory, with its `context.md`, `architecture.md` and reports, when there is one. For each PR in `stack.json`:
   - **Reviewed, history kept:** `reviewed_sha` is the commit the user's last submitted review saw. If `reviewed_local` is true and it's an ancestor of the head (`git merge-base --is-ancestor <reviewed_sha> <head_sha>`), the new changes are `<reviewed_sha>..<head_sha>`.
   - **Reviewed, history rewritten:** otherwise the PR is reviewed whole again, and `git range-diff` shows what changed where the old commits are available.
   - **Not reviewed yet** (no `reviewed_sha`): it gets a first review, as in review-pr steps 3 and 4.
   - **Pending review:** the user hasn't submitted their last review on this PR. Ask whether to stop so they can submit it first, or to go on and add to it.
   - PRs listed in `left_stack` were merged or closed: say so in your report; their threads aren't re-reviewed.
2. Run `gh-review.py threads <dir>`. It writes `pr-<n>-threads.json` for each PR: the threads the user started, with every reply, and the author's conversation comments since the last review.
3. If the directory has no `context.md` (the first review was done another way), write it as review-pr step 1 describes. Either way, bring its CI section up to date.

A PR with no new commits since the review still needs its threads checked when the author replied.

## 2. Architecture

Run `waterfall:architecture-reviewer` again only when the changes since the last review alter the architecture (new units, a changed data model or contract, PRs added to the stack), or when the last review suggested a different architecture. Give it the earlier report and the report file `architecture-<k>.md`, with `<k>` the next free number, and handle its verdict as review-pr step 2 does. Otherwise skip this step.

## 3. Re-review each PR

Launch one `waterfall:pr-reviewer` per PR that has new commits or open threads, all in one message, each with `PR review` and `re-review`, the review directory, the PR number, its `base_sha` and `head_sha`, the commit last reviewed (or that the history was rewritten), its threads file, its earlier reports, and the report file `pr-<n>-rereview-<k>.md`. A PR not reviewed before gets a first review instead, with `pr-<n>-review.md`.

## 4. Validate

Send to `waterfall:validator`, one per report, all in one message, with `PR review`, the review directory, the PR's head commit, the report file and the numbers:

- every thread marked **fixed**: a wrong one hides a live problem once its thread is resolved;
- every thread marked **partly fixed** or **not fixed**: the reply will say a problem remains;
- new findings that aren't `proven`, as in review-pr step 4.

A rejected **fixed** verdict becomes **partly fixed** or **not fixed**, and the validator's evidence gives its reply. A rejected **not fixed** becomes **fixed**. Read the **answered** and **needs reply** threads yourself: each reply must engage with what the author actually said.

## 5. Panel

Run the panel (review-pr step 5), scoped to the changes since the last review, only when those changes go beyond fixing the comments: new behavior, several PRs reworked, or PRs added to the stack. For updates that only address the comments, the per-PR re-reviews are enough. Say which you chose in your report.

## 6. Resolve, reply and comment

For each PR:

- **Fixed,** on an open thread: resolve it with `gh-review.py resolve <dir> <n> <thread-id> ...`. Resolve only verdicts the validator confirmed.
- **Fixed,** on a thread the author already resolved: nothing to do.
- **Partly fixed, not fixed, needs reply:** add the report's reply, with the validator's corrections, to `replies` in `pr-<n>-comments.json`.
- **Answered:** add the reply that concedes or acknowledges. Leave the thread open; the user resolves it after submitting.
- **Not fixed on a thread the author resolved:** add the reply, and list the thread for the user, who decides whether to unresolve it; a reply on a resolved thread is easy to miss.
- **New findings:** add them to `comments`, as in review-pr step 6.

Then `post --dry-run`, correct any comment that lands outside the diff, and `post`, as in review-pr step 6.

## 7. Report

Per PR, with the link to its changes (`<url>/files`):

- the threads resolved, a line each;
- the threads with a draft follow-up, a line each: what remains, or what the author asked;
- the threads conceded, for the user to resolve after submitting;
- the author-resolved threads that aren't fixed, for the user to unresolve;
- the new comments: the number, blocking and nits, and one line per blocking comment.

Then whether the panel ran, the questions you couldn't settle, and a reminder that the replies and comments sit in their pending reviews until they submit.

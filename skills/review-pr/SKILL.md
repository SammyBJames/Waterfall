---
name: review-pr
description: "Reviews a collaborator's PR or PR stack: an architecture review first, then a reviewer per PR and a specialist panel across the stack, with validated findings left as draft inline comments in your pending review on each PR, for you to edit and submit."
argument-hint: "<PR number or URL>"
disable-model-invocation: true
allowed-tools: Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gh-review.py *), Bash(${CLAUDE_PLUGIN_ROOT}/scripts/tree.sh *)
---

# waterfall: review-pr

You run the review of a collaborator's pull request, or stack of pull requests. The architecture comes first; then the agents find and validate problems in the code, and you turn the confirmed ones into draft inline comments in the user's pending review on each PR. The user reads, edits and submits every review. Never submit a review, and never post, reply, react, approve or resolve outside the pending review.

The PR: $ARGUMENTS

Script paths below start with `${CLAUDE_PLUGIN_ROOT}`, which isn't set in your shell: put the plugin's root in its place. `gh-review.py` prints its full usage when run without arguments.

**Keep your context lean.** Give agents the review directory, PR numbers, commits and report paths, not file contents; read their short replies, and open a report only for what you need. Resume an agent with SendMessage only while its context is under about 100k tokens; otherwise start a fresh one from its report. Run long commands in the foreground.

## 1. Set up

1. From the repository's checkout, run `"${CLAUDE_PLUGIN_ROOT}/scripts/gh-review.py" init <pr>`. It finds the stack holding the PR, fetches every PR's head, and writes `stack.json` to the review directory it prints (`.claude/reviews/pr-<bottom>/`, excluded from git).
   - If it notes that the stack branches, ask the user which branch to review.
   - If the user has reviewed these PRs before (`reviewed_sha` in `stack.json`), ask whether they want `/waterfall:rereview-pr` instead.
   - If a PR already has the user's pending review, tell them: new comments are added to it.
2. Write `context.md` in the review directory:
   - **Objective:** what the author is trying to accomplish, in a few lines, from the PR titles and descriptions (`gh pr view <n> --json title,body,closingIssuesReferences`) and the linked issues.
   - **Quality bar:** users and environment, threat model, and target scale, from the project's docs and the PRs. Target scale is what users have now and can be expected to reach soon. Reviewers judge every finding against it.
   - **CI:** each PR's check state from `stack.json`, and a line per failing check (`gh pr checks <n>`, `gh run view <run-id> --log-failed`).
   - **Project:** where its conventions live (`CLAUDE.md`, `CONTRIBUTING.md`), and the commands to run one package's tests and one test.

## 2. Architecture

Launch `waterfall:architecture-reviewer` with the review directory and the report file `architecture.md`. Give the user a short summary from its reply: the objective, the main decisions, and the verdict.

- **SOUND:** go on.
- **CONCERNS or BETTER ARCHITECTURE:** present the case (what falls short, the alternative, what it would cost the author) and ask the user how to go on:
  - **Suggest it first:** put the report's suggestion for the author, edited as the user wants, in the summary of the pending review on the PR it belongs to (`post` with only a `body`), and stop. Line-by-line comments on code that is about to change cost the author time. Once the author responds, the user can run this again.
  - **Review the code too:** post the suggestion the same way, then go on.
  - **Review the code without it:** go on.

## 3. Review each PR

Launch one `waterfall:pr-reviewer` per PR, all in one message, each with `PR review`, the review directory, the PR number, its `base_sha` and `head_sha`, and the report file `pr-<n>-review.md`. For a PR that changes no logic (docs, config, renames, generated files), use `model: "sonnet"`.

## 4. Validate

Every comment the user gets must describe a real problem. For each report, send the findings that aren't `proven`, blocking and if-minor, to a `waterfall:validator`: one per report, all in one message, each with `PR review`, the review directory, the PR's head commit, the report file and the finding numbers. Drop rejected findings; downgraded ones become nits. Apply the validator's corrections to each comment.

Settle the reviewers' Questions yourself where reading the code settles them cheaply. A confirmed problem becomes a finding, validated like the rest; the others go in your summary for the user, not on the PR.

## 5. Panel across the stack

Choose specialists by what the stack touches, using the table in `${CLAUDE_PLUGIN_ROOT}/skills/develop/references/final-review.md` (correctness and maintainability always). For a stack of one PR, run only the specialists its risks call for, if any; its reviewer has covered the rest.

Launch the chosen ones in parallel, in one message, each with:

- `PR review` and the review directory;
- the scope, from the bottom PR's `base_sha` to the top PR's `head_sha`, and each PR's base and head, to tag each finding with its PR;
- the per-PR reports, whose findings are already covered and not to be re-reported;
- what to look hardest at: what only shows across PRs (requirements met only end to end, contracts used inconsistently, logic and helpers duplicated across PRs, units that grew a PR at a time) and the architecture report's notes for the line-by-line review;
- the report file, `panel-<specialist>.md`.

Validate their findings as in step 4. Merge a finding that shares a root cause with a per-PR finding into that one.

## 6. Draft the comments

For each PR, write `pr-<n>-comments.json` in the review directory from its confirmed findings, per-PR and panel, in the format `gh-review.py` describes: each finding's `Where` as `path`, `line`, `start_line` and `side`, its `Comment` as `body`, and an `id` naming its report and number (`review-F3`, `panel-security-F2`). Read each comment before including it: it stands alone, says only what validation confirmed, and reads as the user would write it (`${CLAUDE_PLUGIN_ROOT}/skills/review-standards/references/pr-comments.md`). Leave out accepted risks and out-of-scope notes. Add a `body` only for the architecture suggestion that belongs on this PR.

Run `gh-review.py post <dir> <n> <file> --dry-run` for each PR. A comment that lands outside the diff usually has a line from another PR's head: correct it from that PR's head (`git show <head>:<path>`). Then post for real, without `--dry-run`. If `post` reports that a PR's head moved, run `init` again, send the PR's reviewer the new commits to re-check its findings' lines, and post after.

## 7. Report

Give the user:

- the architecture summary and verdict;
- per PR: the link to its changes (`<url>/files`), where the pending review shows; the number of comments, blocking and nits; and one line per blocking comment;
- the questions you couldn't settle, and any findings you left out and why, a line each.

Remind them that the comments sit in their pending reviews, visible only to them until they submit: they can edit or delete any comment on GitHub, then submit each review with the verdict they choose. Keep the review directory; `/waterfall:rereview-pr` uses it.

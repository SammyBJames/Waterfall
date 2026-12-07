# PR comments

In a PR review, each finding becomes an inline comment on a collaborator's pull request, posted in the user's name. The user reads every comment before submitting the review, but write each one as finished text they'd be glad to send.

Give each finding, besides the usual fields:

- **Where:** the path and line in the head of the PR that introduced the problem (`git show <head>:<path>`): the line at fault, or for something missing, the line where it belongs. For a problem that spans a few lines, give the range (`path:118-123`). For a problem in lines the PR removed, give the line in the PR's base and add `(LEFT)`. Lines outside the PR's diff can't take an inline comment, so prefer a changed line or one next to a change; anything else becomes a file-level comment.
- **Comment:** the text to post, in GitHub Markdown.

## Writing the comment

1. **The problem,** in a sentence or two, concrete to this code: what goes wrong, with which input or state. Name code in backticks.
2. **Why it's a problem,** as a short paragraph starting `**Why it's a problem:**`, only when the consequence isn't obvious from the problem itself: what a user, an operator or the next developer runs into, and when. Leave it out when the problem already says it ("page 1 returns the second page").
3. **The fix,** in a sentence. When the fix replaces exactly the commented lines and you're sure of it, give it as a ` ```suggestion ` block instead, holding the complete replacement lines with the file's indentation; the author can apply it in one click.

Write to the author as a colleague: direct, specific and plain. State a proven problem plainly; for a traced one, give the path that triggers it. Back the claim with something the author can check: the input that breaks it, a short failing test, or the quoted line of the spec or docs.

- One problem per comment. When the same problem appears in several places, comment where it first appears and list the other locations in that comment.
- Each comment stands alone: the author sees only the comment, next to the code. Don't mention finding numbers, gates, evidence levels, impact, other reviewers, agents, tools, Waterfall or a plan.
- Minor (if-minor) findings start with `Nit:` and take a sentence or two.
- Most comments are two to five sentences.

## Examples

````
`offset` is `page * size`, but pages start at 1, so page 1 returns the second page of results and the first page can never be fetched.

```suggestion
    let offset = (page - 1) * size;
```
````

````
`save()` writes `cache.json` in place, so a crash mid-write leaves a truncated file that the next start fails to parse.

**Why it's a problem:** nothing recovers from a corrupt cache, so the app won't start again until the user finds and deletes the file.

Write to a temporary file in the same directory and rename it over `cache.json`; the rename is atomic.
````

````
This adds artwork fetching to `Engine` as six private methods and three maps keyed by library ID, next to the download and delete logic already there.

**Why it's a problem:** changing how artwork retries now means reading and testing all of `Engine`, and the three maps have to be kept in step by hand.

An `ArtFetcher` that owns its queue and retry state, called by `Engine`, would keep artwork in one place with one map of per-library state.
````

````
Nit: this re-implements `str::split_once`; `line.split_once('=')` does the same.
````

## Replies on a re-review

A reply continues a thread the user started, so it can lean on the original comment.

- **Partly fixed:** say in a few words what the change fixed, then what remains, concretely: "`retry()` now checks `attempts`, but `resume()` still calls `fetch()` directly, so a resumed download retries forever."
- **Not fixed:** say what the code at the head still does, in terms of the new code, and repeat the fix only if the original didn't make it clear.
- **The author disagreed or explained:** answer their point. If they're right, say so in a sentence ("You're right: `require_auth()` can't return null here."). If not, give the evidence that answers their argument.
- **The author asked a question:** answer it.

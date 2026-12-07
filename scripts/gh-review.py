#!/usr/bin/env python3
"""GitHub helpers for reviewing a collaborator's PR stack with Waterfall.

usage:
  gh-review.py init <pr>                          find the stack holding <pr>, fetch it, write stack.json
  gh-review.py threads <dir>                      write pr-<n>-threads.json: the review threads you started
  gh-review.py post <dir> <pr> <file> [--dry-run] add comments and replies to your pending review on <pr>
  gh-review.py resolve <dir> <pr> <thread-id>...  resolve review threads you started, as addressed

Run it from a checkout of the PR's repository. Nothing here submits a review:
comments and replies go into your pending review on each PR, which only you can
see until you submit it on GitHub. `resolve` is the one command that changes
what others see.

init: <pr> is a number or URL of any PR in the stack. The stack is the chain of
open PRs whose base branch is another PR's head branch, followed down to the
trunk and up while each PR has exactly one child. Each PR's head is fetched to
refs/waterfall/pr/<n>/head, and every head ever fetched is kept at
refs/waterfall/pr/<n>/<sha> so a later re-review can diff against it. The review
directory is .claude/reviews/pr-<bottom>/ in the main worktree (git-excluded),
reused when an earlier stack.json shares a PR with this stack. stack.json lists
the PRs bottom to top with: head_sha; base_sha (the merge base GitHub diffs
against); ci (the head's check rollup); reviewed_sha (the commit your last
submitted review on it was made on, and reviewed_local, whether that commit is
here); pending (whether you have an unsubmitted review); and previous_head (the
head at the last init).

threads: for each PR, the threads whose first comment is yours, with every
comment, plus the PR author's conversation comments since your last review.

post: <file> is JSON:
  {"body": "optional text for the review's summary",
   "comments": [{"id": "F3", "path": "src/a.rs", "line": 120, "start_line": 118,
                 "side": "RIGHT", "body": "..."}],
   "replies": [{"id": "T2", "thread": "<thread id>", "body": "..."}]}
`line` and `start_line` are line numbers in the PR head's file (LEFT: in the
base's file, for a comment on removed lines); `start_line` and `side` are
optional. A comment whose lines aren't in the PR's diff becomes a file comment
starting with its line number; one on a file the PR doesn't change is added to
the review's summary. Ids already posted (recorded in pr-<n>-posted.json) are
skipped, so a failed run can be repeated. --dry-run prints where each comment
would go and posts nothing. post refuses if the PR's head moved since init.

Exit codes: 0 done, 1 an API or git error, 2 usage error.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def die(msg, code=1):
    print(f"gh-review: {msg}", file=sys.stderr)
    sys.exit(code)


def run(*args, stdin=None, check=True):
    r = subprocess.run(args, input=stdin, text=True, capture_output=True)
    if check and r.returncode:
        die(f"{' '.join(args[:4])} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r


def git(*args, check=True):
    return run("git", *args, check=check)


def gql(query, **variables):
    body = json.dumps({"query": query, "variables": variables})
    data = json.loads(run("gh", "api", "graphql", "--input", "-", stdin=body).stdout)
    if data.get("errors"):
        die("GraphQL: " + "; ".join(e.get("message", "?") for e in data["errors"]))
    return data["data"]


def main_worktree():
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    return common.parent if common.name == ".git" else common, common


def repo_slug():
    return run("gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner").stdout.strip()


def remote_for(slug):
    """The git remote that points at github.com/<slug>, or its HTTPS URL."""
    pattern = re.compile(r"github\.com[:/]" + re.escape(slug) + r"(\.git)?/?$", re.I)
    for line in git("remote", "-v").stdout.splitlines():
        name, url = line.split()[:2]
        if pattern.search(url):
            return name
    return f"https://github.com/{slug}.git"


def pr_number(arg):
    m = re.search(r"(?:/pull/)?(\d+)/?$", arg)
    if not m:
        die(f"not a PR number or URL: {arg}", 2)
    return int(m.group(1))


PR_FIELDS = """number title url isDraft isCrossRepository state
  headRefName baseRefName headRefOid baseRefOid author { login }"""


def open_prs(owner, name):
    prs, after = [], None
    while True:
        d = gql(
            f"""query($o:String!,$n:String!,$after:String){{ repository(owner:$o,name:$n){{
              pullRequests(states:OPEN, first:100, after:$after){{
                pageInfo {{ hasNextPage endCursor }} nodes {{ {PR_FIELDS} }} }} }} }}""",
            o=owner, n=name, after=after,
        )["repository"]["pullRequests"]
        prs += d["nodes"]
        if not d["pageInfo"]["hasNextPage"]:
            return prs
        after = d["pageInfo"]["endCursor"]


def find_stack(target, prs):
    """The open PRs chained to `target` by head and base branches, bottom first,
    and a note when the chain branches above."""
    by_head = {p["headRefName"]: p for p in prs if not p["isCrossRepository"]}
    stack, seen, cur = [target], {target["number"]}, target
    while cur["baseRefName"] in by_head and by_head[cur["baseRefName"]]["number"] not in seen:
        cur = by_head[cur["baseRefName"]]
        stack.insert(0, cur)
        seen.add(cur["number"])
    note, cur = None, target
    while not cur["isCrossRepository"]:
        kids = [p for p in prs if not p["isCrossRepository"] and p["baseRefName"] == cur["headRefName"]
                and p["number"] not in seen]
        if len(kids) != 1:
            if kids:
                note = f"#{cur['number']} has several child PRs ({', '.join('#%d' % k['number'] for k in kids)}); the stack stops there"
            break
        cur = kids[0]
        stack.append(cur)
        seen.add(cur["number"])
    return stack, note


def pr_details(owner, name, number, viewer):
    return gql(
        """query($o:String!,$n:String!,$num:Int!,$me:String!){ repository(owner:$o,name:$n){ pullRequest(number:$num){
             id
             commits(last:1){ nodes { commit { statusCheckRollup { state } } } }
             submitted: reviews(author:$me, last:1, states:[APPROVED,CHANGES_REQUESTED,COMMENTED,DISMISSED]){
               nodes { commit { oid } submittedAt } }
             pending: reviews(states:[PENDING], first:5){ nodes { id viewerDidAuthor body } } } } }""",
        o=owner, n=name, num=number, me=viewer,
    )["repository"]["pullRequest"]


def has_commit(sha):
    return bool(sha) and git("cat-file", "-e", f"{sha}^{{commit}}", check=False).returncode == 0


def load_stack(d):
    path = Path(d) / "stack.json"
    if not path.exists():
        die(f"{path} not found: run init first", 2)
    return json.loads(path.read_text())


def stack_pr(stack, number):
    for p in stack["prs"]:
        if p["number"] == number:
            return p
    die(f"#{number} isn't in {stack['dir']}/stack.json", 2)


# ---------------------------------------------------------------- init

def cmd_init(arg):
    slug = repo_slug()
    owner, name = slug.split("/")
    m = re.search(r"github\.com/([^/]+/[^/]+)/pull/", arg)
    if m and m.group(1).lower() != slug.lower():
        die(f"{arg} is in {m.group(1)}, but this checkout is {slug}", 2)
    number = pr_number(arg)
    viewer = gql("{ viewer { login } }")["viewer"]["login"]
    prs = open_prs(owner, name)
    target = next((p for p in prs if p["number"] == number), None)
    if not target:
        die(f"#{number} isn't an open PR in {slug}")
    stack, note = find_stack(target, prs)
    trunk = stack[0]["baseRefName"]

    remote = remote_for(slug)
    specs = [f"+refs/heads/{trunk}:refs/waterfall/trunk"]
    specs += [f"+refs/pull/{p['number']}/head:refs/waterfall/pr/{p['number']}/head" for p in stack]
    git("fetch", "--quiet", "--no-tags", remote, *specs)

    main, common = main_worktree()
    reviews = main / ".claude" / "reviews"
    numbers = {p["number"] for p in stack}
    old, review_dir = None, None
    for f in sorted(reviews.glob("*/stack.json")):
        data = json.loads(f.read_text())
        if numbers & {p["number"] for p in data.get("prs", [])}:
            old, review_dir = data, f.parent
            break
    review_dir = review_dir or reviews / f"pr-{stack[0]['number']}"
    review_dir.mkdir(parents=True, exist_ok=True)
    exclude = common / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    lines = exclude.read_text().splitlines() if exclude.exists() else []
    if ".claude/reviews/" not in lines:
        with exclude.open("a") as fh:
            fh.write(".claude/reviews/\n")

    previous = {p["number"]: p.get("head_sha") for p in (old or {}).get("prs", [])}
    out = []
    for p in stack:
        n, head = p["number"], p["headRefOid"]
        git("update-ref", f"refs/waterfall/pr/{n}/{head}", head)
        if not has_commit(p["baseRefOid"]):
            git("fetch", "--quiet", "--no-tags", remote, p["baseRefOid"], check=False)
        base = git("merge-base", p["baseRefOid"], head, check=False).stdout.strip()
        if not base:
            die(f"can't find the merge base of #{n}'s head and base; fetch {p['baseRefName']} and retry")
        d = pr_details(owner, name, n, viewer)
        rollup = (d["commits"]["nodes"] or [{}])[0].get("commit", {}).get("statusCheckRollup") or {}
        sub = d["submitted"]["nodes"]
        reviewed = sub[0]["commit"]["oid"] if sub and sub[0].get("commit") else None
        if reviewed and not has_commit(reviewed):
            git("fetch", "--quiet", "--no-tags", remote, reviewed, check=False)
        out.append({
            "number": n, "id": d["id"], "title": p["title"], "url": p["url"],
            "author": (p["author"] or {}).get("login"), "draft": p["isDraft"],
            "head_ref": p["headRefName"], "base_ref": p["baseRefName"],
            "head_sha": head, "base_sha": base, "ci": rollup.get("state", "NONE"),
            "reviewed_sha": reviewed, "reviewed_at": sub[0]["submittedAt"] if sub else None,
            "reviewed_local": has_commit(reviewed) if reviewed else None,
            "pending": any(r["viewerDidAuthor"] for r in d["pending"]["nodes"]),
            "previous_head": previous.get(n),
        })

    stack_json = {
        "repo": slug, "viewer": viewer, "remote": remote, "trunk": trunk,
        "dir": str(review_dir), "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "note": note, "prs": out,
        "left_stack": sorted(set(previous) - numbers),
    }
    (review_dir / "stack.json").write_text(json.dumps(stack_json, indent=2) + "\n")

    print(f"Review dir: {review_dir}")
    print(f"Stack in {slug}, bottom to top, onto {trunk}:")
    for p in out:
        flags = [p["ci"].lower()]
        if p["draft"]:
            flags.append("draft")
        if p["pending"]:
            flags.append("you have a pending review")
        if p["reviewed_sha"]:
            flags.append("reviewed at " + p["reviewed_sha"][:9] + ("" if p["reviewed_local"] else " (not fetchable)"))
        if p["previous_head"] and p["previous_head"] != p["head_sha"]:
            flags.append("head moved since last init")
        print(f"  #{p['number']} {p['title']} ({p['author']}) {p['base_sha'][:9]}..{p['head_sha'][:9]} [{', '.join(flags)}]")
    if note:
        print("Note: " + note)
    if stack_json["left_stack"]:
        print("No longer open in this stack: " + ", ".join(f"#{n}" for n in stack_json["left_stack"]))


# ---------------------------------------------------------------- threads

def cmd_threads(d):
    stack = load_stack(d)
    owner, name = stack["repo"].split("/")
    me = stack["viewer"]
    for p in stack["prs"]:
        threads, after = [], None
        while True:
            r = gql(
                """query($o:String!,$n:String!,$num:Int!,$after:String){ repository(owner:$o,name:$n){ pullRequest(number:$num){
                     reviewThreads(first:50, after:$after){ pageInfo { hasNextPage endCursor } nodes {
                       id isResolved isOutdated path line startLine originalLine originalStartLine diffSide subjectType
                       resolvedBy { login }
                       comments(first:100){ nodes { author { login } body createdAt url state
                         originalCommit { oid } pullRequestReview { state } } } } }
                     comments(last:50){ nodes { author { login } body createdAt url } } } } }""",
                o=owner, n=name, num=p["number"], after=after,
            )["repository"]["pullRequest"]
            for t in r["reviewThreads"]["nodes"]:
                cs = t["comments"]["nodes"]
                if not cs or (cs[0]["author"] or {}).get("login") != me:
                    continue
                threads.append({
                    "id": t["id"], "resolved": t["isResolved"],
                    "resolved_by": (t["resolvedBy"] or {}).get("login"), "outdated": t["isOutdated"],
                    "path": t["path"], "subject": t["subjectType"], "side": t["diffSide"],
                    "line": t["line"], "start_line": t["startLine"],
                    "original_line": t["originalLine"], "original_start_line": t["originalStartLine"],
                    "url": cs[0]["url"],
                    "comments": [{
                        "author": (c["author"] or {}).get("login"), "body": c["body"], "created": c["createdAt"],
                        "commit": (c["originalCommit"] or {}).get("oid"),
                        "pending": (c["pullRequestReview"] or {}).get("state") == "PENDING",
                    } for c in cs],
                })
            if not r["reviewThreads"]["pageInfo"]["hasNextPage"]:
                break
            after = r["reviewThreads"]["pageInfo"]["endCursor"]
        since = p.get("reviewed_at") or ""
        conversation = [
            {"body": c["body"], "created": c["createdAt"], "url": c["url"]}
            for c in r["comments"]["nodes"]
            if (c["author"] or {}).get("login") == p["author"] and c["createdAt"] > since
        ]
        out = Path(d) / f"pr-{p['number']}-threads.json"
        out.write_text(json.dumps({"pr": p["number"], "threads": threads, "author_comments": conversation}, indent=2) + "\n")
        open_ = sum(not t["resolved"] for t in threads)
        replied = sum(not t["resolved"] and t["comments"][-1]["author"] != me for t in threads)
        print(f"#{p['number']}: {len(threads)} threads you started, {open_} open, {replied} awaiting your reply, "
              f"{len(conversation)} new author comments -> {out}")


# ---------------------------------------------------------------- post

def diff_hunks(slug, number):
    """{path: [hunk]} where each hunk is {"RIGHT": set of new-file lines, "LEFT": set of old-file lines},
    or None for a file GitHub shows without a patch (binary or too large)."""
    raw = run("gh", "api", "--paginate", f"repos/{slug}/pulls/{number}/files?per_page=100",
              "--jq", ".[] | {filename, patch}").stdout
    files = {}
    for line in raw.splitlines():
        f = json.loads(line)
        files[f["filename"]] = parse_patch(f["patch"]) if f.get("patch") else None
    return files


def parse_patch(patch):
    hunks, cur, old, new = [], None, 0, 0
    for line in patch.split("\n"):
        m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if m:
            old, new = int(m.group(1)), int(m.group(2))
            cur = {"RIGHT": set(), "LEFT": set()}
            hunks.append(cur)
        elif cur is None or line.startswith("\\"):
            continue
        elif line.startswith("+"):
            cur["RIGHT"].add(new)
            new += 1
        elif line.startswith("-"):
            cur["LEFT"].add(old)
            old += 1
        else:
            cur["RIGHT"].add(new)
            cur["LEFT"].add(old)
            new += 1
            old += 1
    return hunks


def anchor(c, files):
    """Where a comment can go: ("line", start_line or None), ("file", None) or ("body", None), and why."""
    path, line, side = c["path"], c.get("line"), c.get("side", "RIGHT")
    start = c.get("start_line") if c.get("start_line") not in (None, line) else None
    if path not in files:
        return "body", None, "file not changed by this PR"
    hunks = files[path]
    if hunks is None or line is None:
        return "file", None, "no diff shown for this file" if hunks is None else "no line given"
    in_hunk = [h for h in hunks if line in h[side]]
    if not in_hunk:
        return "file", None, f"line {line} is outside the diff"
    if start is not None and not (start < line and start in in_hunk[0][side]):
        return "line", None, f"start_line {start} isn't in line {line}'s hunk; anchored to line {line} only"
    return "line", start, ""


def pending_review(pr_id):
    nodes = gql(
        """query($id:ID!){ node(id:$id){ ... on PullRequest {
             reviews(states:[PENDING], first:5){ nodes { id viewerDidAuthor body } } } } }""", id=pr_id,
    )["node"]["reviews"]["nodes"]
    return next((r for r in nodes if r["viewerDidAuthor"]), None)


def cmd_post(d, number, file, dry):
    stack = load_stack(d)
    p = stack_pr(stack, number)
    spec = json.loads(Path(file).read_text())
    live = gql("query($id:ID!){ node(id:$id){ ... on PullRequest { headRefOid state } } }", id=p["id"])["node"]
    if live["state"] != "OPEN":
        die(f"#{number} is {live['state'].lower()}")
    if live["headRefOid"] != p["head_sha"]:
        die(f"#{number}'s head moved to {live['headRefOid'][:9]} since init (reviewed {p['head_sha'][:9]}); "
            "rerun init and check the comments' lines against the new head")
    files = diff_hunks(stack["repo"], number)
    log_path = Path(d) / f"pr-{number}-posted.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else {"comments": {}, "replies": {}, "body": []}

    plan, extra_body = [], []
    for c in spec.get("comments", []):
        if c["id"] in log["comments"]:
            plan.append((c, "skip", None, "already posted"))
            continue
        where, start, why = anchor(c, files)
        plan.append((c, where, start, why))
        if where == "body":
            loc = f"`{c['path']}" + (f":{c['line']}" if c.get("line") else "") + "`"
            extra_body.append(f"**{loc}:** {c['body']}")
    replies = [r for r in spec.get("replies", []) if r["id"] not in log["replies"]]
    body = "\n\n".join(x for x in [spec.get("body", "").strip()] + extra_body if x)
    if body in log["body"]:
        body = ""

    for c, where, start, why in plan:
        lines = f"{start}-{c.get('line')}" if start else str(c.get("line"))
        print(f"{c['id']}: {where} {c['path']}:{lines}" + (f" ({why})" if why else ""))
    for r in replies:
        print(f"{r['id']}: reply on thread {r['thread']}")
    if body:
        print(f"summary: {len(body)} characters" + (f"; comments on files the PR doesn't change: {len(extra_body)}" if extra_body else ""))
    if dry:
        return

    review = pending_review(p["id"])
    if not review:
        review = gql(
            """mutation($pr:ID!,$sha:GitObjectID!){ addPullRequestReview(input:{pullRequestId:$pr, commitOID:$sha}){
                 pullRequestReview { id body } } }""", pr=p["id"], sha=p["head_sha"],
        )["addPullRequestReview"]["pullRequestReview"]
    rid = review["id"]

    def save():
        log_path.write_text(json.dumps(log, indent=2) + "\n")

    for c, where, start, _ in plan:
        if where in ("skip", "body"):
            continue
        side = c.get("side", "RIGHT")
        args = {"rid": rid, "path": c["path"], "body": c["body"]}
        if where == "line":
            args.update(line=c["line"], side=side, subject="LINE")
            if start:
                args.update(start=start)
        else:
            prefix = f"**Line {c['line']}:** " if c.get("line") else ""
            args.update(body=prefix + c["body"], subject="FILE")
        t = gql(
            """mutation($rid:ID!,$path:String!,$body:String!,$line:Int,$start:Int,$side:DiffSide,
                        $subject:PullRequestReviewThreadSubjectType){
                 addPullRequestReviewThread(input:{pullRequestReviewId:$rid, path:$path, body:$body, line:$line,
                   startLine:$start, side:$side, startSide:$side, subjectType:$subject}){ thread { id } } }""",
            **args,
        )["addPullRequestReviewThread"]["thread"]
        log["comments"][c["id"]] = {"thread": t["id"] if t else None, "where": where}
        save()
    for r in replies:
        gql(
            """mutation($rid:ID!,$tid:ID!,$body:String!){ addPullRequestReviewThreadReply(input:{
                 pullRequestReviewId:$rid, pullRequestReviewThreadId:$tid, body:$body}){ comment { id } } }""",
            rid=rid, tid=r["thread"], body=r["body"],
        )
        log["replies"][r["id"]] = r["thread"]
        save()
    if body:
        current = (review.get("body") or "").strip()
        gql(
            """mutation($rid:ID!,$body:String!){ updatePullRequestReview(input:{pullRequestReviewId:$rid, body:$body}){
                 pullRequestReview { id } } }""",
            rid=rid, body=(current + "\n\n" + body).strip(),
        )
        log["body"].append(body)
        save()
    print(f"Added to your pending review on #{number}: {p['url']}/files")


# ---------------------------------------------------------------- resolve

def cmd_resolve(d, number, thread_ids):
    stack = load_stack(d)
    p = stack_pr(stack, number)
    for tid in thread_ids:
        t = gql(
            """query($id:ID!){ node(id:$id){ ... on PullRequestReviewThread {
                 isResolved pullRequest { number } comments(first:1){ nodes { author { login } } } } } }""", id=tid,
        )["node"]
        if not t or t["pullRequest"]["number"] != number:
            die(f"{tid} isn't a review thread on #{number}", 2)
        if t["comments"]["nodes"][0]["author"]["login"] != stack["viewer"]:
            die(f"{tid} wasn't started by you; not resolving it", 2)
        if t["isResolved"]:
            print(f"{tid}: already resolved")
            continue
        gql("""mutation($id:ID!){ resolveReviewThread(input:{threadId:$id, resolutionReason:ADDRESSED}){
                 thread { id } } }""", id=tid)
        print(f"{tid}: resolved")


def main(argv):
    if argv[:1] == ["init"] and len(argv) == 2:
        return cmd_init(argv[1])
    if len(argv) == 2 and argv[0] == "threads":
        return cmd_threads(argv[1])
    if argv[:1] == ["post"] and len(argv) in (4, 5):
        dry = "--dry-run" in argv
        rest = [a for a in argv[1:] if a != "--dry-run"]
        if len(rest) == 3:
            return cmd_post(rest[0], pr_number(rest[1]), rest[2], dry)
    if argv[:1] == ["resolve"] and len(argv) >= 4:
        return cmd_resolve(argv[1], pr_number(argv[2]), argv[3:])
    print(__doc__.split("\n\n")[1], file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])

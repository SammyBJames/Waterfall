#!/usr/bin/env python3
"""Maps a repository for a Waterfall refactor: where the code is, which parts
change most, and which files change together.

usage: survey.py --out DIR [--since 12.months] [PATH ...]

Reads tracked files (under PATHs, if given) and git history; changes nothing in
the repo. Writes DIR/map.md for people and agents, and DIR/map.json with the
same data.

- Size is non-blank lines. Files are product or test code by their path and
  name (test/, tests/, __tests__/, spec/, *_test.*, *.test.*, *.spec.*,
  test_*.py); generated and vendored files are left out. Tests inside product
  files (a Rust `mod tests` block) count as product code.
- Churn is the number of commits in the --since window that touched a file.
- A hotspot is a file that is both large and changed often: churn times size,
  each scaled to the largest. Hotspots are where structure costs the most,
  because people keep working in them.
- Change coupling lists pairs of product files that changed in the same commits
  at least 3 times and in at least half the commits of the less-changed one.
  Pairs in different directories often mean one concept spread across modules.
- The directory table lists every directory holding at least 1.5% of the
  product code, to help divide the project into areas.
"""
import argparse
import os
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import PurePosixPath

SOURCE = {
    ".rs", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".svelte", ".vue", ".astro", ".py", ".go",
    ".java", ".kt", ".kts", ".swift", ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".rb", ".php",
    ".scala", ".m", ".mm", ".sql", ".sh", ".bash", ".lua", ".dart", ".ex", ".exs", ".erl", ".hs",
    ".ml", ".clj", ".zig", ".css", ".scss",
}
SKIP_DIRS = {"vendor", "third_party", "third-party", "node_modules", "dist", "build", "generated", "gen", ".git"}
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "e2e", "testing", "fixtures"}
TEST_NAME = re.compile(r"(^test_.*\.py$|_test\.\w+$|\.test\.\w+$|\.spec\.\w+$|_spec\.rb$|^tests?\.rs$)")
GENERATED = re.compile(r"@generated|do not edit|automatically generated|auto-generated", re.I)
MAX_COMMIT_FILES = 40


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"survey: git {' '.join(args[:2])} failed: {r.stderr.strip()}")
    return r.stdout


def is_test(path):
    p = PurePosixPath(path)
    return bool(TEST_DIRS & set(p.parts[:-1])) or bool(TEST_NAME.search(p.name))


def read_lines(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().splitlines()
    except OSError:
        return None


def files_in(paths):
    out = {}
    for path in git("ls-files", "-z", "--", *paths).split("\0"):
        p = PurePosixPath(path)
        if not path or p.suffix not in SOURCE or SKIP_DIRS & set(p.parts[:-1]) or ".min." in p.name:
            continue
        lines = read_lines(path)
        if lines is None or any(GENERATED.search(line) for line in lines[:5]):
            continue
        loc = sum(1 for line in lines if line.strip())
        if loc:
            out[path] = {"loc": loc, "test": is_test(path), "churn": 0}
    return out


def history(files, since, paths):
    """Per-commit lists of surveyed files, from the --since window, merges excluded."""
    raw = git("log", f"--since={since}", "--no-merges", "--no-renames", "--format=@%H", "--name-only", "--", *paths)
    commits, cur = [], None
    for line in raw.splitlines():
        if line.startswith("@"):
            cur = []
            commits.append(cur)
        elif line and cur is not None and line in files:
            cur.append(line)
    return [c for c in commits if c]


def same_module(x, y):
    """Same directory, or one file is the other's module root (`api.rs` and `api/testing.rs`)."""
    px, py = PurePosixPath(x), PurePosixPath(y)
    if px.parent == py.parent:
        return True
    stem_x, stem_y = str(px.with_suffix("")), str(py.with_suffix(""))
    return y.startswith(stem_x + "/") or x.startswith(stem_y + "/")


def directory_table(files, total):
    loc, tests, churn, count = Counter(), Counter(), Counter(), Counter()
    for path, f in files.items():
        for parent in list(PurePosixPath(path).parents)[:-1]:
            d = str(parent)
            if f["test"]:
                tests[d] += f["loc"]
            else:
                loc[d] += f["loc"]
                count[d] += 1
            churn[d] += f["churn"]
    rows = [
        {"dir": d, "loc": loc[d], "test_loc": tests[d], "files": count[d], "churn": churn[d]}
        for d in set(loc) | set(tests)
        if loc[d] >= 0.015 * total
    ]
    rows.sort(key=lambda r: r["dir"])
    # Drop a directory that only repeats its parent's numbers (`crate` and `crate/src`).
    kept = []
    for r in rows:
        parent = next((k for k in reversed(kept) if r["dir"].startswith(k["dir"] + "/")), None)
        if not (parent and (parent["loc"], parent["test_loc"]) == (r["loc"], r["test_loc"])):
            kept.append(r)
    return kept


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", default="12.months")
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args()
    root = git("rev-parse", "--show-toplevel").strip()

    os.chdir(root)

    files = files_in(a.paths)
    commits = history(files, a.since, a.paths)
    for c in commits:
        for path in c:
            files[path]["churn"] += 1

    product = {p: f for p, f in files.items() if not f["test"]}
    total = sum(f["loc"] for f in product.values())
    test_total = sum(f["loc"] for f in files.values() if f["test"])
    max_loc = max((f["loc"] for f in product.values()), default=1)
    max_churn = max((f["churn"] for f in product.values()), default=0) or 1
    for f in product.values():
        f["hotspot"] = round(f["loc"] / max_loc * f["churn"] / max_churn, 3)

    pairs = Counter()
    for c in commits:
        changed = sorted(p for p in c if p in product)
        if 2 <= len(changed) <= MAX_COMMIT_FILES:
            pairs.update(combinations(changed, 2))
    coupling = []
    for (x, y), shared in pairs.items():
        least = min(product[x]["churn"], product[y]["churn"])
        if shared >= 3 and shared / least >= 0.5:
            coupling.append({
                "a": x, "b": y, "shared": shared, "degree": round(shared / least, 2),
                "cross_dir": not same_module(x, y),
            })
    coupling.sort(key=lambda c: (-c["cross_dir"], -c["shared"], -c["degree"]))

    hotspots = sorted(product.items(), key=lambda kv: -kv[1]["hotspot"])[:25]
    largest = sorted(product.items(), key=lambda kv: -kv[1]["loc"])[:25]
    dirs = directory_table(files, total)

    data = {
        "since": a.since, "paths": a.paths, "commits": len(commits),
        "product_loc": total, "test_loc": test_total, "files": files,
        "directories": dirs, "coupling": coupling[:60],
    }
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "map.json"), "w") as fh:
        json.dump(data, fh, indent=1)

    md = [
        "# Project map",
        "",
        f"Scope: {', '.join(a.paths) or 'whole repository'}. History: {len(commits)} commits since {a.since}.",
        f"Product code: {total} lines in {len(product)} files. Tests: {test_total} lines"
        + (f" ({test_total / total:.2f}× product)." if total else "."),
        "",
        "## Directories",
        "",
        "| Directory | Product lines | Test lines | Files | Churn |",
        "|---|---|---|---|---|",
        *[f"| `{r['dir']}` | {r['loc']} | {r['test_loc']} | {r['files']} | {r['churn']} |" for r in dirs],
        "",
        "## Hotspots (large and often changed)",
        "",
        "| File | Lines | Commits | Score |",
        "|---|---|---|---|",
        *[f"| `{p}` | {f['loc']} | {f['churn']} | {f['hotspot']} |" for p, f in hotspots if f["hotspot"] > 0],
        "",
        "## Largest files",
        "",
        "| File | Lines | Commits |",
        "|---|---|---|",
        *[f"| `{p}` | {f['loc']} | {f['churn']} |" for p, f in largest],
        "",
        "## Change coupling",
        "",
        "Pairs of files that usually change together; cross-directory pairs first.",
        "",
        "| File | File | Shared commits | Degree |",
        "|---|---|---|---|",
        *[f"| `{c['a']}` | `{c['b']}` | {c['shared']} | {c['degree']} |" for c in coupling[:30]],
        "",
    ]
    with open(os.path.join(a.out, "map.md"), "w") as fh:
        fh.write("\n".join(md))
    print(f"{os.path.join(a.out, 'map.md')}: {total} product lines, {test_total} test lines, "
          f"{len(commits)} commits, {len(coupling)} coupled pairs")


if __name__ == "__main__":
    main()

# The lessons file

Each repo has one lessons file: `lessons.md` in the directory that `"${CLAUDE_PLUGIN_ROOT}/scripts/tree.sh" shared` prints. Agents read it directly; only you write it, at each push point when the group taught you something, and at Finish.

Put in only what would change what an agent does next time, in this repo:

- **Building and testing:** slow or flaky checks and how to scope them; dependency setup in snapshot worktrees; CI-only failures and how to catch them locally; commands that need something unusual.
- **Review findings:** problems reviewers kept finding, with how to avoid them while building; escapes, with the check that would have caught them; findings validators kept rejecting, so reviewers stop raising them.
- **Planning:** estimates that were badly off; contracts that had to change after their PRs were out; assumptions that a spike would have settled.
- **Conventions:** project rules that aren't written down anywhere else.

Write one line per lesson, `- <lesson>. (<feature>, step <n>, <date>)`, under those four headings. Keep the file under about 80 lines: merge duplicates, sharpen a lesson when it recurs, and delete lessons the code no longer needs (a fixed flaky test, a removed module). Don't copy what `CLAUDE.md`, `CONTRIBUTING.md` or the docs already say.

When the file is over that size at the start of a run, trim it first, starting with lessons that no longer apply: modules that are gone, commands or tools that have changed.

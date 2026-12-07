# Phase 0: survey

## 1. Set up

Do develop's setup (`${CLAUDE_PLUGIN_ROOT}/skills/develop/references/planning.md`, Setup), using the plan name from `SKILL.md`. Start the plan from `${CLAUDE_PLUGIN_ROOT}/skills/develop/references/plan-template.md` with Status `survey`, the Task, and a draft Quality bar. The auditors use the Quality bar to tell real problems from acceptable ones, and later every finding and fix is judged against it. Ask the user about anything in it the project doesn't settle.

## 2. Map

Run `"${CLAUDE_PLUGIN_ROOT}/scripts/survey.py" --out .claude/plans/<name>/survey [paths]`, with the focus's paths if it names any. It writes `map.md`: sizes by directory, hotspots (large files that change often), the largest files, and change coupling (files that usually change together). For a project with a short history, widen `--since`.

Read `map.md` and divide the scope into **areas** for the auditors:

- Each area is a coherent part, such as a package, a layer or a feature's modules, of roughly 5,000 to 10,000 lines of product code, together with its tests.
- Keep files that change together in one area where you can.
- Give a hotspot an area small enough to read closely.

Write `survey/areas.md`: per area, an id, its paths, its size and its hotspots. When the focus names a concern rather than paths ("error handling", "state management"), map the whole project and give every auditor the concern.

List in the plan's Context what the architect should read: the project's docs and requirements, and earlier Waterfall plans in `.claude/plans/`, whose Final design sections describe features as built.

## 3. Audit

Launch one `waterfall:auditor` per area, all in one message, each with the survey directory, its area's id and paths, the plan path, the focus, and the report file `survey/audit-<area>.md`. Their replies are summaries; the architect reads the reports.

## 4. Architecture

Launch `waterfall:architect` with the survey directory, the plan path, the focus, and the report file `survey/architecture.md`.

If its Research section names sub-problems, launch `waterfall:researcher` for them as develop's planning describes, with the report file `.claude/plans/<name>/research.md`. Then send the architect that path to revise the affected themes: resume it, or start a fresh one with both report paths.

Send the defects to `waterfall:validator`s, one per audit report with its `D` numbers, all in one message. Only confirmed defects are offered to the user.

## 5. Choose the themes

Give the user, from the architecture report:

- the architecture as built and the target, in a paragraph each;
- the change scenarios: what each touches now and in the target;
- the themes in the recommended order, each with its value, cost, risk and prerequisites, in a line or two;
- the confirmed defects, a line each.

Then ask, recommending a set:

- **Which themes this run delivers.** Three to six themes keep the plan reviewable; recommend those with the most value for their cost, plus their prerequisites. With more candidates than AskUserQuestion's four options, list them in your message and ask the user to name theirs.
- **Which confirmed defects to fix in this run,** each as its own behavior-changing step. The rest go to Follow-ups.

Record the choices in the plan's Decisions. Put the themes not chosen in Follow-ups, each with a pointer to its section of the architecture report. Then go to planning.

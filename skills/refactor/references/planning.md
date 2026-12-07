# Phase 1: plan the refactor

Plan as develop's `${CLAUDE_PLUGIN_ROOT}/skills/develop/references/planning.md` describes, from Study and research on (setup is done), with the changes below. Read develop's `design-principles.md` and `lessons.md` as its Plan phase says.

## Study and research

The survey did most of the study. Read the architecture report's sections on the chosen themes and the audit findings they cite, then the code those themes move. The researcher has already run for any sub-problem that needed it.

Ask up front as develop does, plus whatever the chosen themes leave open, such as the order of themes or a migration's downtime.

## The plan

Use develop's plan template, with these additions:

- **Context:** the survey files, and the features the chosen themes touch, from the architecture report.
- **Design:** the target architecture for the chosen themes, with its Units table, and three more sections:
  - **Behavior to preserve:** the features, external contracts and persisted data the themes touch, each with the tests that pin it now, and the gaps the characterization steps will fill.
  - **Change scenarios:** the architect's scenarios that the themes improve, with what each touches now and should touch after. The final review measures the result against them.
  - **Migration:** per theme, the strategy and why. For persisted data and external contracts, give the expand, migrate and contract stages and the push point each one ships in.
- **Steps:** each theme is one group or a few, in this order:
  1. **Characterization tests,** wherever the behavior the theme moves isn't pinned. These are tests through public interfaces that pass on the code as it is. Make these steps full tier so the reviewer mutation-checks the tests: a characterization test that survives a mutation pins nothing.
  2. **The new structure,** built in place by small moves (extract, move, inline, rename, split), or beside the old code behind the seam the migration strategy names. Each step stays green.
  3. **Callers moved over,** in steps by group of callers.
  4. **The old code deleted,** with everything only it used.
- **Behavior field:** every step's plan entry says `Behavior: unchanged`, except an approved behavior change (a chosen defect fix, or a behavior the user agreed to simplify), which says `Behavior: changes:` and what changes. A defect fix is its own step, with a regression test that fails before the fix.
- **Tiers:** a step that only moves or renames code, with no logic change, is light tier: its reviewer confirms that only structure changed. A step that rewrites logic is full tier.
- **Push points:** a group ends where the product is consistent: never with two live sources of truth for the same data, or with a data migration partly shipped. Each theme's last group includes its deletion step, so the run never ends with a theme half migrated.

## During the build

Develop's phases 1 to 3 run as written, with these additions:

- **Step review:** for a step marked `Behavior: unchanged`, the reviewer's conformance check treats any change in behavior as a blocking finding.
- **New problems:** problems and defects found during the build go to Follow-ups, or to Open questions when the user would want them in this run. A fix is a behavior change, so it never goes into a refactor step.
- **Final review:** also give the maintainability and design specialists the target architecture and the change scenarios, and ask where the result falls short of the target: moves left unfinished, old paths left behind, scenarios that still touch more than planned.
- **Finish:** in the overview, include the change scenarios (before, planned and after), the themes delivered and those left for later, and the defects found.

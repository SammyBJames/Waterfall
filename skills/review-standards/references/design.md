# Design

Judge how the change fits the plan's design and the project's architecture, boundaries and conventions, across modules. The structure inside each unit (responsibilities, state, duplication, speculative abstraction) belongs to the maintainability checklist.

- **Plan fit.** Where the change departs from the plan's design or decisions, whether that is better or worse, and whether it was approved.
- **Non-standard patterns.** Home-made versions of well-known patterns or protocols (state machines, retries, caching, migrations, auth flows, parsing). Code that breaks the project's conventions for structure, naming, error handling or layering.
- **Boundaries.** Logic in the wrong layer, such as business rules in handlers or UI, or SQL in views. Modules that know too much about each other. Dependencies that point the wrong way (domain code importing UI, framework, storage or transport code) and import cycles between modules. Public APIs bigger than needed.
- **Consistency.** The same job done differently across the change, or differently from the rest of the project.
- **Naming.** Misleading names, and names that don't match the domain's or the rest of the project's.

For each finding, show the better structure and what it costs to get there.

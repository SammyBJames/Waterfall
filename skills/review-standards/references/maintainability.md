# Maintainability

Is the code simple, extensible and easy to work with? Judge the units the change adds or grows against `${CLAUDE_PLUGIN_ROOT}/skills/develop/references/design-principles.md`, which the implementer built to. Ask: will the next person to change or test this find it easy? Architecture across modules (layers, dependency direction, plan fit, conventions) belongs to the design checklist.

- **Units with several jobs.** A class, module or component that does more than one thing you can name: a new concern added to an existing unit as more private methods and more state, where it should have been its own unit. Name each responsibility and the unit it belongs in.
- **Scattered or exposed state.** One concern's state kept in another unit's fields; parallel maps or arrays keyed by the same ID (a missing per-ID object); booleans that must agree where one enum would do; internals made public so callers or tests can reach them; callers that read a unit's state and decide for it instead of asking it.
- **Data kept in step by hand.** Derived or copied data stored beside its source: a stored count, a store that mirrors another, a flag that could be computed. Name the source of truth and how the rest derives from it.
- **Hidden shared state and side effects.** Module-level mutable variables, singletons and global registries; functions that both change state and return what callers rely on, or have side effects their names don't reveal; state that several tasks, workers or tabs write with no single owner.
- **Easy to misuse.** Objects that need an `init()` or a set call order before they work; boolean parameters that switch behavior; raw strings or numbers for IDs, units or money where two can be swapped and still compile; callers reaching through a collaborator's internals (`a.b().c().d`).
- **Hard to extend where change is expected.** A family of variants the domain or plan names, handled by the same `switch` or `if` chain in several places, so adding one means editing all of them.
- **Hard to test.** Core logic that reaches for the network, storage, clock or platform directly instead of receiving it, so tests need large fakes; decisions tangled with the actions that carry them out.
- **Speculative generality.** Interfaces, generics, factories, options or config with one implementation and no real boundary behind them; extension points no requirement names; wrappers that only forward calls.
- **Duplication.** The same rule or protocol detail in two places, including helpers several steps each wrote. Name the one place it should live.
- **Scattered concepts.** Knowledge of one format, message or rule split in pieces across several units, so one feature change has to edit them all.
- **Leaking third-party APIs.** A library's or platform's types and quirks used throughout the change instead of behind one adapter in the project's terms.
- **Defensive clutter.** Checks for states the types or callers rule out; `try`/`catch` that only rethrows, or logs and continues; fallbacks for situations that can't happen; handling for inputs the Quality bar rules out.
- **Unclear code.** Long functions that mix levels of abstraction; names that don't say what something does; clever code where plain code would read better.
- **Fix residue.** Review-round fixes that bolt on a special case where a small restructure would remove the problem.
- **Dead code.** Unused functions, parameters, fields, exports, flags and config; unreachable branches; leftover scaffolding or debug code. Search for callers before you claim something is unused.
- **Dependencies.** A new dependency that a few lines or something already in the project would replace, or the reverse: a lot of custom code that an existing dependency covers.
- **Tests that fight change.** Tests that reach into private state or pin internals, so a behavior-preserving refactor breaks them; many near-identical tests where one table-driven test would do; fakes far larger than the boundary they stand in for.

**Not reported:** a small unit with one caller that gives one responsibility a home; style the formatter or linter enforces; a different structure that is merely as good.

For each finding, show the better structure in a few lines (the units, what each owns, how they connect) and roughly what moving to it costs.

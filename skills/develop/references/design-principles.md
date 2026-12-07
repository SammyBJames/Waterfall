# Design principles

Waterfall aims for code that is **simple, extensible and easy to work with**: code a new engineer can read, change and test with confidence. A few small units that each do one job beat one large unit that does everything, and plain code that says what it does beats clever code that hides it.

A **unit** here is whatever the language uses to hold one responsibility: a class, a module of functions, a Rust struct with its `impl`, a trait and its implementations, a Svelte component or store.

## Units

- **Single responsibility.** Each unit has one reason to change, and you can say what it does in one sentence without "and". When new work brings a concern with its own state or rules (fetching art, tracking a storage budget, a retry schedule, a protocol), it gets its own unit, even if only one caller uses it. Don't grow an existing unit with another group of private methods and another map.
- **Own your state.** State lives in the unit that enforces its rules, behind methods that keep it valid; callers tell a unit what to do rather than reading its fields and deciding for it. Several maps keyed by the same ID are a missing object: one per-ID object holding those fields. Make invalid states unrepresentable: an enum or discriminated union over a set of booleans that must agree.
- **One source of truth.** Each piece of data has one owner and one copy. Derive what can be computed (a count, a filtered list, a status) from its source when it's needed, or as one derived value the framework keeps current (a Svelte `$derived`, a database view), rather than storing it beside the source and updating both by hand.
- **What changes together lives together.** Knowledge of one concept (a file format, a message, what a status means) lives in one unit, so a feature change touches few units. Single responsibility splits units by reason to change; this keeps one reason from being spread across many.
- **Deep, not wide.** A unit's public interface should be much smaller than what it hides. Avoid shallow units that only forward calls, and avoid exposing internals so tests or callers can poke them.
- **Composition.** Build behavior by combining small units that are passed what they need. Use inheritance only for a true is-a with shared behavior, which is rare.

## State and effects

- **No hidden shared state.** No module-level mutable variables, singletons or global registries: pass state to the code that needs it, so every reader and writer is visible.
- **Commands and queries.** A function either changes state or answers a question. One that does both, or has side effects its name doesn't reveal, surprises its callers.
- **One owner for concurrent state.** State that several tasks, workers or tabs touch has one owner that writes it; the others send it messages or go through its methods, which hold the only lock.

## Boundaries

- **Dependencies point toward the core.** Domain logic doesn't import UI, framework, storage or transport code; those layers import it. No import cycles between modules.
- **Wrap what you don't own.** A third-party library or platform API is used through one adapter that speaks the project's types, so its types and quirks don't spread through the code, and a test fakes only the adapter. The adapter translates; a wrapper that only renames calls adds nothing, and a small, stable standard library needs none.

## SOLID, applied with judgment

- **S: single responsibility.** As above. It is the principle that matters most here.
- **O: open for extension where change is expected.** Where the domain or the plan names a family of variants (kinds of item, sync sources, file formats that exist), make adding one cheap: one implementation or one data entry per variant, not a `switch` repeated in five places. Don't build extension points for variants nobody has named.
- **L: substitutability.** Every implementation of an interface honours its whole contract; none throws "not supported" or quietly behaves differently.
- **I: narrow interfaces.** A unit depends on only what it uses: pass the two functions it calls, or a small interface, not a whole service object.
- **D: depend on abstractions at real boundaries.** Core logic receives the things it can't control (network, storage, the clock, randomness, workers, the platform) through its constructor or parameters, so it can be tested with plain values or a small fake. Don't put an interface between two pieces of your own in-process code just to have one: one implementation and no boundary means no interface.

## Functions

- Short, at one level of abstraction, and named for what they do. A name that needs "and" is two functions.
- Few parameters; group ones that travel together into a type.
- **Hard to misuse.** An object works as soon as it's constructed: no `init()` to call first, and no methods that only work in a certain order; where stages matter, give each stage its own type. No boolean parameters that switch behavior: write two functions, or take an enum. Use domain types for IDs, units and money (`LibraryId`, `Duration`, `Cents`) where swapping two raw strings or numbers would still compile.
- **Talk to your collaborators, not their parts.** Use what a collaborator offers (`order.total()`), not what it holds (`order.items[i].price.amount`), so its internals can change without breaking you.
- Separate deciding from doing where you can: a pure function computes what should happen from plain values, and a thin shell performs it. The decisions are then easy to read and to test.
- Validate at system boundaries (user input, network, files, external processes); inside, trust the types and callers. Handle an error where something useful can be done about it, and otherwise let it propagate. Don't catch, log and carry on.

## Duplication and abstraction

- **One rule, one place.** Two copies of the same business rule or protocol detail must become one. Code that merely looks alike but changes for different reasons can stay apart; extract mechanical similarity on the third copy, not the second.
- **No speculative generality.** No options, config, generics, plugin points or layers for needs no requirement names. A new unit that gives a real responsibility its home is not speculative.
- **Prefer the known.** The standard library, framework built-ins, project helpers and well-known patterns (state machine, queue, repository, observer) over home-made versions. Follow the project's existing conventions for structure, naming and error handling.

## Tests

- Test behavior through a unit's public interface, not its private methods or internal state. A refactor that keeps behavior shouldn't break a test.
- One test per behavior. When only the inputs differ, use one table-driven test.
- Fake only what crosses a real boundary, and keep fakes small. Prefer the real thing when it's cheap (an in-memory database, a temporary directory).
- Test code is code: share setup through a few clear helpers, but keep each test readable on its own.
- Keep tests in proportion. Tests much larger than the code they cover (more than about 1.5×) usually test permutations, internals or the framework.

## Comments

A doc comment on every public or exported function, type and module, saying what it does and what a caller must know. Private functions get one only when the name and signature don't say enough. Inline comments only for what the code can't say: a non-obvious reason, a workaround, an invariant. Good names and small functions do most of the explaining.

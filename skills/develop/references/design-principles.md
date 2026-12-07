# Design principles

Waterfall aims for code that is **simple, extensible and easy to work with**: code a new engineer can read, change and test with confidence. A few small units that each do one job beat one large unit that does everything, and plain code that says what it does beats clever code that hides it.

A **unit** here is whatever the language uses to hold one responsibility: a class, a module of functions, a Rust struct with its `impl`, a trait and its implementations, a Svelte component or store.

## Units

- **Single responsibility.** Each unit has one reason to change, and you can say what it does in one sentence without "and". When new work brings a concern with its own state or rules (fetching art, tracking a storage budget, a retry schedule, a protocol), it gets its own unit, even if only one caller uses it. Don't grow an existing unit with another group of private methods and another map.
- **Own your state.** State lives in the unit that enforces its rules, behind methods that keep it valid; callers tell a unit what to do rather than reading its fields and deciding for it. Several maps keyed by the same ID are a missing object: one per-ID object holding those fields. Make invalid states unrepresentable: an enum or discriminated union over a set of booleans that must agree.
- **Deep, not wide.** A unit's public interface should be much smaller than what it hides. Avoid shallow units that only forward calls, and avoid exposing internals so tests or callers can poke them.
- **Composition.** Build behavior by combining small units that are passed what they need. Use inheritance only for a true is-a with shared behavior, which is rare.

## SOLID, applied with judgment

- **S: single responsibility.** As above. It is the principle that matters most here.
- **O: open for extension where change is expected.** Where the domain or the plan names a family of variants (kinds of item, sync sources, file formats that exist), make adding one cheap: one implementation or one data entry per variant, not a `switch` repeated in five places. Don't build extension points for variants nobody has named.
- **L: substitutability.** Every implementation of an interface honours its whole contract; none throws "not supported" or quietly behaves differently.
- **I: narrow interfaces.** A unit depends on only what it uses: pass the two functions it calls, or a small interface, not a whole service object.
- **D: depend on abstractions at real boundaries.** Core logic receives the things it can't control (network, storage, the clock, randomness, workers, the platform) through its constructor or parameters, so it can be tested with plain values or a small fake. Don't put an interface between two pieces of your own in-process code just to have one: one implementation and no boundary means no interface.

## Functions

- Short, at one level of abstraction, and named for what they do. A name that needs "and" is two functions.
- Few parameters; group ones that travel together into a type.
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

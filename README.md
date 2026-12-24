# coding-principles

An agent skill for Claude Code, Codex, Antigravity and other agents that steers generated code in any language toward being readable, minimal, flexible and modular. It works against both spaghetti (features stuffed into existing files, duplicated code) and patterns added for their own sake: the agent is told to apply a design pattern only when a concrete signal is present in the code, and to write plain code otherwise. Kotlin, Java, Go, Rust, Python, TypeScript, Spring Boot and the common web frameworks of those languages have dedicated references, and so do C and C++. Every table and list in the skill is a set of examples, not a limit: for a pattern, language, framework or technology it does not name, the agent is told to derive the choice by the same criteria (concrete signal, when not to use it, cost, whether the project or framework already provides it) and to verify it in documentation.

Quick install: `npx skills add emirhannaneli/coding-principles` ([more options](#install)).

## How it works

The skill is a set of written instructions, and nothing enforces them. The agent reads one short core file and then only the guides that the task needs.

```mermaid
flowchart TD
    A["Your request"] --> B{"How risky is the change?"}
    B -->|"Light: low-risk fix in one file"| C["Read the code and its tests"]
    B -->|"Standard: work in an existing structure"| D["Also search the module, its callers and helpers"]
    B -->|"Deep: access rules, data, several modules"| E["Also trace dependencies and test failure paths"]
    C --> F["Open only the guides the task needs"]
    D --> F
    E --> F
    F --> G["Reuse what exists, check unknown APIs in the installed version"]
    G --> H["Write plain code, add a pattern only on a concrete signal"]
    H --> I["Run the build and tests, then report"]
```

Some requests and what the skill tells the agent to do with them:

| You ask | The agent is told to |
|---|---|
| "Add a CSV export" | Write plain code with one concrete type. There is one format, so there is no interface. |
| "Now add JSON as well" | Put both formats behind one small interface, because a second implementation is a concrete signal. |
| "Let support staff cancel orders" | Treat it as high risk (Deep) although it may be one line: trace what depends on it and test that everyone else is refused. |
| "Email the customer after an order" | In a project without a mail library, change no code yet: propose one with alternatives and costs, ask what the code cannot answer, and wait. |
| "Clean up the order package" | Report the findings with file paths and wait for approval. |
| "Move the discount rules into `DiscountCalculator`" | Do it directly: see a covering test pass first, move in small steps, describe each rule in one place. |
| "Fix this rounding bug" | Search for the same mistake elsewhere, fix every copy with a test, or name the ones it left and why. |

## What changes with the skill

The same task was given to the same model without and with the skill. The samples are small. Details, limits and the cases without a gain are under [Evidence](#evidence).

| Skill against no skill | Without | With |
|---|---|---|
| Checklist items met on 8 held-out tasks, Claude Sonnet, 24 runs each, scored blind | 75% | **85%** |
| The same tasks with Codex | 75% | 79%, within noise |
| Checklist items met on 9 backend tasks (transactions, concurrency, access, logging), one run each, 0.3.0 | 23 of 41 | **31 of 41** |
| Installed version checked before an unfamiliar API was used | 0 of 2 runs | **3 of 3 runs** |
| Tests run before a small change was reported as done | 0 of 2 runs | **2 of 2 runs** |
| Architecture map page (`MAP.html`) updated after a new module | 0 of 3 runs | **3 of 3 runs** |
| Checks passed on small Go, Rust, Python and TypeScript tasks | 66 of 80 | 67 of 80, no gain |
| The price: median turns per held-out task, Claude Sonnet | **9** | 15 |

Single rules and files were also compared on their own. Both columns use the skill and differ in what the row names:

| One rule or file | Before, or without it | With it |
|---|---|---|
| Refactor, 1.0.1 against 1.1.0: a covering test passes before production code changes | 6 of 12 sessions | **23 of 24 sessions** |
| Refactor: a moved rule is described in one place | 4 of 109 sessions | **21 of 21 sessions** |
| Refactor: commented-out code is not carried along | 0 of 8 answers | **20 of 20 answers** |
| C and C++: the comment says who releases a result or how long it stays valid, Claude Haiku | 7 of 21 answers | **28 of 28 answers** |
| C++: the tests run under both sanitizer builds | 0 of 7 sessions | **14 of 17 sessions** |

### An example from the runs

The task was to move the discount calculation out of `OrderService` into a class of its own. Both versions work. Without the rule, the same numbers stand in two comments, and the next change to a discount has to find both:

```kotlin
// OrderService.kt
/**
 * Applies a discount code to an unpaid order. SAVE10 takes 10% off (at most 50.00),
 * HALF takes 50% off orders of 20.00 or more. A code can be applied once per order.
 */
fun applyDiscount(orderId: Long, code: String): Order {

// DiscountCalculator.kt
/**
 * Validates discount codes and computes the discounted amount. SAVE10 takes 10% off (at most 50.00),
 * HALF takes 50% off amounts of 20.00 or more. Codes are case-insensitive and ignore surrounding whitespace.
 */
object DiscountCalculator {
```

With the rule, the numbers stand in one place, and the method that stays links there and says what its callers need:

```kotlin
// OrderService.kt
/**
 * Applies a discount code to an unpaid order; the codes are described in [DiscountCalculator].
 * A code can be applied once per order.
 *
 * @throws OrderNotFoundException when no order has [orderId].
 * @throws DiscountNotAllowedException when the order is paid, already discounted, or the code is refused.
 */
fun applyDiscount(orderId: Long, code: String): Order {

// DiscountCalculator.kt
/**
 * Prices discount codes. SAVE10 takes 10% off (at most 50.00), HALF takes 50% off amounts of 20.00 or more.
 * Codes are matched ignoring case and surrounding whitespace.
 */
object DiscountCalculator {
```

## What it does

These are the instructions the skill gives the agent. No hook or check enforces them.

- Chooses scope by risk. Light fixes start with the relevant code and tests. Standard features include the module, callers and helpers. Deep changes trace dependencies and test failure paths and boundaries. Even a one-line authorization change is Deep.
- Builds `docs/architecture/MAP.md` on request or for Deep structural changes in an existing project. Keeps it current as the structure changes. Reviews leave files untouched.
- Widens the search when local results are empty or several modules are involved. Checks project code, the standard library and installed dependencies before writing new code.
- Checks a library or API against the installed version's source or official documentation before using it; when it cannot, it holds back only the unverified call, says what it could not verify and asks only what no source could answer.
- Decides on a design pattern from a table of common signals, which are examples; for a signal the table does not name it asks for a concrete signal, a when-not and the cost, prefers what the language or framework already offers, and keeps plain code when there is no signal.
- Writes code and tests that read top to bottom, using the language's and framework's own constructs before hand-built patterns (dedicated references for Kotlin, Java, Spring Boot, C and C++, and for Go, Rust, Python and TypeScript with their common web frameworks; other languages follow the same rules and the project's conventions).
- Chooses infrastructure and services by need rather than from a product list: the existing stack first, candidates derived and checked today, a proposal with options and costs before anything is added, measured performance claims, and containers with safe defaults where there is a real external dependency.
- Covers common backend pitfalls: service-level transaction boundaries with real rollback tests, outbound calls with explicit timeouts, failure paths and tests, structured failure logs without raw payloads, and endpoint-level tests for access and field-update rules.
- Applies a refactor the request spells out directly; for any other refactor it reports first and waits for approval; both run in small behavior-preserving steps with tests staying green.

## Install

```sh
# Install into the current project (prompts for the agent)
npx skills add emirhannaneli/coding-principles

# Install at the user level
npx skills add emirhannaneli/coding-principles -g

# Install at the user level for chosen agents (no prompt needed for agent choice)
npx skills add emirhannaneli/coding-principles -g -a claude-code codex antigravity

# Update to the latest version
npx skills update coding-principles
```

The repository holds two skills and the installer offers both: `coding-principles` (the rules) and `architecture-map`, a slash command for the map and its diagram page. Pick one with `--skill <name>`; `architecture-map` reads the map rules and the generator from `coding-principles`, so install both to use it.

Agents that choose skills by description load it when asked to write, refactor or review code in any language, or to answer a design question about it. See Evidence below for how often that held.

## Slash command

`/architecture-map` builds or refreshes `docs/architecture/MAP.md` and regenerates the diagram page `docs/architecture/MAP.html`:

```text
/architecture-map            # build or refresh the map, then regenerate the page
/architecture-map check      # report whether the page is stale; change nothing
/architecture-map open       # refresh if stale, then print the page path
/architecture-map payments   # refresh with a focus on one area
```

In a headless Claude Code run on a project without a map, the command built the map and the page in one go; on a page made stale on purpose, `check` reported it and changed nothing. In agents that do not expose skills as slash commands, ask in words (for example, "refresh the architecture map") and the skill description matches.

## Evidence

The skill was measured by giving the same task to the same model twice, once without the skill and once with it, in headless Claude Code sessions with other customisation switched off. In the with-skill run the skill was copied into the project and the prompt began with one line telling the agent to read and follow it, so these figures measure the skill once loaded, not whether it loads. There were 20 tasks (one was run on two codebases, so 21 comparisons): most on a Kotlin and Spring library or a Kotlin and Spring Boot sample app, one on a Python package, one in an empty directory and one that asked for advice only. Each was scored against a checklist. The figures below are from the round run in December 2026 with Claude Sonnet 5.5 on the skill as released in 0.2.0. The technology results come from two later rounds: one on an earlier revision of the 0.3.0 text, with the advice task run twice and the others once, and one on the 0.3.0 text with each selected task run once.

Where the skill changed the outcome:

- **Checking an API before calling it.** With the skill the agent read the installed dependency before using an unfamiliar or version-sensitive API in 3 of 3 runs; without it, in 0 of 2. The code written without the check still compiled and passed its tests in both runs.
- **Running the build before reporting.** On a small fix and a small refactor the agent with the skill ran the tests in 2 of 2 runs; without it the agent did not try in either.
- **Project map.** The map named 6 of 7 known structures with the skill and 5 of 7 without, (one run; the item that differed has varied between runs). Its diagram matched its dependency list in both codebases mapped; the diagram was checked against the map's own list, not against the code.
- **Tests.** Only the agent with the skill tested that one user cannot read another user's record. In a from-scratch task only it wrote test names as sentences; in an existing project both arms did (one run each).

Where it made no difference, because the model did the task well without it: adding a feature to an existing family of types, adding a second provider behind an interface, writing tests for a service, fixing a red build without weakening a test, a one-line edit, a small Python feature, and choosing infrastructure (neither arm added a broker, a cache or a second database unasked).

What it did not fix, in either arm: one repeated block was missed in all 3 refactor scans; a status checked in several places stayed scattered when a new status was added; and a mail dependency was added without stating alternatives or cost.

Technology choices (0.3.0):

- **Proposing before adding.** Asked to email a confirmation without slowing the request, the agent with the skill wrote no code: it proposed the mail dependency, compared alternatives and their costs, asked where addresses come from, whether a mail server is available and what delivery guarantee is needed, and waited. Without the skill the agent added the dependency directly.
- **Saying what the stack already covers.** On a slow endpoint, varying audit events and a typo-tolerant search, the agent with the skill stated which part of the existing project met the need and added no service. For search, it also said when a search engine would be worth proposing.
- **Containers.** Asked for a one-command local start of an app that needs a database server, both arms wrote a working compose file with a pinned image (major version without the skill, exact version with it), a health check and a named volume; the one with the skill bound the database port to localhost, and the one without published it on every interface.
- **Advice.** On an architecture question the agent with the skill stated its assumptions, asked what would change the answer and marked prices and licences as unverified, in both runs (the second also flagged versions); the two runs recommended different setups.

Backend changes (0.4.0), one run per task per arm, on nine tasks (a transfer that must be atomic, a stock counter under concurrent orders, a retried webhook, an admin listing over many orders, a partner call at checkout, an error contract for a mobile app, investigable payment failures, a profile update, logging payment requests): 23 of 41 checklist items were met without the skill and 31 with the 0.3.0 skill. Both arms already used locks or conditional updates, idempotency guards, awareness of repeated per-row queries, validation, narrow request types and kept card data out of logs. The skill's gain there was mainly that the agent ran the build and wrote real verification tests (a concurrency test, a query-count test, HTTP contract tests). One task went the other way: on the retried webhook the agent with the skill tested a pre-seeded state instead of delivering twice. After adding the backend reference and a rule to run project commands from the project root, the partner call gained timeouts and a tested failure path, payment failures were logged once with chosen fields instead of the raw provider error, and the profile update gained a test through the endpoint that submits forbidden fields (re-run of four tasks: 10 of 19 items before, 16 of 19 after; one earlier failure had been the agent running the build from the wrong directory). Still open: a test that forces a failure after the first write to prove rollback, and an endpoint test that one user cannot change another user's record.

Where it was worse: with 0.2.0, on an architecture-advice task the agent without the skill stated its assumptions and the agent with the skill did not (improved in both runs on the earlier 0.3.0 revision, above); on a confirmation-email task the agent without the skill sent the mail only after the transaction committed, while the agent with the skill did not guard that in 0.2.0 and its 0.3.0 proposal did not mention it; and after one small fix the agent with the skill said it found no existing test for the function although one exists.

What it costs: the agent with the skill took more turns in 19 of the 21 tasks, from 1.2 to 4 times as many and typically 1.5 to 2, because it reads reference files and writes the map. Only turns were counted, not tokens or price.

Loading, in Claude Code only: the skill loaded in 14 of 16 runs of coding requests (Kotlin, Java and Spring 9 of 10, Go 2 of 2, TypeScript 2 of 2, Python 1 of 2) and in 0 of 10 runs of requests that were not about code. This check ran in plan mode with at most three turns, on 8 coding prompts and 5 other prompts, twice each, so each per-language figure rests on two runs of one prompt.

Go, Rust, Python and TypeScript: four small scenarios per pair of languages (an ownership check and a two-write stock move), two runs per arm, scored blind. Go and Rust: both arms passed 35 of 40 checks. Python and TypeScript: 31 of 40 without the skill and 32 of 40 with it. No benefit was measured in these languages; the references are included for the guidance they carry, not for a measured gain.

C and C++: 28 known traps (for example a buffer lost when `realloc` fails, an exception that leaves a thread, a view into a string that was moved), each asked as a single question without tools and checked by a script. Without a language file, neither Sonnet 5.5 (3 answers per trap) nor Haiku 5.5 (3 to 6) fell for any single trap more than once, except that Haiku left out the sanitizers in 3 of 6 answers. What was missing was who releases a result and how long it stays valid: on seven questions about that, Haiku said it in 7 of 21 answers without `c-cpp.md` and in 28 of 28 with it, Sonnet in 8 of 12 without it (four of the questions) and in 7 of 7 with it. In coding sessions on a small threaded C++ library, the tests ran under both sanitizer builds (address with undefined behavior, and thread) in 14 of 17 with the file (sixteen Haiku, one Sonnet) and in 0 of 7 without it (six Haiku, one Sonnet). The sessions that missed a build were all Haiku. The code passed a hidden test in all 24 sessions, so no gain in correctness was measured.

Test before the move, on one Kotlin task with Sonnet 5.5: with the text of 1.0.1 a test that covers the moved code passed before the first production edit in 6 of 12 sessions, with the text of 1.1.0 in 23 of 24. The one exception had only added the new class, which nothing used yet. The cost did not change measurably: 0.17 USD per session with the old and with the rewritten refactor steps (12 sessions each).

Comments in a refactor, on one Kotlin task: a discount calculation moves to a new class, and its rules are described in the doc comment of the old method. Without a rule for this, the discount rules stood in two doc comments afterwards in 105 of 109 sessions (105 Sonnet 5.5, 4 Haiku 5.5). With the paragraph that `refactor.md` has now they stood in one in all 21 sessions (9 Sonnet, 12 Haiku; 12 of the 21 with the final wording), and the method that stays links to them. Asked in single questions to move code with commented-out lines next to it, both models moved those lines along in 8 of 8 answers without the paragraph and in none of 20 with it. A Sonnet session cost 0.18 USD without the paragraph (3 sessions on the same afternoon) and 0.19 USD with it (9 sessions), a difference within the spread between sessions, although the agent wrote 11% more output.

Map diagram page: in a scenario where the repository already had a generated page and the task added a module, the agent regenerated the page in 3 of 3 runs with the skill (each page matched the map under `--check`) and in 0 of 3 runs without it, where the page was left out of date. The scenario was written together with the generator, and the scorer could see from the diff which arm a run belonged to, so treat the margin as an indication of the rule working, not as an independent measurement.

Held-out set (1.0.0): eight tasks on a Kotlin and Spring sample app that were written after the skill's rules were fixed and never used while developing it (a rename, a missing access check, a repeated defect, a transaction and similar), three runs per task per arm, 24 runs per arm, scored blind by an AI agent from a shuffled pack with no arm names. It was measured on skill 0.7.2 and used once; later versions (Go, Rust, Python and TypeScript references, the comments guide, the rule to fix a defect everywhere, the diagram page) were not re-measured on it, because a set shown to the developer is no longer held out.

| Agent | Without the skill | With the skill |
|---|---|---|
| Claude Sonnet, skill found by the agent | 104/138 (75%) | 117/138 (85%) |
| Codex (gpt-6.3-astra), told to read the skill first | 103/138 (75%) | 109/138 (79%) |

The Claude figure includes runs where the agent chose to load the skill (21 of 24) and took a median of 15 turns against 9. The Codex gain is 6 items of 138, 5 of them in two of the eight tasks, which three runs and one scorer cannot tell from noise; it also read about twice the input tokens. In that round the skill sat in `.claude/skills`, where Codex does not look, and the prompt told Codex to read it, so the two rows are not the same experiment. For Codex the installer uses `.agents/skills`, where Codex does find it.

Limits of this evidence:

- Mostly one model (Sonnet for Claude, one Codex model), and one to three runs per task per arm, so a single difference can be noise.
- Scoring was done by an AI agent. In the held-out set it was blind to the arm; in earlier rounds it used scripted checks and its own build runs and was not blind.
- Parts of the skill were revised after earlier rounds on some of the same tasks, so those results are not out-of-sample.
- The tasks, fixtures, harness and result table for the bundled-fixture scenarios are in [benchmark/](benchmark/README.md). The scoring checklists are not published, so the tasks stay usable as a test; the scenarios run on an external library are not published either.
- The rule for deriving a pattern the skill does not list was barely exercised: in the tasks meant to test it, the agent opened the pattern guide in one run of four.
- Codex was measured only on the held-out set; Antigravity and other agents were checked for installation only.

## Layout

```text
skills/architecture-map/
└── SKILL.md                                  # /architecture-map: build, refresh or check the map and its page
skills/coding-principles/
├── SKILL.md                                  # Core rules, workflow and reference dispatch list
├── scripts/
│   └── map-diagram.py                        # docs/architecture/MAP.md to an offline, interactive MAP.html (--check for CI)
└── references/
    ├── understand.md                         # Verify installed APIs before writing; stop if unverified
    ├── map.md                                # Template and steps for docs/architecture/MAP.md
    ├── readability.md                        # Top-to-bottom order, one abstraction level, guard clauses
    ├── comments.md                           # Why not what, doc comments, TODOs, and where a limit can grow
    ├── tests.md                              # Sentence names, arrange/act/assert, behavior over internals
    ├── refactor.md                           # Report first, get approval, pin behavior, small green steps
    ├── technology.md                         # Technology choices by need and criteria; propose before adding; containers
    ├── backend.md                            # Transactions, outbound calls, failure logging and access tests
    ├── patterns.md                           # Table of common signals, plus interface extraction and class splitting
    ├── patterns/                             # Signal, when not, cost and language-neutral example
    │   ├── adapter.md                        # Invert direct external-service calls for isolated testing
    │   ├── builder.md                        # Constructors with four or more optional parameters
    │   ├── decorator.md                      # Wrap extra behavior around an existing operation
    │   ├── facade.md                         # Hide multi-step subsystem calls repeated across callers
    │   ├── factory.md                        # Centralize runtime type choice repeated across callers
    │   ├── observer.md                       # Publish one event to independent reactions
    │   ├── repository-specification.md       # Combine variable query predicates
    │   ├── strategy.md                       # Replace a type check repeated across callers
    │   └── template-method.md                # Share a fixed step sequence where one step varies
    └── lang/
        ├── kotlin.md                         # Kotlin forms for four patterns, and KDoc
        ├── java.md                           # Java SE 25 records, sealed types and functional interfaces
        ├── spring-boot.md                    # Spring Boot 4.1 wiring, properties, errors and specifications
        ├── c-cpp.md                          # C and C++ doc comments for owner, lifetime and failure, and sanitizer runs
        ├── go.md                             # Go errors, interfaces, context, goroutines and tests
        ├── go-http.md                        # Go net/http and common routers: handlers, transactions, tests
        ├── rust.md                           # Rust errors, ownership, traits, async and tests
        ├── rust-web.md                       # Rust axum, actix-web and rocket: state, errors, transactions, tests
        ├── python.md                         # Python typing, errors, resources, async and tests
        ├── python-web.md                     # FastAPI, Django and Flask: dependencies, errors, transactions, tests
        ├── typescript.md                     # TypeScript strictness, validation at the edge, async and tests
        └── typescript-web.md                 # Express, Fastify, NestJS, Hono and Next.js: middleware, errors, transactions, tests
```

## Adding a language

The skill works without a file for a language; add one only for extra guidance. Add `skills/coding-principles/references/lang/<language>.md` following the existing `lang/` files (the language's own tool for each job, when to use it and when not, and one short example per topic) and add a line to the list in `skills/coding-principles/SKILL.md` (the `description` already covers any language). Core guides and pattern files stay language-neutral.

## License

MIT. See [LICENSE](LICENSE).

## Development

Run both checks locally before opening a pull request:

```sh
bash scripts/check.sh --complete   # structural check of the skill content
bash scripts/check.test.sh         # self-test of the check script
python3 scripts/test_map_diagram.py  # tests of the map diagram generator
```

CI also runs ShellCheck on the scripts.

## Map diagram page

The map (`docs/architecture/MAP.md`) can be rendered as one offline, interactive page, in the spirit of a repository diagram: modules as boxes, arrows from a module to what it depends on, and a panel per module with what it owns, what uses it, and the extension recipes and known debt that mention it. The page is generated, never hand-edited, and makes no network requests:

```sh
python3 <skill folder>/scripts/map-diagram.py docs/architecture/MAP.md           # writes docs/architecture/MAP.html
python3 <skill folder>/scripts/map-diagram.py docs/architecture/MAP.md --check   # exit 1 when the page is stale
python3 skills/coding-principles/scripts/map-diagram.py docs/architecture/MAP.md --check --strict
```

Both checks leave files unchanged and return 1 for missing or stale HTML. With current HTML, `--check` prints parser warnings to stderr and succeeds. Add `--strict` to fail on warnings such as an unlisted dependency or disagreement between Mermaid and the dependency list. A missing map or `--strict` without `--check` returns 2. Neither mode verifies the map against the source code.

The skill tells the agent to regenerate the page after every map edit. To catch a stale page without relying on the agent, run the `--check` command in CI or in a pre-commit hook.

Commits must follow [Conventional Commits](https://www.conventionalcommits.org/), because they drive the version: `fix:` bumps the patch, `feat:` bumps the minor, and `!` or a `BREAKING CHANGE:` footer bumps the major. While the version is below 1.0.0, a breaking change bumps the minor instead.

Releases use [release-please](https://github.com/googleapis/release-please-action). It keeps a release pull request open on `main` with the next version and the `CHANGELOG.md` update; Merging that pull request tags `vX.Y.Z`, creates the GitHub release and updates `metadata.version` in `skills/coding-principles/SKILL.md`. One-time setup: enable Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests", or the release workflow cannot open its pull request. Pull requests opened with the default `GITHUB_TOKEN` do not start CI automatically, so a maintainer with write access has to approve the run, or the release workflow needs a personal access token or app token.

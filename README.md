# coding-principles

An agent skill for Claude Code, Codex, Antigravity and other agents that steers generated Kotlin, Java and Spring Boot code toward being readable, minimal, flexible and modular. It works against both spaghetti (features stuffed into existing files, duplicated code) and patterns added for their own sake: the agent is told to apply a design pattern only when a concrete signal is present in the code, and to write plain code otherwise.

## What it does

These are the instructions the skill gives the agent. No hook or check enforces them.

- Builds a project map at `docs/architecture/MAP.md` when one is missing (layers, extension points, patterns in use, shared helpers, house style) and updates it when a change adds to them.
- Searches the map, codebase, standard library and installed dependencies for existing code before writing new code.
- Checks a library or API against the installed version's source or official documentation before using it; when it cannot, it holds back only the unverified call, says what it could not verify and asks only what no source could answer.
- Decides on a design pattern from a signal table, keeping a single concrete type when no signal matches.
- Writes code and tests that read top to bottom, using native Kotlin, Java and Spring Boot constructs before hand-built patterns.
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

Agents that choose skills by description load it when asked to write, refactor or review Kotlin, Java or Spring Boot code, or to answer a design question about it. Loading was checked in Claude Code only.

## Layout

```text
skills/coding-principles/
├── SKILL.md                                  # Core rules, workflow and reference dispatch table
└── references/
    ├── understand.md                         # Verify installed APIs before writing; stop if unverified
    ├── map.md                                # Template and steps for docs/architecture/MAP.md
    ├── readability.md                        # Top-to-bottom order, one abstraction level, guard clauses
    ├── tests.md                              # Sentence names, arrange/act/assert, behavior over internals
    ├── refactor.md                           # Report first, get approval, pin behavior, small green steps
    ├── patterns.md                           # Signal table plus interface extraction and class splitting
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
        ├── kotlin.md                         # Kotlin 2.4 constructs, when to use and when not
        ├── java.md                           # Java SE 25 records, sealed types and functional interfaces
        └── spring-boot.md                    # Spring Boot 4.1 wiring, properties, errors and specifications
```

## Adding a language

Add `skills/coding-principles/references/lang/<language>.md` following the existing `lang/` files (the language's own tool for each job, when to use it and when not, and one short example per topic) and add a row to the table in `skills/coding-principles/SKILL.md` (plus the language name in its frontmatter `description` if it should trigger automatically). Core guides and pattern files stay language-neutral.

## License

MIT. See [LICENSE](LICENSE).

## Development

Run both checks locally before opening a pull request:

```sh
bash scripts/check.sh --complete   # structural check of the skill content
bash scripts/check.test.sh         # self-test of the check script
```

Commits must follow [Conventional Commits](https://www.conventionalcommits.org/), because they drive the version: `fix:` bumps the patch, `feat:` bumps the minor, and `!` or a `BREAKING CHANGE:` footer bumps the major. While the version is below 1.0.0, a breaking change bumps the minor instead.

Releases use [release-please](https://github.com/googleapis/release-please-action). It keeps a release pull request open on `main` with the next version and the `CHANGELOG.md` update; the first release is `v0.1.0`. Merging that pull request tags `vX.Y.Z`, creates the GitHub release and updates `metadata.version` in `skills/coding-principles/SKILL.md`. One-time setup: enable Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests", or the release workflow cannot open its pull request. Pull requests opened with the default `GITHUB_TOKEN` do not start CI automatically, so a maintainer with write access has to approve the run, or the release workflow needs a personal access token or app token.

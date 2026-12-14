---
name: coding-principles
description: Use when writing code in any language, adding a feature or endpoint, refactoring, reviewing code, or answering a design question (interface or abstract class, which pattern, how to structure or split a class, architecture decision). Kotlin, Java and Spring Boot have dedicated references; any other language, framework or technology follows the same rules.
metadata:
  version: "0.3.0" # x-release-please-version
---

# Coding principles

- **Readable:** reads top to bottom like a story, across code, comments and tests.
- **Minimal:** write only what the task needs.
- **Flexible:** a change lands in one place.
- **Modular:** each part has one reason to change.

## Main rule

Open a seam only on a signal; fill it only when needed. A seam (interface, generic parameter, open or default method) needs a concrete signal: a second implementation, an external service the code cannot be tested without, or something untestable otherwise. Apply a pattern only on a concrete signal; until then plain code with one concrete type.

**Lists are examples.** The signal table and the pattern and language files are examples, not limits; the workflow steps, the small-fix exemption and required sections are not. For a case they do not name, apply the criteria in [references/patterns.md](references/patterns.md) "A pattern not listed", verify it in its documentation, and state the choice and signal in the final message. With no signal, write plain code.

## Second rule

Do not write what you do not understand, and do not force code to work. Before the first line that calls a library or framework API not literally present in project code, open [references/understand.md](references/understand.md). When something fails, stop and read the error and docs rather than trying variations. If a call cannot be verified, do not invent it: hold back only code that depends on it, write the rest, and say in the final message which source was unreachable and what you verified instead.

## Workflow

Whenever you changed code or configuration, before the final message run the build and the tests covering the change, and validate changed configuration with the relevant tooling; if you cannot, say what you checked instead. Report nothing as working that you did not run. Read skill files by their path; run project commands from the project root.

Skip the steps below only for a localized, low-risk correction (a typo, a one-line fix, or a bug fix in one existing file) that adds no type, file, dependency, service or operational obligation.

Otherwise, by entry point:

- **Build the map:** [references/map.md](references/map.md), stop there.
- **Refactor or scan for refactoring:** open [references/refactor.md](references/refactor.md) first and take the branch it names; on its report branch, create or edit no file, `MAP.md` included, before approval.
- **Review code or decide architecture (including technology choices):** read `docs/architecture/MAP.md` if present, never create it; open matching references only.
- **Write code or add a feature:** steps 1-7 (skip 1 and 7 when there is no codebase). For routine feature work in a small codebase (about twenty source files or fewer), search the code directly instead of building a map; keep an existing map accurate when its contents change.

1. Read `docs/architecture/MAP.md`; if missing, build it, see [references/map.md](references/map.md).
2. Search what exists, in order: map, codebase (full search, not sampling), standard library, installed dependencies. Reuse; new code comes last. Before introducing a dependency, check whether it adds a process, external account, credential, data destination, recurring cost or deployment requirement; if so, open [references/technology.md](references/technology.md) and propose it unless the user already approved that specific addition. Also open [references/technology.md](references/technology.md) when the task stores or moves data, defers or retries work, needs speed, search or files, or sets up a local or test environment.
3. Understand the API: [references/understand.md](references/understand.md).
4. Decide with the signal table in [references/patterns.md](references/patterns.md): on a match, follow that row's Open column. For an abstraction the table does not name, apply its "A pattern not listed" section. Otherwise write plain code.
5. Write per [references/readability.md](references/readability.md) and the matching `references/lang/` file. With no matching file, apply the same rules and the project's conventions, prefer the language's and framework's own constructs over a hand-built pattern, and verify each construct in its documentation.
6. Test per [references/tests.md](references/tests.md). If a test fails, return to step 3.
7. Update the map for a new or removed module, dependency between modules, extension point, shared helper or pattern.

## Which file to open when

| Situation | Open |
|---|---|
| Using any library or API, or something fails | [references/understand.md](references/understand.md) |
| Mapping, or sent here by step 1 or 7 | [references/map.md](references/map.md) |
| Writing or reviewing code | [references/readability.md](references/readability.md) |
| Writing or reviewing tests | [references/tests.md](references/tests.md) |
| Refactor or scan | [references/refactor.md](references/refactor.md) |
| Deciding whether to abstract or apply a pattern: a second implementation, repeated type checks, a shared skeleton, two reasons to change, a hard-wired external service, many optional parameters, runtime type choice, wrapped behavior, piecemeal subsystem calls, one event fanning out, combined query filters, or another signal like these | [references/patterns.md](references/patterns.md), its index |
| The task stores or moves data, defers or retries work, needs speed, search or files, sets up a local or test environment, or adds a dependency or service | [references/technology.md](references/technology.md) |
| Transactions, calls to other services, logging failures, or who may change what | [references/backend.md](references/backend.md) |
| Working in Kotlin | [references/lang/kotlin.md](references/lang/kotlin.md) |
| Working in Java | [references/lang/java.md](references/lang/java.md) |
| Working with Spring Boot | [references/lang/spring-boot.md](references/lang/spring-boot.md) |
| A language or framework with no file here | No file; apply step 5 |

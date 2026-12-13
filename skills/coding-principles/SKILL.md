---
name: coding-principles
description: Use when writing code, adding a feature or endpoint, refactoring, reviewing code, or answering a design question (interface or abstract class, which pattern, how to structure or split a class, architecture decision) in Kotlin, Java or Spring Boot projects.
metadata:
  version: "0.1.0" # x-release-please-version
---

# Coding principles

- **Readable:** reads top to bottom like a story, across code, comments and tests.
- **Minimal:** write only what the task needs.
- **Flexible:** a change lands in one place.
- **Modular:** each part has one reason to change.

## Main rule

Open the seam; fill it when needed. A seam (interface, generic parameter, open or default method) costs almost nothing; unused implementation is maintenance cost. Apply a pattern only on a concrete signal; otherwise write plain code: keep one concrete type until a signal calls for an interface.

## Second rule

Do not write what you do not understand, and do not force code to work. Before the first line that calls a library or framework API not literally present in project code, open [references/understand.md](references/understand.md). When something fails, stop and read the error and docs rather than trying variations. If a call cannot be verified, do not invent it: hold back only code that depends on it, write the rest, and say in the final message which source was unreachable and what you verified instead.

## Workflow

If the change is a one-line fix or a typo: make the change; skip the workflow.

Otherwise, by entry point:

- **Build the map:** [references/map.md](references/map.md), stop there.
- **Refactor or scan for refactoring:** open [references/refactor.md](references/refactor.md) first; report and wait for approval before creating or editing any file, `MAP.md` included.
- **Review code or decide architecture:** read `docs/architecture/MAP.md` if present, never create it; open matching references only.
- **Write code or add a feature:** steps 1-7, skipping 1 and 7 when there is no existing codebase.

1. Read `docs/architecture/MAP.md`; if missing, build it, see [references/map.md](references/map.md).
2. Search what exists, in order: map, codebase (full search, not sampling), standard library, installed dependencies. Reuse; new code comes last.
3. Understand the API: [references/understand.md](references/understand.md).
4. Decide: check the signal table in [references/patterns.md](references/patterns.md); on a match, open its `references/patterns/<pattern>.md`; otherwise plain code.
5. Write following [references/readability.md](references/readability.md) and the matching files under `references/lang/`.
6. Test following [references/tests.md](references/tests.md). If a test fails, return to step 3.
7. Update the map for a new extension point, shared helper or pattern use.

## Which file to open when

| Situation | Open |
|---|---|
| About to use any library or API, or something fails | [references/understand.md](references/understand.md) |
| Asked to map, or sent here by step 1 or 7 | [references/map.md](references/map.md) |
| Writing or reviewing a file | [references/readability.md](references/readability.md) |
| Writing or reviewing tests | [references/tests.md](references/tests.md) |
| Asked to refactor or scan for refactoring opportunities | [references/refactor.md](references/refactor.md) |
| Deciding whether to abstract; a second implementation, repeated type checks, a shared skeleton, two reasons to change, a hard-wired external service, many optional parameters, runtime type choice, wrapped behavior, piecemeal subsystem calls, one event fanning out, combined query filters | [references/patterns.md](references/patterns.md), its index |
| Working in Kotlin | [references/lang/kotlin.md](references/lang/kotlin.md) |
| Working in Java | [references/lang/java.md](references/lang/java.md) |
| Working with Spring Boot | [references/lang/spring-boot.md](references/lang/spring-boot.md) |

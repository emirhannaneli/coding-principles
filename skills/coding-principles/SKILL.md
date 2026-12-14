---
name: coding-principles
description: Use when writing code in any language, adding a feature or endpoint, refactoring, reviewing code, or answering a design question (interface or abstract class, which pattern, how to structure or split a class, architecture decision). Kotlin, Java and Spring Boot have dedicated references; any other language, framework or technology follows the same rules.
metadata:
  version: "0.1.0" # x-release-please-version
---

# Coding principles

- **Readable:** reads top to bottom like a story, across code, comments and tests.
- **Minimal:** write only what the task needs.
- **Flexible:** a change lands in one place.
- **Modular:** each part has one reason to change.

## Main rule

Open the seam; fill it when needed. Open a seam (interface, generic parameter, open or default method) only on a concrete signal: a second implementation, a dependency boundary, something untestable. Apply a pattern only on a concrete signal; until then plain code with one concrete type.

**Lists are examples.** The tables and lists in this skill are examples, not limits. For a case they do not name (another pattern, language, framework, library or technology), ask what the listed ones answer: what concrete signal calls for it, when it should not be used, what it costs, and whether the project, language or framework already provides it. Verify it in its documentation as the Second rule requires. With no signal, write plain code. State the choice and its signal in the final message.

## Second rule

Do not write what you do not understand, and do not force code to work. Before the first line that calls a library or framework API not literally present in project code, open [references/understand.md](references/understand.md). When something fails, stop and read the error and docs rather than trying variations. If a call cannot be verified, do not invent it: hold back only code that depends on it, write the rest, and say in the final message which source was unreachable and what you verified instead.

## Workflow

On every path, before the final message, run the build and tests covering your change; if you cannot, say what you checked instead. Report nothing as working that you did not run.

For a typo, a one-line fix, or a bug fix in one existing file adding no type, file or dependency: make it, skip the workflow.

Otherwise, by entry point:

- **Build the map:** [references/map.md](references/map.md), stop there.
- **Refactor or scan for refactoring:** open [references/refactor.md](references/refactor.md) first and take the branch it names; on its report branch, create or edit no file, `MAP.md` included, before approval.
- **Review code or decide architecture:** read `docs/architecture/MAP.md` if present, never create it; open matching references only.
- **Write code or add a feature:** steps 1-7, skipping 1 and 7 when there is no existing codebase.

1. Read `docs/architecture/MAP.md`; if missing, build it, see [references/map.md](references/map.md).
2. Search what exists, in order: map, codebase (full search, not sampling), standard library, installed dependencies. Reuse; new code comes last.
3. Understand the API: [references/understand.md](references/understand.md).
4. Decide: a match in the signal table in [references/patterns.md](references/patterns.md) opens its `references/patterns/<pattern>.md`. With no match, derive one by the criteria in its "A pattern not listed" section, or write plain code.
5. Write per [references/readability.md](references/readability.md) and the matching `references/lang/` file. With no matching file, apply the same rules, prefer the language's and framework's own constructs over a hand-built pattern, follow the project's conventions, and verify each construct in its documentation.
6. Test per [references/tests.md](references/tests.md). If a test fails, return to step 3.
7. Update the map for a new extension point, shared helper or pattern.

## Which file to open when

| Situation | Open |
|---|---|
| Using any library or API, or something fails | [references/understand.md](references/understand.md) |
| Mapping, or sent here by step 1 or 7 | [references/map.md](references/map.md) |
| Writing or reviewing code | [references/readability.md](references/readability.md) |
| Writing or reviewing tests | [references/tests.md](references/tests.md) |
| Refactor or scan | [references/refactor.md](references/refactor.md) |
| Deciding whether to abstract; a second implementation, repeated type checks, a shared skeleton, two reasons to change, a hard-wired external service, many optional parameters, runtime type choice, wrapped behavior, piecemeal subsystem calls, one event fanning out, combined query filters | [references/patterns.md](references/patterns.md), its index |
| Working in Kotlin | [references/lang/kotlin.md](references/lang/kotlin.md) |
| Working in Java | [references/lang/java.md](references/lang/java.md) |
| Working with Spring Boot | [references/lang/spring-boot.md](references/lang/spring-boot.md) |
| A language or framework with no file here | No file; apply step 5 |

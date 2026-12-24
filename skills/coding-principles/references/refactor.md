# Refactor

Scope: only the area you are touching, or what the user asked for. A nearby mess is reported, not fixed.

Pick one branch:

- **Spelled-out request.** The user names the change and destination (move X to Y, rename X to Y, extract X into Y). Inspect the affected code, callers and tests directly. Skip candidate discovery and unrelated inventory. Follow steps 3 to 5 for the requested change only.
- **Any other request.** An open-ended request (such as "clean this up") or a request to scan or find candidates. Follow steps 1 to 5; step 2 is a stop: create or edit no file, `MAP.md` included, until the user approves.

Steps:

1. Find and report. Inventory every source file in scope. Read or search each and run a search for each category below across the full scope. Report file counts for the total and the files inspected. Name any unexamined paths and explain why. For each category give findings with file paths or say "none found" for the inspected scope. Label additional findings separately.
   - Repeated blocks (including inside one file):
   - Same type or constant declared in more than one place:
   - Family names: check every type in each family for inconsistent prefixes, suffixes or word forms. Include long type lists only to explain a finding or when requested.
   - Family shape: compare what the siblings contain (methods, modifiers, structure) and flag any that differ without reason:
   - Files or classes with more than one reason to change:

   Then list what you would change and why. Include any public API change and, for libraries, its semver impact. Do not edit yet.
2. Wait for the user's approval. Change only what they approved.
3. Before editing production code, run the tests that cover the code you will change. If a path you will change has no test, add one first and see it pass:
   - **Code that moves unchanged:** two cases through a method or caller that stays, one normal result and, if it can fail, one error. They remain as the test of the call. Write the detailed cases once, at the new place, after the move. If nothing stays, write the tests first and move them with the code.
   - **Code you rewrite:** one case per outcome and boundary, through a method that stays.
   - **Rename:** no new test. Check first whether something uses the name as text, such as a JSON field, a database column, a configuration key or reflection. If so, the rename changes behavior: report it.

   List other missing tests in the summary instead of writing them.
4. Work in small steps that preserve behavior. Send a step's edits and its test run in one turn; the tests must stay green before the next step.
   Comments move with their code. State each rule in one doc comment only. After a move that is the new one: in the doc comment that stays, even on a public method, replace the rule with a link, and keep the result, the errors and what callers must do. If callers cannot see the new place (a private helper, an internal type of a library), state the rule in the old one only. Delete commented-out code instead of moving it, and say so in the summary.
5. Flag any public API change separately in your summary. For libraries, state its semver impact (patch, minor or major).

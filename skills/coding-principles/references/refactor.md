# Refactor

Scope: only the area you are touching, or what the user asked for. A nearby mess is reported, not fixed.

Follow in order:

1. Find and report. First list every source file in scope and account for each: read it or search it, and name any you did not open. Then run one search per slot below and report with exactly these labelled slots, each holding findings with file paths or the words "none found":
   - Repeated blocks (including inside one file):
   - Same type or constant declared in more than one place:
   - Family names: list the names of every type in each family (a file listing is enough, no need to open them) and flag any that break the family's convention in prefix, suffix or word form:
   - Family shape: compare what the siblings contain (methods, modifiers, structure) and flag any that differ without reason:
   - Files or classes with more than one reason to change:

   Then list what you would change and why. Include any public API change and, for libraries, its semver impact. Do not edit yet.
2. Wait for the user's approval. Change only what they approved.
3. If the area has no tests, first write a test that pins the current behavior. Refactoring without a safety net is rewriting.
4. Work in small steps that preserve behavior. Run the tests after each step; they must stay green before the next one.
5. Flag any public API change separately in your summary. For libraries, state its semver impact (patch, minor or major).

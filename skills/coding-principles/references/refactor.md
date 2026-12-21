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
3. Before editing production code, run the tests covering the behavior you will change. If coverage is missing, first write a test that pins the current behavior. Confirm it passes before refactoring.
4. Work in small steps that preserve behavior. Run the tests after each step; they must stay green before the next one.
5. Flag any public API change separately in your summary. For libraries, state its semver impact (patch, minor or major).

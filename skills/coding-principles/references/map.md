# Architecture Map (`docs/architecture/MAP.md`)

## Template

Use these sections in order:

```markdown
# Architecture Map

## Layers and dependency direction
Modules or top-level packages, what each owns, and which direction dependencies move between them.

## Extension points
First place to check before adding a feature — concrete recipes in the form "To add a new X: implement Y, register it in Z" (or how Y is discovered automatically).
- To add a new notification channel: implement `NotificationSender`, register it in `NotificationModule`.

## Patterns in use
Design patterns present in the codebase, the types and packages involved, and why each is used there.

## Shared helpers
Existing base types, utilities, mappers, and shared contracts (what exists and where) to reuse instead of writing duplicates.

## House style
Project-specific naming conventions, type prefixes or suffixes, package layout, and error-handling habits derived from the code.

## Known debt
Duplication, mixed-responsibility files, naming inconsistencies, or fragile areas noticed while reading and left untouched.
```

## How to build it

Read from the outside in, sampling enough of each group to establish the structure without reading every file line by line:

1. **Build configuration and directory tree (`Layers and dependency direction`).** Read root and module build files to identify modules, language and dependency versions, and entry points. List top-level packages and inspect `import` statements across packages to confirm the actual dependency direction.
2. **Contracts, base types, and implementations (`Extension points`, `Patterns in use`).** Locate interfaces, abstract classes, sealed hierarchies, and open base classes.
   - **With LSP:** use `find-implementations` (and `find-references` for registration or wiring sites) on each contract or base type.
   - **Without LSP:** run `grep -rnE '(:|implements|extends|,)[[:space:]]*InterfaceName\b' --include='*.kt' --include='*.java' .` (adjust `--include` for other languages). Also check nested or sealed subtypes and places where the framework registers implementations.
   - Read each contract alongside representative implementations and turn families of interchangeable implementations into `Extension points` recipes.
   - Record under `Patterns in use` any contract whose implementations are chosen or combined at runtime, or whose base type fixes a skeleton and leaves steps open, with why it exists.
3. **Shared and utility code (`Shared helpers`).** Inspect common packages and list shared and utility code any feature would reuse, with paths.
4. **Conventions in concrete code (`House style`).** Sample representative classes and record how packages are organized, how things are named, how dependencies are wired, and how errors are reported — all derived from the code, never from external preferences.
5. **Structural issues (`Known debt`).** Record duplication, files or classes with more than one responsibility, and inconsistent naming spotted while reading, each with file paths. Do not fix them while mapping.

6. **Completeness pass (before the map is done).** Every template section has entries or says "none found". Each family listed under `Extension points` carries its naming convention with one example. Each base type listed under `Patterns in use` as a fixed skeleton names the steps it fixes and the steps it leaves open.

## How to keep it current

- **Commit it:** `docs/architecture/MAP.md` lives in the repository and is committed alongside the code changes it describes.
- **Update on new seams:** Update the map when work adds a new extension point, a new shared helper, or a new pattern use.
- **Record only project-specific facts:** Document only what is specific to this project; never record standard language or framework behavior.
- **Keep it short:** Maintain a concise index of types, paths, and recipes — not tutorials or copied comments — and remove stale entries when code moves or is deleted.

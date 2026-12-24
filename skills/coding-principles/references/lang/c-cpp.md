# C and C++

## Doc comments

Every function and type that you add or change and that other files use has a doc comment: at its declaration in the header, or above its definition when there is no header. The first sentence says what the caller gets. Then come the facts that the signature cannot show:

- **Owner**, when it returns memory or a handle: who releases it, and with which call. Say also when the function keeps a pointer that it is given.
- **Lifetime**, when the caller receives a pointer, reference, view or span, also inside an output struct: what it points into, and until when it is valid.
- **Failure**, when it can fail: what comes back or is thrown, and what the output parameters hold then.

```c
/**
 * Reads the chart of a harbour from `path`. The caller releases it with chart_free().
 * Returns NULL when the file cannot be read; errno holds the reason.
 */
struct chart *chart_load(const char *path);

/**
 * Finds the first light on the chart. Returns false and leaves `light` unchanged when there is none.
 * `light->name` points into the chart and is valid until chart_free().
 */
bool chart_first_light(const struct chart *chart, struct light *light);
```

```cpp
/// The free berths, longest first. The view points into the harbour and is valid until the next `moor`.
std::span<const Berth> free_berths() const;
```

## Checks

With GCC or Clang, run the tests that cover a change under the sanitizers before you report it. Use the sanitizer builds of the project, or separate build directories with only those test targets:

1. After every change: `-fsanitize=address,undefined -fno-sanitize-recover=all`. Without the second flag, undefined behavior is printed but the test still passes.
2. Also, when threads share the changed code: `-fsanitize=thread`. It needs its own build because it cannot be combined with `address`.

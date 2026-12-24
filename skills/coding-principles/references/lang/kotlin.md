# Kotlin

## Native form before a pattern

- **Strategy**, for a closed set that you own: a sealed type and a `when` without `else`, so a new case fails to compile where it is not handled. If other packages or modules add cases, use an interface.
- **Template Method:** an interface with default methods. If the shared part keeps state or a step must stay hidden, use an abstract class.
- **Decorator:** delegation with `by`. The delegate never calls your overrides, so its other members keep the old behavior unless you override them too.
- **Builder:** default and named arguments. Java callers cannot name them: add `@JvmOverloads`, which only drops trailing arguments, or a factory.

## Doc comments

Every public type and function carries KDoc, including result and exception types:

- The first sentence says what the caller gets or can rely on, not what the signature already shows.
- `@throws` names each error and the condition that raises it.
- `@param`, `@return` and `@property` appear only for units, bounds or meanings that the names do not show.

```kotlin
/** The berth proposed for a ship; [spareMeters] is the length left over. */
data class BerthChoice(val berth: Berth, val spareMeters: Int)

/**
 * Picks the smallest free berth that fits a ship of [lengthMeters]. Reserves nothing.
 *
 * @throws NoSuchElementException when no free berth is long enough.
 */
fun chooseBerth(free: List<Berth>, lengthMeters: Int): BerthChoice {
    val berth = free.filter { it.lengthMeters >= lengthMeters }.minBy { it.lengthMeters }
    return BerthChoice(berth, berth.lengthMeters - lengthMeters)
}
```

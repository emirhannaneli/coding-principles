# Patterns

| Signal | Response | Open |
|---|---|---|
| The same type check (`if`/`when`/`switch`) appears in a second place | Strategy / polymorphism | [`patterns/strategy.md`](patterns/strategy.md) |
| A second implementation of the same behavior is arriving | Extract an interface | below |
| Same skeleton, one step varies | Template Method | [`patterns/template-method.md`](patterns/template-method.md) |
| A class changes for two different reasons | Split it | below, [`readability.md`](readability.md) |
| Bound directly to an external service, cannot be tested | Invert the dependency, Adapter | [`patterns/adapter.md`](patterns/adapter.md) |
| A constructor takes four or more optional parameters | Builder / named parameters | [`patterns/builder.md`](patterns/builder.md) |
| The class to create is known only at runtime | Factory | [`patterns/factory.md`](patterns/factory.md) |
| Extra behavior wrapped around existing behavior | Decorator | [`patterns/decorator.md`](patterns/decorator.md) |
| The caller drives a complex subsystem piece by piece | Facade | [`patterns/facade.md`](patterns/facade.md) |
| One event triggers several unrelated places | Observer / event | [`patterns/observer.md`](patterns/observer.md) |
| Query conditions are built by combining | Specification / Repository | [`patterns/repository-specification.md`](patterns/repository-specification.md) |
| None of these | Plain code, no abstraction | — |

## Signals without a pattern file

**Extract an interface.** Keep the concrete implementation until the second one arrives. Then extract the operations their caller needs and both implementations share. Leave details unique to each implementation on its concrete type.

**Split a class.** Identify which methods and data change together for each reason. Move each group behind an operation its caller can name. See [`readability.md`](readability.md).

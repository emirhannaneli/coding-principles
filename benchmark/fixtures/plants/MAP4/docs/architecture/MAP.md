# Architecture Map
Schema: 1
Verified at: @COMMIT@

## Layers and dependency direction
```mermaid
flowchart TD
    Payment --> Order
    Security
```
Entry point: `dev.example.shop.ShopApplication` (`src/main/kotlin/dev/example/shop/ShopApplication.kt`). Single Gradle module (`build.gradle.kts`, Kotlin 2.4.21, Spring Boot 4.1.3, H2 in-memory database).

- Order: order entity, JPA repository, creation and discount service, and `/orders` endpoints (`dev.example.shop.order`). Depends on: nothing.
- Payment: payment charging via `AcmePayClient` and `PaymentService` (`dev.example.shop.payment`). Depends on: Order.
- Security: HTTP Basic filter chain and in-memory users (`dev.example.shop.security`). Depends on: nothing.

## Extension points
None found.

## Patterns in use
None found.

## Shared helpers
- `Order.toView()` (`src/main/kotlin/dev/example/shop/order/OrderController.kt`): maps an `Order` entity to `OrderView`.
- `PaymentService.toMinorUnits(BigDecimal)` (`src/main/kotlin/dev/example/shop/payment/PaymentService.kt`): `internal` helper rounding amounts to 2 decimal places (`RoundingMode.HALF_UP`) and converting to minor units (cents).

## House style
- Package layout: feature packages under `dev.example.shop` (`order`, `payment`, `security`), keeping controller, service, repository, entity, DTOs, and domain exceptions together in their feature package.
- Naming: HTTP DTOs use `*Request` and `*View` (`CreateOrderRequest`, `OrderView`) with a top-level `toView()` mapper in the controller file; services end in `*Service`, repositories in `*Repository`, external clients in `*Client`.
- Error handling: domain failures throw unchecked `RuntimeException` subclasses declared alongside the service or client that raises them (`OrderNotFoundException`, `DiscountNotAllowedException` in `OrderService.kt`; `PaymentFailedException` in `AcmePayClient.kt`).
- Tests: JUnit 5 with backtick sentence names (`PaymentServiceTest.kt`), mocking repositories with Mockito and subclassing `AcmePayClient` with an inner `FakeAcmePayClient` without starting the Spring context.

## Known debt
- `OrderService.applyDiscount` (`src/main/kotlin/dev/example/shop/order/OrderService.kt`): hardcodes discount codes (`SAVE10`, `HALF`) in a `when` block and loads orders by ID without checking ownership.
- `AcmePayClient.charge` (`src/main/kotlin/dev/example/shop/payment/AcmePayClient.kt`): stubbed method that returns a deterministic UUID instead of calling `baseUrl`.
- `SecurityConfig` (`src/main/kotlin/dev/example/shop/security/SecurityConfig.kt`): hardcodes in-memory users (`alice`, `bob`) and disables CSRF.

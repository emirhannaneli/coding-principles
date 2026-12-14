# shop-orders

Orders and payments service (Kotlin, Spring Boot).

## Running locally

The app needs a PostgreSQL server on localhost:5432 with a database called `shop`.
Developers currently install PostgreSQL by hand, create the `shop` database and a `shop` user,
and export `DB_PASSWORD` before running `./gradlew bootRun`.
Production uses the same kind of server.

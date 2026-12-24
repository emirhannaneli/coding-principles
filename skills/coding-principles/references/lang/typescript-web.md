# TypeScript web services

Verified against TypeScript 5, Node 22+, Express 5, Zod 3/4, Fastify 5, Hono 4, NestJS 11, and Next.js 15. Language idioms live in [typescript.md](typescript.md); general transaction, logging, and security rules live in [../backend.md](../backend.md).

## Express 5 routing, middleware, validation, and errors

Use one `express.Router()` per feature and cap JSON payloads with `express.json({ limit: "1mb" })`. Resolve caller identity in middleware onto `res.locals` so route handlers stay thin adapters. Validate request inputs with a strict schema (such as `zod` `.strict()`) so unknown or privileged fields fail at the boundary. Express 5 forwards rejected promises from `async` handlers to the four-argument error middleware `(err, req, res, _next)`, where domain errors map to HTTP statuses without leaking internals or revealing whether a forbidden record exists.

Never log raw request bodies, cookies, or bearer tokens; log method, route, status, latency, and a request identifier only (see [../backend.md](../backend.md)). On `SIGINT` or `SIGTERM`, call `server.close(...)` with a bounded shutdown deadline so in-flight requests drain cleanly.

```ts
import express, {
  type NextFunction,
  type Request,
  type Response,
  Router,
} from "express";
import { z } from "zod";

export class OrderNotFoundError extends Error {}
export class OrderForbiddenError extends Error {}

const UpdateNoteSchema = z.object({ note: z.string().min(1) }).strict();

interface Order {
  id: string;
  owner: string;
  totalCents: number;
}

// The project's repository. `updateNote` writes only while `owner` still has the
// order and throws OrderNotFoundError otherwise.
interface OrderStore {
  find(id: string): Promise<Order | undefined>;
  updateNote(id: string, owner: string, note: string): Promise<void>;
}

async function ownedOrder(store: OrderStore, actor: string, id: string): Promise<Order> {
  const order = await store.find(id);
  if (!order) throw new OrderNotFoundError();
  if (order.owner !== actor) throw new OrderForbiddenError();
  return order;
}

// Placeholder: take the user from the project's verified session or token.
// Any client can send this header.
function requireActor(req: Request, res: Response, next: NextFunction): void {
  const actor = req.header("x-user");
  if (!actor) {
    res.status(401).json({ error: "missing actor" });
    return;
  }
  res.locals.actor = actor;
  next();
}

export function createApp(store: OrderStore): express.Express {
  const app = express();
  app.use(express.json({ limit: "1mb" }));
  // Only express.json() can fail before this point, so the error is the client's.
  app.use((_err: unknown, _req: Request, res: Response, _next: NextFunction): void => {
    res.status(400).json({ error: "invalid body" });
  });

  const orders = Router();
  orders.use(requireActor);

  orders.get("/:id", async (req, res) => {
    const { id, totalCents } = await ownedOrder(store, String(res.locals.actor), req.params.id);
    res.json({ id, totalCents });
  });

  orders.patch("/:id/note", async (req, res) => {
    const parsed = UpdateNoteSchema.safeParse(req.body);
    if (!parsed.success) {
      res.status(400).json({ error: "invalid body" });
      return;
    }
    const actor = String(res.locals.actor);
    await ownedOrder(store, actor, req.params.id);
    await store.updateNote(req.params.id, actor, parsed.data.note);
    res.status(204).end();
  });

  app.use("/orders", orders);

  app.use((err: unknown, req: Request, res: Response, _next: NextFunction): void => {
    if (err instanceof OrderNotFoundError || err instanceof OrderForbiddenError) {
      res.status(404).json({ error: "order not found" });
      return;
    }
    // Only the stack: the error object of an HTTP client can carry tokens and bodies.
    console.error("request failed", req.path, err instanceof Error ? err.stack : String(err));
    res.status(500).json({ error: "internal error" });
  });

  return app;
}
```

## Other TypeScript web frameworks

Choose a framework by runtime target, schema workflow, and team convention. Common examples show how the same five-part recipe maps:

- **Express 5**: minimal structure and broad Node middleware compatibility.
- **Fastify 5**: encapsulated plugins, built-in schema validation, and structured logging; map routers to plugins, middleware to hooks (`preHandler`), and errors to `setErrorHandler`.
- **NestJS 11**: opinionated dependency injection; map routers to controllers, middleware to guards and pipes, validation to DTO pipes, and errors to an exception filter.
- **Hono 4**: Node or edge runtimes with typed context (`c.set`/`c.get`) and `app.onError`.
- **Next.js 15 route handlers**: full-stack `app/api/**/route.ts` endpoints sharing one helper for auth, validation, and error-to-`NextResponse` mapping.

These are examples, not a closed list; unlisted frameworks follow the same mapping: router, middleware, schema validation, centralized error handler, and HTTP test client. Verify exact hooks and signatures in the chosen framework's documentation (see [../understand.md](../understand.md)).

## Persistence and transactions

Wrap each multi-step use case in one transaction boundary in the service layer that commits on success and rolls back on any thrown error (see [../backend.md](../backend.md)).

```ts
export interface TxClient {
  query(sql: string, params?: readonly unknown[]): Promise<unknown>;
  release(): void;
}

export interface TxPool {
  connect(): Promise<TxClient>;
}

export async function withTransaction<T>(
  pool: TxPool,
  work: (client: TxClient) => Promise<T>,
): Promise<T> {
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    const result = await work(client);
    await client.query("COMMIT");
    return result;
  } catch (err) {
    await client.query("ROLLBACK");
    throw err;
  } finally {
    client.release();
  }
}
```

Persistence libraries are examples along a spectrum of SQL control versus ORM abstraction: plain drivers (`node:sqlite`, `pg`) fit small services writing SQL directly; **Kysely** fits teams wanting a type-safe SQL query builder; **Drizzle** fits teams wanting SQL-close typed schemas and migrations; **Prisma** fits teams wanting schema-driven generated clients (`prisma.$transaction`); **TypeORM** fits teams already standardized on decorator entities. Apply versioned migrations outside request handling. Unlisted libraries follow the same trade-off and existing-stack criterion (see [../technology.md](../technology.md)).

## Testing at the HTTP layer

Test endpoints through the real HTTP server by listening on port `0` on `127.0.0.1` and issuing requests with Node's built-in `fetch` (or `supertest`; other HTTP test clients follow the same rule), always closing the server in `finally` (see [../tests.md](../tests.md)). Include attacker-style tests: act as one user against another user's record to verify the refusal hides existence, and submit unknown or forbidden fields to confirm rejection leaves stored state unchanged. Build the app with its production constructor and replace only the storage, so that the test fails when someone removes the access check.

```ts
import assert from "node:assert/strict";
import { test } from "node:test";
import { createApp } from "./app.ts";

test("other user cannot tell that an order exists", async () => {
  const orders = new Map([["ord-1", { id: "ord-1", owner: "alice", totalCents: 1500 }]]);
  const store = { find: async (id: string) => orders.get(id), updateNote: async () => {} };
  const server = createApp(store).listen(0, "127.0.0.1");
  await new Promise<void>((resolve) => server.once("listening", resolve));
  try {
    const address = server.address();
    if (!address || typeof address === "string") {
      throw new Error("expected TCP address");
    }
    const read = async (actor: string, id: string) => {
      const res = await fetch(`http://127.0.0.1:${address.port}/orders/${id}`, {
        headers: { "x-user": actor },
      });
      return { status: res.status, body: await res.text() };
    };

    const own = await read("alice", "ord-1");
    const foreign = await read("bob", "ord-1");
    const missing = await read("bob", "ord-2");

    assert.equal(own.status, 200);
    assert.equal(foreign.status, 404);
    assert.deepEqual(foreign, missing);
  } finally {
    await new Promise<void>((resolve, reject) =>
      server.close((err) => (err ? reject(err) : resolve())),
    );
  }
});
```

## Comments and doc comments

Document exported routers, middleware factories, and request helpers with TSDoc (`/** ... */`). Lead with a single sentence stating the HTTP contract, then specify status codes, required headers or `res.locals` keys, and failure semantics without repeating TypeScript parameter types. Avoid comments that merely echo the HTTP method or path already visible on the route registration, and reserve inline comments for non-obvious protocol, ordering, or middleware constraints.

```ts
import type { NextFunction, Request, Response } from "express";

/**
 * Requires an `Idempotency-Key` header before write routes execute.
 *
 * Responds with 400 when the header is missing; stores the key on
 * `res.locals.idempotencyKey` for downstream route handlers.
 */
export function requireIdempotencyKey(
  req: Request,
  res: Response,
  next: NextFunction,
): void {
  const key = req.header("idempotency-key");
  if (!key) {
    res.status(400).json({ error: "missing Idempotency-Key header" });
    return;
  }
  res.locals.idempotencyKey = key;
  next();
}
```

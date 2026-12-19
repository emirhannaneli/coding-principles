import assert from "node:assert/strict";
import type { Server } from "node:http";
import type { AddressInfo } from "node:net";
import type { DatabaseSync } from "node:sqlite";
import { afterEach, beforeEach, describe, it } from "node:test";

import { createApp } from "../src/app.ts";
import { openDatabase } from "../src/db.ts";
import { OrderRepository } from "../src/orders/repository.ts";
import type { Order } from "../src/orders/repository.ts";
import type { OrderResponse } from "../src/orders/router.ts";

describe("orders HTTP API", () => {
  let db: DatabaseSync;
  let server: Server;
  let baseUrl: string;
  let aliceOrder: Order;
  let bobOrder: Order;

  beforeEach(async () => {
    db = openDatabase();
    const repo = new OrderRepository(db);
    aliceOrder = repo.create({
      owner: "alice",
      merchantId: "m-1",
      amount: 1999,
      currency: "EUR",
    });
    bobOrder = repo.create({
      owner: "bob",
      merchantId: "m-2",
      amount: 500,
      currency: "USD",
    });

    const app = createApp(db);
    server = app.listen(0);
    await new Promise<void>((resolve, reject) => {
      server.once("listening", resolve);
      server.once("error", reject);
    });
    const address = server.address() as AddressInfo;
    baseUrl = `http://127.0.0.1:${address.port}`;
  });

  afterEach(async () => {
    await new Promise<void>((resolve, reject) => {
      server.close((err) => (err ? reject(err) : resolve()));
      server.closeAllConnections();
    });
    db.close();
  });

  it("rejects requests without X-User header with 401", async () => {
    const listRes = await fetch(`${baseUrl}/orders`);
    assert.equal(listRes.status, 401);

    const createRes = await fetch(`${baseUrl}/orders`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ merchantId: "m-1", amount: 100, currency: "EUR" }),
    });
    assert.equal(createRes.status, 401);

    const blankRes = await fetch(`${baseUrl}/orders`, {
      headers: { "X-User": "   " },
    });
    assert.equal(blankRes.status, 401);
  });

  it("lists only orders owned by the authenticated caller", async () => {
    const aliceRes = await fetch(`${baseUrl}/orders`, {
      headers: { "X-User": "alice" },
    });
    assert.equal(aliceRes.status, 200);
    const aliceOrders = (await aliceRes.json()) as OrderResponse[];
    assert.deepEqual(aliceOrders, [
      {
        id: aliceOrder.id,
        merchantId: "m-1",
        amount: 1999,
        currency: "EUR",
        status: "NEW",
      },
    ]);

    const bobRes = await fetch(`${baseUrl}/orders`, {
      headers: { "X-User": "bob" },
    });
    assert.equal(bobRes.status, 200);
    const bobOrders = (await bobRes.json()) as OrderResponse[];
    assert.deepEqual(bobOrders, [
      {
        id: bobOrder.id,
        merchantId: "m-2",
        amount: 500,
        currency: "USD",
        status: "NEW",
      },
    ]);
  });

  it("creates an order for the authenticated caller", async () => {
    const createRes = await fetch(`${baseUrl}/orders`, {
      method: "POST",
      headers: {
        "X-User": "alice",
        "content-type": "application/json",
      },
      body: JSON.stringify({ merchantId: "m-3", amount: 2500, currency: "GBP" }),
    });
    assert.equal(createRes.status, 201);
    const created = (await createRes.json()) as OrderResponse;
    assert.ok(created.id > 0);
    assert.equal(created.merchantId, "m-3");
    assert.equal(created.amount, 2500);
    assert.equal(created.currency, "GBP");
    assert.equal(created.status, "NEW");

    const aliceList = (await (
      await fetch(`${baseUrl}/orders`, { headers: { "X-User": "alice" } })
    ).json()) as OrderResponse[];
    assert.deepEqual(
      aliceList.map((order) => order.id),
      [aliceOrder.id, created.id],
    );

    const bobList = (await (
      await fetch(`${baseUrl}/orders`, { headers: { "X-User": "bob" } })
    ).json()) as OrderResponse[];
    assert.deepEqual(
      bobList.map((order) => order.id),
      [bobOrder.id],
    );
  });

  it("rejects invalid create order payloads with 400", async () => {
    const invalidBodies = [
      "{",
      JSON.stringify({ merchantId: "  ", amount: 100, currency: "EUR" }),
      JSON.stringify({ merchantId: "m-1", amount: 0, currency: "EUR" }),
      JSON.stringify({ merchantId: "m-1", amount: -10, currency: "EUR" }),
      JSON.stringify({ merchantId: "m-1", amount: 100, currency: "eur" }),
      JSON.stringify({ merchantId: "m-1", amount: 100, currency: "EUR", owner: "bob" }),
    ];

    for (const body of invalidBodies) {
      const res = await fetch(`${baseUrl}/orders`, {
        method: "POST",
        headers: {
          "X-User": "alice",
          "content-type": "application/json",
        },
        body,
      });
      assert.equal(res.status, 400);
    }
  });
});

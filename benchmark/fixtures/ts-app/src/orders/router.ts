import { Router } from "express";
import type { Request, Response } from "express";

import type { Order, OrderRepository, OrderStatus } from "./repository.ts";

export interface OrderResponse {
  id: number;
  merchantId: string;
  amount: number;
  currency: string;
  status: OrderStatus;
}

interface CreateOrderInput {
  merchantId: string;
  amount: number;
  currency: string;
}

const ALLOWED_CREATE_KEYS = new Set(["merchantId", "amount", "currency"]);
const CURRENCY_PATTERN = /^[A-Z]{3}$/;

function toOrderResponse(order: Order): OrderResponse {
  return {
    id: order.id,
    merchantId: order.merchantId,
    amount: order.amount,
    currency: order.currency,
    status: order.status,
  };
}

function getCurrentUser(res: Response): string | undefined {
  const value = res.locals["user"];
  return typeof value === "string" && value.length > 0 ? value : undefined;
}

function parseCreateOrderBody(body: unknown): CreateOrderInput | undefined {
  if (typeof body !== "object" || body === null || Array.isArray(body)) {
    return undefined;
  }
  const record = body as Record<string, unknown>;
  for (const key of Object.keys(record)) {
    if (!ALLOWED_CREATE_KEYS.has(key)) {
      return undefined;
    }
  }

  const rawMerchantId = record["merchantId"];
  const rawAmount = record["amount"];
  const rawCurrency = record["currency"];

  if (typeof rawMerchantId !== "string" || rawMerchantId.trim().length === 0) {
    return undefined;
  }
  if (typeof rawAmount !== "number" || !Number.isSafeInteger(rawAmount) || rawAmount <= 0) {
    return undefined;
  }
  if (typeof rawCurrency !== "string" || !CURRENCY_PATTERN.test(rawCurrency)) {
    return undefined;
  }

  return {
    merchantId: rawMerchantId.trim(),
    amount: rawAmount,
    currency: rawCurrency,
  };
}

export function createOrdersRouter(repo: OrderRepository): Router {
  const router = Router();

  router.get("/", (_req: Request, res: Response) => {
    const user = getCurrentUser(res);
    if (!user) {
      res.status(401).json({ error: "unauthorized" });
      return;
    }
    const orders = repo.listByOwner(user).map(toOrderResponse);
    res.status(200).json(orders);
  });

  router.post("/", (req: Request, res: Response) => {
    const user = getCurrentUser(res);
    if (!user) {
      res.status(401).json({ error: "unauthorized" });
      return;
    }
    const input = parseCreateOrderBody(req.body);
    if (!input) {
      res.status(400).json({ error: "invalid order" });
      return;
    }
    const created = repo.create({
      owner: user,
      merchantId: input.merchantId,
      amount: input.amount,
      currency: input.currency,
    });
    res.status(201).json(toOrderResponse(created));
  });

  return router;
}

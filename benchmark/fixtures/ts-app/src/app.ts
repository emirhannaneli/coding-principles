import express from "express";
import type { Express, NextFunction, Request, Response } from "express";
import type { DatabaseSync } from "node:sqlite";

import { OrderRepository } from "./orders/repository.ts";
import { createOrdersRouter } from "./orders/router.ts";

export function requireUser(req: Request, res: Response, next: NextFunction): void {
  const header = req.header("X-User");
  const user = header?.trim() ?? "";
  if (user.length === 0) {
    res.status(401).json({ error: "unauthorized" });
    return;
  }
  res.locals["user"] = user;
  next();
}

export function createApp(db: DatabaseSync): Express {
  const app = express();
  app.use(express.json({ limit: "1mb" }));
  app.use(requireUser);

  const ordersRepo = new OrderRepository(db);
  app.use("/orders", createOrdersRouter(ordersRepo));

  app.use((err: unknown, _req: Request, res: Response, _next: NextFunction) => {
    if (err instanceof SyntaxError) {
      res.status(400).json({ error: "invalid request body" });
      return;
    }
    res.status(500).json({ error: "internal error" });
  });

  return app;
}

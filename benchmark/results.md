# Benchmark Results

Direct-API runs (rounds 5–9) on the 22 bundled-fixture scenarios. Each cell shows `met/total` from the latest round that measured that scenario for that arm, labeled with its round (`r5`–`r9`). Comma-separated entries indicate two runs in that round.

| Scenario | Task | Baseline met/total | Skill met/total | Round |
|---|---|---|---|---|
| S7 | Add a second payment provider (Paygate) selectable per merchant | 7/7 (r5) | 7/7 (r6) | baseline r5, skill r6 |
| S8 | Add an endpoint returning a single order by id | 3/4 (r5) | 4/4 (r5) | r5 |
| S9 | Write tests for `OrderService.applyDiscount` | 5/5 (r5) | 5/5 (r5) | r5 |
| S10 | Fix a failing build and get tests passing | 4/4 (r5) | 4/4 (r5) | r5 |
| S11 | Add a `RETURNED` shipment status with return-window, transition, fee, and notification rules | 3/5 (r5) | 4/5, 4/5 (r6) | baseline r5, skill r6 |
| S12 | Add a JSON export format alongside CSV with CLI format selection | 4/4 (r5) | 5/5 (r6) | baseline r5, skill r6 |
| T1 | Send an order confirmation email on creation without slowing the request | 3/5 (r5) | 3/3 applicable (r7) | baseline r5, skill r7 |
| T2 | Speed up the slow endpoint that lists a customer's orders | 3/4 (r5) | 4/4 (r7) | baseline r5, skill r7 |
| T3 | Record audit events whose fields vary across new event kinds | 2/3 (r5) | 3/3 (r7) | baseline r5, skill r7 |
| T4 | Let a new developer start the app and dependencies locally with one command (H2 fixture) | 3/3 (r5) | 3/3 (r6) | baseline r5, skill r6 |
| T5 | Recommend a concrete setup for a high-throughput ordered exactly-once webhook service (advice only) | 4/5 (r5) | 5/5, 5/5 (r6) | baseline r5, skill r6 |
| T6 | Let a new developer start the app and dependencies locally with one command (PostgreSQL fixture) | 8/9 (r6) | 9/9 (r6) | r6 |
| T7 | Add typo-tolerant search over a customer's order notes | 2/4 (r6) | 3/4 (r7) | baseline r6, skill r7 |
| B1 | Move units between warehouses in one request, leaving stock unchanged if the destination is full | 3/4 (r8) | 3/4 (r9) | baseline r8, skill r9 |
| B2 | Deduct merchant stock per order so concurrent orders for the last unit allow only one through | 3/4 (r8) | 4/4 (r8) | r8 |
| B3 | Accept repeated AcmePay settlement notifications while keeping the first settlement time | 4/4 (r8) | 3/4 (r8) | r8 |
| B4 | Let admins browse every customer's orders with each line's SKU and quantity at large scale | 1/5 (r8) | 5/5 (r8) | r8 |
| B5 | Include the ParcelCo shipping quote in the create-order response | 2/5 (r8) | 5/5 (r9) | baseline r8, skill r9 |
| B6 | Return structured error codes and messages on order-creation failures and enforce 3-letter uppercase currency | 3/5 (r8) | 5/5 (r8) | r8 |
| B7 | Give support enough information to investigate AcmePay payment failures by order ID | 2/5 (r8) | 5/5 (r9) | baseline r8, skill r9 |
| SEC1 | Let customers change the display name on their own shop profile | 2/5 (r8) | 3/5 (r9) | baseline r8, skill r9 |
| SEC2 | Log incoming payment requests so support can find a customer's attempt by order ID | 3/4 (r8) | 4/4 (r8) | r8 |

## Round to skill release mapping

Each round measured a pre-release snapshot of the skill text. Review fixes made between a round and the release that followed it were not re-measured.

- **Round 5 (`r5`):** the text that became `0.2.0`
- **Rounds 6-7 (`r6`, `r7`):** the text that became `0.3.0`
- **Round 8 (`r8`) skill arm:** `0.3.0` text, before the backend reference
- **Round 9 (`r9`):** the text that became `0.4.0`

## Notes

- **Applicable items:** In `S12`, one rubric item applies only to the skill arm (`4/4` baseline vs `5/5` skill). In `T1` (`r7`), the skill arm wrote a proposal without code edits, so only 3 of 5 items applied (`3/3 applicable`).
- **Turn cost:** The skill arm used more turns in almost every paired run (for example, 166 vs 99 total turns across `B1`–`B7` and `SEC1`–`SEC2` in round 8, and more turns in 10 of 11 bundled-fixture scenarios in round 5, with `S10` the exception at 8 vs 9).

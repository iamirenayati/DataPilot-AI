# Semantic Layer & Data Dictionary

**Fictional Company:** **ParsKala Express (پارس‌کالا اکسپرس)**  
**Seed Script:** `backend/scripts/seed_db.py` (`random.Random(20260401)`)  
**Fixed Reference Date:** `2026-03-31` (`2025-04-01` to `2026-03-31`)  
**Currency Policy:** All monetary columns (`*_toman`) use integer **Iranian Toman (`IRT` / تومان)** — never mixed with Rial.

---

## 1. Warehouse Tables (8 Allowlisted Tables)

| Table | Rows | Primary Key | Purpose |
|---|---:|---|---|
| `delivery_zones` | 8 | `zone_id` | Iranian logistics zones, SLA hours (24–72h), base shipping fee |
| `customers` | 1,800 | `customer_id` | Synthetic customers segmented into `retail`, `loyal`, `vip` |
| `products` | 85 | `product_id` | SKUs across 6 categories (`electronics`, `home_appliances`, `fashion`, `beauty_health`, `supermarket`, `sports_outdoor`) |
| `orders` | 7,200 | `order_id` | Order headers, status (`completed`, `returned`, `cancelled`, `processing`), channel, amounts in Toman |
| `order_items` | 11,641 | `item_id` | Line items linking orders to products |
| `payments` | 7,200 | `payment_id` | Payment settlements (`online_gateway`, `wallet`, `bnpl`, `cod`) |
| `shipments` | 7,200 | `shipment_id` | Carrier (`ParsPost`, `TipaxPro`, `KalaExpress`, `JetBar`), delivery hours, SLA breach flag |
| `returns` | 713 | `return_id` | Item-level returns, reasons (`size_mismatch`, `damaged_in_transit`, `defective`, etc.), refund amount |

---

## 2. Formal Semantic KPIs (`backend/app/semantic/metrics.yaml`)

1. **Gross Revenue (`gross_revenue`, IRT):** `SUM(orders.gross_amount_toman)` for `status != 'cancelled'`.
2. **Net Revenue (`net_revenue`, IRT):** `SUM(orders.net_amount_toman - COALESCE(r.refunded_toman, 0))` where `r` pre-aggregates `returns` (`return_status IN ('refunded', 'approved')`) by `order_id` in a CTE to prevent `1:N` join fan-out.
3. **Average Order Value (`average_order_value`, IRT):** `ROUND(AVG(orders.net_amount_toman), 0)` across non-cancelled orders.
4. **Order Return Rate (`return_rate`, %):** `100.0 * COUNT(returned orders) / COUNT(non-cancelled orders)`.
5. **Delivery Delay Rate (`delay_rate`, %):** `100.0 * SUM(shipments.is_delayed) / COUNT(delivered shipments)`.
6. **Repeat Purchase Rate (`repeat_purchase_rate`, %):** `100.0 * COUNT(active customers with >= 2 non-cancelled orders) / COUNT(active customers)`.

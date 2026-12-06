# Data Dictionary — ParsKala Express (پارس‌کالا اکسپرس)

**Disclaimer:** All records, customer names, SKUs, payments, shipments, and operational patterns in `backend/data/datapilot_synthetic.sqlite` are **100% synthetic**, generated deterministically via `backend/scripts/seed_db.py` using `random.Random(20260401)`.

- **Fixed Demo Reference Date:** `2026-03-31`
- **Date Coverage:** `2025-04-01` to `2026-03-31` (12 months)
- **Currency & Unit Standard:** Every monetary column (`*_toman`) is stored as integer **Iranian Toman (`IRT` / تومان)** — never mixed with Rial.

---

## 1. Allowlisted Warehouse Tables (8 Tables)

| Table | Row Count | Primary Key | Description |
|---|---:|---|---|
| `delivery_zones` | 8 | `zone_id` | Iranian logistics zones (`zone_code`, `zone_name_en`, `zone_name_fa`, `region_group`, `sla_hours`, `base_shipping_toman`) |
| `customers` | 1,800 | `customer_id` | Synthetic customers (`customer_code`, `full_name_fa`, `full_name_en`, `segment` in `retail\|loyal\|vip`, `zone_id`, `signup_date`) |
| `products` | 85 | `product_id` | Synthetic catalog across 6 categories (`sku`, `product_name_fa/en`, `category_code/fa/en`, `unit_price_toman`, `unit_cost_toman`) |
| `orders` | 7,200 | `order_id` | Order headers (`order_number`, `customer_id`, `zone_id`, `order_date`, `order_month`, `status`, `channel`, `gross_amount_toman`, `discount_toman`, `shipping_fee_toman`, `net_amount_toman`) |
| `order_items` | 11,641 | `item_id` | Order line items (`order_id`, `product_id`, `quantity`, `unit_price_toman`, `discount_toman`, `line_total_toman`) |
| `payments` | 7,200 | `payment_id` | Payment settlements (`order_id`, `payment_method` in `online_gateway\|wallet\|bnpl\|cod`, `payment_status`, `paid_amount_toman`, `paid_at`) |
| `shipments` | 7,200 | `shipment_id` | Fulfillment telemetry (`order_id`, `zone_id`, `carrier`, `dispatched_at`, `promised_delivery_at`, `delivered_at`, `delivery_hours`, `sla_hours`, `is_delayed`, `delay_hours`, `shipment_status`) |
| `returns` | 713 | `return_id` | Item-level returns (`order_id`, `item_id`, `product_id`, `return_date`, `return_reason`, `return_status`, `refund_amount_toman`) |

---

## 2. Engineered Synthetic Patterns

- **Pre-Norooz Peak & Post-Peak Contraction:** Monthly net revenue peaks in `2026-02` (Esfand pre-Norooz surge) and contracts in `2026-03` driven primarily by `electronics` and `home_appliances`.
- **Regional SLA Delay Skew:** `ahvaz_south` (33.13% delay rate) and `rasht_north` (23.41%) exhibit the highest delay rates, while `tehran_central` holds the largest delivered volume (2,328 orders) with only 5.07% delay rate.
- **Category Return Behavior:** `fashion` carries the highest return rate (mainly `size_mismatch`), whereas `supermarket` has the lowest return rate.
- **Customer Retention:** Skewed customer sampling yields ~76.31% repeat purchase rate across active customers over the 12-month window.

---

## 3. Formal Semantic KPI Definitions (`backend/app/semantic/metrics.yaml`)

1. **Gross Revenue (`gross_revenue`, IRT):** `SUM(orders.gross_amount_toman)` for `status != 'cancelled'`.
2. **Net Revenue (`net_revenue`, IRT):** `SUM(orders.net_amount_toman - COALESCE(r.refunded_toman, 0))` for `status != 'cancelled'`, where `r` pre-aggregates `returns` (`return_status IN ('refunded', 'approved')`) by `order_id` to prevent 1:N join fan-out.
3. **Average Order Value (`average_order_value`, IRT):** `ROUND(AVG(orders.net_amount_toman), 0)` over non-cancelled orders.
4. **Order Return Rate (`return_rate`, %):** `100.0 * COUNT(returned orders) / COUNT(non-cancelled orders)`.
5. **Delivery Delay Rate (`delay_rate`, %):** `100.0 * SUM(shipments.is_delayed) / COUNT(delivered shipments)`.
6. **Repeat Purchase Rate (`repeat_purchase_rate`, %):** `100.0 * COUNT(active customers with >= 2 non-cancelled orders) / COUNT(active customers)`.

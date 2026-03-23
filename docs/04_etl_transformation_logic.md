# Part 4 – ETL Transformation Logic

## Pipeline Architecture

```
┌─────────────────┐     ┌──────────────────────────────────────────┐     ┌─────────────────────┐
│   data/raw/     │     │            ETL Pipeline                   │     │  data/analytics/    │
│                 │     │                                            │     │                     │
│  customers.csv  │────▶│  1. Load CSV                               │────▶│  customers_analytics │
│  services.csv   │     │  2. Transform (dedupe, validate, impute)   │     │  services_analytics  │
│  reservations   │     │  3. Enforce referential integrity          │     │  reservations_...    │
│  transactions   │     │  4. Write analytics schema                 │     │  transactions_...    │
│  payments       │     │  5. Build SQLite DB                        │     │  payments_...        │
│  operational_   │     │                                            │     │  operational_events  │
│    events       │     │                                            │     │  booking.db         │
└─────────────────┘     └──────────────────────────────────────────┘     └─────────────────────┘
```

## Transformation Logic by Entity

### Customers

| Step | Logic |
|------|-------|
| Normalize | `email` → lowercase, trim |
| Fill nulls | `name` → "Unknown" if null |
| Parse | `created_at` → datetime |
| Deduplicate | By `email`, keep first (earliest `created_at`) |
| Surrogate key | `customer_analytics_id` assigned sequentially |

### Services

| Step | Logic |
|------|-------|
| Validate category | Map invalid values to "UNKNOWN" |
| Deduplicate | By `service_id`, keep first |

### Reservations

| Step | Logic |
|------|-------|
| Map customer | Replace `customer_id` with `customer_analytics_id` via email-based mapping |
| Filter orphans | Drop rows where `customer_analytics_id` is null or `service_id` not in services |
| Parse dates | `booking_date`, `checkin_date`, `checkout_date` → datetime |
| Impute dates | If `checkin_date` null → use `booking_date`; if `checkout_date` null → use `checkin_date` |
| Validate amount | If `total_amount` ≤ 0 → set `total_amount_clean` to null, flag `AMOUNT_INVALID` |
| Output | `total_amount` (clean), `total_amount_raw` (original), `data_quality_flag` |

### Transactions

| Step | Logic |
|------|-------|
| Filter orphans | Drop rows where `reservation_id` not in cleaned reservations |
| Parse | `created_at` → datetime |
| Deduplicate | By `(reservation_id, transaction_type, amount, created_at)`, keep first |

### Payments

| Step | Logic |
|------|-------|
| Filter orphans | Drop rows where `transaction_id` not in cleaned transactions |
| Parse | `paid_at` → datetime |
| Normalize | `gateway_response` → fill null with "", trim |

### Operational Events

| Step | Logic |
|------|-------|
| Filter orphans | For `entity_type='RESERVATION'`, drop where `entity_id` not in cleaned reservations |
| Parse | `event_timestamp` → datetime |
| Preserve | All other event types retained (no FK validation on entity_id) |

## Data Quality Flags

| Flag | Condition |
|------|-----------|
| OK | Valid total_amount, dates present |
| AMOUNT_INVALID | total_amount null or ≤ 0 |

## Output Schema

Analytics tables use `customer_analytics_id` instead of `customer_id` for the customer dimension. All foreign key relationships are enforced by the pipeline (orphans removed).

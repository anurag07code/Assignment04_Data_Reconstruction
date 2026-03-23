# Part 3 – Synthetic Data Anomaly Rules

## Overview

The synthetic data generation script introduces **realistic operational inconsistencies** to simulate a fragmented, multi-system environment. Below are the logic and rules used.

## Anomaly Categories

### 1. Duplicate Records

| Entity | Rule | Rate | Description |
|--------|------|------|-------------|
| Customers | Same email across different `source_system` | 3% | Same person has multiple accounts from legacy systems |
| Transactions | Same reservation_id, amount, type duplicated | 2% | Double-charge or system sync duplicate |

### 2. Orphaned / Broken References

| Entity | Rule | Rate | Description |
|--------|------|------|-------------|
| Reservations | `customer_id` references non-existent customer | 2% | FK violation from data migration |
| Reservations | `service_id` references non-existent service | 1% | Deleted product still referenced |
| Transactions | `reservation_id` references non-existent reservation | 3% | Orphan payment/charge record |
| Payments | `transaction_id` references non-existent transaction | 2% | Settlement record without parent |
| Operational Events | `entity_id` references non-existent reservation | 2% | Event log for deleted record |

### 3. Missing / Null Values

| Entity | Rule | Rate | Description |
|--------|------|------|-------------|
| Reservations | `checkin_date` or `checkout_date` empty | 2% | Incomplete booking data |
| Payments | `gateway_response` empty | 10% | Legacy system didn't store response |

### 4. Invalid Values

| Entity | Rule | Rate | Description |
|--------|------|------|-------------|
| Reservations | `total_amount` ≤ 0 (zero or negative) | 1.5% | Data entry error or refund misapplied |
| Transactions | `status` = PENDING or FAILED for charges | 5% | Payment gateway failures |

### 5. Inconsistent State

| Scenario | Description |
|----------|-------------|
| Reservation CANCELLED but no REFUND transaction | ~5% of cancellations |
| Successful CHARGE but no PAYMENT record | 5% |
| Event CREATED for entity that doesn't exist | Via orphan events |

## Relationship Consistency

- **Preserved**: Customer → Reservation → Transaction → Payment chains are mostly intact for non-anomalous records.
- **Violated**: Orphans break referential integrity; duplicates create many-to-many ambiguity.

## Reproducibility

- `RANDOM_SEED = 42` ensures identical output across runs.
- Anomaly application uses `random.random() < ANOMALY_RATE` with `ANOMALY_RATE = 0.12`.

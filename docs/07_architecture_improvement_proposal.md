# Part 7 – Data Architecture Improvement Proposal

## 7.1 Current State (Problems)

- **Fragmented sources:** Multiple legacy systems with different schemas, ID formats, and business rules
- **No single source of truth:** Conflicting metrics across finance, operations, and product
- **Reactive data quality:** Issues discovered only during reporting or audits
- **Batch-only, no lineage:** No visibility into data lineage or freshness
- **Manual reconciliation:** Finance manually matches payments to bank statements

---

## 7.2 Proposed Improvements

### A. Unified Data Model and ID Strategy

| Recommendation | Description |
|----------------|-------------|
| **Central ID registry** | Assign platform-wide surrogate IDs (e.g., `platform_reservation_id`) at ingestion; maintain mapping to legacy IDs |
| **Canonical schema** | Define one canonical schema per entity; source-specific fields stored in `extended_attributes` JSON |
| **Shared reference data** | Single services, countries, and payment-method catalogs; source systems reference by ID |

### B. Event-Driven Integration Architecture

Replace point-to-point batch sync with an event-driven approach:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        PROPOSED ARCHITECTURE                                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│  [PMS] [GDS] [Car] [Activity]                                                    │
│    │     │     │       │                                                         │
│    └─────┴─────┴───────┴──────▶  Event Bus (Kafka / AWS EventBridge)              │
│                                       │                                          │
│                    ┌──────────────────┼──────────────────┐                       │
│                    │                  │                  │                       │
│                    ▼                  ▼                  ▼                       │
│             [ID Registry]    [Validation Service]  [Transaction Ledger]           │
│                    │                  │                  │                       │
│                    └──────────────────┼──────────────────┘                       │
│                                       │                                          │
│                                       ▼                                          │
│                           [Data Lake / Warehouse]                                │
│                                       │                                          │
│                    ┌──────────────────┼──────────────────┐                       │
│                    ▼                  ▼                  ▼                       │
│             [Finance Ops]      [Product Analytics]   [Support Tools]             │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

**Benefits:**
- Real-time event flow; reduced batch lag
- Validation at ingestion; reject or quarantine invalid records before persistence
- Single transaction ledger as source of truth for payments

### C. Data Quality and Validation Rules

| Rule | Check | Action |
|------|-------|--------|
| **FK validation** | Every `customer_id`, `service_id`, `reservation_id` must exist in parent table | Reject or quarantine; alert |
| **Payment linkage** | Every successful CHARGE must have ≥1 PAYMENT within N hours | Alert; auto-retry callback |
| **Refund consistency** | CANCELLED reservation with amount > 0 must have REFUND or explicit waiver | Alert operations |
| **Idempotency** | Duplicate (reservation_id, type, amount, timestamp) | Deduplicate; log |
| **Amount validation** | total_amount, transaction amount must be non-negative for charges | Reject; alert |
| **Reconciliation SLA** | Payments reconciled within 48 hours | Dashboard; escalate |

### D. Monitoring Metrics

| Metric | Definition | Target | Alert |
|--------|------------|--------|-------|
| **Orphan rate** | % of records with invalid FK | < 0.1% | > 0.5% |
| **Missing payment rate** | % of successful charges without payment record | < 0.5% | > 2% |
| **Unreconciled amount** | $ of payments not reconciled | $0 within 48h | > $X |
| **Transaction failure rate** | % of CHARGE in FAILED status | < 2% | > 5% |
| **Duplicate rate** | % of duplicate transactions | 0% | > 0% |
| **ETL freshness** | Max lag of analytics data | < 4 hours | > 8 hours |

### E. High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     IMPROVED DATA PLATFORM ARCHITECTURE                       │
└─────────────────────────────────────────────────────────────────────────────┘

  SOURCE SYSTEMS              INGESTION LAYER              PROCESSING LAYER
  ┌────────────┐              ┌──────────────┐             ┌────────────────┐
  │ Hotel PMS  │─────────────▶│              │             │  Validation    │
  ├────────────┤   Events     │  Event Bus   │────────────▶│  + Dedup       │
  │ Flight GDS │─────────────▶│  (Kafka)     │             │  + FK Check    │
  ├────────────┤              │              │             └───────┬────────┘
  │ Car Rental │─────────────▶│              │                     │
  ├────────────┤              └──────────────┘                     ▼
  │ Activities │                    │                    ┌────────────────┐
  └────────────┘                    │                    │  ID Registry   │
                                    │                    │  (surrogate)   │
                                    │                    └───────┬────────┘
                                    │                            │
                                    ▼                            ▼
  ┌──────────────────────────────────────────────────────────────────────┐
  │                    ANALYTICS LAYER                                    │
  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │
  │  │ Raw Zone    │─▶│ Staged Zone │─▶│ Clean Zone  │─▶│ Marts       │  │
  │  │ (parquet)   │  │ (validated) │  │ (conformed) │  │ (finance,   │  │
  │  └─────────────┘  └─────────────┘  └─────────────┘  │  product)   │  │
  └──────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
  ┌──────────────────────────────────────────────────────────────────────┐
  │                    GOVERNANCE & MONITORING                            │
  │  • Data quality dashboards  • Lineage tracking  • SLA alerts          │
  └──────────────────────────────────────────────────────────────────────┘
```

---

## 7.3 Implementation Roadmap

| Phase | Focus | Timeline |
|-------|-------|----------|
| **1** | Unified ID registry, canonical schema for reservations and transactions | 2–3 months |
| **2** | Event bus adoption for 1–2 source systems; validation service | 2–3 months |
| **3** | Automated reconciliation; payment linkage enforcement | 1–2 months |
| **4** | Data quality monitoring and alerting | 1 month |
| **5** | Migrate remaining sources to event-driven model | 3–6 months |

---

## 7.4 Expected Outcomes

- **Single source of truth** for reservations, transactions, and payments
- **Real-time or near-real-time** analytics (vs. overnight batch)
- **Proactive detection** of data quality issues before they affect reports
- **Faster financial close** via automated reconciliation
- **Improved customer support** with end-to-end traceability

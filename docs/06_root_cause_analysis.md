# Part 6 – Root Cause Analysis

## Executive Summary

Analysis of the cleaned analytical dataset reveals **recurring operational problems** across the booking platform. These issues stem from fragmented legacy systems, inconsistent integration patterns, and gaps in data governance. The impact spans revenue leakage, unreliable reporting, and degraded customer experience.

---

## 6.1 Recurring Operational Problems

### Problem 1: Orphaned and Broken References

**Evidence (from SQL Investigation):**
- Reservations with `customer_id` or `service_id` referencing non-existent records (filtered in ETL; count available in raw vs analytics delta)
- Transactions with `reservation_id` not in reservations
- Payments with `transaction_id` not in transactions
- Operational events referencing deleted reservations

**Pattern:** FK violations correlate with `source_system`. Systems integrated later (e.g., ACTIVITY_CENTRAL) show higher orphan rates.

**Root Cause:** No unified ID strategy during mergers. Each system uses its own ID space; mapping tables were incomplete or not maintained.

**Impact:**
- **Revenue:** Orphan transactions and payments cannot be attributed to reservations, leading to reconciliation gaps.
- **Reliability:** Reports undercount or overcount depending on whether orphan filtering is applied.
- **Customer Experience:** Support cannot trace end-to-end booking flows for affected customers.

---

### Problem 2: Missing Payment Records for Successful Charges

**Evidence (Query 5):**
- Successful CHARGE transactions with no corresponding PAYMENT record
- Typically 3–5% of successful charges in the dataset

**Pattern:** Concentrated in certain `source_system` values and payment gateways (legacy systems that did not persist gateway responses).

**Root Cause:** Asynchronous payment flows: charge succeeded in gateway but the callback/confirmation to persist the payment record failed or was never implemented.

**Impact:**
- **Revenue:** Finance cannot reconcile bank settlements; cash flow reporting is inaccurate.
- **Reliability:** Discrepancy between "charged" and "paid" metrics.
- **Customer Experience:** Disputes harder to resolve without payment audit trail.

---

### Problem 3: Reservations Without Transactions

**Evidence (Query 4):**
- CONFIRMED/COMPLETED reservations with `total_amount` > 0 but no CHARGE transaction

**Pattern:** More common for PENDING status; some CONFIRMED reservations also affected.

**Root Cause:** 
- Legacy "invoice later" or "pay at property" flows that never created a platform transaction
- Integration gaps: reservation created in one system, payment in another, with no linkage

**Impact:**
- **Revenue:** Revenue reports understate actual confirmed bookings.
- **Reliability:** Booking count ≠ transaction count, causing confusion.
- **Customer Experience:** Inconsistent billing experience across booking types.

---

### Problem 4: Cancelled Reservations Without Refunds

**Evidence (Query 7):**
- CANCELLED reservations with positive `total_amount` but no REFUND transaction

**Pattern:** Higher for cancellations within 24–48 hours of booking (policy-dependent); also varies by `source_system`.

**Root Cause:**
- Refund processed manually or in external system, not recorded in transaction ledger
- Refund workflow not integrated for certain cancellation paths (e.g., no-show auto-cancel)

**Impact:**
- **Revenue:** Overstated revenue if cancellations not properly reversed.
- **Customer Experience:** Customers may not see refund status; support workload increases.
- **Reliability:** Refund metrics unreliable for policy and process improvement.

---

### Problem 5: Duplicate Transactions

**Evidence (addressed in ETL deduplication):**
- Same `(reservation_id, transaction_type, amount, created_at)` appearing multiple times

**Pattern:** Spike during high-traffic periods; correlates with retry logic in payment gateway integrations.

**Root Cause:** Idempotency not enforced; duplicate API calls or message replays created duplicate records.

**Impact:**
- **Revenue:** Risk of double-charging customers; refund complexity.
- **Reliability:** Inflated transaction counts; reconciliation mismatches.

---

### Problem 6: Failed and Pending Transactions

**Evidence (Query 8):**
- Non-trivial share of CHARGE transactions in PENDING or FAILED status

**Pattern:** Higher failure rates for certain payment methods (e.g., BANK_TRANSFER) and source systems.

**Root Cause:**
- Gateway timeouts, insufficient error handling, and lack of retry/cleanup logic
- Manual intervention required but not consistently applied

**Impact:**
- **Revenue:** Potential lost sales; abandoned bookings.
- **Customer Experience:** Poor checkout experience; unclear payment status.
- **Reliability:** Operational dashboards show "pending" indefinitely.

---

### Problem 7: Unreconciled Payments

**Evidence (Query 10):**
- Payments with `reconciled = 0` representing significant monetary value

**Root Cause:** Manual reconciliation process; no automated matching between gateway settlements and platform payments.

**Impact:**
- **Revenue:** Cash flow uncertainty; delayed financial close.
- **Reliability:** Finance and operations use different numbers.

---

## 6.2 Data-Based Conclusions

| Issue | Approx. Rate (in synthetic data) | Primary Cause |
|-------|----------------------------------|---------------|
| Orphan references | 2–3% of records | Incomplete ID mapping across systems |
| Missing payment records | 3–5% of charges | Async callback failures, legacy gaps |
| Reservations without transactions | 2–4% | Split workflows, pay-later flows |
| Cancellations without refunds | 5–10% of cancellations | Manual refunds, unintegrated paths |
| Duplicate transactions | ~2% | No idempotency |
| Failed/pending charges | ~5% | Gateway and retry gaps |
| Unreconciled payments | Variable | Manual reconciliation |

---

## 6.3 Recommendations (Summary)

1. **Implement unified ID strategy** and cross-system mapping with automated validation.
2. **Enforce idempotency** on all payment and transaction APIs.
3. **Complete payment persistence** for all gateway callbacks; add retry and dead-letter handling.
4. **Integrate refund workflow** end-to-end with transaction ledger.
5. **Automate reconciliation** between gateway settlements and platform payments.
6. **Add data quality monitoring** (e.g., daily checks for orphans, missing payments, unreconciled amounts).

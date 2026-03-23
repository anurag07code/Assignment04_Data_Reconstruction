# Part 1 – Problem Definition

## Booking Platform Data Reconstruction

### 1.1 Problem Statement

The travel booking platform has experienced rapid growth through acquisitions and integration of multiple independent operational systems. As a result, the data ecosystem has become **fragmented and unreliable** for analytics and operational monitoring. Leadership has identified the following critical issues:

1. **Transaction Inconsistencies**: Reservations may exist without corresponding payment records, or payments may be recorded for non-existent reservations. Duplicate transactions appear across systems with conflicting statuses.

2. **Incomplete Data Records**: Customer profiles are fragmented across legacy systems. Missing foreign key references, null critical fields (e.g., booking dates, amounts), and orphaned records make it impossible to trace end-to-end booking lifecycles.

3. **Operational Anomalies**: Unusual patterns in cancellations, refunds, and no-shows cannot be reliably diagnosed. System-generated events (e.g., confirmation emails, inventory updates) may be logged inconsistently or not at all.

4. **Unreliable Reporting**: Dashboards and reports produce conflicting metrics depending on the source system. Revenue figures differ between finance and operations; booking counts vary by department. There is no single source of truth.

### 1.2 Proposed Root Causes

| Root Cause | Description |
|------------|-------------|
| **System Proliferation** | Each acquired company brought its own database schema, ID formats, and business rules. No unified data model was established during integration. |
| **Lack of Data Governance** | No ownership, validation rules, or data quality standards exist across systems. Different teams define "booking" and "cancellation" differently. |
| **Asynchronous Integrations** | Event-driven integrations between reservation, payment, and inventory systems create timing gaps. Failed or delayed messages lead to inconsistent state. |
| **Legacy Code Paths** | Legacy systems still handle certain booking types (e.g., group bookings, corporate contracts) with different logic, producing schema and value variations. |
| **Manual Overrides** | Support agents and operations staff can manually adjust records in production systems. These changes are often not logged, creating untraceable discrepancies. |

### 1.3 Data Required for Diagnosis

To investigate and resolve these issues, the following data types are required:

| Data Type | Purpose | Key Fields |
|-----------|---------|------------|
| **Customers** | Profile unification, deduplication | customer_id, email, created_at, source_system |
| **Reservations** | Core booking lifecycle | reservation_id, customer_id, service_id, status, dates, amount |
| **Transactions** | Payment and refund flows | transaction_id, reservation_id, type, amount, status, timestamp |
| **Payments** | Payment method and settlement | payment_id, transaction_id, method, gateway_response, reconciled |
| **Operational Events** | Audit trail, anomaly detection | event_id, entity_type, entity_id, event_type, timestamp, payload |
| **Services/Products** | Reference data | service_id, name, category, inventory_rules |

### 1.4 Assumptions

1. **Time Horizon**: The analysis covers approximately one year of operations (365 days).
2. **Source Systems**: Data originates from at least three legacy systems (e.g., Hotel PMS, Flight GDS, Car Rental), each with different schemas merged into staging tables.
3. **Currency**: All monetary values are in a single currency (e.g., USD) for simplification; multi-currency reconciliation is out of scope.
4. **Real-time Requirements**: The analytics foundation is batch-oriented; near-real-time operational dashboards are a future phase.
5. **Historical Correction**: Historical data will not be corrected at source; the ETL pipeline will apply business rules to produce a cleaned analytical layer.

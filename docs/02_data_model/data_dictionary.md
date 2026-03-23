# Part 2 – Data Dictionary & ER Diagram

## 2.1 Entity Relationship Diagram

The following Mermaid diagram describes the normalized relational model:

```mermaid
erDiagram
    CUSTOMERS ||--o{ RESERVATIONS : places
    SERVICES ||--o{ RESERVATIONS : "booked for"
    RESERVATIONS ||--o{ TRANSACTIONS : "has"
    TRANSACTIONS ||--o{ PAYMENTS : "settled by"
    RESERVATIONS ||--o{ OPERATIONAL_EVENTS : "generates"
    
    CUSTOMERS {
        int customer_id PK
        string email
        string name
        string country
        datetime created_at
        string source_system
        boolean is_verified
    }
    
    SERVICES {
        int service_id PK
        string service_name
        string category
        decimal base_price
        string inventory_type
    }
    
    RESERVATIONS {
        int reservation_id PK
        int customer_id FK
        int service_id FK
        datetime booking_date
        datetime checkin_date
        datetime checkout_date
        string status
        decimal total_amount
        string source_system
        string raw_reference
    }
    
    TRANSACTIONS {
        int transaction_id PK
        int reservation_id FK
        string transaction_type
        decimal amount
        string status
        datetime created_at
        string source_system
    }
    
    PAYMENTS {
        int payment_id PK
        int transaction_id FK
        string payment_method
        string gateway_response
        boolean reconciled
        datetime paid_at
    }
    
    OPERATIONAL_EVENTS {
        int event_id PK
        string entity_type
        int entity_id
        string event_type
        datetime event_timestamp
        string payload
        string source_system
    }
```

## 2.2 Data Dictionary

### Table: `customers`

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| customer_id | INTEGER | PK, NOT NULL | Unique identifier for the customer |
| email | VARCHAR(255) | NOT NULL | Customer email address |
| name | VARCHAR(200) | | Full name |
| country | VARCHAR(2) | | ISO country code |
| created_at | TIMESTAMP | NOT NULL | Account creation timestamp |
| source_system | VARCHAR(50) | | Legacy system origin (PMS_A, GDS_B, etc.) |
| is_verified | BOOLEAN | DEFAULT FALSE | Whether identity is verified |

### Table: `services`

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| service_id | INTEGER | PK, NOT NULL | Unique identifier for the service/product |
| service_name | VARCHAR(200) | NOT NULL | Display name |
| category | VARCHAR(50) | NOT NULL | HOTEL, FLIGHT, CAR, ACTIVITY |
| base_price | DECIMAL(12,2) | | Base price for the service |
| inventory_type | VARCHAR(50) | | PER_UNIT, SHARED, DYNAMIC |

### Table: `reservations`

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| reservation_id | INTEGER | PK, NOT NULL | Unique reservation identifier |
| customer_id | INTEGER | FK(customers) | Reference to customer |
| service_id | INTEGER | FK(services) | Reference to service |
| booking_date | TIMESTAMP | NOT NULL | When the booking was made |
| checkin_date | DATE | | Service start date |
| checkout_date | DATE | | Service end date |
| status | VARCHAR(20) | NOT NULL | CONFIRMED, PENDING, CANCELLED, NO_SHOW, COMPLETED |
| total_amount | DECIMAL(12,2) | | Total booking amount |
| source_system | VARCHAR(50) | | Originating system |
| raw_reference | VARCHAR(100) | | Original system reference (for traceability) |

### Table: `transactions`

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| transaction_id | INTEGER | PK, NOT NULL | Unique transaction identifier |
| reservation_id | INTEGER | FK(reservations) | Reference to reservation |
| transaction_type | VARCHAR(20) | NOT NULL | CHARGE, REFUND, ADJUSTMENT, FEE |
| amount | DECIMAL(12,2) | NOT NULL | Transaction amount (negative for refunds) |
| status | VARCHAR(20) | NOT NULL | SUCCESS, PENDING, FAILED, REVERSED |
| created_at | TIMESTAMP | NOT NULL | Transaction timestamp |
| source_system | VARCHAR(50) | | Originating system |

### Table: `payments`

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| payment_id | INTEGER | PK, NOT NULL | Unique payment identifier |
| transaction_id | INTEGER | FK(transactions) | Reference to transaction |
| payment_method | VARCHAR(50) | NOT NULL | CARD, BANK_TRANSFER, WALLET, etc. |
| gateway_response | VARCHAR(500) | | Raw gateway response or status |
| reconciled | BOOLEAN | DEFAULT FALSE | Whether matched with bank/finance |
| paid_at | TIMESTAMP | | Payment completion timestamp |
| source_system | VARCHAR(50) | | Originating system |

### Table: `operational_events`

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| event_id | INTEGER | PK, NOT NULL | Unique event identifier |
| entity_type | VARCHAR(50) | NOT NULL | RESERVATION, TRANSACTION, PAYMENT |
| entity_id | INTEGER | NOT NULL | ID of the referenced entity |
| event_type | VARCHAR(50) | NOT NULL | CREATED, UPDATED, CANCELLED, CONFIRMED, etc. |
| event_timestamp | TIMESTAMP | NOT NULL | When the event occurred |
| payload | TEXT | | JSON or text payload with event details |
| source_system | VARCHAR(50) | | Originating system |

## 2.3 Relationship Cardinality

| Relationship | Cardinality | Description |
|--------------|-------------|-------------|
| CUSTOMERS → RESERVATIONS | 1:N | One customer can place many reservations |
| SERVICES → RESERVATIONS | 1:N | One service can be booked many times |
| RESERVATIONS → TRANSACTIONS | 1:N | One reservation can have multiple transactions (charge + refund) |
| TRANSACTIONS → PAYMENTS | 1:N | One transaction can have multiple payment attempts |
| RESERVATIONS → OPERATIONAL_EVENTS | 1:N | One reservation can generate many events |

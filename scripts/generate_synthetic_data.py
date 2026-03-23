"""
Part 3 – Synthetic Data Generation

Generates ~1 year of platform operational data with realistic inconsistencies.
Run: python scripts/generate_synthetic_data.py
Output: data/raw/*.csv
"""

import os
import random
import csv
from datetime import datetime, timedelta
from pathlib import Path

# Configuration
RANDOM_SEED = 42
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2024, 12, 31)
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "raw"

# Scale factors (~1 year of data)
NUM_CUSTOMERS = 5000
NUM_SERVICES = 200
NUM_RESERVATIONS = 25000
ANOMALY_RATE = 0.12  # ~12% of records have some anomaly

# Source systems (simulating legacy systems)
SOURCE_SYSTEMS = ["PMS_HOTEL", "GDS_FLIGHT", "CAR_RENTAL", "ACTIVITY_CENTRAL"]

# Categories
SERVICE_CATEGORIES = ["HOTEL", "FLIGHT", "CAR", "ACTIVITY"]
RESERVATION_STATUSES = ["CONFIRMED", "PENDING", "CANCELLED", "NO_SHOW", "COMPLETED"]
TRANSACTION_TYPES = ["CHARGE", "REFUND", "ADJUSTMENT", "FEE"]
TRANSACTION_STATUSES = ["SUCCESS", "PENDING", "FAILED", "REVERSED"]
PAYMENT_METHODS = ["CARD", "BANK_TRANSFER", "WALLET", "PAYPAL", "DIRECT_DEBIT"]
EVENT_TYPES = ["CREATED", "UPDATED", "CANCELLED", "CONFIRMED", "PAYMENT_RECEIVED", "NO_SHOW"]


def ensure_output_dir():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_customers():
    """Generate customer records. Introduces duplicates across source systems."""
    print("Generating customers...")
    customers = []
    used_emails = set()
    
    first_names = ["James", "Emma", "Olivia", "Liam", "Noah", "Ava", "Sophia", "Isabella",
                   "Mia", "Charlotte", "Amelia", "Harper", "Evelyn", "Abigail", "Emily"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
                  "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez"]
    countries = ["US", "UK", "DE", "FR", "CA", "AU", "IN", "BR", "JP", "ES"]
    
    for i in range(1, NUM_CUSTOMERS + 1):
        # 3% duplicate emails across different source systems (same person, multiple accounts)
        if random.random() < 0.03 and used_emails:
            email = random.choice(list(used_emails))
        else:
            email = f"user{i}@{random.choice(['gmail.com', 'yahoo.com', 'outlook.com'])}"
            used_emails.add(email)
        
        customers.append({
            "customer_id": i,
            "email": email,
            "name": f"{random.choice(first_names)} {random.choice(last_names)}",
            "country": random.choice(countries),
            "created_at": (START_DATE + timedelta(days=random.randint(0, 365))).strftime("%Y-%m-%d %H:%M:%S"),
            "source_system": random.choice(SOURCE_SYSTEMS),
            "is_verified": random.choice([True, False, True])  # ~66% verified
        })
    
    write_csv(OUTPUT_DIR / "customers.csv", customers, ["customer_id", "email", "name", "country", "created_at", "source_system", "is_verified"])
    return customers


def generate_services():
    """Generate service/product catalog."""
    print("Generating services...")
    services = []
    for i in range(1, NUM_SERVICES + 1):
        category = random.choice(SERVICE_CATEGORIES)
        services.append({
            "service_id": i,
            "service_name": f"{category} Service #{i}",
            "category": category,
            "base_price": round(random.uniform(50, 1500), 2),
            "inventory_type": random.choice(["PER_UNIT", "SHARED", "DYNAMIC"])
        })
    write_csv(OUTPUT_DIR / "services.csv", services, ["service_id", "service_name", "category", "base_price", "inventory_type"])
    return services


def generate_reservations(customers, services):
    """Generate reservations with anomalies: orphaned, missing dates, invalid amounts."""
    print("Generating reservations...")
    reservations = []
    valid_customer_ids = {c["customer_id"] for c in customers}
    valid_service_ids = {s["service_id"] for s in services}
    
    for i in range(1, NUM_RESERVATIONS + 1):
        is_anomaly = random.random() < ANOMALY_RATE
        
        # Anomaly: 2% orphan - reference non-existent customer
        if is_anomaly and random.random() < 0.17:
            customer_id = random.randint(NUM_CUSTOMERS + 1, NUM_CUSTOMERS + 500)
        else:
            customer_id = random.choice(list(valid_customer_ids))
        
        # Anomaly: 1% orphan - reference non-existent service
        if is_anomaly and random.random() < 0.08:
            service_id = random.randint(NUM_SERVICES + 1, NUM_SERVICES + 100)
        else:
            service_id = random.choice(list(valid_service_ids))
        
        booking_date = START_DATE + timedelta(days=random.randint(0, 365), hours=random.randint(0, 23))
        checkin_offset = random.randint(1, 90)
        checkout_offset = checkin_offset + random.randint(1, 14)
        
        # Anomaly: 2% missing checkin/checkout
        if is_anomaly and random.random() < 0.17:
            checkin_date = "" if random.random() < 0.5 else (booking_date + timedelta(days=checkin_offset)).strftime("%Y-%m-%d")
            checkout_date = "" if checkin_date else (booking_date + timedelta(days=checkout_offset)).strftime("%Y-%m-%d")
        else:
            checkin_date = (booking_date + timedelta(days=checkin_offset)).strftime("%Y-%m-%d")
            checkout_date = (booking_date + timedelta(days=checkout_offset)).strftime("%Y-%m-%d")
        
        base_price = next((s["base_price"] for s in services if s["service_id"] == service_id), 200)
        total_amount = round(base_price * random.uniform(0.8, 1.5), 2)
        
        # Anomaly: 1.5% negative or zero amount
        if is_anomaly and random.random() < 0.125:
            total_amount = random.choice([0, -abs(total_amount)])
        
        status = random.choices(RESERVATION_STATUSES, weights=[50, 10, 15, 5, 20])[0]
        source = random.choice(SOURCE_SYSTEMS)
        
        reservations.append({
            "reservation_id": i,
            "customer_id": customer_id,
            "service_id": service_id,
            "booking_date": booking_date.strftime("%Y-%m-%d %H:%M:%S"),
            "checkin_date": checkin_date,
            "checkout_date": checkout_date,
            "status": status,
            "total_amount": total_amount,
            "source_system": source,
            "raw_reference": f"{source[:3]}-{i}-{random.randint(1000, 9999)}"
        })
    
    write_csv(OUTPUT_DIR / "reservations.csv", reservations,
              ["reservation_id", "customer_id", "service_id", "booking_date", "checkin_date", "checkout_date",
               "status", "total_amount", "source_system", "raw_reference"])
    return reservations


def generate_transactions(reservations):
    """Generate transactions. Introduces: orphaned tx, missing reservation ref, status mismatch."""
    print("Generating transactions...")
    transactions = []
    valid_res_ids = {r["reservation_id"] for r in reservations}
    tx_id = 1
    
    for r in reservations:
        # Each reservation typically has 1 charge, sometimes refund
        amount = r["total_amount"]
        if amount <= 0:
            continue
        
        # Charge transaction
        is_anomaly = random.random() < ANOMALY_RATE
        res_id = r["reservation_id"]
        
        # Anomaly: 3% orphan transaction (no valid reservation)
        if is_anomaly and random.random() < 0.25:
            res_id = random.randint(NUM_RESERVATIONS + 1, NUM_RESERVATIONS + 2000)
        
        transactions.append({
            "transaction_id": tx_id,
            "reservation_id": res_id,
            "transaction_type": "CHARGE",
            "amount": amount,
            "status": "SUCCESS" if random.random() > 0.05 else random.choice(["PENDING", "FAILED"]),
            "created_at": r["booking_date"],
            "source_system": r["source_system"]
        })
        tx_id += 1
        
        # 15% have refund
        if random.random() < 0.15 and r["status"] in ["CANCELLED", "NO_SHOW"]:
            refund_amt = -round(amount * random.uniform(0.5, 1.0), 2)
            transactions.append({
                "transaction_id": tx_id,
                "reservation_id": r["reservation_id"],
                "transaction_type": "REFUND",
                "amount": refund_amt,
                "status": "SUCCESS" if random.random() > 0.08 else "PENDING",
                "created_at": (datetime.strptime(r["booking_date"], "%Y-%m-%d %H:%M:%S") + timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d %H:%M:%S"),
                "source_system": r["source_system"]
            })
            tx_id += 1
    
    # Anomaly: 2% duplicate transactions (same reservation, same amount, different IDs)
    dup_count = int(len(transactions) * 0.02)
    for _ in range(dup_count):
        t = random.choice(transactions)
        transactions.append({
            "transaction_id": tx_id,
            "reservation_id": t["reservation_id"],
            "transaction_type": t["transaction_type"],
            "amount": t["amount"],
            "status": t["status"],
            "created_at": t["created_at"],
            "source_system": t["source_system"]
        })
        tx_id += 1
    
    write_csv(OUTPUT_DIR / "transactions.csv", transactions,
              ["transaction_id", "reservation_id", "transaction_type", "amount", "status", "created_at", "source_system"])
    return transactions


def generate_payments(transactions):
    """Generate payments. Some transactions may have no payment; some payments may be orphaned."""
    print("Generating payments...")
    payments = []
    valid_tx_ids = {t["transaction_id"] for t in transactions}
    payment_id = 1
    
    for t in transactions:
        if t["transaction_type"] != "CHARGE" or t["amount"] <= 0:
            continue
        
        # Anomaly: 5% of successful charges have no payment record
        if t["status"] == "SUCCESS" and random.random() > 0.05:
            is_anomaly = random.random() < ANOMALY_RATE
            tx_id = t["transaction_id"]
            # 2% orphan payment
            if is_anomaly and random.random() < 0.17:
                tx_id = random.randint(max(valid_tx_ids) + 1, max(valid_tx_ids) + 500)
            
            paid_at = datetime.strptime(t["created_at"], "%Y-%m-%d %H:%M:%S") + timedelta(minutes=random.randint(1, 60))
            payments.append({
                "payment_id": payment_id,
                "transaction_id": tx_id,
                "payment_method": random.choice(PAYMENT_METHODS),
                "gateway_response": "OK" if random.random() > 0.1 else ("DECLINED" if random.random() < 0.3 else ""),
                "reconciled": random.choice([True, False, True, True]),
                "paid_at": paid_at.strftime("%Y-%m-%d %H:%M:%S"),
                "source_system": t["source_system"]
            })
            payment_id += 1
    
    write_csv(OUTPUT_DIR / "payments.csv", payments,
              ["payment_id", "transaction_id", "payment_method", "gateway_response", "reconciled", "paid_at", "source_system"])
    return payments


def generate_operational_events(reservations, transactions):
    """Generate operational events. Some entities may have no events; events may reference deleted entities."""
    print("Generating operational events...")
    events = []
    event_id = 1
    valid_res = {r["reservation_id"] for r in reservations}
    
    for r in reservations[:int(len(reservations) * 0.8)]:  # 80% of reservations have events
        entity_id = r["reservation_id"]
        # 2% orphan event
        if random.random() < 0.025:
            entity_id = random.randint(NUM_RESERVATIONS + 1, NUM_RESERVATIONS + 1000)
        
        ts = datetime.strptime(r["booking_date"], "%Y-%m-%d %H:%M:%S")
        events.append({
            "event_id": event_id,
            "entity_type": "RESERVATION",
            "entity_id": entity_id,
            "event_type": "CREATED",
            "event_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "payload": f'{{"status":"{r["status"]}","amount":{r["total_amount"]}}}',
            "source_system": r["source_system"]
        })
        event_id += 1
        
        if r["status"] == "CONFIRMED":
            events.append({
                "event_id": event_id,
                "entity_type": "RESERVATION",
                "entity_id": r["reservation_id"],
                "event_type": "CONFIRMED",
                "event_timestamp": (ts + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S"),
                "payload": "{}",
                "source_system": r["source_system"]
            })
            event_id += 1
    
    write_csv(OUTPUT_DIR / "operational_events.csv", events,
              ["event_id", "entity_type", "entity_id", "event_type", "event_timestamp", "payload", "source_system"])
    return events


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"  Wrote {path} ({len(rows)} rows)")


def main():
    random.seed(RANDOM_SEED)
    ensure_output_dir()
    
    customers = generate_customers()
    services = generate_services()
    reservations = generate_reservations(customers, services)
    transactions = generate_transactions(reservations)
    payments = generate_payments(transactions)
    generate_operational_events(reservations, transactions)
    
    print("\nSynthetic data generation complete.")


if __name__ == "__main__":
    main()

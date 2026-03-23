"""
Part 4 – ETL Pipeline

Loads raw datasets, applies transformations to address inconsistencies,
and produces an analytics-ready schema.
Run: python scripts/etl_pipeline.py
Prerequisite: Run generate_synthetic_data.py first
Input: data/raw/*.csv
Output: data/analytics/*.csv, data/analytics/booking.db (SQLite)
"""

import os
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime

# Paths
BASE_DIR = Path(__file__).parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
ANALYTICS_DIR = BASE_DIR / "data" / "analytics"
DB_PATH = ANALYTICS_DIR / "booking.db"


def ensure_dirs():
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)


def load_raw_csv(filename):
    path = RAW_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Run generate_synthetic_data.py first. Missing: {path}")
    return pd.read_csv(path)


# --- Transformation Logic ---

def transform_customers(df):
    """
    - Deduplicate by email, keeping the earliest created_at
    - Normalize email to lowercase
    - Fill null name with 'Unknown'
    - Create customer_analytics_id as surrogate key
    """
    df = df.copy()
    df["email"] = df["email"].str.lower().str.strip()
    df["name"] = df["name"].fillna("Unknown")
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    # Deduplicate: keep first (earliest) by email
    df = df.sort_values("created_at").drop_duplicates(subset=["email"], keep="first")
    df = df.reset_index(drop=True)
    df["customer_analytics_id"] = range(1, len(df) + 1)
    return df[["customer_analytics_id", "customer_id", "email", "name", "country", "created_at", "source_system", "is_verified"]]


def transform_services(df):
    """- Drop duplicates by service_id. - Validate category against allowed values."""
    df = df.copy()
    valid_categories = {"HOTEL", "FLIGHT", "CAR", "ACTIVITY"}
    df["category"] = df["category"].apply(lambda x: x if x in valid_categories else "UNKNOWN")
    df = df.drop_duplicates(subset=["service_id"])
    return df


def build_customer_id_map(customers_raw, customers_clean):
    """Map original customer_id -> customer_analytics_id for reservation join."""
    email_to_clean = dict(zip(customers_clean["email"], customers_clean["customer_analytics_id"]))
    mapping = {}
    for _, row in customers_raw.iterrows():
        email = str(row["email"]).lower().strip()
        orig_id = row["customer_id"]
        if email in email_to_clean:
            mapping[orig_id] = email_to_clean[email]
    return mapping


def transform_reservations(df, customer_id_map, services_df):
    """
    - Filter orphan reservations (invalid customer_id or service_id)
    - Replace customer_id with customer_analytics_id
    - Impute missing checkin/checkout from booking_date
    - Set invalid total_amount (<=0) to NULL for flagging
    - Add data_quality_flag
    """
    df = df.copy()
    valid_service_ids = set(services_df["service_id"])
    
    # Map customer
    df["customer_analytics_id"] = df["customer_id"].map(customer_id_map)
    
    # Filter: keep only valid customer and service refs
    df = df[df["customer_analytics_id"].notna()]
    df = df[df["service_id"].isin(valid_service_ids)]
    
    # Dates
    df["booking_date"] = pd.to_datetime(df["booking_date"], errors="coerce")
    df["checkin_date"] = pd.to_datetime(df["checkin_date"], errors="coerce")
    df["checkout_date"] = pd.to_datetime(df["checkout_date"], errors="coerce")
    
    # Impute missing checkin/checkout
    mask_no_checkin = df["checkin_date"].isna()
    df.loc[mask_no_checkin, "checkin_date"] = df.loc[mask_no_checkin, "booking_date"]
    mask_no_checkout = df["checkout_date"].isna()
    df.loc[mask_no_checkout, "checkout_date"] = df.loc[mask_no_checkout, "checkin_date"]
    
    # Amount validation
    df["total_amount_clean"] = df["total_amount"]
    df.loc[df["total_amount"] <= 0, "total_amount_clean"] = pd.NA
    
    df["data_quality_flag"] = "OK"
    df.loc[df["total_amount"].isna() | (df["total_amount"] <= 0), "data_quality_flag"] = "AMOUNT_INVALID"
    
    out = df[["reservation_id", "customer_analytics_id", "service_id", "booking_date", "checkin_date", "checkout_date",
              "status", "total_amount_clean", "total_amount", "data_quality_flag", "source_system", "raw_reference"]].copy()
    out = out.rename(columns={"total_amount_clean": "total_amount", "total_amount": "total_amount_raw"})
    return out


def transform_transactions(df, valid_reservation_ids):
    """
    - Filter orphan transactions (reservation_id not in valid set)
    - Deduplicate by (reservation_id, transaction_type, amount, created_at) keeping first
    - Normalize status
    """
    df = df.copy()
    df = df[df["reservation_id"].isin(valid_reservation_ids)]
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    df = df.sort_values("created_at").drop_duplicates(
        subset=["reservation_id", "transaction_type", "amount", "created_at"], keep="first"
    )
    return df


def transform_payments(df, valid_transaction_ids):
    """- Filter orphan payments. - Normalize gateway_response."""
    df = df.copy()
    df = df[df["transaction_id"].isin(valid_transaction_ids)]
    df["paid_at"] = pd.to_datetime(df["paid_at"], errors="coerce")
    df["gateway_response"] = df["gateway_response"].fillna("").str.strip()
    return df


def transform_operational_events(df, valid_reservation_ids):
    """- Filter events where entity_type=RESERVATION and entity_id not in valid set."""
    df = df.copy()
    res_events = df[df["entity_type"] == "RESERVATION"]
    other_events = df[df["entity_type"] != "RESERVATION"]
    res_events = res_events[res_events["entity_id"].isin(valid_reservation_ids)]
    df = pd.concat([res_events, other_events], ignore_index=True)
    df["event_timestamp"] = pd.to_datetime(df["event_timestamp"], errors="coerce")
    return df


def run_pipeline():
    ensure_dirs()
    
    print("Loading raw data...")
    customers_raw = load_raw_csv("customers.csv")
    services_raw = load_raw_csv("services.csv")
    reservations_raw = load_raw_csv("reservations.csv")
    transactions_raw = load_raw_csv("transactions.csv")
    payments_raw = load_raw_csv("payments.csv")
    events_raw = load_raw_csv("operational_events.csv")
    
    print("Transforming customers...")
    customers_clean = transform_customers(customers_raw)
    customer_id_map = build_customer_id_map(customers_raw, customers_clean)
    
    print("Transforming services...")
    services_clean = transform_services(services_raw)
    
    print("Transforming reservations...")
    reservations_clean = transform_reservations(reservations_raw, customer_id_map, services_clean)
    valid_res_ids = set(reservations_clean["reservation_id"])
    
    print("Transforming transactions...")
    transactions_clean = transform_transactions(transactions_raw, valid_res_ids)
    valid_tx_ids = set(transactions_clean["transaction_id"])
    
    print("Transforming payments...")
    payments_clean = transform_payments(payments_raw, valid_tx_ids)
    
    print("Transforming operational events...")
    events_clean = transform_operational_events(events_raw, valid_res_ids)
    
    # Write analytics CSVs
    customers_clean.to_csv(ANALYTICS_DIR / "customers_analytics.csv", index=False)
    services_clean.to_csv(ANALYTICS_DIR / "services_analytics.csv", index=False)
    reservations_clean.to_csv(ANALYTICS_DIR / "reservations_analytics.csv", index=False)
    transactions_clean.to_csv(ANALYTICS_DIR / "transactions_analytics.csv", index=False)
    payments_clean.to_csv(ANALYTICS_DIR / "payments_analytics.csv", index=False)
    events_clean.to_csv(ANALYTICS_DIR / "operational_events_analytics.csv", index=False)
    
    # Build SQLite analytics DB
    conn = sqlite3.connect(DB_PATH)
    customers_clean.to_sql("customers", conn, if_exists="replace", index=False)
    services_clean.to_sql("services", conn, if_exists="replace", index=False)
    reservations_clean.to_sql("reservations", conn, if_exists="replace", index=False)
    transactions_clean.to_sql("transactions", conn, if_exists="replace", index=False)
    payments_clean.to_sql("payments", conn, if_exists="replace", index=False)
    events_clean.to_sql("operational_events", conn, if_exists="replace", index=False)
    conn.close()
    
    print(f"\nETL complete. Analytics DB: {DB_PATH}")
    print(f"  Customers: {len(customers_clean)}, Reservations: {len(reservations_clean)}, Transactions: {len(transactions_clean)}")


if __name__ == "__main__":
    run_pipeline()

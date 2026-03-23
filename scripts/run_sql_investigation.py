"""
Runs SQL investigation queries and prints results.
Run after ETL: python scripts/run_sql_investigation.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "analytics" / "booking.db"
SQL_PATH = Path(__file__).parent / "sql_investigation.sql"


def run_investigation():
    if not DB_PATH.exists():
        print(f"Database not found. Run ETL first: python scripts/etl_pipeline.py")
        return
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    
    with open(SQL_PATH) as f:
        content = f.read()
    
    # Split by semicolon; each block is one query with preceding comments
    blocks = content.split(";")
    for block in blocks:
        block = block.strip()
        if "SELECT" not in block:
            continue
        lines = block.split("\n")
        title = "SQL Query"
        query_lines = []
        for line in lines:
            s = line.strip()
            if s.startswith("-- ") and "SELECT" not in s and not s.startswith("-- ==="):
                t = s.replace("--", "").strip()
                if t and t[0].isdigit():
                    title = t
            elif not s.startswith("--"):
                query_lines.append(line)
        query = "\n".join(query_lines).strip() + ";"
        
        try:
            cur.execute(query)
            rows = cur.fetchall()
            print("\n" + "=" * 60)
            print(f"Query: {title[:70]}" if title else "Query")
            print("=" * 60)
            if rows:
                cols = rows[0].keys()
                print(" | ".join(str(c) for c in cols))
                print("-" * 60)
                for r in rows[:15]:
                    print(" | ".join(str(r[c]) for c in cols))
                if len(rows) > 15:
                    print(f"... ({len(rows) - 15} more rows)")
            else:
                print("(no rows)")
        except Exception as e:
            print(f"Error: {e}")
    
    conn.close()
    print("\nInvestigation complete.")


if __name__ == "__main__":
    run_investigation()

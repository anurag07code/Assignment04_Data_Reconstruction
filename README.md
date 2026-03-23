# Booking Platform Data Reconstruction

Data Engineering Intern Assignment: Reconstructing a trustworthy analytics foundation for a fragmented travel booking platform.

## Project Structure

```
A04-Assignment/
├── docs/                          # Documentation
│   ├── 01_problem_definition.md   # Part 1: Problem statement & root causes
│   ├── 02_data_model/
│   │   ├── data_dictionary.md     # Part 2: ER diagram (Mermaid) & data dictionary
│   │   └── er_diagram.svg         # ER diagram (SVG)
│   ├── 03_synthetic_data_anomaly_rules.md   # Part 3: Anomaly generation logic
│   ├── 04_etl_transformation_logic.md       # Part 4: ETL pipeline documentation
│   ├── 06_root_cause_analysis.md  # Part 6: Root cause investigation report
│   └── 07_architecture_improvement_proposal.md  # Part 7: Architecture proposal
├── scripts/
│   ├── generate_synthetic_data.py # Part 3: Synthetic data generation
│   ├── etl_pipeline.py            # Part 4: ETL pipeline
│   ├── sql_investigation.sql      # Part 5: SQL queries for analysis
│   └── run_sql_investigation.py   # Runs SQL queries against analytics DB
├── data/
│   ├── raw/                       # Generated raw datasets (CSV)
│   └── analytics/                 # Cleaned analytics schema (CSV + SQLite)
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Generate Synthetic Data (~1 year)

```bash
python scripts/generate_synthetic_data.py
```

Output: `data/raw/customers.csv`, `reservations.csv`, `transactions.csv`, `payments.csv`, `services.csv`, `operational_events.csv`

### 3. Run ETL Pipeline

```bash
python scripts/etl_pipeline.py
```

Output: `data/analytics/*.csv` and `data/analytics/booking.db`

### 4. Run SQL Investigation

```bash
python scripts/run_sql_investigation.py
```

Or run queries directly against the SQLite DB:

```bash
sqlite3 data/analytics/booking.db < scripts/sql_investigation.sql
```

## Assignment Deliverables

| Part | Deliverable | Location |
|------|-------------|----------|
| 1 | Problem definition | `docs/01_problem_definition.md` |
| 2 | ER diagram & data dictionary | `docs/02_data_model/` |
| 3 | Synthetic data scripts & anomaly rules | `scripts/generate_synthetic_data.py`, `docs/03_synthetic_data_anomaly_rules.md` |
| 4 | ETL pipeline & transformation logic | `scripts/etl_pipeline.py`, `docs/04_etl_transformation_logic.md` |
| 5 | SQL investigation queries | `scripts/sql_investigation.sql` |
| 6 | Root cause analysis report | `docs/06_root_cause_analysis.md` |
| 7 | Architecture improvement proposal | `docs/07_architecture_improvement_proposal.md` |

## Assumptions

- Python 3.8+
- Single currency (USD) for all amounts
- One-year time horizon (2024)
- Batch-oriented analytics; real-time is out of scope
- Synthetic data uses `RANDOM_SEED=42` for reproducibility

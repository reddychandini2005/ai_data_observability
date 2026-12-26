# AI Data Observability

An end-to-end Data Engineering platform for monitoring data ingestion, detecting data changes, validating data quality, and tracking pipeline execution.

## Project Overview

AI Data Observability is built using Python, PostgreSQL, FastAPI, and React. It processes e-commerce datasets and provides visibility into data quality, ingestion history, and pipeline health through a monitoring dashboard.

## Architecture

```text
                 Olist CSV Datasets
                         |
                         v
                 Data Ingestion
                         |
                         v
             Fingerprinting & Change Detection
                         |
                         v
                Incremental Data Loading
                         |
                         v
                    PostgreSQL
                         |
              +----------+----------+
              |                     |
              v                     v
       Data Validation        Audit & Lineage
              |
              v
       Quality Metrics
              |
              v
          FastAPI
              |
              v
       React Dashboard
```

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Database | PostgreSQL |
| Backend | FastAPI |
| Frontend | React, Vite |
| Data Processing | Pandas, NumPy |
| Database Connectivity | SQLAlchemy, psycopg2 |
| Visualization | Recharts |
| Testing | Pytest |
| Version Control | Git, GitHub |

## Key Features

- **Data Ingestion:** Load customer, order, and payment datasets into PostgreSQL.
- **Incremental Loading:** Detect new and modified records using fingerprints and row hashing.
- **Change Detection:** Identify inserts, updates, unchanged records, and potential deletions.
- **Data Quality Validation:** Check completeness, uniqueness, validity, consistency, and referential integrity.
- **Issue Tracking:** Record data quality warnings and validation failures.
- **Audit Logging:** Track ingestion runs, record counts, execution status, and duration.
- **Retry Mechanism:** Handle transient database failures.
- **Transactional Processing:** Protect database operations using transactions and rollback.
- **Data Lineage:** Generate ingestion lineage reports.
- **Monitoring API:** Expose pipeline statistics, quality metrics, issues, and recent runs.
- **React Dashboard:** Monitor current database records, historical ingestion activity, and data quality.

## Dataset

This project uses the Brazilian E-Commerce Public Dataset by Olist.

Datasets used:
- Customers
- Orders
- Order Payments

The datasets contain anonymized e-commerce records.

## Project Structure

```text
ai_data_observability/
|
|-- api/
|   |-- main.py
|   |-- database.py
|   |-- monitoring.py
|
|-- data/
|   |-- raw/
|   |-- processed/
|
|-- frontend/
|   |-- src/
|   |-- package.json
|
|-- ingestion/
|   |-- audit.py
|   |-- change_detector.py
|   |-- fingerprint.py
|   |-- incremental_loader.py
|   |-- lineage_report.py
|   |-- retry_handler.py
|   |-- watermark.py
|
|-- pipeline/
|   |-- run_pipeline.py
|
|-- quality_engine/
|   |-- rules.py
|   |-- metrics.py
|   |-- validate_data.py
|   |-- issue_tracker.py
|
|-- tests/
|
|-- .gitignore
|-- README.md
```

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/reddychandini2005/ai_data_observability.git
cd ai_data_observability
```

### 2. Create a Python virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Python dependencies

Install the packages used by the project:

```bash
pip install pandas numpy sqlalchemy psycopg2-binary python-dotenv pydantic fastapi uvicorn pytest
```

### 4. Configure PostgreSQL

Create a PostgreSQL database named:

```text
ai_data_observability
```

Configure your database credentials in a local `.env` file. Refer to `ingestion/db.py` for the exact environment variable names.

Never commit `.env` or database credentials.

### 5. Add the datasets

Download the Olist datasets and place the required CSV files inside:

```text
data/raw/
```

### 6. Run the backend

```bash
uvicorn api.main:app --reload
```

API documentation:

http://127.0.0.1:8000/docs

### 7. Run the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open:

http://localhost:5173

## Testing

Run the regression test suite:

```bash
pytest -v
```

**Current verified test result: 33 passed.**

## Monitoring Dashboard

The dashboard provides:
- Current customer, order, and payment record counts.
- Pipeline execution statistics.
- Historical ingestion records.
- Data quality metrics.
- Data quality issue tracking.
- Recent ingestion run details.
- Automatic monitoring data refresh.

## Engineering Practices

- Modular Python architecture.
- PostgreSQL relational constraints.
- SHA-256 file fingerprinting.
- Row-level change detection.
- Incremental upserts.
- Transaction rollback and retry handling.
- Automated regression testing.
- Environment-based database configuration.
- REST API integration.

## Future Enhancements

- Docker-based deployment.
- CI/CD integration with GitHub Actions.
- Cloud deployment.
- Advanced anomaly detection.
- Role-based dashboard access.
- Alert notifications for pipeline failures.

## Author

**Chandini Reddy**

GitHub: https://github.com/reddychandini2005

---

*An end-to-end Data Engineering and Observability project.*
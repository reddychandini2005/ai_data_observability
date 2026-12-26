from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from api.database import check_database_connection
from api.monitoring import (
    get_ingestion_summary,
    get_recent_ingestion_runs,
    get_quality_metrics,
    get_quality_issues,
    get_current_record_counts,
)

app = FastAPI(
    title="AI Data Observability API",
    description="Monitoring API for data ingestion and quality",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "message": "AI Data Observability API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "ai_data_observability"
    }


@app.get("/health/database")
def database_health():
    try:
        return check_database_connection()

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        ) from error

@app.get("/monitoring/summary")
def ingestion_summary():
    try:
        return get_ingestion_summary()

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve ingestion summary",
        ) from error


@app.get("/monitoring/recent-runs")
def recent_ingestion_runs(limit: int = 10):
    if not 1 <= limit <= 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100",
        )

    try:
        return get_recent_ingestion_runs(limit)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve recent ingestion runs",
        ) from error

@app.get("/monitoring/quality-metrics")
def quality_metrics():
    try:
        return get_quality_metrics()

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve quality metrics",
        ) from error


@app.get("/monitoring/quality-issues")
def quality_issues():
    try:
        return get_quality_issues()

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve quality issues",
        ) from error

@app.get("/monitoring/current-record-counts")
def current_record_counts():
    try:
        return get_current_record_counts()

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve current record counts",
        ) from error
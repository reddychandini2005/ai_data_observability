
import logging
import time
import subprocess
import sys
import pandas as pd

from pathlib import Path
from datetime import datetime


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

LOG_DIR = BASE_DIR / "logs"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

LOG_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# LOGGING CONFIGURATION
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "pipeline_execution.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("data_pipeline")


# ============================================================
# PIPELINE TASK EXECUTION
# ============================================================

def run_task(task_name, command):

    logger.info("Starting task: %s", task_name)

    start_time = time.time()

    try:
        subprocess.run(
            command,
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            check=True
        )

        duration = round(time.time() - start_time, 2)

        logger.info(
            "Task completed successfully: %s | Duration: %s seconds",
            task_name,
            duration
        )

        return {
            "task": task_name,
            "status": "SUCCESS",
            "duration_seconds": duration,
            "message": "Task completed successfully."
        }

    except subprocess.CalledProcessError as error:

        duration = round(time.time() - start_time, 2)

        error_message = (
            error.stderr or error.stdout or ""
        ).strip()

        logger.error(
            "Task failed: %s | Error: %s",
            task_name,
            error_message
        )

        return {
            "task": task_name,
            "status": "FAILED",
            "duration_seconds": duration,
            "message": (
                error_message
                or "Task failed without an error message."
            )
        }


# ============================================================
# MAIN PIPELINE
# ============================================================

def main():

    pipeline_start = time.time()

    execution_time = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    logger.info("=" * 60)
    logger.info("DATA OBSERVABILITY PIPELINE STARTED")
    logger.info("Execution time: %s", execution_time)
    logger.info("=" * 60)

    tasks = [
        (
            "Data Ingestion and Verification",
            [
                sys.executable,
                "-m",
                "ingestion.load_data"
            ]
        ),
        (
            "Data Quality Validation",
            [
                sys.executable,
                "-m",
                "quality_engine.validate_data"
            ]
        ),
        (
            "Data Quality Metrics",
            [
                sys.executable,
                "-m",
                "quality_engine.metrics"
            ]
        )
    ]

    execution_results = []

    for task_name, command in tasks:

        result = run_task(task_name, command)

        execution_results.append(result)

        if result["status"] == "FAILED":
            logger.error(
                "Pipeline stopped because task failed: %s",
                task_name
            )
            break

    total_duration = round(
        time.time() - pipeline_start, 2
    )

    successful_tasks = sum(
        result["status"] == "SUCCESS"
        for result in execution_results
    )

    failed_tasks = sum(
        result["status"] == "FAILED"
        for result in execution_results
    )

    pipeline_status = (
        "SUCCESS"
        if failed_tasks == 0 and successful_tasks == len(tasks)
        else "FAILED"
    )

    # ========================================================
    # PIPELINE SUMMARY REPORT
    # ========================================================

    summary_report = {
        "execution_time": execution_time,
        "total_tasks": len(tasks),
        "completed_tasks": len(execution_results),
        "successful_tasks": successful_tasks,
        "failed_tasks": failed_tasks,
        "pipeline_status": pipeline_status,
        "total_duration_seconds": total_duration
    }

    summary_path = (
        PROCESSED_DIR / "pipeline_execution_report.csv"
    )

    pd.DataFrame([summary_report]).to_csv(
        summary_path,
        index=False
    )

    # ========================================================
    # TASK-LEVEL EXECUTION REPORT
    # ========================================================

    task_report = pd.DataFrame(execution_results)

    task_report.insert(
        0,
        "execution_time",
        execution_time
    )

    task_report_path = (
        PROCESSED_DIR / "pipeline_task_report.csv"
    )

    task_report.to_csv(
        task_report_path,
        index=False
    )

    # ========================================================
    # EXECUTION SUMMARY LOGS
    # ========================================================

    logger.info("=" * 60)
    logger.info("PIPELINE EXECUTION SUMMARY")
    logger.info("Successful tasks: %s", successful_tasks)
    logger.info("Failed tasks: %s", failed_tasks)
    logger.info("Pipeline status: %s", pipeline_status)
    logger.info("Total duration: %s seconds", total_duration)
    logger.info("Summary report: %s", summary_path)
    logger.info("Task report: %s", task_report_path)
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

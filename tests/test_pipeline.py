
import subprocess
import pandas as pd

import pipeline.run_pipeline as pipeline_runner


def test_run_task_success(monkeypatch):
    def mock_run(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=["fake"],
            returncode=0,
            stdout="Success",
            stderr=""
        )

    monkeypatch.setattr(
        pipeline_runner.subprocess,
        "run",
        mock_run
    )

    result = pipeline_runner.run_task(
        "Test Task",
        ["fake"]
    )

    assert result["status"] == "SUCCESS"
    assert result["task"] == "Test Task"


def test_run_task_failure(monkeypatch):
    def mock_run(*args, **kwargs):
        raise subprocess.CalledProcessError(
            returncode=1,
            cmd=["fake"],
            stderr="Simulated failure"
        )

    monkeypatch.setattr(
        pipeline_runner.subprocess,
        "run",
        mock_run
    )

    result = pipeline_runner.run_task(
        "Test Task",
        ["fake"]
    )

    assert result["status"] == "FAILED"
    assert "Simulated failure" in result["message"]


def test_complete_pipeline_success(monkeypatch, tmp_path):
    monkeypatch.setattr(
        pipeline_runner,
        "PROCESSED_DIR",
        tmp_path
    )

    def mock_run_task(task_name, command):
        return {
            "task": task_name,
            "status": "SUCCESS",
            "duration_seconds": 1.0,
            "message": "Task completed successfully."
        }

    monkeypatch.setattr(
        pipeline_runner,
        "run_task",
        mock_run_task
    )

    pipeline_runner.main()

    summary = pd.read_csv(
        tmp_path / "pipeline_execution_report.csv"
    )

    task_report = pd.read_csv(
        tmp_path / "pipeline_task_report.csv"
    )

    assert summary.iloc[0]["pipeline_status"] == "SUCCESS"
    assert summary.iloc[0]["successful_tasks"] == 3
    assert len(task_report) == 3


def test_pipeline_stops_after_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(
        pipeline_runner,
        "PROCESSED_DIR",
        tmp_path
    )

    called_tasks = []

    def mock_run_task(task_name, command):
        called_tasks.append(task_name)

        return {
            "task": task_name,
            "status": "FAILED",
            "duration_seconds": 0.5,
            "message": "Simulated failure"
        }

    monkeypatch.setattr(
        pipeline_runner,
        "run_task",
        mock_run_task
    )

    pipeline_runner.main()

    summary = pd.read_csv(
        tmp_path / "pipeline_execution_report.csv"
    )

    task_report = pd.read_csv(
        tmp_path / "pipeline_task_report.csv"
    )

    assert len(called_tasks) == 1
    assert summary.iloc[0]["pipeline_status"] == "FAILED"
    assert summary.iloc[0]["failed_tasks"] == 1
    assert len(task_report) == 1

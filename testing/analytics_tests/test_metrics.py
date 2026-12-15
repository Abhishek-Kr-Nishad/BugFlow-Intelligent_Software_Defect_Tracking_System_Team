
from datetime import datetime, timedelta

from analytics.metrics import calculate_defect_metrics
from analytics.reports import (
    generate_defect_report,
    generate_csv_report,
)


def test_generate_defect_report():
    metrics = {
        "total_defects": 3,
        "open_defects": 2,
        "resolved_defects": 1,
        "resolution_rate": 33.33,
        "severity_counts": {
            "high": 1,
            "medium": 1,
            "low": 1,
        },
    }

    report = generate_defect_report(metrics)

    assert "BUGFLOW ANALYTICS REPORT" in report
    assert "Total Defects" in report
    assert "high: 1" in report


def test_calculate_defect_metrics():
    defects = [
        {"status": "open", "severity": "high"},
        {"status": "resolved", "severity": "medium"},
        {"status": "open", "severity": "low"},
    ]

    metrics = calculate_defect_metrics(defects)

    assert metrics["total_defects"] == 3
    assert metrics["open_defects"] == 2
    assert metrics["resolved_defects"] == 1
    assert metrics["resolution_rate"] == 33.33


def test_status_severity_and_priority_counts():
    defects = [
        {"status": "open", "severity": "critical", "priority": "urgent"},
        {"status": "in_progress", "severity": "high", "priority": "high"},
        {"status": "resolved", "severity": "medium", "priority": "medium"},
        {"status": "closed", "severity": "low", "priority": "low"},
    ]

    metrics = calculate_defect_metrics(defects)

    assert metrics["total_defects"] == 4
    assert metrics["open_defects"] == 1
    assert metrics["in_progress_defects"] == 1
    assert metrics["resolved_defects"] == 1
    assert metrics["closed_defects"] == 1
    assert metrics["resolution_rate"] == 50.0

    assert metrics["severity_counts"]["critical"] == 1
    assert metrics["priority_counts"]["urgent"] == 1


def test_average_resolution_hours():
    created = datetime(2026, 12, 1, 10, 0)

    defects = [
        {
            "status": "resolved",
            "created_at": created,
            "resolved_at": created + timedelta(hours=4),
        },
        {
            "status": "closed",
            "created_at": created,
            "resolved_at": created + timedelta(hours=8),
        },
    ]

    metrics = calculate_defect_metrics(defects)

    assert metrics["average_resolution_hours"] == 6.0


def test_daily_trends():
    created = datetime(2026, 12, 1, 10, 0)
    resolved = datetime(2026, 12, 2, 12, 0)

    defects = [
        {
            "status": "resolved",
            "created_at": created,
            "resolved_at": resolved,
        },
        {
            "status": "open",
            "created_at": created,
        },
    ]

    metrics = calculate_defect_metrics(defects)

    assert len(metrics["daily_trends"]) == 2
    assert metrics["daily_trends"][0] == {
        "date": "2026-12-01",
        "reported": 2,
        "resolved": 0,
    }
    assert metrics["daily_trends"][1]["resolved"] == 1


def test_empty_defects():
    metrics = calculate_defect_metrics([])

    assert metrics["total_defects"] == 0
    assert metrics["open_defects"] == 0
    assert metrics["resolution_rate"] == 0
    assert metrics["average_resolution_hours"] is None
    assert metrics["daily_trends"] == []


def test_generate_csv_report():
    defects = [
        {
            "issue_id": "BUG-001",
            "title": "Login failure",
            "status": "resolved",
            "severity": "high",
            "priority": "urgent",
            "created_at": "2026-12-01",
            "updated_at": "2026-12-02",
        }
    ]

    csv_report = generate_csv_report(defects)

    assert "Issue ID" in csv_report
    assert "BUG-001" in csv_report
    assert "Login failure" in csv_report
    assert "resolved" in csv_report

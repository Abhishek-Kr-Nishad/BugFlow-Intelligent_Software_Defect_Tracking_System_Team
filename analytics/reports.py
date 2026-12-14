
import csv
import io


def generate_defect_report(metrics):
    """Generate a readable defect analytics report."""

    report = f"""
====================================
       BUGFLOW ANALYTICS REPORT
====================================

Total Defects      : {metrics.get("total_defects", 0)}
Open Defects       : {metrics.get("open_defects", 0)}
In Progress        : {metrics.get("in_progress_defects", 0)}
Resolved Defects   : {metrics.get("resolved_defects", 0)}
Closed Defects     : {metrics.get("closed_defects", 0)}
Resolution Rate    : {metrics.get("resolution_rate", 0)}%

------------------------------------
DEFECTS BY SEVERITY
------------------------------------
"""

    severity_counts = metrics.get("severity_counts", {})

    if severity_counts:
        for severity, count in severity_counts.items():
            report += f"{severity}: {count}\n"
    else:
        report += "No severity data available.\n"

    report += """
------------------------------------
DEFECTS BY PRIORITY
------------------------------------
"""

    priority_counts = metrics.get("priority_counts", {})

    if priority_counts:
        for priority, count in priority_counts.items():
            report += f"{priority}: {count}\n"
    else:
        report += "No priority data available.\n"

    average = metrics.get("average_resolution_hours")

    report += (
        f"\nAverage Resolution Hours: {average}\n"
        if average is not None
        else "\nAverage Resolution Hours: Not available\n"
    )

    report += "===================================="

    return report


def _value(item, key, default=""):
    """Read dictionary or ORM object fields."""
    if isinstance(item, dict):
        return item.get(key, default)

    return getattr(item, key, default)


def generate_csv_report(defects):
    """Generate a downloadable CSV report from defects."""

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Issue ID",
        "Title",
        "Status",
        "Severity",
        "Priority",
        "Created At",
        "Updated At",
        "Resolved At",
        "Assigned To",
    ])

    for defect in defects:
        resolution = _value(defect, "resolution")
        resolved_at = (
            _value(resolution, "resolved_at")
            if resolution is not None
            else None
        )

        resolved_at = (
            resolved_at or _value(defect, "resolved_at")
        )

        status = str(_value(defect, "status", "")).lower()

        if not resolved_at and status in ("resolved", "closed"):
            resolved_at = _value(defect, "updated_at")

        writer.writerow([
            _value(defect, "issue_id"),
            _value(defect, "title"),
            _value(defect, "status"),
            _value(defect, "severity"),
            _value(defect, "priority"),
            _value(defect, "created_at"),
            _value(defect, "updated_at"),
            resolved_at or "",
            _value(defect, "assigned_to"),
        ])

    return output.getvalue()

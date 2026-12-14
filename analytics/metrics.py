
from datetime import date, datetime
from collections import defaultdict


def _get_value(item, key, default=None):
    """Read a field from either a dictionary or an ORM object."""
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def _get_resolution_timestamp(defect):
    """Get the actual resolution timestamp when available."""
    resolution = _get_value(defect, "resolution")

    resolved_at = (
        _get_value(resolution, "resolved_at")
        if resolution is not None
        else None
    )

    resolved_at = (
        resolved_at
        or _get_value(defect, "resolved_at")
    )

    status = str(_get_value(defect, "status", "")).lower()

    if not resolved_at and status in ("resolved", "closed"):
        resolved_at = _get_value(defect, "updated_at")

    return resolved_at


def _to_date(value):
    """Convert datetime/date or ISO date strings into a date."""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).date()
        except ValueError:
            try:
                return date.fromisoformat(value)
            except ValueError:
                return None

    return None


def calculate_defect_metrics(defects):
    """
    Calculate comprehensive defect analytics.

    Supports dictionaries and SQLAlchemy Issue objects.

    Resolution rate:
        (resolved + closed) / total * 100

    Average resolution time uses actual resolution timestamps.
    For resolved/closed issues without a resolution record,
    updated_at is used as a fallback.
    """

    defects = list(defects)

    total_defects = len(defects)

    statuses = ("open", "in_progress", "resolved", "closed")
    severities = ("critical", "high", "medium", "low")
    priorities = ("urgent", "high", "medium", "low")

    status_counts = {status: 0 for status in statuses}
    severity_counts = {severity: 0 for severity in severities}
    priority_counts = {priority: 0 for priority in priorities}

    daily = defaultdict(
        lambda: {"reported": 0, "resolved": 0}
    )

    resolution_hours = []

    for defect in defects:
        status = str(
            _get_value(defect, "status", "")
        ).lower()

        if status in status_counts:
            status_counts[status] += 1

        severity = str(
            _get_value(defect, "severity", "unknown") or "unknown"
        ).lower()

        priority = str(
            _get_value(defect, "priority", "unknown") or "unknown"
        ).lower()

        severity_counts[severity] = (
            severity_counts.get(severity, 0) + 1
        )

        priority_counts[priority] = (
            priority_counts.get(priority, 0) + 1
        )

        created_at = _get_value(defect, "created_at")
        created_date = _to_date(created_at)

        if created_date:
            daily[created_date.isoformat()]["reported"] += 1

        resolved_at = _get_resolution_timestamp(defect)
        resolved_date = _to_date(resolved_at)

        if resolved_date and status in ("resolved", "closed"):
            daily[resolved_date.isoformat()]["resolved"] += 1

        if created_at and resolved_at:
            if isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(
                        created_at.replace("Z", "+00:00")
                    )
                except ValueError:
                    created_at = None

            if isinstance(resolved_at, str):
                try:
                    resolved_at = datetime.fromisoformat(
                        resolved_at.replace("Z", "+00:00")
                    )
                except ValueError:
                    resolved_at = None

            if (
                isinstance(created_at, datetime)
                and isinstance(resolved_at, datetime)
            ):
                try:
                    hours = (
                        resolved_at - created_at
                    ).total_seconds() / 3600

                    if hours >= 0:
                        resolution_hours.append(hours)
                except TypeError:
                    # Ignore timestamps with incompatible timezones.
                    pass

    resolved_defects = status_counts["resolved"]
    closed_defects = status_counts["closed"]

    resolution_rate = (
        (resolved_defects + closed_defects) / total_defects * 100
        if total_defects
        else 0
    )

    average_resolution_hours = (
        sum(resolution_hours) / len(resolution_hours)
        if resolution_hours
        else None
    )

    daily_trends = [
        {
            "date": day,
            "reported": daily[day]["reported"],
            "resolved": daily[day]["resolved"],
        }
        for day in sorted(daily)
    ]

    return {
        "total_defects": total_defects,
        "open_defects": status_counts["open"],
        "in_progress_defects": status_counts["in_progress"],
        "resolved_defects": resolved_defects,
        "closed_defects": closed_defects,
        "resolution_rate": round(resolution_rate, 2),
        "severity_counts": severity_counts,
        "priority_counts": priority_counts,
        "status_counts": status_counts,
        "average_resolution_hours": (
            round(average_resolution_hours, 2)
            if average_resolution_hours is not None
            else None
        ),
        "daily_trends": daily_trends,
    }


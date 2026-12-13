from dataclasses import dataclass
import json
import re
from typing import Iterable, Optional
import urllib.error
import urllib.request

from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.issue import Issue
from ..models.issue_resolution import IssueResolution

VALID_SEVERITIES = ("critical", "high", "medium", "low")
VALID_PRIORITIES = ("urgent", "high", "medium", "low")

_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "after",
    "before", "not", "are", "was", "were", "have", "has", "does", "cannot", "cant",
    "page", "user", "users", "issue", "bug", "error", "bugflow", "system",
}


@dataclass(frozen=True)
class TriageRule:
    """Weighted domain triage pattern matching defect symptoms to guidance."""

    category: str
    keywords: frozenset[str]
    severity: str
    priority: str
    root_cause: str
    solution: str


_TRIAGE_RULES: tuple[TriageRule, ...] = (
    TriageRule(
        category="critical_outage_security",
        keywords=frozenset({
            "crash", "outage", "down", "500", "corrupt", "data loss", "security",
            "vulnerability", "xss", "sql injection", "csrf", "bypass", "leak", "payment",
        }),
        severity="critical",
        priority="urgent",
        root_cause="Critical runtime failure, unhandled exception, or security boundary vulnerability in core execution path.",
        solution="Add immediate input/boundary guards, inspect server stack traces, write a regression test, and deploy a hotfix patch.",
    ),
    TriageRule(
        category="auth_rbac",
        keywords=frozenset({
            "login", "auth", "authentication", "jwt", "token", "password", "bcrypt",
            "401", "403", "rbac", "permission", "role", "session", "register", "signup",
        }),
        severity="high",
        priority="high",
        root_cause="Authentication token validation mismatch, credential verification failure, or missing role-based access check.",
        solution="Verify JWT signing settings, bcrypt hash checks, and backend RBAC dependencies (ensure_project_access / require_roles).",
    ),
    TriageRule(
        category="database_persistence",
        keywords=frozenset({
            "database", "postgres", "postgresql", "alembic", "migration", "sql",
            "constraint", "foreign key", "deadlock", "503", "timeout", "query", "null",
        }),
        severity="high",
        priority="high",
        root_cause="Database schema constraint mismatch, missing migration state, or unindexed/failing SQL query execution.",
        solution="Confirm `alembic upgrade head` is applied, inspect constraint/foreign-key definitions, and validate nullable payload handling.",
    ),
    TriageRule(
        category="performance_stability",
        keywords=frozenset({
            "slow", "latency", "lag", "freeze", "hang", "memory", "cpu", "infinite", "loop",
        }),
        severity="medium",
        priority="high",
        root_cause="Inefficient query pattern, unpaginated dataset retrieval, or blocking frontend render cycle.",
        solution="Profile request timing, add pagination or query filtering, and memoize expensive UI re-renders.",
    ),
    TriageRule(
        category="ui_layout",
        keywords=frozenset({
            "ui", "css", "layout", "alignment", "button", "responsive", "mobile",
            "chart", "overflow", "modal", "sidebar", "navbar", "typo", "font", "padding",
        }),
        severity="low",
        priority="medium",
        root_cause="CSS layout constraint conflict, missing responsive breakpoint rule, or component state formatting issue.",
        solution="Inspect container grid/flexbox widths across desktop and mobile viewports and align styles with shared design tokens.",
    ),
)


def _tokenize(text: str) -> set[str]:
    """Extract normalized alphanumeric tokens excluding common stopwords."""
    tokens = re.findall(r"[a-z0-9]{3,}", text.lower())
    return {tok for tok in tokens if tok not in _STOPWORDS}


def _find_historical_match(
    db: Session,
    issue: Issue,
    query_tokens: set[str],
) -> tuple[float, Optional[Issue], Optional[IssueResolution]]:
    """Find the closest resolved defect within the same project using Jaccard overlap."""
    if not query_tokens:
        return 0.0, None, None

    candidates: Iterable[tuple[Issue, IssueResolution]] = (
        db.query(Issue, IssueResolution)
        .join(IssueResolution, IssueResolution.issue_id == Issue.issue_id)
        .filter(
            Issue.project_id == issue.project_id,
            Issue.issue_id != issue.issue_id,
        )
        .order_by(IssueResolution.resolved_at.desc())
        .limit(50)
        .all()
    )

    best_score = 0.0
    best_pair: tuple[Optional[Issue], Optional[IssueResolution]] = (None, None)

    for past_issue, resolution in candidates:
        past_text = f"{past_issue.title} {past_issue.description or ''} {resolution.root_cause}"
        past_tokens = _tokenize(past_text)
        union = query_tokens | past_tokens
        if not union:
            continue
        score = len(query_tokens & past_tokens) / len(union)
        if score > best_score:
            best_score = score
            best_pair = (past_issue, resolution)

    if best_score < 0.15:
        return 0.0, None, None
    return best_score, best_pair[0], best_pair[1]


def _clamp_enum(value: Optional[str], allowed: tuple[str, ...], fallback: str) -> str:
    """Clamp LLM or computed enum values to allowed schema literals."""
    normalized = (value or "").strip().lower()
    return normalized if normalized in allowed else fallback


def _try_gemini_triage(
    issue: Issue,
    historical_context: Optional[str],
) -> Optional[dict]:
    """Optionally request structured triage suggestions from Gemini when configured."""
    if not settings.GEMINI_API_KEY:
        return None

    prompt = (
        "You are a software defect triage assistant. Respond ONLY with a raw JSON object having keys: "
        "predicted_severity (critical|high|medium|low), suggested_priority (urgent|high|medium|low), "
        "possible_root_cause (concise 1-2 sentences), suggested_solution (concise 1-2 sentences), "
        "confidence_score (number between 50 and 99).\n\n"
        f"Issue Type: {issue.issue_type or 'bug'}\n"
        f"Title: {issue.title}\n"
        f"Description: {issue.description or 'N/A'}\n"
    )
    if historical_context:
        prompt += f"\nSimilar Past Project Fix:\n{historical_context}\n"

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        score = float(parsed.get("confidence_score", 85.0))
        return {
            "predicted_severity": _clamp_enum(parsed.get("predicted_severity"), VALID_SEVERITIES, "medium"),
            "suggested_priority": _clamp_enum(parsed.get("suggested_priority"), VALID_PRIORITIES, "medium"),
            "possible_root_cause": str(parsed.get("possible_root_cause") or "").strip()[:2000] or None,
            "suggested_solution": str(parsed.get("suggested_solution") or "").strip()[:2000] or None,
            "confidence_score": round(max(10.0, min(99.0, score)), 2),
        }
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, TypeError):
        return None


def generate_triage_recommendation(db: Session, issue: Issue) -> dict:
    """Compute severity, priority, root-cause, and fix recommendations for an issue."""
    full_text = f"{issue.title} {issue.description or ''}".lower()
    query_tokens = _tokenize(full_text)

    similarity, matched_issue, matched_resolution = _find_historical_match(db, issue, query_tokens)
    historical_context = None
    if matched_issue is not None and matched_resolution is not None:
        historical_context = (
            f"Issue '{matched_issue.title}' -> Root Cause: {matched_resolution.root_cause}; "
            f"Solution: {matched_resolution.solution_description}"
        )

    gemini_result = _try_gemini_triage(issue, historical_context)
    if gemini_result is not None and gemini_result["possible_root_cause"] and gemini_result["suggested_solution"]:
        return gemini_result

    best_rule: Optional[TriageRule] = None
    best_hits = 0
    for rule in _TRIAGE_RULES:
        hits = sum(1 for kw in rule.keywords if kw in full_text)
        if hits > best_hits:
            best_hits = hits
            best_rule = rule

    if best_rule is not None:
        severity = best_rule.severity
        priority = best_rule.priority
        root_cause = best_rule.root_cause
        solution = best_rule.solution
    else:
        severity = "medium"
        priority = "medium"
        root_cause = (
            f"Unclassified {issue.issue_type or 'defect'} in module described as '{issue.title}'. "
            "Requires log inspection and reproduction verification."
        )
        solution = "Reproduce the reported behavior locally, inspect API/client logs, and add targeted unit coverage before closing."

    if issue.issue_type in ("feature_request", "enhancement") and best_hits == 0:
        severity = "low"
        priority = "low"

    if matched_issue is not None and matched_resolution is not None:
        root_cause = f"{root_cause} Similar resolved defect ('{matched_issue.title}'): {matched_resolution.root_cause}"
        solution = f"{solution} Historical fix reference: {matched_resolution.solution_description}"

    desc_len = len((issue.description or "").strip())
    confidence = 62.0
    if desc_len >= 40:
        confidence += 8.0
    if "steps" in full_text or "reproduce" in full_text or "traceback" in full_text:
        confidence += 6.0
    confidence += min(15.0, best_hits * 5.0)
    confidence += min(12.0, round(similarity * 25.0, 2))

    return {
        "predicted_severity": severity,
        "suggested_priority": priority,
        "possible_root_cause": root_cause,
        "suggested_solution": solution,
        "confidence_score": round(min(96.0, confidence), 2),
    }

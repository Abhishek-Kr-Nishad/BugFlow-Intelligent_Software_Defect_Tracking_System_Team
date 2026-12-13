import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.config import settings
from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.main import app


@pytest.fixture()
def client(monkeypatch):
    """Provide isolated TestClient running deterministic offline AI triage."""
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _register_and_login(test_client: TestClient, name: str, email: str, role: str):
    reg = test_client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123!", "role": role},
    )
    assert reg.status_code == 201, reg.text
    login = test_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert login.status_code == 200, login.text
    body = login.json()
    return body["access_token"], body["user"]


def test_ai_triage_generation_similarity_and_apply_flow(client):
    pm_token, _ = _register_and_login(client, "Abhishek PM", "pm@bugflow.com", "project_manager")
    outsider_token, _ = _register_and_login(client, "Outsider", "out@bugflow.com", "developer")

    project = client.post(
        "/api/v1/projects",
        json={"project_name": "AI Triage Project"},
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    project_id = project["project_id"]

    # Seed a past resolved JWT authentication issue in the project
    past_issue = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={
            "title": "JWT login token expires prematurely on refresh",
            "description": "Users encounter 401 unauthorized when refreshing JWT session token.",
            "severity": "high",
            "priority": "high",
        },
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    res_create = client.post(
        f"/api/v1/issues/{past_issue['issue_id']}/resolution",
        json={
            "root_cause": "ACCESS_TOKEN_EXPIRE_MINUTES defaulted to short clock skew window.",
            "solution_description": "Verify JWT secret key and refresh expiry buffer.",
        },
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert res_create.status_code == 201

    # Create a new similar authentication bug with default medium severity/priority
    new_issue = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={
            "title": "JWT login returns 401 after token refresh",
            "description": "Steps to reproduce: log in and wait for JWT token validation, returns 401.",
            "severity": "medium",
            "priority": "medium",
        },
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    issue_id = new_issue["issue_id"]

    # Unauthorized / non-member checks
    assert client.get(f"/api/v1/issues/{issue_id}/ai-recommendations").status_code == 401
    assert (
        client.post(
            f"/api/v1/issues/{issue_id}/ai-recommendations",
            headers={"Authorization": f"Bearer {outsider_token}"},
        ).status_code
        == 403
    )

    # Latest before generation returns 404
    assert (
        client.get(
            f"/api/v1/issues/{issue_id}/ai-recommendations/latest",
            headers={"Authorization": f"Bearer {pm_token}"},
        ).status_code
        == 404
    )

    # Generate AI triage recommendation
    gen_res = client.post(
        f"/api/v1/issues/{issue_id}/ai-recommendations",
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert gen_res.status_code == 201, gen_res.text
    rec = gen_res.json()
    assert rec["predicted_severity"] == "high"
    assert rec["suggested_priority"] == "high"
    assert rec["confidence_score"] >= 70.0
    assert "ACCESS_TOKEN_EXPIRE_MINUTES" in rec["possible_root_cause"]

    # Create a pure CSS alignment issue -> low/medium
    ui_issue = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={
            "title": "Sidebar button alignment overflow on mobile",
            "description": "CSS padding causes sidebar layout overflow on narrow mobile screens.",
        },
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    ui_rec = client.post(
        f"/api/v1/issues/{ui_issue['issue_id']}/ai-recommendations",
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    assert ui_rec["predicted_severity"] == "low"
    assert ui_rec["suggested_priority"] == "medium"

    # List & latest on first issue
    list_res = client.get(
        f"/api/v1/issues/{issue_id}/ai-recommendations",
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    latest_res = client.get(
        f"/api/v1/issues/{issue_id}/ai-recommendations/latest",
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert latest_res.status_code == 200
    assert latest_res.json()["recommendation_id"] == rec["recommendation_id"]

    # Apply suggestion updates issue and logs IssueHistory
    apply_res = client.post(
        f"/api/v1/issues/{issue_id}/ai-recommendations/{rec['recommendation_id']}/apply",
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert apply_res.status_code == 200, apply_res.text
    updated_issue = apply_res.json()
    assert updated_issue["severity"] == "high"
    assert updated_issue["priority"] == "high"

    hist_res = client.get(
        f"/api/v1/issues/{issue_id}/history",
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    changed_fields = {h["field_changed"]: (h["old_value"], h["new_value"]) for h in hist_res.json()}
    assert changed_fields["severity"] == ("medium", "high")
    assert changed_fields["priority"] == ("medium", "high")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.main import app


@pytest.fixture()
def client_and_db():
    """Provide a TestClient backed by an isolated in-memory SQLite database."""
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
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _register_and_login(
    client: TestClient,
    name: str,
    email: str,
    password: str = "StrongPass123!",
    role: str = "developer",
):
    reg_res = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    assert reg_res.status_code == 201, reg_res.text
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    body = login_res.json()
    return body["access_token"], body["user"]


def test_app_docs_and_health_db_without_env(client_and_db):
    client, _ = client_and_db

    docs_res = client.get("/docs")
    assert docs_res.status_code == 200

    openapi_res = client.get("/openapi.json")
    assert openapi_res.status_code == 200
    paths = openapi_res.json()["paths"]
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/projects" in paths
    assert "/api/v1/projects/{project_id}/issues" in paths

    # Without a live PostgreSQL URL configured in backend/.env, /health/db reports 503 cleanly
    db_health = client.get("/health/db")
    assert db_health.status_code in (200, 503)


def test_register_login_and_me_flow(client_and_db):
    client, _ = client_and_db

    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Abhishek Lead",
            "email": "Abhishek@BugFlow.com",
            "password": "Password123!",
            "role": "admin",
        },
    )
    assert reg_res.status_code == 201
    user_data = reg_res.json()
    assert user_data["email"] == "abhishek@bugflow.com"
    assert user_data["role"] == "admin"
    assert "password_hash" not in user_data

    # Duplicate email rejected
    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Duplicate",
            "email": "abhishek@bugflow.com",
            "password": "Password123!",
            "role": "developer",
        },
    )
    assert dup_res.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "abhishek@bugflow.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login returns JWT token
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "abhishek@bugflow.com", "password": "Password123!"},
    )
    assert login_res.status_code == 200
    token_data = login_res.json()
    assert token_data["token_type"] == "bearer"
    token = token_data["access_token"]

    # Protected /me endpoint rejects unauthenticated and accepts valid token
    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        ).status_code
        == 401
    )

    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "abhishek@bugflow.com"


def test_rbac_projects_and_membership(client_and_db):
    client, _ = client_and_db

    pm_token, _ = _register_and_login(
        client, "Neela PM", "neela@bugflow.com", role="project_manager"
    )
    dev_token, dev_user = _register_and_login(
        client, "Dev One", "dev1@bugflow.com", role="developer"
    )
    outsider_token, _ = _register_and_login(
        client, "Outsider", "outsider@bugflow.com", role="developer"
    )

    # Developer cannot create projects or list all users
    assert (
        client.post(
            "/api/v1/projects",
            json={"project_name": "Unauthorized Project"},
            headers={"Authorization": f"Bearer {dev_token}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/auth/users",
            headers={"Authorization": f"Bearer {dev_token}"},
        ).status_code
        == 403
    )

    # Project manager creates project
    proj_res = client.post(
        "/api/v1/projects",
        json={"project_name": "BugFlow Core", "description": "Main tracker"},
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["project_id"]

    # Add developer as project member
    add_res = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": dev_user["user_id"], "role": "developer"},
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert add_res.status_code == 201

    # Duplicate member returns 409
    assert (
        client.post(
            f"/api/v1/projects/{project_id}/members",
            json={"user_id": dev_user["user_id"], "role": "developer"},
            headers={"Authorization": f"Bearer {pm_token}"},
        ).status_code
        == 409
    )

    # Developer sees project; outsider gets 403
    dev_projects = client.get(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert dev_projects.status_code == 200
    assert len(dev_projects.json()) == 1

    assert (
        client.get(
            f"/api/v1/projects/{project_id}",
            headers={"Authorization": f"Bearer {outsider_token}"},
        ).status_code
        == 403
    )


def test_issues_lifecycle_history_comments_and_summary(client_and_db):
    client, _ = client_and_db

    pm_token, _ = _register_and_login(
        client, "Abhishek PM", "pm@bugflow.com", role="project_manager"
    )
    dev_token, dev_user = _register_and_login(
        client, "Ritika Dev", "dev@bugflow.com", role="developer"
    )
    tester_token, _ = _register_and_login(
        client, "Nandana QA", "qa@bugflow.com", role="tester"
    )
    outsider_token, outsider_user = _register_and_login(
        client, "External User", "ext@bugflow.com", role="developer"
    )

    proj = client.post(
        "/api/v1/projects",
        json={"project_name": "BugFlow Web"},
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    project_id = proj["project_id"]

    # Enroll developer and tester
    for uid, role in [(dev_user["user_id"], "developer")]:
        client.post(
            f"/api/v1/projects/{project_id}/members",
            json={"user_id": uid, "role": role},
            headers={"Authorization": f"Bearer {pm_token}"},
        )
    # Also fetch tester user_id via /auth/users
    users_list = client.get(
        "/api/v1/auth/users",
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    tester_id = next(u["user_id"] for u in users_list if u["email"] == "qa@bugflow.com")
    client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": tester_id, "role": "tester"},
        headers={"Authorization": f"Bearer {pm_token}"},
    )

    # Tester reports a bug
    issue_res = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={
            "title": "Login fails on blank password",
            "description": "Submitting form hangs",
            "issue_type": "bug",
            "severity": "critical",
            "priority": "urgent",
        },
        headers={"Authorization": f"Bearer {tester_token}"},
    )
    assert issue_res.status_code == 201
    issue_id = issue_res.json()["issue_id"]

    # Developer cannot assign issue (requires PM/admin)
    assert (
        client.patch(
            f"/api/v1/issues/{issue_id}",
            json={"assigned_to": dev_user["user_id"]},
            headers={"Authorization": f"Bearer {dev_token}"},
        ).status_code
        == 403
    )

    # PM cannot assign to non-member outsider
    assert (
        client.patch(
            f"/api/v1/issues/{issue_id}",
            json={"assigned_to": outsider_user["user_id"]},
            headers={"Authorization": f"Bearer {pm_token}"},
        ).status_code
        == 400
    )

    # PM assigns issue to developer
    assign_res = client.patch(
        f"/api/v1/issues/{issue_id}",
        json={"assigned_to": dev_user["user_id"], "status": "in_progress"},
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["status"] == "in_progress"

    # Developer resolves issue
    resolve_res = client.patch(
        f"/api/v1/issues/{issue_id}",
        json={"status": "resolved"},
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "resolved"

    # Verify audit history captured creation + assignment + status transitions
    history_res = client.get(
        f"/api/v1/issues/{issue_id}/history",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert history_res.status_code == 200
    history = history_res.json()
    assert len(history) >= 4
    fields = [h["field_changed"] for h in history]
    assert "assigned_to" in fields
    assert "status" in fields

    # Collaboration comments work for members and fail for outsider
    comment_res = client.post(
        f"/api/v1/issues/{issue_id}/comments",
        json={"comment_text": "Verified fix locally."},
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert comment_res.status_code == 201
    assert comment_res.json()["author_name"] == "Ritika Dev"

    assert (
        client.get(
            f"/api/v1/issues/{issue_id}/comments",
            headers={"Authorization": f"Bearer {outsider_token}"},
        ).status_code
        == 403
    )

    # Filter & summary endpoints
    filtered = client.get(
        f"/api/v1/projects/{project_id}/issues",
        params={"status": "resolved", "search": "Login"},
        headers={"Authorization": f"Bearer {tester_token}"},
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    summary = client.get(
        f"/api/v1/projects/{project_id}/issues/summary",
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["total_issues"] == 1
    assert s_data["resolved_issues"] == 1
    assert s_data["by_severity"]["critical"] == 1
    assert s_data["by_priority"]["urgent"] == 1

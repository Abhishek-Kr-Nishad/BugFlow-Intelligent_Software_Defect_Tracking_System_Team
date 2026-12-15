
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
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_sqlite_fk(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, TestingSessionLocal

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register_login(client, name, email, role="developer"):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "email": email,
            "password": "StrongPass123!",
            "role": role,
        },
    )
    assert response.status_code == 201, response.text

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123!"},
    )
    assert login.status_code == 200, login.text

    return login.json()["access_token"], login.json()["user"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def create_project(client, manager_token):
    response = client.post(
        "/api/v1/projects",
        json={"project_name": "M4 Analytics Test Project"},
        headers=auth(manager_token),
    )
    assert response.status_code == 201, response.text
    return response.json()["project_id"]


def add_member(client, project_id, manager_token, user_id, role="developer"):
    response = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": user_id, "role": role},
        headers=auth(manager_token),
    )
    assert response.status_code == 201, response.text


def create_issue(client, project_id, token):
    response = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={
            "title": "Test analytics issue",
            "description": "Issue created for M4 tests",
            "issue_type": "bug",
            "severity": "high",
            "priority": "urgent",
        },
        headers=auth(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["issue_id"]


def test_sprint_crud_and_date_validation(client_and_db):
    client, _ = client_and_db

    manager_token, _ = register_login(
        client, "M4 Manager", "m4manager@example.com", "project_manager"
    )
    project_id = create_project(client, manager_token)

    sprint_payload = {
        "sprint_name": "Sprint One",
        "goal": "Complete analytics",
        "start_date": "2026-12-01",
        "end_date": "2026-12-14",
        "status": "planned",
    }

    created = client.post(
        f"/api/v1/projects/{project_id}/sprints",
        json=sprint_payload,
        headers=auth(manager_token),
    )
    assert created.status_code == 201, created.text

    sprint = created.json()
    sprint_id = sprint["sprint_id"]
    assert sprint["sprint_name"] == "Sprint One"

    listed = client.get(
        f"/api/v1/projects/{project_id}/sprints",
        headers=auth(manager_token),
    )
    assert listed.status_code == 200
    assert any(item["sprint_id"] == sprint_id for item in listed.json())

    fetched = client.get(
        f"/api/v1/projects/{project_id}/sprints/{sprint_id}",
        headers=auth(manager_token),
    )
    assert fetched.status_code == 200

    updated = client.patch(
        f"/api/v1/projects/{project_id}/sprints/{sprint_id}",
        json={"sprint_name": "Updated Sprint"},
        headers=auth(manager_token),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["sprint_name"] == "Updated Sprint"

    invalid = client.post(
        f"/api/v1/projects/{project_id}/sprints",
        json={
            **sprint_payload,
            "sprint_name": "Invalid Sprint",
            "start_date": "2026-12-20",
            "end_date": "2026-12-10",
        },
        headers=auth(manager_token),
    )
    assert invalid.status_code == 422

    deleted = client.delete(
        f"/api/v1/projects/{project_id}/sprints/{sprint_id}",
        headers=auth(manager_token),
    )
    assert deleted.status_code == 200


def test_sprint_manager_permissions(client_and_db):
    client, _ = client_and_db

    manager_token, _ = register_login(
        client, "Sprint Manager", "sprintmanager@example.com",
        "project_manager",
    )
    developer_token, developer = register_login(
        client, "Sprint Developer", "sprintdeveloper@example.com"
    )

    project_id = create_project(client, manager_token)
    add_member(
        client, project_id, manager_token, developer["user_id"], "developer"
    )

    payload = {
        "sprint_name": "Developer Sprint",
        "start_date": "2026-12-01",
        "end_date": "2026-12-14",
        "status": "planned",
    }

    response = client.post(
        f"/api/v1/projects/{project_id}/sprints",
        json=payload,
        headers=auth(developer_token),
    )
    assert response.status_code == 403

    # Project members can list sprints.
    listed = client.get(
        f"/api/v1/projects/{project_id}/sprints",
        headers=auth(developer_token),
    )
    assert listed.status_code == 200


def test_resolution_workflow_duplicate_and_verification_rbac(client_and_db):
    client, _ = client_and_db

    manager_token, _ = register_login(
        client, "Resolution Manager", "resolutionmanager@example.com",
        "project_manager",
    )
    developer_token, developer = register_login(
        client, "Resolution Developer", "resolutiondeveloper@example.com"
    )

    project_id = create_project(client, manager_token)
    add_member(
        client, project_id, manager_token, developer["user_id"], "developer"
    )

    issue_id = create_issue(client, project_id, developer_token)

    payload = {
        "root_cause": "Incorrect input validation",
        "debugging_steps": "Reviewed validation and reproduced the defect",
        "solution_description": "Corrected the input validation logic",
    }

    created = client.post(
        f"/api/v1/issues/{issue_id}/resolution",
        json=payload,
        headers=auth(developer_token),
    )
    assert created.status_code == 201, created.text

    # Resolution creation changes the issue status.
    assert created.json()["issue_id"] == issue_id

    duplicate = client.post(
        f"/api/v1/issues/{issue_id}/resolution",
        json=payload,
        headers=auth(developer_token),
    )
    assert duplicate.status_code == 409

    fetched = client.get(
        f"/api/v1/issues/{issue_id}/resolution",
        headers=auth(developer_token),
    )
    assert fetched.status_code == 200

    # A developer cannot verify a resolution.
    denied = client.patch(
        f"/api/v1/issues/{issue_id}/resolution",
        json={"is_verified": True},
        headers=auth(developer_token),
    )
    assert denied.status_code == 403

    # A project manager can verify it.
    verified = client.patch(
        f"/api/v1/issues/{issue_id}/resolution",
        json={"is_verified": True},
        headers=auth(manager_token),
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["is_verified"] is True


def test_analytics_and_csv_export(client_and_db):
    client, _ = client_and_db

    manager_token, _ = register_login(
        client, "Analytics Manager", "analyticsmanager@example.com",
        "project_manager",
    )
    project_id = create_project(client, manager_token)

    issue_id = create_issue(client, project_id, manager_token)

    analytics = client.get(
        f"/api/v1/projects/{project_id}/analytics",
        headers=auth(manager_token),
    )
    assert analytics.status_code == 200, analytics.text

    data = analytics.json()
    assert data["total_issues"] == 1
    assert data["severity_counts"]["high"] == 1
    assert data["priority_counts"]["urgent"] == 1
    assert "resolution_rate" in data
    assert "average_resolution_hours" in data
    assert "daily_trends" in data
    assert "sprint_breakdown" in data
    assert "release_breakdown" in data

    exported = client.get(
        f"/api/v1/projects/{project_id}/analytics/export.csv",
        headers=auth(manager_token),
    )
    assert exported.status_code == 200, exported.text
    assert "text/csv" in exported.headers.get("content-type", "")
    assert "attachment;" in exported.headers.get(
        "content-disposition", ""
    )
    assert "Test analytics issue" in exported.text
    assert str(issue_id) in exported.text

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


def register_and_login(client, name, email, role="project_manager"):
    password = "StrongPass123!"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "role": role,
        },
    )
    assert response.status_code == 201, response.text

    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200, response.text

    return response.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def create_project(client, token, name):
    response = client.post(
        "/api/v1/projects",
        json={"project_name": name},
        headers=auth(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["project_id"]


def create_sprint(client, token, project_id, name="Sprint One"):
    response = client.post(
        f"/api/v1/projects/{project_id}/sprints",
        json={
            "sprint_name": name,
            "goal": "Complete project tasks",
            "start_date": "2026-12-01",
            "end_date": "2026-12-20",
            "status": "active",
        },
        headers=auth(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["sprint_id"]


def create_release(client, token, project_id, version="1.0.0"):
    response = client.post(
        f"/api/v1/projects/{project_id}/releases",
        json={
            "version_number": version,
            "release_name": "Initial Release",
            "description": "Demo release",
            "release_date": "2026-12-30",
            "status": "planned",
        },
        headers=auth(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["release_id"]


def create_issue(
    client,
    token,
    project_id,
    title,
    sprint_id=None,
    release_id=None,
):
    payload = {
        "title": title,
        "description": "Test issue",
        "issue_type": "bug",
        "severity": "medium",
        "priority": "high",
    }

    if sprint_id is not None:
        payload["sprint_id"] = sprint_id

    if release_id is not None:
        payload["release_id"] = release_id

    response = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json=payload,
        headers=auth(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_release_crud_and_duplicate_version(client_and_db):
    client, _ = client_and_db

    token = register_and_login(
        client, "Release Manager", "release_pm@test.com"
    )
    project_id = create_project(client, token, "Release Test Project")

    release_id = create_release(client, token, project_id)

    # List releases
    response = client.get(
        f"/api/v1/projects/{project_id}/releases",
        headers=auth(token),
    )
    assert response.status_code == 200
    assert len(response.json()) == 1

    # Retrieve release
    response = client.get(
        f"/api/v1/projects/{project_id}/releases/{release_id}",
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["version_number"] == "1.0.0"

    # Duplicate version must be rejected
    response = client.post(
        f"/api/v1/projects/{project_id}/releases",
        json={"version_number": "1.0.0"},
        headers=auth(token),
    )
    assert response.status_code == 409

    # Update release
    response = client.patch(
        f"/api/v1/projects/{project_id}/releases/{release_id}",
        json={
            "release_name": "Updated Release",
            "status": "in_progress",
        },
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["release_name"] == "Updated Release"
    assert response.json()["status"] == "in_progress"

    # Delete release
    response = client.delete(
        f"/api/v1/projects/{project_id}/releases/{release_id}",
        headers=auth(token),
    )
    assert response.status_code == 204


def test_issue_sprint_release_linking_and_filters(client_and_db):
    client, _ = client_and_db

    token = register_and_login(
        client, "Linking Manager", "link_pm@test.com"
    )
    project_id = create_project(client, token, "Linking Test Project")

    sprint_id = create_sprint(client, token, project_id)
    release_id = create_release(client, token, project_id)

    issue = create_issue(
        client,
        token,
        project_id,
        "Linked issue",
        sprint_id,
        release_id,
    )

    assert issue["sprint_id"] == sprint_id
    assert issue["release_id"] == release_id

    # Filter issues by sprint
    response = client.get(
        f"/api/v1/projects/{project_id}/issues",
        params={"sprint_id": sprint_id},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert len(response.json()) == 1

    # Filter issues by release
    response = client.get(
        f"/api/v1/projects/{project_id}/issues",
        params={"release_id": release_id},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert len(response.json()) == 1

    # Update sprint and release links
    response = client.patch(
        f"/api/v1/issues/{issue['issue_id']}",
        json={"sprint_id": None, "release_id": None},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["sprint_id"] is None
    assert response.json()["release_id"] is None


def test_reject_sprint_and_release_from_another_project(client_and_db):
    client, _ = client_and_db

    token = register_and_login(
        client, "Ownership Manager", "ownership_pm@test.com"
    )

    project_one = create_project(client, token, "Project One")
    project_two = create_project(client, token, "Project Two")

    sprint_two = create_sprint(
        client, token, project_two, "Other Project Sprint"
    )
    release_two = create_release(
        client, token, project_two, "2.0.0"
    )

    # Sprint from another project must be rejected
    response = client.post(
        f"/api/v1/projects/{project_one}/issues",
        json={
            "title": "Invalid Sprint Link",
            "sprint_id": sprint_two,
        },
        headers=auth(token),
    )
    assert response.status_code == 400

    # Release from another project must be rejected
    response = client.post(
        f"/api/v1/projects/{project_one}/issues",
        json={
            "title": "Invalid Release Link",
            "release_id": release_two,
        },
        headers=auth(token),
    )
    assert response.status_code == 400


def test_sprint_summary_counts_and_completion(client_and_db):
    client, _ = client_and_db

    token = register_and_login(
        client, "Summary Manager", "summary_pm@test.com"
    )
    project_id = create_project(client, token, "Summary Test Project")

    sprint_id = create_sprint(client, token, project_id)

    create_issue(
        client, token, project_id, "Resolved issue", sprint_id
    )
    second_issue = create_issue(
        client, token, project_id, "Open issue", sprint_id
    )

    # Resolve the first issue
    first_issue_response = client.get(
        f"/api/v1/projects/{project_id}/issues",
        params={"sprint_id": sprint_id},
        headers=auth(token),
    )
    assert first_issue_response.status_code == 200

    first_issue_id = next(
        item["issue_id"]
        for item in first_issue_response.json()
        if item["title"] == "Resolved issue"
    )

    response = client.patch(
        f"/api/v1/issues/{first_issue_id}",
        json={"status": "resolved"},
        headers=auth(token),
    )
    assert response.status_code == 200, response.text

    # Check summary
    response = client.get(
        f"/api/v1/projects/{project_id}/sprints/{sprint_id}/summary",
        headers=auth(token),
    )

    assert response.status_code == 200, response.text

    summary = response.json()
    assert summary["sprint_id"] == sprint_id
    assert summary["total_issues"] == 2
    assert summary["resolved_issues"] == 1
    assert summary["open_issues"] == 1
    assert summary["completion_percentage"] == 50.0

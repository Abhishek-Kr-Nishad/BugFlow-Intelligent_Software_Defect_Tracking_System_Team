import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.main import app


@pytest.fixture()
def client():
    """Provide an isolated TestClient backed by an in-memory SQLite database."""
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


def _register_and_login(client: TestClient, name: str, email: str, role: str):
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123!", "role": role},
    )
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert login.status_code == 200, login.text
    body = login.json()
    return body["access_token"], body["user"]


def test_notifications_auto_created_on_assignment_and_read_flow(client):
    pm_token, _ = _register_and_login(client, "Abhishek PM", "pm@bugflow.com", "project_manager")
    dev_token, dev_user = _register_and_login(client, "Ritika Dev", "dev@bugflow.com", "developer")

    project = client.post(
        "/api/v1/projects",
        json={"project_name": "BugFlow Notifications"},
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    project_id = project["project_id"]

    client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": dev_user["user_id"], "role": "developer"},
        headers={"Authorization": f"Bearer {pm_token}"},
    )

    # Unauthenticated check
    assert client.get("/api/v1/notifications").status_code == 401

    # 1. Create issue directly assigned to developer -> auto-creates 1st notification
    issue1 = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={
            "title": "Fix login validation",
            "severity": "high",
            "priority": "high",
            "assigned_to": dev_user["user_id"],
        },
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert issue1.status_code == 201

    # 2. Create unassigned issue, then assign via PATCH -> auto-creates 2nd notification
    issue2 = client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={"title": "Add sprint filter"},
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    patch_res = client.patch(
        f"/api/v1/issues/{issue2['issue_id']}",
        json={"assigned_to": dev_user["user_id"]},
        headers={"Authorization": f"Bearer {pm_token}"},
    )
    assert patch_res.status_code == 200

    # Developer checks unread count and notifications
    count_res = client.get(
        "/api/v1/notifications/unread-count",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert count_res.status_code == 200
    assert count_res.json()["unread_count"] == 2

    list_res = client.get(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert list_res.status_code == 200
    notes = list_res.json()
    assert len(notes) == 2
    assert all(n["notification_type"] == "issue_assigned" for n in notes)

    # Another user (PM) cannot read/mark developer's notification
    first_id = notes[0]["notification_id"]
    assert (
        client.patch(
            f"/api/v1/notifications/{first_id}/read",
            headers={"Authorization": f"Bearer {pm_token}"},
        ).status_code
        == 404
    )

    # Developer marks one notification read
    read_one = client.patch(
        f"/api/v1/notifications/{first_id}/read",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert read_one.status_code == 200
    assert read_one.json()["is_read"] is True

    unread_list = client.get(
        "/api/v1/notifications",
        params={"unread_only": True},
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert len(unread_list.json()) == 1

    # Mark all remaining notifications read
    read_all = client.patch(
        "/api/v1/notifications/read-all",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert read_all.status_code == 200

    final_count = client.get(
        "/api/v1/notifications/unread-count",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert final_count.json()["unread_count"] == 0

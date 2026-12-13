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
def client(tmp_path, monkeypatch):
    """Provide isolated TestClient with temp SQLite DB and temp UPLOAD_DIR."""
    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(upload_dir))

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
        yield test_client, upload_dir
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


def test_attachment_upload_download_validation_and_rbac_delete(client, monkeypatch):
    test_client, _ = client
    pm_token, _ = _register_and_login(test_client, "Abhishek PM", "pm@bugflow.com", "project_manager")
    dev_token, dev_user = _register_and_login(test_client, "Ritika Dev", "dev@bugflow.com", "developer")
    tester_token, tester_user = _register_and_login(test_client, "Nandana QA", "qa@bugflow.com", "tester")
    outsider_token, _ = _register_and_login(test_client, "Outsider", "out@bugflow.com", "developer")

    project = test_client.post(
        "/api/v1/projects",
        json={"project_name": "Attachment Project"},
        headers={"Authorization": f"Bearer {pm_token}"},
    ).json()
    project_id = project["project_id"]

    for user_id, role in [(dev_user["user_id"], "developer"), (tester_user["user_id"], "tester")]:
        test_client.post(
            f"/api/v1/projects/{project_id}/members",
            json={"user_id": user_id, "role": role},
            headers={"Authorization": f"Bearer {pm_token}"},
        )

    issue = test_client.post(
        f"/api/v1/projects/{project_id}/issues",
        json={"title": "Crash log upload test"},
        headers={"Authorization": f"Bearer {tester_token}"},
    ).json()
    issue_id = issue["issue_id"]

    # Non-member cannot upload or list
    assert (
        test_client.get(
            f"/api/v1/issues/{issue_id}/attachments",
            headers={"Authorization": f"Bearer {outsider_token}"},
        ).status_code
        == 403
    )

    # Disallowed extension rejected
    bad_ext = test_client.post(
        f"/api/v1/issues/{issue_id}/attachments",
        files={"file": ("payload.exe", b"MZ", "application/octet-stream")},
        headers={"Authorization": f"Bearer {tester_token}"},
    )
    assert bad_ext.status_code == 400

    # Empty upload rejected
    empty_res = test_client.post(
        f"/api/v1/issues/{issue_id}/attachments",
        files={"file": ("empty.txt", b"", "text/plain")},
        headers={"Authorization": f"Bearer {tester_token}"},
    )
    assert empty_res.status_code == 400

    # Oversized upload rejected
    monkeypatch.setattr(settings, "MAX_ATTACHMENT_BYTES", 10)
    big_res = test_client.post(
        f"/api/v1/issues/{issue_id}/attachments",
        files={"file": ("big.txt", b"0123456789ABCDEF", "text/plain")},
        headers={"Authorization": f"Bearer {tester_token}"},
    )
    assert big_res.status_code == 413
    monkeypatch.setattr(settings, "MAX_ATTACHMENT_BYTES", 5 * 1024 * 1024)

    # Valid upload with path traversal characters in filename is sanitized cleanly
    up_res = test_client.post(
        f"/api/v1/issues/{issue_id}/attachments",
        files={"file": ("../../logs/crash_trace.log", b"Traceback error line 42", "text/plain")},
        headers={"Authorization": f"Bearer {tester_token}"},
    )
    assert up_res.status_code == 201, up_res.text
    uploaded = up_res.json()
    assert uploaded["file_name"] == "crash_trace.log"
    assert uploaded["uploader_name"] == "Nandana QA"
    assert "file_path" not in uploaded

    # List & Download
    list_res = test_client.get(
        f"/api/v1/issues/{issue_id}/attachments",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    attachment_id = uploaded["attachment_id"]
    dl_res = test_client.get(
        f"/api/v1/issues/{issue_id}/attachments/{attachment_id}/download",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert dl_res.status_code == 200
    assert dl_res.content == b"Traceback error line 42"

    # Another regular developer cannot delete tester's attachment
    deny_del = test_client.delete(
        f"/api/v1/issues/{issue_id}/attachments/{attachment_id}",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert deny_del.status_code == 403

    # Uploader (or PM/Admin) can delete
    ok_del = test_client.delete(
        f"/api/v1/issues/{issue_id}/attachments/{attachment_id}",
        headers={"Authorization": f"Bearer {tester_token}"},
    )
    assert ok_del.status_code == 200
    assert (
        test_client.get(
            f"/api/v1/issues/{issue_id}/attachments/{attachment_id}/download",
            headers={"Authorization": f"Bearer {pm_token}"},
        ).status_code
        == 404
    )

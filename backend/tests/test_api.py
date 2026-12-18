import pytest
from fastapi.testclient import TestClient
import app.database as database
from app import main as main_module
app = main_module.app
from app.core.security import hash_password, create_access_token


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")
    class OfflineKnowledge:
        chunks = [{"text": "Acme support FAQ", "source": "company_faq.md"}]
        index = None

        def search(self, query, k=4):
            if "Qxzvblorp" in query:
                return []
            return [{"text": "Unused items can be returned within 30 days.", "source": "company_faq.md", "confidence": 0.8}]
    monkeypatch.setattr(main_module, "KnowledgeBase", OfflineKnowledge)
    with TestClient(app) as test_client:
        yield test_client


def register(client, email="customer@example.com"):
    response = client.post("/api/auth/register", json={"full_name": "Taylor Customer", "email": email, "password": "safe-test-password-123"})
    assert response.status_code == 201
    return response.json()


def auth(data):
    return {"Authorization": f"Bearer {data['access_token']}"}


def test_registration_and_duplicate_email(client):
    first = register(client)
    assert first["user"]["role"] == "customer"
    assert client.post("/api/auth/register", json={"full_name": "Taylor Customer", "email": "CUSTOMER@example.com", "password": "safe-test-password-123"}).status_code == 409


def test_ticket_owner_and_customer_cannot_change_status(client):
    customer = register(client)
    headers = auth(customer)
    created = client.post("/api/tickets", headers=headers, json={"subject": "Damaged bottle", "description": "The item arrived broken"})
    assert created.status_code == 201
    ticket = created.json()
    assert ticket["ticket_key"].startswith("ACM-")
    assert ticket["priority"] == "high"
    assert client.get("/api/tickets/" + ticket["ticket_key"], headers=headers).status_code == 200
    assert client.patch("/api/tickets/" + ticket["ticket_key"] + "/status", headers=headers, json={"status": "resolved"}).status_code == 403
    other = register(client, "other@example.com")
    assert client.get("/api/tickets/" + ticket["ticket_key"], headers=auth(other)).status_code == 404


def test_login_and_invalid_token(client):
    register(client)
    response = client.post("/api/auth/login", json={"email": "customer@example.com", "password": "safe-test-password-123"})
    assert response.status_code == 200
    assert client.get("/api/tickets", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_low_confidence_chat_opens_ticket_and_persists_history(client):
    customer = register(client)
    headers = auth(customer)
    response = client.post("/api/chat", headers=headers, json={"message": "Qxzvblorp zopzop"})
    assert response.status_code == 200
    data = response.json()
    assert data["escalated"] is True
    assert data["ticket"]["ticket_key"].startswith("ACM-")
    detail = client.get(f"/api/conversations/{data['conversation_id']}", headers=headers).json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
    assert "references" in data
    assert detail["messages"][1]["references"] == data["references"]


def test_validation_and_health(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.post("/api/auth/register", json={"full_name": "A", "email": "bad", "password": "x"}).status_code == 422


def test_admin_dashboard_requires_admin_role(client):
    customer = register(client)
    assert client.get("/api/admin/dashboard", headers=auth(customer)).status_code == 403
    ticket = client.post("/api/tickets", headers=auth(customer), json={"subject": "Damaged item", "description": "Package arrived damaged"}).json()
    with database.connect() as db:
        cursor = db.execute("INSERT INTO users(email,full_name,password_hash,role) VALUES(?,?,?,'admin')",
                            ("admin@example.com", "Acme Admin", hash_password("admin-test-password-123")))
        admin_id = cursor.lastrowid
    token = create_access_token(admin_id, "admin")
    response = client.get("/api/admin/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert "common_complaints" in response.json()
    assert "ticket_priorities" in response.json()
    assert "customer_activity" in response.json()
    assert response.json()["total_tickets"] == 1
    updated = client.patch(f"/api/tickets/{ticket['ticket_key']}/status", headers={"Authorization": f"Bearer {token}"}, json={"status": "resolved"})
    assert updated.status_code == 200 and updated.json()["status"] == "resolved"

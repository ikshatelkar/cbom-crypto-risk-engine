from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_cyber_ai_status():
    r = client.get("/cyber-ai/status")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data["configured"], bool)


def test_cyber_ai_chat_requires_messages():
    r = client.post("/cyber-ai/chat", json={})
    assert r.status_code == 422

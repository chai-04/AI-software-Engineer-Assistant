import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.connection import Base, engine

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    # We could drop tables, but SQLite is local

def test_conversations_api():
    # 1. Create a conversation
    response = client.post("/api/conversations")
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["title"] == "New Conversation"
    conv_id = data["id"]

    # 2. Get active list
    response = client.get("/api/conversations")
    assert response.status_code == 200
    convs = response.json()
    assert len(convs) > 0
    assert any(c["id"] == conv_id for c in convs)

    # 3. Clean delete
    response = client.delete(f"/api/conversations/{conv_id}")
    assert response.status_code == 200

def test_settings_api():
    response = client.get("/api/settings")
    assert response.status_code == 200
    data = response.json()
    assert "simulation_mode" in data
    
    # Update settings
    response = client.post("/api/settings", json={
        "simulation_mode": True,
        "openai_key": "sk-testkey",
        "tavily_key": "tv-testkey"
    })
    assert response.status_code == 200
    
    # Fetch and check
    response = client.get("/api/settings")
    data = response.json()
    assert data["simulation_mode"] is True
    assert data["openai_key"] == "sk-testkey"

def test_sandbox_run_api():
    response = client.post("/api/sandbox/run", json={
        "code": "print('hello from sandbox')"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "hello from sandbox" in data["stdout"]

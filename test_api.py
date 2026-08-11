import importlib
import os

from fastapi.testclient import TestClient


def make_client(tmp_path):
    os.environ["MEMORY_DB_PATH"] = str(tmp_path / "test_memory.db")

    import app.store
    import app.main

    importlib.reload(app.store)
    importlib.reload(app.main)

    with TestClient(app.main.app) as client:
        yield client


def test_health(tmp_path):
    client = next(make_client(tmp_path))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_add_then_search_immediately(tmp_path):
    client = next(make_client(tmp_path))

    payload = {
        "request_id": "req-1",
        "messages": [
            {
                "role": "user",
                "timestamp": 1704067200000,
                "content": "My cat Snowy is allergic to chicken."
            }
        ],
        "user_id": "user-a",
        "session_id": "session-a",
    }

    add_response = client.post("/add", json=payload)
    assert add_response.status_code == 200
    body = add_response.json()
    assert body == {
        "success": True,
        "request_id": "req-1",
        "user_id": "user-a",
        "session_id": "session-a",
    }

    search_response = client.post(
        "/search",
        json={
            "query": "What is Snowy allergic to?",
            "options": ["Chicken", "Fish", "Beef"],
            "user_id": "user-a",
            "top_k": 100,
        },
    )
    assert search_response.status_code == 200
    data = search_response.json()["data"]
    assert data
    assert "chicken" in data[0]["content"].lower()


def test_user_isolation(tmp_path):
    client = next(make_client(tmp_path))

    for request_id, user_id, content in [
        ("req-a", "user-a", "Alice secret keyword pineapple"),
        ("req-b", "user-b", "Bob secret keyword pineapple"),
    ]:
        response = client.post(
            "/add",
            json={
                "request_id": request_id,
                "messages": [{"role": "user", "content": content}],
                "user_id": user_id,
                "session_id": f"session-{user_id}",
            },
        )
        assert response.status_code == 200

    response = client.post(
        "/search",
        json={
            "query": "pineapple",
            "user_id": "user-a",
            "top_k": 100,
        },
    )
    data = response.json()["data"]
    assert data
    assert all("Bob" not in item["content"] for item in data)
    assert any("Alice" in item["content"] for item in data)


def test_add_is_idempotent(tmp_path):
    client = next(make_client(tmp_path))

    payload = {
        "request_id": "same-request",
        "messages": [{"role": "user", "content": "Unique memory token zebra"}],
        "user_id": "user-x",
        "session_id": "session-x",
    }

    assert client.post("/add", json=payload).status_code == 200
    assert client.post("/add", json=payload).status_code == 200

    response = client.post(
        "/search",
        json={"query": "zebra", "user_id": "user-x", "top_k": 100},
    )
    assert len(response.json()["data"]) == 1

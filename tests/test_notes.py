import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test_notes.db")
    with TestClient(main.app) as test_client:
        yield test_client


def create(client, title="Shopping", content="Milk and bread"):
    return client.post("/notes", json={"title": title, "content": content})


def test_create_note_returns_created_note(client):
    response = create(client)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["title"] == "Shopping"
    assert body["content"] == "Milk and bread"
    assert body["created_at"] == body["updated_at"]


def test_create_note_strips_whitespace(client):
    response = create(client, title="  Idea  ", content="  text  ")
    assert response.json()["title"] == "Idea"
    assert response.json()["content"] == "text"


def test_create_note_without_content_uses_empty_string(client):
    response = client.post("/notes", json={"title": "Only title"})
    assert response.status_code == 201
    assert response.json()["content"] == ""


@pytest.mark.parametrize("title", ["", "   ", "x" * 101])
def test_create_note_rejects_invalid_title(client, title):
    assert create(client, title=title).status_code == 422


def test_create_note_rejects_missing_title(client):
    assert client.post("/notes", json={"content": "text"}).status_code == 422


def test_list_notes_is_empty_at_start(client):
    response = client.get("/notes")
    assert response.status_code == 200
    assert response.json() == []


def test_list_notes_returns_newest_first(client):
    create(client, title="First")
    create(client, title="Second")
    titles = [note["title"] for note in client.get("/notes").json()]
    assert titles == ["Second", "First"]


def test_search_finds_notes_by_title_and_content(client):
    create(client, title="Shopping", content="Milk")
    create(client, title="Work", content="Write the report")
    assert [n["title"] for n in client.get("/notes", params={"search": "shop"}).json()] == ["Shopping"]
    assert [n["title"] for n in client.get("/notes", params={"search": "report"}).json()] == ["Work"]
    assert client.get("/notes", params={"search": "nothing"}).json() == []


def test_get_note_by_id(client):
    note_id = create(client).json()["id"]
    response = client.get(f"/notes/{note_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Shopping"


def test_get_missing_note_returns_404(client):
    response = client.get("/notes/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Note not found"


def test_update_note_changes_fields(client):
    note_id = create(client).json()["id"]
    response = client.put(f"/notes/{note_id}", json={"title": "Updated", "content": "New text"})
    assert response.status_code == 200
    assert response.json()["title"] == "Updated"
    assert client.get(f"/notes/{note_id}").json()["content"] == "New text"


def test_update_missing_note_returns_404(client):
    response = client.put("/notes/999", json={"title": "Updated"})
    assert response.status_code == 404


def test_update_note_rejects_invalid_data(client):
    note_id = create(client).json()["id"]
    assert client.put(f"/notes/{note_id}", json={"title": ""}).status_code == 422


def test_delete_note(client):
    note_id = create(client).json()["id"]
    assert client.delete(f"/notes/{note_id}").status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404
    assert client.get("/notes").json() == []


def test_delete_missing_note_returns_404(client):
    assert client.delete("/notes/999").status_code == 404


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

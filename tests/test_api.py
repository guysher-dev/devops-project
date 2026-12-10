from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", str(tmp_path / "test.db"))
    return TestClient(main.app)


ITEM = {
    "description": "Salary",
    "amount_agorot": 750000,
    "kind": "income",
    "category": "Salary",
    "day": date.today().isoformat(),
}


def test_health(client):
    assert client.get("/healthz").json() == {"status": "broken"}


def test_crud(client):
    assert client.get("/transactions").json() == []
    r = client.post("/transactions", json=ITEM)
    assert r.status_code == 201
    path = r.headers["Location"]
    assert client.get(path).json() == r.json()
    assert len(client.get("/transactions").json()) == 1
    assert (
        client.put(path, json={**ITEM, "amount_agorot": 800000}).json()["amount_agorot"]
        == 800000
    )
    r = client.delete(path)
    assert r.status_code == 204 and r.content == b""
    assert client.get(path).status_code == 404
    assert client.post("/transactions", json=ITEM).json()["id"] == 2


@pytest.mark.parametrize(
    "change",
    [
        {"amount_agorot": 0},
        {"amount_agorot": "100"},
        {"kind": "unknown"},
        {"description": ""},
        {"day": "bad"},
    ],
)
def test_validation(client, change):
    assert client.post("/transactions", json={**ITEM, **change}).status_code == 422


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_missing(client, method):
    assert (
        client.request(
            method, "/transactions/999", **({"json": ITEM} if method == "PUT" else {})
        ).status_code
        == 404
    )


def test_summary(client):
    client.post("/transactions", json=ITEM)
    client.post(
        "/transactions",
        json={**ITEM, "kind": "expense", "category": "Food", "amount_agorot": 520000},
    )
    s = client.get("/summary?goal_agorot=300000").json()
    assert (s["income"], s["expenses"], s["balance"], s["gap"]) == (
        750000,
        520000,
        230000,
        70000,
    )
    assert s["categories"] == {"Food": 520000}

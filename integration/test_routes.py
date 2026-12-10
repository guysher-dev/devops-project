import os
import uuid
from datetime import date

import pytest
import requests

API = os.getenv("API_URL", "http://127.0.0.1:8000")
WEB = os.getenv("WEB_URL", "http://127.0.0.1:5000")

ITEM = {
    "description": "Salary",
    "amount_agorot": 750000,
    "kind": "income",
    "category": "Salary",
    "day": date.today().isoformat(),
}


@pytest.fixture
def created():
    item = {**ITEM, "description": "it-" + uuid.uuid4().hex[:8]}
    r = requests.post(f"{API}/transactions", json=item, timeout=5)
    assert r.status_code == 201
    yield r.json()
    requests.delete(f"{API}/transactions/{r.json()['id']}", timeout=5)


def test_api_health():
    r = requests.get(f"{API}/healthz", timeout=5)
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_api_create(created):
    assert created["amount_agorot"] == 750000
    assert created["id"] > 0


def test_api_create_location():
    r = requests.post(f"{API}/transactions", json=ITEM, timeout=5)
    assert r.status_code == 201
    path = r.headers["Location"]
    assert path == f"/transactions/{r.json()['id']}"
    assert requests.delete(API + path, timeout=5).status_code == 204


def test_api_list(created):
    r = requests.get(f"{API}/transactions", timeout=5)
    assert r.status_code == 200
    assert created["id"] in [row["id"] for row in r.json()]


def test_api_read(created):
    r = requests.get(f"{API}/transactions/{created['id']}", timeout=5)
    assert r.status_code == 200
    assert r.json()["description"] == created["description"]


def test_api_update(created):
    body = {**ITEM, "description": created["description"], "amount_agorot": 800000}
    r = requests.put(f"{API}/transactions/{created['id']}", json=body, timeout=5)
    assert r.status_code == 200
    assert r.json()["amount_agorot"] == 800000
    r = requests.get(f"{API}/transactions/{created['id']}", timeout=5)
    assert r.json()["amount_agorot"] == 800000


def test_api_delete():
    r = requests.post(f"{API}/transactions", json=ITEM, timeout=5)
    path = f"{API}/transactions/{r.json()['id']}"
    r = requests.delete(path, timeout=5)
    assert r.status_code == 204
    assert r.content == b""
    assert requests.get(path, timeout=5).status_code == 404


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_api_missing(method):
    kwargs = {"json": ITEM} if method == "PUT" else {}
    r = requests.request(method, f"{API}/transactions/999999", timeout=5, **kwargs)
    assert r.status_code == 404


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
def test_api_validation(change):
    r = requests.post(f"{API}/transactions", json={**ITEM, **change}, timeout=5)
    assert r.status_code == 422


def test_api_summary(created):
    r = requests.get(f"{API}/summary?goal_agorot=100", timeout=5)
    assert r.status_code == 200
    body = r.json()
    assert body["income"] >= 750000
    assert body["goal"] == 100


def test_web_health():
    r = requests.get(f"{WEB}/healthz", timeout=5)
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_web_dashboard(created):
    r = requests.get(WEB + "/", timeout=5)
    assert r.status_code == 200
    assert "BudgetBuddy" in r.text
    assert created["description"] in r.text


def test_web_add_and_delete():
    description = "web-" + uuid.uuid4().hex[:8]
    form = {
        "description": description,
        "amount": "12.50",
        "kind": "expense",
        "category": "Food",
        "day": date.today().isoformat(),
        "goal": "2000",
    }
    r = requests.post(WEB + "/", data=form, allow_redirects=False, timeout=5)
    assert r.status_code == 302
    rows = requests.get(f"{API}/transactions", timeout=5).json()
    found = [row for row in rows if row["description"] == description]
    assert len(found) == 1
    assert found[0]["amount_agorot"] == 1250
    r = requests.post(
        f"{WEB}/delete/{found[0]['id']}",
        data={"goal": "2000"},
        allow_redirects=False,
        timeout=5,
    )
    assert r.status_code == 302
    r = requests.get(f"{API}/transactions/{found[0]['id']}", timeout=5)
    assert r.status_code == 404


def test_web_rejects_bad_amount():
    form = {
        "description": "bad",
        "amount": "-5",
        "kind": "expense",
        "category": "Food",
        "day": date.today().isoformat(),
    }
    r = requests.post(WEB + "/", data=form, allow_redirects=False, timeout=5)
    assert r.status_code == 400

from frontend import app as web


def test_health():
    client = web.app.test_client()
    assert client.get("/healthz").get_json() == {"status": "ok"}


def test_version(monkeypatch):
    monkeypatch.setattr(web, "VERSION", "abc1234def")
    monkeypatch.setattr(web, "POD", "web-1")
    client = web.app.test_client()
    assert client.get("/version").get_json() == {
        "version": "abc1234def",
        "pod": "web-1",
    }

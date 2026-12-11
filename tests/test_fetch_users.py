import httpx
import pytest

from fetch_users import (
    JSONPLACEHOLDER_URL,
    REQRES_URL,
    fetch_reqres_users,
    fetch_users,
    main,
)


class FakeResponse:
    def __init__(self, payload, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx.Request("GET", "https://example.com")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError(
                f"{self.status_code} error", request=request, response=response
            )


def mock_get(payload=None, status_code: int = 200, calls: list | None = None):
    def fake_get(url, **kwargs) -> FakeResponse:
        if calls is not None:
            calls.append({"url": url, **kwargs})
        return FakeResponse(payload if payload is not None else [], status_code)

    return fake_get


def test_fetch_users_returns_list(monkeypatch):
    payload = [{"id": 1, "name": "Ada", "email": "ada@example.com"}]
    monkeypatch.setattr(httpx, "get", mock_get(payload))
    assert fetch_users() == payload


def test_fetch_users_calls_jsonplaceholder_url_with_timeout(monkeypatch):
    calls = []
    monkeypatch.setattr(httpx, "get", mock_get([], calls=calls))
    fetch_users()
    assert calls == [{"url": JSONPLACEHOLDER_URL, "timeout": 10.0}]


def test_fetch_users_http_error_propagates(monkeypatch):
    monkeypatch.setattr(httpx, "get", mock_get(status_code=500))
    with pytest.raises(httpx.HTTPStatusError):
        fetch_users()


def test_fetch_users_network_error_propagates(monkeypatch):
    def fake_get(url, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(httpx, "get", fake_get)
    with pytest.raises(httpx.ConnectError):
        fetch_users()


def test_fetch_reqres_users_extracts_data(monkeypatch):
    users = [{"id": 1, "first_name": "George", "last_name": "Bluth"}]
    payload = {"page": 1, "per_page": 6, "total": 12, "data": users}
    monkeypatch.setattr(httpx, "get", mock_get(payload))
    assert fetch_reqres_users() == users


def test_fetch_reqres_users_passes_page_param(monkeypatch):
    calls = []
    monkeypatch.setattr(httpx, "get", mock_get({"data": []}, calls=calls))
    fetch_reqres_users(page=2)
    assert calls == [
        {"url": REQRES_URL, "params": {"page": 2}, "timeout": 10.0}
    ]


def test_fetch_reqres_users_defaults_to_page_1(monkeypatch):
    calls = []
    monkeypatch.setattr(httpx, "get", mock_get({"data": []}, calls=calls))
    fetch_reqres_users()
    assert calls[0]["params"] == {"page": 1}


def test_fetch_reqres_users_http_error_propagates(monkeypatch):
    monkeypatch.setattr(httpx, "get", mock_get(status_code=404))
    with pytest.raises(httpx.HTTPStatusError):
        fetch_reqres_users()


def test_main_prints_both_sections(monkeypatch, capsys):
    def fake_get(url, **kwargs) -> FakeResponse:
        if url == JSONPLACEHOLDER_URL:
            return FakeResponse(
                [{"id": 1, "name": "Ada", "email": "a@x.com", "company": {}}]
            )
        return FakeResponse(
            {
                "data": [
                    {
                        "id": 1,
                        "first_name": "George",
                        "last_name": "Bluth",
                        "email": "g@x.com",
                    }
                ]
            }
        )

    monkeypatch.setattr(httpx, "get", fake_get)
    main()
    out = capsys.readouterr().out
    assert "Ada <a@x.com>" in out
    assert "reqres.in users:" in out
    assert "George Bluth <g@x.com>" in out


def test_main_continues_when_first_api_fails(monkeypatch, capsys):
    def fake_get(url, **kwargs) -> FakeResponse:
        if url == JSONPLACEHOLDER_URL:
            return FakeResponse({}, status_code=500)
        return FakeResponse(
            {
                "data": [
                    {
                        "id": 2,
                        "first_name": "Janet",
                        "last_name": "Weaver",
                        "email": "j@x.com",
                    }
                ]
            }
        )

    monkeypatch.setattr(httpx, "get", fake_get)
    main()
    out = capsys.readouterr().out
    assert "Could not reach the JSONPlaceholder API" in out
    assert "Janet Weaver <j@x.com>" in out


def test_main_continues_when_second_api_fails(monkeypatch, capsys):
    def fake_get(url, **kwargs) -> FakeResponse:
        if url == REQRES_URL:
            return FakeResponse({}, status_code=500)
        return FakeResponse([])

    monkeypatch.setattr(httpx, "get", fake_get)
    main()
    out = capsys.readouterr().out
    assert "Could not reach the reqres.in API" in out

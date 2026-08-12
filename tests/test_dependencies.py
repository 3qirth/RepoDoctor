from pathlib import Path

import httpx
import pytest

from repodoctor.analyzers import dependencies
from repodoctor.analyzers.manifests import Pin, pins
from repodoctor.config import Settings
from repodoctor.workspace import Workspace


def test_pin_formats() -> None:
    assert list(pins("requirements.txt", "a_b==1.0\nb>=3\n-c other\n")) == [
        Pin("PyPI", "a-b", "1.0"),
        None,
        None,
    ]
    assert list(pins("pyproject.toml", '[project.optional-dependencies]\ntest=["abc==2"]')) == [
        Pin("PyPI", "abc", "2")
    ]
    assert list(pins("package.json", '{"dependencies":{"@demo/lib":"2.1.0","x":"^9"}}')) == [
        Pin("npm", "@demo/lib", "2.1.0"),
        None,
    ]


def fixture(tmp_path: Path) -> Workspace:
    (tmp_path / "requirements.txt").write_text("demo==1.2.0\n")
    w = Workspace(tmp_path, Settings(), offline=False)
    w.index()
    return w


def test_no_requests_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    w = fixture(tmp_path)
    w.offline = True
    monkeypatch.setattr(httpx, "Client", lambda **kw: pytest.fail("network"))
    assert dependencies.analyze(w).unknowns


@pytest.mark.parametrize("data", ["{", "[]", '{"dependencies":null}'])
def test_bad_manifest(tmp_path: Path, data: str) -> None:
    (tmp_path / "package.json").write_text(data)
    w = fixture(tmp_path)
    w.offline = True
    assert dependencies.analyze(w).unknowns


@pytest.mark.parametrize("mode", ["normal", "timeout", "invalid", "404"])
def test_online(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        if mode == "timeout":
            raise httpx.ReadTimeout("timeout")
        if mode == "invalid":
            return httpx.Response(200, content=b"??")
        if mode == "404":
            return httpx.Response(404)
        if request.url.host == "api.osv.dev":
            assert request.method == "POST"
            return httpx.Response(200, json={"results": [{"vulns": [{"id": "TEST-123"}]}]})
        return httpx.Response(200, json={"info": {"version": "1.10.0"}})

    client = httpx.Client(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(httpx, "Client", lambda **kw: client)
    check = dependencies.analyze(fixture(tmp_path))
    if mode == "normal":
        assert [f.rule for f in check.findings] == [
            "dependencies.outdated",
            "dependencies.advisory",
        ]
        assert not check.unknowns
    else:
        assert len(check.unknowns) == 2
        assert not check.findings

import pytest
from conftest import TOKEN
from windows import FakeWindow

from orion.bundle import BundleStore
from orion.flow import Flow

AUTHORIZATION = {
    "device_code": "d",
    "user_code": "WDJB-MJHT",
    "verification_uri": "https://orion.example.org/staff/device",
    "expires_in": 600,
    "interval": 0,
}
IDENTITY = {"email": "staff@example.org", "name": "Test Staff"}


class PageFlow(Flow):
    page = "/orca/page"


@pytest.fixture
def window(sessions, bundles):
    return PageFlow(sessions, bundles, FakeWindow).open()


@pytest.fixture
def opened(monkeypatch):
    opened = []
    monkeypatch.setattr("orion.flow.webbrowser.open", opened.append)
    return opened


def test_the_shell_goes_to_the_page_only_when_orion_has_it(window, orion):
    assert window.url == f"{orion.url}/orca/page"
    assert window.call("available") == {"result": None}
    orion.page_status = 404
    assert window.call("available")["error"]["type"] == "unavailable"


@pytest.mark.parametrize("key", [None, "", "wrong", "é"])
def test_a_call_without_the_key_does_nothing(window, sessions, key):
    window.on_message({"id": 1, "key": key, "call": "signOut", "args": {}})
    assert "result" in window.call("session")
    assert len(window.posts) == 1
    assert sessions.identity() is not None


def test_each_window_has_its_own_key(window, sessions, bundles):
    assert PageFlow(sessions, bundles, FakeWindow).open().key != window.key


def test_the_page_signs_in_and_gets_the_token(window, sessions, orion):
    sessions.clear()
    orion.token = ""
    orion.replies["startDeviceAuthorization"] = [(200, AUTHORIZATION)]
    assert window.call("session")["result"] == {"version": 1}
    session = window.call("signIn")["result"]
    assert session == {"version": 1, "token": orion.token, "identity": IDENTITY}
    assert window.events("sign-in-code") == [{"type": "sign-in-code", "user_code": "WDJB-MJHT", "expires_in": 600}]


def test_sign_out_revokes_the_token(window, orion, sessions):
    window.call("signOut")
    assert orion.token == ""
    assert sessions.identity() is None


def test_sign_out_with_a_token_that_orion_does_not_know(window, orion, sessions):
    orion.token = "other"
    assert "error" not in window.call("signOut")
    assert sessions.identity() is None


def test_sign_out_without_orion_keeps_the_token(window, orion, sessions):
    orion.replies["revokeToken"] = [(502, "Bad gateway")]
    assert window.call("signOut")["error"]["type"] == "unavailable"
    assert sessions.token() == TOKEN


def test_the_browser_opens_only_orion(window, orion, opened):
    page = f"{orion.url}/staff/device"
    window.call("openBrowser", url=page)
    for url in ("https://example.org/", f"{orion.url}.example.org/", f"{orion.url}@example.org/", "file:///etc/passwd"):
        assert window.call("openBrowser", url=url)["error"]["type"] == "failed"
    assert opened == [page]


def test_a_refused_reload_gives_its_reason(sessions, tmp_path):
    def refuse(bundle_id):
        raise RuntimeError("Preset Draft has unsaved changes")

    bundles = BundleStore(tmp_path, tmp_path / "bundle.json", "orion.example.org", refuse)
    window = PageFlow(sessions, bundles, FakeWindow).open()
    assert window.call("syncBundle")["result"] == {"reload_error": "Preset Draft has unsaved changes"}

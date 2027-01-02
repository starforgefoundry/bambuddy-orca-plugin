import json

import pytest
from windows import FakeWindow

from orion.account_flow import AccountFlow
from orion.bundle import BundleStore

PRODUCT_ID = "4c0d2a7e-1b3f-4e5a-9c8d-7f6e5d4c3b2a"


@pytest.fixture
def selection(tmp_path):
    file = tmp_path / "Draft.json"
    content = {
        "type": "process",
        "name": "Draft",
        "from": "User",
        "inherits": "0.20mm Standard @BBL X1C",
        "print_settings_id": "Draft",
        "version": "2.5.0.0",
        "brim_type": "auto_brim",
        "wall_loops": "3",
    }
    file.write_text(json.dumps(content))
    preset = {"kind": "process", "name": "Draft", "saved": True, "file": str(file)}
    return {"printer_model": "P1S", "presets": [preset]}


@pytest.fixture
def window(sessions, bundles, selection):
    return AccountFlow(sessions, bundles, FakeWindow, lambda: selection).open()


def test_publish_sends_only_the_settings_that_differ(window, orion):
    window.call("selection")
    window.call("publish", kind="process", name="Draft", product_id=PRODUCT_ID)
    assert orion.of("publishPreset")[0].body == {
        "kind": "process",
        "printer_model": "P1S",
        "product_id": PRODUCT_ID,
        "inherits": "0.20mm Standard @BBL X1C",
        "settings": {"brim_type": "auto_brim", "wall_loops": "3"},
    }


def test_a_brim_needs_a_confirmation(window, orion):
    orion.refuse("publishPreset", 409, "brim_on")
    window.call("selection")
    assert window.call("publish", kind="process", name="Draft")["error"]["type"] == "brim_on"
    assert "names" in window.call("publish", kind="process", name="Draft", confirm_brim=True)["result"]
    assert [call.body.get("confirm_brim") for call in orion.of("publishPreset")] == [None, True]


def test_a_refused_reload_is_shown_and_the_products_stay(sessions, tmp_path, selection):
    def refuse(bundle_id):
        raise RuntimeError("Preset Draft has unsaved changes")

    bundles = BundleStore(tmp_path, tmp_path / "bundle.json", "orion.example.org", refuse)
    window = AccountFlow(sessions, bundles, FakeWindow, lambda: selection).open()
    result = window.call("syncBundle")["result"]
    assert result["reload_error"] == "Preset Draft has unsaved changes"
    assert len(result["products"]) == 1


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
    assert sessions.identity() is not None

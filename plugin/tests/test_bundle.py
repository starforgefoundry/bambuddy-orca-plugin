import json

import pytest

from orion import bundle as bundle_module
from orion.bundle import BundleStore, UnknownBundle

MACHINE = "machine/Farm P1S 0.4.json"


@pytest.fixture
def directory(tmp_path):
    return tmp_path / "user" / "default" / "_local" / "orionfarm"


def test_writes_the_presets_and_reloads(bundles, sessions, directory, reloaded):
    bundles.sync(sessions.client())
    assert sorted(path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_file()) == [
        "bundle_metadata.json",
        "filament/Bambu Lab PLA Basic Cobalt P1S.json",
        MACHINE,
        "process/Farm P1S 0.20mm.json",
    ]
    assert json.loads((directory / "bundle_metadata.json").read_text())["id"] == "orionfarm"
    machine = json.loads((directory / MACHINE).read_text())
    assert (machine["printer_agent"], machine["print_host"], machine["inherits"]) == (
        "orion",
        "orion.example.org",
        "Bambu Lab P1S 0.4 nozzle",
    )
    assert [product["material_type"] for product in bundles.products] == ["PLA Basic"]
    assert reloaded == ["orionfarm"]


def test_an_equal_bundle_is_not_written_again(bundles, sessions, directory, reloaded):
    bundles.sync(sessions.client())
    (directory / MACHINE).write_text("{}")
    bundles.sync(sessions.client())
    assert (directory / MACHINE).read_text() == "{}"
    assert reloaded == ["orionfarm"]


def test_a_preset_that_orion_removed_is_deleted(bundles, sessions, directory):
    old = directory / "filament" / "Old.json"
    old.parent.mkdir(parents=True)
    old.write_text("{}")
    bundles.sync(sessions.client())
    assert not old.exists()


def test_each_user_folder_gets_the_bundle(bundles, sessions, tmp_path, directory):
    bundles.sync(sessions.client())
    (tmp_path / "user" / "1234").mkdir()
    bundles.sync(sessions.client())
    assert (directory / MACHINE).is_file()
    assert (tmp_path / "user" / "1234" / "_local" / "orionfarm" / MACHINE).is_file()


def test_waits_for_the_main_window_at_the_start(tmp_path, sessions, orion, monkeypatch):
    results = [RuntimeError("OrcaSlicer main window is not available"), None]

    def reload(bundle_id):
        result = results.pop(0)
        if result:
            raise result

    monkeypatch.setattr(bundle_module.time, "sleep", lambda seconds: None)
    BundleStore(tmp_path, tmp_path / "bundle.json", "orion.example.org", reload).sync_when_ready(sessions.client())
    assert results == []
    assert [call.headers["If-None-Match"] for call in orion.of("getBundle")] == [None, None]


def test_refuses_an_unknown_bundle(bundles, sessions, orion):
    orion.replies["getBundle"] = [(200, {"bundle_id": "../other", "name": "Other", "products": [], "presets": []})]
    with pytest.raises(UnknownBundle, match="Update the Orion plugin"):
        bundles.sync(sessions.client())

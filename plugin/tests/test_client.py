import sys

import pytest
from conftest import TOKEN

from orion import client as client_module
from orion.client import NetworkPermissionError, OrionClient, OrionError, OrionUnavailable

audited: list[tuple[str, tuple]] = []
sys.addaudithook(
    lambda event, args: audited.append((event, args)) if event in ("urllib.Request", "http.client.connect") else None
)


@pytest.fixture
def client(orion):
    return OrionClient(orion.url, TOKEN)


def test_upload_streams_the_file_with_progress(client, orion, tmp_path, monkeypatch):
    monkeypatch.setattr(client_module, "UPLOAD_CHUNK_BYTES", 4)
    file = tmp_path / "plate.gcode.3mf"
    file.write_bytes(b"0123456789")
    progress = []
    query = {"filename": "Rover arm & base.gcode.3mf"}
    upload = client.upload("/api/farm/v1/uploads", query, file, lambda sent, total: progress.append((sent, total)))
    assert upload["printer_model"] == "P1S"
    assert progress == [(4, 10), (8, 10), (10, 10)]
    [call] = orion.of("uploadSlicedFile")
    assert (call.query, call.body) == (query, b"0123456789")


@pytest.mark.parametrize(
    "path",
    [
        "/files/x",
        "/api/farm/v1",
        "/api/farm/v1/../../files",
        "/api/farm/v1/%2e%2e/x",
        "/api/farm/v1/uploads?a=b",
        "/api/farm/v1/uploads\n",
    ],
)
def test_an_upload_goes_only_to_the_api(client, tmp_path, path):
    with pytest.raises(ValueError, match="not a path of the Orion API"):
        client.upload(path, {}, tmp_path / "plate.gcode.3mf", lambda sent, total: None)


def test_a_long_device_name_is_cut_to_the_limit_of_the_contract(client, orion):
    client.start_device_authorization("L" * 101)
    assert orion.of("startDeviceAuthorization")[0].body == {"device_name": "L" * 100}


def test_a_refusal_has_the_code_of_the_contract(client, orion):
    orion.refuse("getBundle", 403, "not_staff", detail="This account is not a staff account.")
    with pytest.raises(OrionError, match="not a staff account") as error:
        client.bundle(None)
    assert error.value.problem["type"] == "not_staff"


@pytest.mark.parametrize("reply", [(502, "Bad gateway"), (404, "Not found"), (500, {"type": "x", "title": "x"})])
def test_an_answer_that_is_not_from_the_api_is_no_answer(client, orion, reply):
    orion.replies["getBundle"] = [reply]
    with pytest.raises(OrionUnavailable):
        client.bundle(None)


def test_no_server_is_no_answer():
    with pytest.raises(OrionUnavailable):
        OrionClient("http://127.0.0.1:1").bundle(None)


def test_connections_are_audited_by_host_not_url(client):
    """OrcaSlicer grants urllib.Request per URL, so each new request id would prompt again."""
    audited.clear()
    client.bundle(None)
    client.start_device_authorization("Laptop 3")
    assert [(event, args[1]) for event, args in audited] == [("http.client.connect", "127.0.0.1")] * 2


def test_a_blocked_connection_asks_for_the_permission(client, monkeypatch):
    def deny(*args):
        raise PermissionError("audit permission required")

    monkeypatch.setattr("http.client.HTTPConnection.connect", deny)
    with pytest.raises(NetworkPermissionError, match="try again"):
        client.bundle(None)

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
    upload = client.upload(file, "Rover arm & base.gcode.3mf", lambda sent, total: progress.append((sent, total)))
    assert upload["printer_model"] == "P1S"
    assert progress == [(4, 10), (8, 10), (10, 10)]
    [call] = orion.of("uploadSlicedFile")
    assert (call.query, call.body) == ({"filename": "Rover arm & base.gcode.3mf"}, b"0123456789")


def test_project_file_names_the_request_the_model_and_the_project(client, orion, tmp_path):
    file = tmp_path / "project.3mf"
    file.write_bytes(b"project")
    client.upload_project_file("1f2e3d4c-5b6a-4978-8695-a4b3c2d1e0f9", "P1S", "Rover arm P1S", file)
    [call] = orion.of("uploadProjectFile")
    assert (call.query, call.body) == ({"printer_model": "P1S", "name": "Rover arm P1S"}, b"project")


def test_a_long_device_name_is_cut_to_the_limit_of_the_contract(client, orion):
    client.start_device_authorization("L" * 101)
    assert orion.of("startDeviceAuthorization")[0].body == {"device_name": "L" * 100}


def test_a_refusal_has_the_code_of_the_contract(client, orion):
    orion.refuse("listRequests", 403, "not_staff", detail="This account is not a staff account.")
    with pytest.raises(OrionError, match="not a staff account") as error:
        client.requests("rover")
    assert error.value.problem["type"] == "not_staff"
    assert orion.of("listRequests")[0].query == {"query": "rover"}


@pytest.mark.parametrize("reply", [(502, "Bad gateway"), (404, "Not found"), (500, {"type": "x", "title": "x"})])
def test_an_answer_that_is_not_from_the_api_is_no_answer(client, orion, reply):
    orion.replies["getMe"] = [reply]
    with pytest.raises(OrionUnavailable):
        client.me()


def test_no_server_is_no_answer():
    with pytest.raises(OrionUnavailable):
        OrionClient("http://127.0.0.1:1").me()


def test_connections_are_audited_by_host_not_url(client):
    """OrcaSlicer grants urllib.Request per URL, so each new request id would prompt again."""
    audited.clear()
    client.me()
    client.printers()
    assert [(event, args[1]) for event, args in audited] == [("http.client.connect", "127.0.0.1")] * 2


def test_a_blocked_connection_asks_for_the_permission(client, monkeypatch):
    def deny(*args):
        raise PermissionError("audit permission required")

    monkeypatch.setattr("http.client.HTTPConnection.connect", deny)
    with pytest.raises(NetworkPermissionError, match="try again"):
        client.me()

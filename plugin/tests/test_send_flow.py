import threading
import zipfile

import pytest
from windows import FakeWindow

from orion.send_flow import RESULT_CANCELED, RESULT_OK, SendFlow, SendJob

REQUEST_ID = "1f2e3d4c-5b6a-4978-8695-a4b3c2d1e0f9"
UPLOAD_ID = "9e8d7c6b-5a4f-4e3d-8c2b-1a0f9e8d7c6b"
MATERIAL_ID = "9d2b7a44-6f0e-4c1b-8e1a-5c3d2b1a0f32"
PLATES = [{"plate_index": 1, "copies": 3, "materials": [{"filament_index": 2, "material_id": MATERIAL_ID}]}]
AUTHORIZATION = {
    "device_code": "d",
    "user_code": "WDJB-MJHT",
    "verification_uri": "https://orion.example.org/staff/device",
    "expires_in": 600,
    "interval": 0,
}
OPTIONS = {"bed_leveling": True, "flow_calibration": False, "vibration_calibration": False, "timelapse": False}


@pytest.fixture
def job(tmp_path):
    sliced = tmp_path / "plate.gcode.3mf"
    with zipfile.ZipFile(sliced, "w") as archive:
        archive.writestr("Metadata/plate_1.gcode", "G1")
    return SendJob(sliced, "Rover arm", tmp_path / "orion", lambda path: path.write_bytes(b"project"))


@pytest.fixture
def run(sessions, bundles, job):
    """Runs the flow with `page(window)` as the page. Gives the result, the window and the progress."""

    def run(page, is_canceled=lambda: False):
        windows, progress, failures = [], [], []

        def script(window):
            try:
                page(window)
            except BaseException as error:
                failures.append(error)
                window.close()

        def open_window(boot, on_message, on_close):
            windows.append(FakeWindow(boot, on_message, on_close))
            threading.Thread(target=script, args=(windows[0],), daemon=True).start()
            return windows[0]

        flow = SendFlow(sessions, bundles, open_window, job)
        code = flow.run(is_canceled, progress.append)
        if failures:
            raise failures[0]
        return code, windows[0], progress

    return run


def submission(window):
    return {
        "submission_id": window.boot["submissionId"],
        "request_id": REQUEST_ID,
        "upload_id": UPLOAD_ID,
        "quote_version": 2,
        "plates": PLATES,
        "options": OPTIONS,
    }


def test_a_send_goes_from_the_file_to_the_plates(run, orion, tmp_path):
    def page(window):
        assert window.call("plates")["result"] == [{"plate_index": 1, "name": "Plate 1"}]
        upload = window.call("upload")["result"]
        price = {"request_id": REQUEST_ID, "upload_id": upload["upload_id"], "plates": PLATES}
        assert window.call("previewPrice", request=price)["result"]["quote_version"] == 2
        threading.Event().wait(0.4)
        window.call("exportProject")
        window.call("uploadProject", request_id=REQUEST_ID, printer_model="P1S")
        window.call("submit", submission=submission(window))

    code, window, progress = run(page)
    assert code == RESULT_OK
    assert window.events("upload-progress") == [{"type": "upload-progress", "percent": 100}]
    assert progress == [100]
    assert orion.of("uploadSlicedFile")[0].query == {"filename": "Rover arm.gcode.3mf"}
    assert orion.of("uploadProjectFile")[0].query == {"printer_model": "P1S", "name": "Rover arm P1S"}
    assert orion.of("submitPlates")[0].body["submission_id"] == window.boot["submissionId"]
    assert not window.is_open()
    assert list((tmp_path / "orion").glob("*.3mf")) == []


def test_a_repeat_after_no_answer_makes_the_plates_one_time(run, orion):
    orion.replies["submitPlates"] = [(502, "Bad gateway")]

    def page(window):
        assert window.call("submit", submission=submission(window))["error"]["type"] == "unavailable"
        window.call("submit", submission=submission(window))

    assert run(page)[0] == RESULT_OK
    assert len(orion.of("submitPlates")) == 2
    assert len(orion.submissions) == 1


def test_a_refusal_keeps_the_window_open(run, orion):
    orion.refuse("submitPlates", 409, "quote_version_changed")

    def page(window):
        assert window.call("submit", submission=submission(window))["error"]["type"] == "quote_version_changed"
        assert window.is_open()
        window.close()

    assert run(page)[0] == RESULT_CANCELED


def test_a_close_during_the_submission_keeps_its_result(run, orion):
    def page(window):
        threading.Thread(target=window.call, args=("submit",), kwargs={"submission": submission(window)}).start()
        while not orion.of("submitPlates"):
            pass
        window.close()

    assert run(page)[0] == RESULT_OK


def test_cancel_in_orcaslicer_closes_the_window(run):
    code, window, _ = run(lambda window: None, is_canceled=lambda: True)
    assert code == RESULT_CANCELED
    assert not window.is_open()


def test_the_window_signs_in_and_continues(run, sessions, orion, monkeypatch):
    sessions.clear()
    orion.token = ""
    opened = []
    monkeypatch.setattr("orion.flow.webbrowser.open", opened.append)
    orion.replies["startDeviceAuthorization"] = [(200, AUTHORIZATION)]

    def page(window):
        assert "identity" not in window.boot
        assert window.call("printers")["error"]["type"] == "unauthorized"
        assert window.call("signIn")["result"] == {"email": "staff@example.org", "name": "Test Staff"}
        assert window.call("printers")["result"]["printers"][0]["name"] == "P1S A"
        window.close()

    _, window, _ = run(page)
    assert window.events("sign-in-code") == [{"type": "sign-in-code", "user_code": "WDJB-MJHT", "expires_in": 600}]
    assert opened == ["https://orion.example.org/staff/device"]


def test_a_blocked_browser_does_not_stop_the_sign_in(run, sessions, orion, monkeypatch):
    sessions.clear()

    def deny(url):
        raise PermissionError("audit permission required")

    monkeypatch.setattr("orion.flow.webbrowser.open", deny)
    orion.replies["startDeviceAuthorization"] = [(200, AUTHORIZATION)]

    def page(window):
        assert "result" in window.call("signIn")
        window.close()

    run(page)

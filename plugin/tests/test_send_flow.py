import threading
import zipfile

import pytest
from windows import FakeWindow

from orion.send_flow import RESULT_CANCELED, RESULT_OK, Notice, SendFlow, SendJob

REQUEST_ID = "1f2e3d4c-5b6a-4978-8695-a4b3c2d1e0f9"
NOTICE = {"text": "Sent to Orion: Arm left × 3", "link_text": "Open Orion"}


@pytest.fixture
def job(tmp_path):
    sliced = tmp_path / "plate.gcode.3mf"
    with zipfile.ZipFile(sliced, "w") as archive:
        archive.writestr("Metadata/plate_1.gcode", "G1")
    return SendJob(sliced, "Rover arm", tmp_path / "orion", lambda path: path.write_bytes(b"project"))


@pytest.fixture
def run(sessions, bundles, job):
    """Runs the flow with `page(window)` as the page. Gives the result, the flow and the progress."""

    def run(page, is_canceled=lambda: False):
        windows, progress, failures = [], [], []

        def script(window):
            try:
                page(window)
            except BaseException as error:
                failures.append(error)
                window.close()

        def open_window(html, on_message, on_close):
            windows.append(FakeWindow(html, on_message, on_close))
            threading.Thread(target=script, args=(windows[0],), daemon=True).start()
            return windows[0]

        flow = SendFlow(sessions, bundles, open_window, job)
        code = flow.run(is_canceled, progress.append)
        if failures:
            raise failures[0]
        return code, flow, progress

    return run


def finish(window, orion):
    return window.call("finish", **NOTICE, link_url=f"{orion.url}/staff/print_requests/queue")


def test_a_send_goes_from_the_file_to_the_notice(run, orion, tmp_path):
    windows = []

    def page(window):
        windows.append(window)
        job = window.call("plates")["result"]
        assert (job["project_name"], job["plates"]) == ("Rover arm", [{"plate_index": 1, "name": "Plate 1"}])
        sliced = {"filename": "Rover arm.gcode.3mf"}
        upload = window.call("upload", file="sliced", path="/api/farm/v1/uploads", query=sliced)["result"]
        assert upload["printer_model"] == "P1S"
        threading.Event().wait(0.4)
        window.call("exportProject")
        path = f"/api/farm/v1/requests/{REQUEST_ID}/project-files"
        window.call("upload", file="project", path=path, query={"printer_model": "P1S", "name": "Rover arm P1S"})
        finish(window, orion)

    code, flow, progress = run(page)
    [window] = windows
    assert code == RESULT_OK
    assert flow.notice == Notice(**NOTICE, link_url=f"{orion.url}/staff/print_requests/queue")
    assert window.events("upload-progress") == [
        {"type": "upload-progress", "file": file, "percent": 100} for file in ("sliced", "project")
    ]
    assert progress[0] == 100
    assert orion.of("uploadSlicedFile")[0].query == {"filename": "Rover arm.gcode.3mf"}
    assert orion.of("uploadProjectFile")[0].body == b"project"
    assert not window.is_open()
    assert list((tmp_path / "orion").glob("*.3mf")) == []


def test_a_close_cancels_the_print_job(run):
    assert run(lambda window: window.close())[0] == RESULT_CANCELED


def test_a_close_immediately_after_the_finish_keeps_the_result(run, orion):
    def page(window):
        finish(window, orion)
        window.close()

    assert run(page)[0] == RESULT_OK


def test_cancel_in_orcaslicer_closes_the_window(run):
    assert run(lambda window: None, is_canceled=lambda: True)[0] == RESULT_CANCELED

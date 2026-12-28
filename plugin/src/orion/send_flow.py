"""The send window of one print job. `run` returns when the plates are in Orion or the window is closed."""

import threading
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .bundle import BundleStore
from .contract import Me, PricePreview, PrinterList, ProjectFile, RequestList, SubmissionResult, Upload
from .flow import Call, Flow, OpenWindow
from .plate import LocalPlate, local_plates
from .session import SessionStore

RESULT_OK = 0
RESULT_CANCELED = -18
POLL_SECONDS = 0.2
SLICED_FILE_SUFFIX = ".gcode.3mf"


@dataclass(frozen=True)
class SendJob:
    sliced_file: Path
    project_name: str
    project_dir: Path
    export_project: Callable[[Path], None]


class UploadStopped(Exception):
    pass


class SendFlow(Flow):
    def __init__(self, sessions: SessionStore, bundles: BundleStore, open_window: OpenWindow, job: SendJob):
        super().__init__(sessions, bundles, open_window)
        self._job = job
        self._submission_id = str(uuid.uuid4())
        self._project_file = job.project_dir / f"{self._submission_id}.3mf"
        self._upload_percent = 0
        self._submitting = threading.Lock()
        self.result: SubmissionResult | None = None

    def boot(self) -> dict[str, Any]:
        return {
            "view": "send",
            "submissionId": self._submission_id,
            "projectName": self._job.project_name,
            **super().boot(),
        }

    def worker_calls(self) -> Mapping[str, Call]:
        return {
            **super().worker_calls(),
            "plates": self._plates,
            "me": self._me,
            "printers": self._printers,
            "requests": self._requests,
            "upload": self._upload,
            "previewPrice": self._preview_price,
            "uploadProject": self._upload_project,
            "submit": self._submit,
        }

    def ui_calls(self) -> Mapping[str, Call]:
        return {"exportProject": self._export_project}

    def run(self, is_canceled: Callable[[], bool], on_progress: Callable[[int], None]) -> int:
        """`on_progress` is called from this thread, the one that OrcaSlicer's progress callback must use."""
        window = self.open()
        reported = 0
        while not self.closed.wait(POLL_SECONDS):
            if is_canceled():
                self.closed.set()
            elif self._upload_percent != reported:
                reported = self._upload_percent
                on_progress(reported)
        window.close()
        # OrcaSlicer closes its print dialog after this returns, and cannot while this window is on top of it.
        while window.is_open():
            time.sleep(POLL_SECONDS)
        self._project_file.unlink(missing_ok=True)
        with self._submitting:
            return RESULT_OK if self.result else RESULT_CANCELED

    def _plates(self, args: dict[str, Any]) -> list[LocalPlate]:
        return local_plates(self._job.sliced_file)

    def _me(self, args: dict[str, Any]) -> Me:
        return self._sessions.client().me()

    def _printers(self, args: dict[str, Any]) -> PrinterList:
        return self._sessions.client().printers()

    def _requests(self, args: dict[str, Any]) -> RequestList:
        return self._sessions.client().requests(args["query"])

    def _upload(self, args: dict[str, Any]) -> Upload:
        self._upload_percent = 0
        filename = f"{self._job.project_name}{SLICED_FILE_SUFFIX}"
        return self._sessions.client().upload(self._job.sliced_file, filename, self._report_upload)

    def _report_upload(self, sent: int, total: int) -> None:
        if self.closed.is_set():
            raise UploadStopped()
        percent = sent * 100 // total
        if percent != self._upload_percent:
            self._upload_percent = percent
            self.post({"type": "upload-progress", "percent": percent})

    def _preview_price(self, args: dict[str, Any]) -> PricePreview:
        return self._sessions.client().price_preview(args["request"])

    def _export_project(self, args: dict[str, Any]) -> None:
        self._project_file.parent.mkdir(parents=True, exist_ok=True)
        self._job.export_project(self._project_file)

    def _upload_project(self, args: dict[str, Any]) -> ProjectFile:
        name = f"{self._job.project_name} {args['printer_model']}"
        return self._sessions.client().upload_project_file(
            args["request_id"], args["printer_model"], name, self._project_file
        )

    def _submit(self, args: dict[str, Any]) -> SubmissionResult:
        with self._submitting:
            self.result = self._sessions.client().submit(args["submission"])
        self.closed.set()
        return self.result

"""The printer models of the farm, by the names that OrcaSlicer and Orion use."""

from typing import NamedTuple


class PrinterModel(NamedTuple):
    short_name: str
    device_id: str


MODELS = {
    "Bambu Lab P1S": PrinterModel("P1S", "C12"),
    "Bambu Lab H2S": PrinterModel("H2S", "O1S"),
}

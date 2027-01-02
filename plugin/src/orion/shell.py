"""The first page of each window. It goes to the page of Orion when Orion answers."""

import json
from importlib.resources import files

PAGE_PLACEHOLDER = "__ORION_PAGE__"


def render_shell(page_url: str) -> str:
    template = files(__package__).joinpath("shell.html").read_text(encoding="utf-8")
    return template.replace(PAGE_PLACEHOLDER, json.dumps(page_url), 1)

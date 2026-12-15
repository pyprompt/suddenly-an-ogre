"""Read the branching gamebook from the bundled Ink source."""

import re
from dataclasses import dataclass
from pathlib import Path


OPENING = "intro"
INK_FILE = Path(__file__).with_name("upstream") / "ogre.ink"
KNOT = re.compile(r"==\s*(\w+)\s*")
# A few upstream diverts end with a stray period; it isn't part of the knot name.
CHOICE = re.compile(r"\*\s+\[(.+)\]\s*->\s*(\w+)\.?")


@dataclass(frozen=True)
class Choice:
    label: str
    target: str


@dataclass(frozen=True)
class Page:
    paragraphs: tuple[str, ...]
    choices: tuple[Choice, ...]
    ending: bool


def parse_ink(source: str) -> dict[str, Page]:
    """Handle the knots, labeled choices and end diverts used by ogre.ink."""
    pages: dict[str, Page] = {}
    key = OPENING
    paragraphs: list[str] = []
    choices: list[Choice] = []
    ending = False

    def finish_page() -> None:
        if key in pages:
            raise ValueError(f"Duplicate story page: {key}")
        if ending == bool(choices):
            raise ValueError(f"Page {key} must have choices or an ending, not both")
        pages[key] = Page(tuple(paragraphs), tuple(choices), ending)

    for raw_line in source.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("//"):
            continue
        if match := KNOT.fullmatch(line):
            finish_page()
            key = match[1]
            paragraphs.clear()
            choices.clear()
            ending = False
        elif match := CHOICE.fullmatch(line):
            choices.append(Choice(match[1], match[2]))
        elif line == "-> END":
            ending = True
        elif line.startswith(("=", "*", "->")):
            raise ValueError(f"Unsupported Ink syntax in {key}: {line}")
        else:
            paragraphs.append(line)
    finish_page()

    for key, page in pages.items():
        for choice in page.choices:
            if choice.target not in pages:
                raise ValueError(f"Page {key} leads to missing knot {choice.target}")
    return pages


def load_story() -> dict[str, Page]:
    return parse_ink(INK_FILE.read_text(encoding="utf-8-sig"))

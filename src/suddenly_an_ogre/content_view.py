"""A single-column reader sized for the smallest watch screens."""

import platform
from collections.abc import Callable
from functools import lru_cache, partial
from pathlib import Path

from views import (
    Alignment, Button, ButtonStyle, Font, HStack, Image, Rectangle,
    ScrollView, Spacer, Text, View, VStack, Window,
)

from suddenly_an_ogre.story import OPENING, Page, load_story


INK = "#111A16"
PANEL = "#22352B"
RULE = "#344B3E"
PAPER = "#F4EDDD"
MUTED = "#AABDB0"
GOLD = "#EBC282"
# A TV's text is nearly twice as large, and the button in focus grows by a tenth, past the page's text.
TV = platform.system() == "tvOS"
PAGE_WIDTH = 1360 if TV else 600
MARGIN = 80 if TV else 12
MARKER = 36 if TV else 20
COVER = Path(__file__).with_name("art") / "cover-forest.jpg"
SCENE_SYMBOLS = {
    "trail": "tree.fill",
    "canopy": "leaf.fill",
    "ogre": "eye.fill",
    "ending": "sparkles",
}

# Selected captions for landmarks and for the source's choice-only pages.
SCENES = {
    OPENING: ("The Healer’s Hut", "cabin"),
    "one": ("The Forest Path", "trail"),
    "two": ("A Stumble", "trail"),
    "three": ("In the Brush", "ogre"),
    "four": ("Above the Trail", "canopy"),
    "five": ("Broken Branches", "canopy"),
    "six": ("Suddenly, an Ogre", "ogre"),
    "seven": ("Caught on the Wind", "canopy"),
    "eight": ("Old Stories", "ogre"),
    "nine": ("A Closer Look", "canopy"),
    "ten": ("Out of Sight", "trail"),
    "eleven": ("From the Treetops", "canopy"),
    "twelve": ("Picking a Strategy", "ogre"),
    "fourteen": ("The Toll", "ogre"),
    "fifteen": ("Red Eyes", "canopy"),
    "twenty": ("An Offering", "ogre"),
    "seventytwo": ("A Bargain", "ogre"),
    "eighty": ("The Price of Passage", "ogre"),
    "eightyone": ("The Black Gates", "ending"),
    "seventy_cont": ("First Light", "ending"),
    "ninetyseven_cont": ("First Light", "ending"),
}


def scene_for(key: str, page: Page) -> tuple[str, str]:
    if key in SCENES:
        return SCENES[key]
    if page.ending:
        return "Journey’s End", "ending"
    prose = " ".join(page.paragraphs).casefold()
    if any(phrase in prose for phrase in ("tree top", "tree limb", "in the tree", "down the tree")):
        return "Among the Branches", "canopy"
    if "ogre" in prose or "club" in prose:
        return "The Encounter", "ogre"
    return "Through the Pines", "trail"


@lru_cache(maxsize=1)
def cover_bytes() -> bytes:
    return COVER.read_bytes()


def cover_image() -> View:
    picture = Image(cover_bytes())
    picture.scale_to_fit = True
    return picture.size(aspect_ratio=2.4).clip(Rectangle(corner_radius=12))


def masthead(step: int, scene: str) -> View:
    return HStack(
        Image.system(SCENE_SYMBOLS.get(scene, "book.closed.fill")),
        Text("DARK WOOD").bold(),
        Spacer(min_length=4),
        Text(f"{step:02d}")
            .monospaced()
            .padding(7, edges="horizontal")
            .padding(4, edges="vertical")
            .background(Rectangle(PANEL, corner_radius=6)),
        spacing=7,
    ).font(Font.CAPTION2).foreground(GOLD)


def section_label(title: str) -> View:
    return HStack(
        Text(title).font(Font.CAPTION2).bold().foreground(GOLD),
        Rectangle(RULE).size(height=1),
        spacing=8,
    )


def choice_button(
    label: str, action: Callable[[], None], marker: str | None = None,
) -> View:
    primary = marker is None
    parts: list[View] = []
    if marker is not None:
        parts.append(
            Text(marker)
                .font(Font.CAPTION2)
                .bold()
                .monospaced()
                .foreground(GOLD)
                .size(width=MARKER, height=MARKER)
                .background(Rectangle(INK, corner_radius=5))
        )
    parts.append(Text(label).font(Font.CALLOUT).align(Alignment.LEADING))
    if primary:
        parts.append(Image.system("chevron.right").font(Font.CAPTION2).foreground(INK))
    return Button(
        HStack(*parts, spacing=8)
            .foreground(INK if primary else PAPER)
            .padding(10, edges="horizontal")
            .padding(8, edges="vertical")
            .size(min_height=44)
            .background(Rectangle(GOLD if primary else PANEL, corner_radius=10)),
        action=action,
    ).button_style(ButtonStyle.PLAIN)


class Gamebook:
    def __init__(self) -> None:
        self.pages = load_story()
        self.window = Window(self.page_view(OPENING, 1))

    def follow(self, destination: str, step: int) -> None:
        self.window.push(self.page_view(destination, step))

    def page_view(self, key: str, step: int) -> View:
        page = self.pages[key]
        is_opening = key == OPENING
        caption, scene = scene_for(key, page)
        multiple = len(page.choices) > 1
        actions = [
            choice_button(
                "Enter the woods" if is_opening else choice.label,
                partial(self.follow, choice.target, step + 1),
                marker=chr(ord("A") + index) if multiple else None,
            )
            for index, choice in enumerate(page.choices)
        ]

        flow: list[View] = [masthead(step, scene)]
        if is_opening:
            flow.extend((
                Text("Suddenly an Ogre").font(Font.TITLE2).bold().foreground(PAPER),
                cover_image(),
                section_label(caption.upper()),
            ))
        else:
            flow.append(Text(caption).font(Font.TITLE3).bold().foreground(PAPER))
        if page.paragraphs:
            flow.append(VStack(
                *(Text(line).font(Font.BODY).foreground(PAPER) for line in page.paragraphs),
                alignment=Alignment.LEADING,
                spacing=8,
            ))
        if page.ending:
            flow.append(section_label("THE END"))
        else:
            if multiple:
                flow.append(section_label("WHAT DO YOU DO?"))
            flow.append(VStack(*actions, spacing=7))
        if is_opening:
            flow.append(Text("A TroyPress gamebook · CC BY-SA 4.0")
                .font(Font.CAPTION2).foreground(MUTED))

        return ScrollView(
            VStack(*flow, alignment=Alignment.LEADING, spacing=12)
                .padding(MARGIN, edges="horizontal")
                .padding(12, edges="top")
                .padding(16, edges="bottom")
                .size(max_width=PAGE_WIDTH)
        ).background(INK)

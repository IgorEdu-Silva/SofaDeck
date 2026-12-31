from PySide6.QtCore import QUrl

from .gamepad import EXTRA_LABELS, LABELS
from .paths import PACKAGE

FOLDER = PACKAGE / "botoes"
SHARED = {
    "l1": "l1", "r1": "r1", "l2": "l2", "r2": "r2", "l3": "l3", "r3": "r3",
    "up": "cima", "down": "baixo", "left": "esquerda", "right": "direita",
}
SHAPES = {**SHARED, "confirm": "cruz", "back": "circulo", "west": "quadrado", "north": "triangulo", "guide": "ps"}
FILES = {
    "xbox": ("xbox", {**SHARED, "confirm": "a", "back": "b", "west": "x", "north": "y", "select": "view", "start": "menu", "guide": "guia"}),
    "nintendo": ("nintendo", {
        **SHARED, "confirm": "a", "back": "b", "west": "y", "north": "x", "select": "menos", "start": "mais", "guide": "home"}),
    "sony": ("ps5", {**SHAPES, "select": "create", "start": "options"}),
    "ps4": ("ps4", {**SHAPES, "select": "share", "start": "options"}),
    "ps3": ("ps4", {**SHAPES, "select": "../ps3/select", "start": "../ps3/start"}),
}
ARROWS = {"▲": "up", "▼": "down", "◀": "left", "▶": "right"}


def drawings(family):
    folder, files = FILES[family]
    texts = {**{text: name for name, text in {**EXTRA_LABELS, **LABELS[family]}.items()}, **ARROWS}
    return {
        text: QUrl.fromLocalFile(str((FOLDER / folder / f"{files[name]}.svg").resolve())).toString()
        for text, name in texts.items()
    }


SYMBOLS = {family: drawings(family) for family in FILES}


def symbols(labels):
    return next((SYMBOLS[family] for family, shown in LABELS.items() if shown is labels), SYMBOLS["xbox"])

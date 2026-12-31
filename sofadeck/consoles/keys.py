import re

from evdev import ecodes as e

NAMES = {
    "ESCAPE": "ESC", "RETURN": "ENTER", "CTRL": "LEFTCTRL", "CONTROL": "LEFTCTRL", "CONTROL_L": "LEFTCTRL", "SHIFT": "LEFTSHIFT",
    "SHIFT_L": "LEFTSHIFT", "LEFT SHIFT": "LEFTSHIFT", "LEFT CTRL": "LEFTCTRL", "LEFT ALT": "LEFTALT", "ALT": "LEFTALT",
    "ALT_L": "LEFTALT", "PGUP": "PAGEUP", "PGDOWN": "PAGEDOWN", "PGDN": "PAGEDOWN", "DEL": "DELETE", "INS": "INSERT", "-": "MINUS",
    "=": "EQUAL", "[": "LEFTBRACE", "]": "RIGHTBRACE", ",": "COMMA", ".": "DOT", "`": "GRAVE", "/": "SLASH", ";": "SEMICOLON",
}
MODIFIERS = {"LEFTCTRL", "LEFTSHIFT", "LEFTALT"}
PLUS = "+"
TYPED = [
    e.KEY_LEFTSHIFT, e.KEY_LEFTALT, e.KEY_TAB, e.KEY_PAGEUP, e.KEY_PAGEDOWN, e.KEY_DELETE, e.KEY_INSERT, e.KEY_MINUS, e.KEY_EQUAL,
    e.KEY_LEFTBRACE, e.KEY_RIGHTBRACE, e.KEY_COMMA, e.KEY_DOT, e.KEY_GRAVE, e.KEY_SLASH, e.KEY_SEMICOLON, e.KEY_PAUSE,
    *(getattr(e, f"KEY_{name}") for name in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
    *(getattr(e, f"KEY_F{number}") for number in range(1, 13)),
]


def code_of(name):
    plain = name.strip().upper()
    code = getattr(e, f"KEY_{NAMES.get(plain, plain)}", None)
    return code if isinstance(code, int) else None


def combination(text):
    if not text:
        return []
    if text == PLUS:
        return [e.KEY_LEFTSHIFT, e.KEY_EQUAL]
    names = text[:-2].split(PLUS) + ["="] if text.endswith("++") else text.split(PLUS)
    codes = [code_of(name) for name in names]
    return codes if codes and None not in codes else []


def dolphin(expression):
    plain = re.sub(r"^@?\((.*)\)$", r"\1", expression.strip()).replace("`", "").replace("&", PLUS)
    return combination(PLUS.join(part.strip() for part in plain.split(PLUS)))

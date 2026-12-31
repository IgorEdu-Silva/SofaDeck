import re
from dataclasses import dataclass, replace

SWITCH, CHOICE, NUMBER, TEXT, FOLDER, FILE, ORIGINAL = "ligar", "escolha", "numero", "texto", "pasta", "arquivo", "original"
ON, OFF = "Ligado", "Desligado"


@dataclass(frozen=True)
class Option:
    name: str
    file: str = ""
    section: str = ""
    key: str = ""
    kind: str = ORIGINAL
    default: str = ""
    values: tuple = ()
    low: float = 0
    high: float = 0
    step: float = 1
    unit: str = ""
    decimals: int = 0
    detail: str = ""
    together: tuple = ()
    known: bool = True

    @property
    def place(self):
        return self.file, self.section, self.key

    @property
    def places(self):
        return [self.place, *((self.file, self.section, key) for key in self.together)]

    def shown(self, raw):
        if self.kind in (SWITCH, CHOICE):
            return next((label for value, label in self.values if value.lower() == raw.lower()), raw or "Padrão")
        if self.kind == NUMBER:
            try:
                number = float(raw)
            except ValueError:
                return raw or "Padrão"
            return f"{number:.{self.decimals}f}".replace(".", ",") + self.unit
        return raw or "Padrão"

    def after(self, raw, step):
        if self.kind in (SWITCH, CHOICE):
            words = [value.lower() for value, _ in self.values]
            place = words.index(raw.lower()) + step if raw.lower() in words else 0
            return self.values[place % len(self.values)][0]
        if self.kind == NUMBER:
            try:
                number = float(raw)
            except ValueError:
                number = float(self.default or 0)
            number = min(self.high, max(self.low, number + step * self.step))
            return f"{number:.{self.decimals}f}"
        return raw


@dataclass(frozen=True)
class Place:
    file: str = ""
    section: str = ""
    on: str = "true"
    off: str = "false"

    def switch(self, name, key, default=False, detail="", flipped=False, together=()):
        values = ((self.on, OFF), (self.off, ON)) if flipped else ((self.off, OFF), (self.on, ON))
        return Option(name, self.file, self.section, key, SWITCH, self.on if default else self.off, values, detail=detail, together=together)

    def choice(self, name, key, default, values, detail="", together=()):
        pairs = values.items() if isinstance(values, dict) else enumerate(values)
        shown = tuple((str(value), label) for value, label in pairs)
        return Option(name, self.file, self.section, key, CHOICE, str(default), shown, detail=detail, together=together)

    def number(self, name, key, default, low, high, step=1, unit="", detail="", decimals=0):
        return Option(
            name, self.file, self.section, key, NUMBER, f"{default:.{decimals}f}", low=low, high=high, step=step, unit=unit,
            decimals=decimals, detail=detail)

    def text(self, name, key, detail=""):
        return Option(name, self.file, self.section, key, TEXT, detail=detail)

    def folder(self, name, key, detail=""):
        return Option(name, self.file, self.section, key, FOLDER, detail=detail)

    def document(self, name, key, detail=""):
        return Option(name, self.file, self.section, key, FILE, detail=detail)


NUMBERED = re.compile(r"(?<![\w.])(-?\d+)\s*[=:]\s*([^,;)]+)")
LISTED = re.compile(r"Use: \[([\w-]+(?:, *[\w-]+)+)\]")


def choices_in(note, value):
    numbered = tuple((number, label.strip()) for number, label in NUMBERED.findall(note))
    if len(numbered) > 1 and value in dict(numbered):
        return numbered
    listed = LISTED.search(note)
    if listed:
        names = [name.strip() for name in listed.group(1).split(",")]
        return tuple((name, name) for name in ([value] if value not in names else []) + names)
    return ()


def original(name, detail=""):
    return Option(name, kind=ORIGINAL, detail=detail)


def found(file, section, key, value, note, words, default):
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", key.rpartition("\\")[2].replace("_", " ").replace("-", " ")).strip()
    base = Option(name[:1].upper() + name[1:], file, section, key, TEXT, value if default is None else default, detail=note, known=default is not None)
    if value.lower() in ("true", "false"):
        off, on = words
        return replace(base, kind=SWITCH, values=((off, OFF), (on, ON)))
    choices = choices_in(note, value)
    if choices:
        return replace(base, kind=CHOICE, values=choices)
    try:
        float(value)
    except ValueError:
        return base
    decimals = min(6, len(value.partition(".")[2])) if "." in value else 0
    return replace(base, kind=NUMBER, low=-2147483648, high=4294967295, decimals=min(decimals, 2), step=0.05 if decimals else 1)

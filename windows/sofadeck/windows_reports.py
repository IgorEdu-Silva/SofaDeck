import platform
import re

import PySide6

from . import reports
from .paths import PACKAGE

QUOTED_PATH = re.compile(r"(['\"“])[A-Za-z]:[\\/][^'\"”\n]*(['\"”])")
PLAIN_PATH = re.compile(r"\b[A-Za-z]:[\\/][^\s'\"”<>|]*")

clean_text = reports.clean


def clean(text):
    for package in (str(PACKAGE), PACKAGE.as_posix(), str(PACKAGE).replace("\\", "\\\\")):
        text = text.replace(package, "sofadeck")
    text = QUOTED_PATH.sub(r"\1(arquivo pessoal)\2", text)
    return clean_text(PLAIN_PATH.sub("(arquivo)", text))


def system():
    return (
        f"Sistema: Windows {platform.release()} ({platform.version()})\nPython: {platform.python_version()}\n"
        f"PySide6: {PySide6.__version__}")


def watch():
    reports.clean = clean
    reports._system = system
    reports.watch()

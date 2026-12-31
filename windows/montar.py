import array
import os
import re
import shutil
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "sofadeck"
BUILD = HERE / "build" / "codigo"
UNUSED = shutil.ignore_patterns("__pycache__", "kwin")
VOLUME = 0.35
ICON_SIZE = 256


def soften(path):
    with wave.open(str(path)) as sound:
        details = sound.getparams()
        samples = array.array("h", sound.readframes(details.nframes))
    with wave.open(str(path), "wb") as sound:
        sound.setparams(details)
        sound.writeframes(array.array("h", (int(sample * VOLUME) for sample in samples)).tobytes())


def write_icon(source, target):
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QGuiApplication, QIcon

    application = QGuiApplication(["montar", "-platform", "offscreen"])
    QIcon(str(source)).pixmap(QSize(ICON_SIZE, ICON_SIZE)).save(str(target), "ICO")
    del application


def write_version(target):
    version = re.fullmatch(r"v?(\d+(?:\.\d+)*)", os.environ.get("TAG", ""))
    if version:
        target.write_text(version.group(1), encoding="utf-8")


def main():
    shutil.rmtree(BUILD, ignore_errors=True)
    shutil.copytree(SOURCE, BUILD / "sofadeck", ignore=UNUSED)
    shutil.copytree(HERE / "sofadeck", BUILD / "sofadeck", ignore=UNUSED, dirs_exist_ok=True)
    shutil.copytree(HERE / "evdev", BUILD / "evdev", ignore=UNUSED)
    for sound in (BUILD / "sofadeck" / "sons").glob("*.wav"):
        soften(sound)
    write_version(BUILD / "sofadeck" / "versao.txt")
    write_icon(BUILD / "sofadeck" / "sofadeck.svg", BUILD / "sofadeck.ico")


if __name__ == "__main__":
    main()

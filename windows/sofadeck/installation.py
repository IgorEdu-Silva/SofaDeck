import os
import subprocess
import sys

from . import releases
from .bugs import REPOSITORY
from .paths import DATA_HOME, PACKAGE
from .releases import UpdateError

VERSION_FILE = PACKAGE / "versao.txt"
INSTALLER = "SofaDeck-Instalador.exe"
FOLDER = DATA_HOME / "sofadeck" / "atualizacao"
ARGUMENTS = ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/reabrir=1")


def version():
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def modified():
    return not getattr(sys, "frozen", False)


def _asset(release):
    return next((asset for asset in release["assets"] if asset["name"] == INSTALLER and asset["digest"]), None)


def available(release):
    return _asset(release) is not None


def size(release):
    return releases.megabytes(_asset(release)["size"])


def fetch(release, advanced, cancelled):
    try:
        FOLDER.mkdir(parents=True, exist_ok=True)
        releases.download(
            REPOSITORY, _asset(release), FOLDER / INSTALLER,
            lambda done, total: advanced(done * 100 // total, releases.megabytes(done)), cancelled)
    except OSError as error:
        raise UpdateError("Não consegui guardar o instalador") from error


def install(_release):
    try:
        subprocess.Popen(
            [str(FOLDER / INSTALLER), *ARGUMENTS], env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"},
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as error:
        raise UpdateError("Não consegui abrir o instalador") from error
    return False

import os
import re
import subprocess
import sys

from .bugs import REPOSITORY
from .paths import PACKAGE
from .releases import DOWNLOADS, DROPPED, OFFLINE, Cancelled, UpdateError

ROOT = PACKAGE.parent
TAG = re.compile(r"v?\d+(\.\d+)*")
PROGRESS = re.compile(rb"Receiving objects:\s+(\d+)%")
QUICK = 20
SETUP_LIMIT = 60
REFUSED = "A versão nova não abre neste computador. Pode faltar um pacote do sistema"


def _git(*arguments, limit=QUICK):
    return subprocess.run(
        ["git", "-C", str(ROOT), *arguments], check=True, capture_output=True, text=True, timeout=limit, stdin=subprocess.DEVNULL,
        env={**os.environ, "LC_ALL": "C", "GIT_TERMINAL_PROMPT": "0"}).stdout.strip()


def version():
    if not (ROOT / ".git").exists():
        return ""
    try:
        return _git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*").removeprefix("v")
    except (OSError, subprocess.SubprocessError):
        return ""


def modified():
    try:
        return bool(_git("status", "--porcelain", "--untracked-files=no"))
    except (OSError, subprocess.SubprocessError):
        return True


def available(release):
    return TAG.fullmatch(release["tag"]) is not None


def size(_release):
    return 0


def fetch(release, advanced, cancelled):
    reference = f"refs/tags/{release['tag']}"
    try:
        process = subprocess.Popen(
            ["git", "-C", str(ROOT), "fetch", "--progress", "--no-tags", f"{DOWNLOADS}/{REPOSITORY}.git", f"{reference}:{reference}"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            env={**os.environ, "LC_ALL": "C", "GIT_TERMINAL_PROMPT": "0"})
    except OSError as error:
        raise UpdateError("O git não está instalado") from error
    started, line = False, b""
    with process:
        while letter := process.stderr.read(1):
            if cancelled.is_set():
                process.terminate()
                raise Cancelled
            if letter not in b"\r\n":
                line += letter
                continue
            if match := PROGRESS.match(line):
                started = True
                advanced(int(match.group(1)), 0)
            line = b""
    if cancelled.is_set():
        raise Cancelled
    if process.returncode:
        raise UpdateError(DROPPED if started else OFFLINE)


def _opens():
    subprocess.run(
        [sys.executable, "-B", "-c", "import sofadeck.__main__"], check=True, capture_output=True, timeout=SETUP_LIMIT, cwd="/",
        env={**os.environ, "PYTHONPATH": str(ROOT)})


def install(release):
    try:
        before = _git("rev-parse", "HEAD")
        _git("merge", "--ff-only", release["tag"], limit=SETUP_LIMIT)
    except (OSError, subprocess.SubprocessError) as error:
        raise UpdateError("Não consegui trocar os arquivos do SofaDeck") from error
    try:
        _opens()
    except (OSError, subprocess.SubprocessError) as error:
        _git("reset", "--keep", before, limit=SETUP_LIMIT)
        raise UpdateError(REFUSED) from error
    try:
        subprocess.run(
            [str(ROOT / "instalar.sh")], capture_output=True, timeout=SETUP_LIMIT, stdin=subprocess.DEVNULL, start_new_session=True)
    except (OSError, subprocess.SubprocessError):
        pass
    return True

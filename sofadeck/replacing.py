import os
import re
import shutil
import zipfile
from pathlib import Path

from .releases import UpdateError

PARTIAL = ".sofadeck-parte"
STAGE = ".sofadeck-atualizacao"
PREVIOUS = ".sofadeck-anterior"
DISCARDED = ".sofadeck-descartar"
PROGRAM = b"\x7fELF"
PERSONAL = re.compile(r"portable(\.\w+)?|user|memstick", re.IGNORECASE)
WRONG = "O arquivo baixado não tem o programa esperado"
IN_USE = "Não consegui trocar os arquivos do programa"


def partial(target):
    return target.with_name(f".{target.name}{PARTIAL}")


def is_program(path):
    with path.open("rb") as file:
        return file.read(4) == PROGRAM


def replace_program(downloaded, target):
    fresh = downloaded
    try:
        if not is_program(downloaded):
            fresh = downloaded.with_name(f"{downloaded.name}-programa")
            with zipfile.ZipFile(downloaded) as package:
                files = [entry for entry in package.infolist() if not entry.is_dir()]
                chosen = next((entry for entry in files if entry.filename.lower().endswith(".appimage")), None) or next(
                    (entry for entry in files if Path(entry.filename).name == target.name), None)
                if not chosen:
                    raise UpdateError(WRONG)
                with package.open(chosen) as source, fresh.open("wb") as file:
                    shutil.copyfileobj(source, file)
        if not is_program(fresh):
            raise UpdateError(WRONG)
        shutil.copymode(target, fresh)
        os.replace(fresh, target)
    except zipfile.BadZipFile as error:
        raise UpdateError(WRONG) from error
    except OSError as error:
        raise UpdateError(IN_USE) from error
    finally:
        fresh.unlink(missing_ok=True)
        downloaded.unlink(missing_ok=True)


def recover(folder):
    previous = folder / PREVIOUS
    if previous.is_dir():
        for path in previous.rglob("*"):
            if path.is_file():
                os.replace(path, folder / path.relative_to(previous))
        shutil.rmtree(previous, ignore_errors=True)
    for name in (STAGE, DISCARDED):
        shutil.rmtree(folder / name, ignore_errors=True)


def replace_folder(downloaded, target, unpack):
    folder = target.parent
    stage, previous = folder / STAGE, folder / PREVIOUS
    moved, added = [], []
    try:
        recover(folder)
        stage.mkdir()
        unpack(downloaded, stage)
        program = next((path for path in stage.rglob("*") if path.is_file() and path.name.lower() == target.name.lower()), None)
        if not program:
            raise UpdateError(WRONG)
        for path in sorted(program.parent.rglob("*")):
            relative = path.relative_to(program.parent)
            if not path.is_file() or PERSONAL.fullmatch(relative.parts[0]):
                continue
            place = folder / relative
            place.parent.mkdir(parents=True, exist_ok=True)
            if place.exists():
                saved = previous / relative
                saved.parent.mkdir(parents=True, exist_ok=True)
                os.replace(place, saved)
                moved.append((saved, place))
            else:
                added.append(place)
            os.replace(path, place)
        if previous.is_dir():
            os.replace(previous, folder / DISCARDED)
    except (OSError, zipfile.BadZipFile) as error:
        for place in added:
            place.unlink(missing_ok=True)
        for saved, place in moved:
            os.replace(saved, place)
        shutil.rmtree(previous, ignore_errors=True)
        raise UpdateError(IN_USE) from error
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        downloaded.unlink(missing_ok=True)
        shutil.rmtree(folder / DISCARDED, ignore_errors=True)

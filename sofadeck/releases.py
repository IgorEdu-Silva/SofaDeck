import hashlib
import json
import re
import shutil
import urllib.error
import urllib.request
from datetime import datetime

API = "https://api.github.com/repos"
DOWNLOADS = "https://github.com"
HEADERS = {"User-Agent": "SofaDeck"}
TIMEOUT = 30
BLOCK = 1 << 18
SPARE = 3
VERSION = re.compile(r"(?<![\w.])v?\.?(\d+(?:\.\d+)+(?:-\d{3,})?|\d{4}[a-z]?(?!\w))")
SILENT = "O GitHub não respondeu"
OFFLINE = "Sem conexão com a internet"
DROPPED = "A internet caiu no meio do caminho"
MISMATCH = "O arquivo baixado não passou na conferência"
FULL = "Não há espaço livre no disco"


class UpdateError(Exception):
    pass


class Cancelled(Exception):
    pass


def version_in(text):
    match = VERSION.search(text)
    return match.group(1) if match else ""


def order(version):
    return [(int(number), letters) for number, letters in re.findall(r"(\d+)([a-z]?)", version)]


def newer(version, than):
    return order(version) > order(than)


def moment(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def date_text(when):
    return datetime.fromtimestamp(when).strftime("%d/%m/%Y")


def megabytes(size):
    return max(1, round(size / 1_000_000))


def _request(address):
    return urllib.request.urlopen(urllib.request.Request(address, headers=HEADERS), timeout=TIMEOUT)


def latest(repository, tag=""):
    address = f"{API}/{repository}/releases/{f'tags/{tag}' if tag else 'latest'}"
    try:
        with _request(address) as answer:
            found = json.load(answer)
        return {
            "tag": found["tag_name"], "notes": found.get("body") or "", "date": found["published_at"],
            "assets": [
                {"name": asset["name"], "size": asset["size"], "date": asset["updated_at"], "digest": asset.get("digest") or "",
                 "url": asset["browser_download_url"]}
                for asset in found["assets"]
            ],
        }
    except urllib.error.HTTPError as error:
        raise UpdateError(SILENT) from error
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise UpdateError(OFFLINE) from error


def file_digest(path):
    with open(path, "rb") as file:
        return f"sha256:{hashlib.file_digest(file, 'sha256').hexdigest()}"


def download(repository, asset, target, advanced, cancelled):
    if not asset["url"].startswith(f"{DOWNLOADS}/{repository}/releases/download/") or not asset["digest"].startswith("sha256:"):
        raise UpdateError(MISMATCH)
    if shutil.disk_usage(target.parent).free < asset["size"] * SPARE:
        raise UpdateError(FULL)
    seen = hashlib.sha256()
    done = 0
    try:
        with target.open("wb") as file:
            try:
                with _request(asset["url"]) as answer:
                    while block := answer.read(BLOCK):
                        if cancelled.is_set():
                            raise Cancelled
                        file.write(block)
                        seen.update(block)
                        done += len(block)
                        advanced(done, asset["size"])
            except urllib.error.HTTPError as error:
                raise UpdateError(SILENT) from error
            except (urllib.error.URLError, TimeoutError, ConnectionError, EOFError) as error:
                raise UpdateError(DROPPED if done else OFFLINE) from error
        if done < asset["size"]:
            raise UpdateError(DROPPED)
        if done != asset["size"] or f"sha256:{seen.hexdigest()}" != asset["digest"]:
            raise UpdateError(MISMATCH)
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def news(notes):
    part = re.search(r"^## Novidades\s*$(.*?)(?=^## |\Z)", notes.replace("\r\n", "\n"), re.MULTILINE | re.DOTALL)
    found = []
    for line in (part.group(1) if part else "").splitlines():
        text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)|[*`_]{1,2}", r"\1", line).strip()
        if line.startswith("### "):
            found.append({"title": text[4:], "items": []})
        elif line.startswith("- ") and found:
            found[-1]["items"].append(text[2:])
        elif line.startswith("- "):
            found.append({"title": text[2:], "items": []})
    return found

import os
import re
from pathlib import Path

from .. import search
from . import videos

LARGE = 300 << 20
YEAR = re.compile(r"(?<!\d)(?:19\d\d|20[0-2]\d)(?!\d)")
YEAR_IN_BRACKETS = re.compile(r"[(\[]((?:19|20)\d\d)[)\]]")
TAGS = re.compile(
    r"\b(?:2160p|1080p|720p|480p|4k|uhd|hdr|blu-?ray|bdrip|brrip|web-?dl|web-?rip|hdtv|hdrip|dvdrip|dvd|x26[45]|h\.?26[45]|hevc|"
    r"dual|dublado|dublada|legendado|legendada|nacional|remux|completo|completa)\b.*", re.IGNORECASE)
SEASON_FOLDER = re.compile(r"^(?:temporada|season|temp|s|t)[ ._-]*\d{1,2}$|^\d{1,2}[aªº]?[ ._-]*(?:temporada|season)$", re.IGNORECASE)
SEASON_ENDING = re.compile(
    r"[ -]*(?:\bs\d{1,2}(?:[ -]*s?\d{1,2})?|\b(?:temporada|season|temp)s?[ -]*\d{1,2}(?:[ -]*\d{1,2})?|\b\d{1,2}[aªº]?[ -]*(?:temporada|season))\b.*$", re.IGNORECASE)
EPISODE = re.compile(r"\bs(\d{1,2})[ ._-]*e(\d{1,3})(?!\d)|\b(\d{1,2})x(\d{2,3})\b|\b(?:epis[oó]dio|episode|ep|cap[ií]tulo|cap)[ ._-]*(\d{1,3})(?!\d)", re.IGNORECASE)
OPENING_NUMBER = re.compile(r"^(\d{1,3})(?=[ ._)-]+\D)|^(\d{1,3})$")
CLOSING_NUMBER = re.compile(r"^(.*?)[ ._#(-]*(?<!\d)(\d{1,3})\)?$")
PART = re.compile(r"\b(?:cd|dvd|disco|disc|parte|part|pt)[ ._-]*\d\b", re.IGNORECASE)
GENERIC = {
    "filme", "filmes", "movie", "movies", "cinema", "serie", "series", "anime", "animes", "desenho", "desenhos", "show", "shows",
    "video", "videos", "download", "downloads", "gravacao", "gravacoes", "captura", "capturas", "captures", "recordings", "screencasts",
    "obs", "camera", "dcim", "whatsapp video", "whatsapp", "backup", "anydesk", "nova pasta", "new folder", "desktop", "area de trabalho",
}


def name_and_year(folder_name):
    text = re.sub(r"[._]+", " ", folder_name)
    text = re.sub(r"\[[^\]]*\]", lambda found: found.group() if YEAR_IN_BRACKETS.fullmatch(found.group()) else " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    marked = YEAR_IN_BRACKETS.search(text)
    years = [found for found in YEAR.finditer(text) if found.start() > 0]
    chosen = marked if marked and marked.start() > 0 else years[-1] if years else None
    year = int(YEAR.search(chosen.group()).group()) if chosen else 0
    title = text[:chosen.start()] if chosen else text
    title = SEASON_ENDING.sub("", TAGS.sub("", title)).strip(" -([")
    return title or text, year


def number_of(stem):
    if found := EPISODE.search(stem):
        numbers = [int(part) for part in found.groups() if part]
        return "", numbers[-1]
    if found := OPENING_NUMBER.match(stem):
        return "", int(found.group(1) or found.group(2))
    if found := CLOSING_NUMBER.match(TAGS.sub("", stem).rstrip(" .-_[(")):
        return search.plain(found.group(1)), int(found.group(2))
    return None


def is_sequence(paths):
    groups = {}
    for path in paths:
        stem = Path(path).stem
        if not PART.search(stem) and (found := number_of(stem)):
            groups.setdefault(found[0], set()).add(found[1])
    numbers = max(groups.values(), key=len, default=set())
    return len(numbers) * 2 > len(paths) and any(number + 1 in numbers for number in numbers)


def size_of(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def separate(paths, roots):
    skipped = {os.path.normcase(os.path.realpath(root)) for root in roots}
    folders = {}
    for path in paths:
        folders.setdefault(str(Path(path).parent), []).append(path)
    movies, series, others = [], {}, []
    for folder, files in folders.items():
        place = Path(folder)
        season = bool(SEASON_FOLDER.match(place.name))
        owner = place.parent if season else place
        name, year = name_and_year(owner.name)
        if os.path.normcase(os.path.realpath(owner)) in skipped or search.plain(name) in GENERIC:
            others += files
        elif season or is_sequence(files):
            found = series.setdefault((str(place.parent), search.plain(name)), {"title": name, "year": year, "folders": []})
            found["folders"].append(folder)
        else:
            large = [path for path in files if size_of(path) >= LARGE]
            if large and (len(large) == 1 or all(PART.search(Path(path).stem) for path in large)):
                movies.append({"title": name, "year": year, "path": large[0]})
            else:
                others += files
    return (
        sorted(movies, key=lambda each: videos.natural(each["title"])),
        sorted(series.values(), key=lambda each: videos.natural(each["title"])), others)

import struct
from pathlib import Path

from .leveldb import Database, DamagedDatabase, varint

CACHES = (
    Path.home() / ".cache/spotify",
    Path.home() / ".var/app/com.spotify.Client/cache/spotify",
    Path.home() / "snap/spotify/common/.cache/spotify",
)
IMAGE = "https://i.scdn.co/image/"
LIST = b"!pl#slc#"
TRACK = b"!xmeta#cache#\x01*#"
PLAYLIST_URI = "spotify:playlist:"
TRACK_URI = "spotify:track:"
ATTEMPTS = 3
COVER_SIZE = 300
READ_ERRORS = (OSError, DamagedDatabase, IndexError, ValueError, struct.error)


def cache_folder():
    return next((cache for cache in CACHES if cache.is_dir()), CACHES[0])


def folder():
    found = [path for cache in CACHES for path in cache.glob("Users/*/primary.ldb") if path.is_dir()]
    return max(found, key=lambda path: path.stat().st_mtime, default=None)


def fields(message):
    found = {}
    position = 0
    while position < len(message):
        tag, position = varint(message, position)
        kind = tag & 7
        if kind == 0:
            value, position = varint(message, position)
        else:
            size = {1: 8, 5: 4}.get(kind)
            if size is None:
                if kind != 2:
                    raise ValueError
                size, position = varint(message, position)
            value = message[position:position + size]
            position += size
        found.setdefault(tag >> 3, []).append(value)
    return found


def text(message, number):
    return message.get(number, [b""])[0].decode(errors="replace")


def uri_key(prefix, uri):
    content = uri.encode()
    return prefix + bytes([len(content)]) + content + b"#"


def cover(album):
    groups = album.get(17)
    images = [fields(image) for image in fields(groups[0]).get(1, [])] if groups else []
    images = [image for image in images if image.get(1)]
    if not images:
        return ""
    best = min(images, key=lambda image: abs(image.get(3, [0])[0] - COVER_SIZE))
    return IMAGE + best[1][0].hex()


def read_track(database, uri):
    record = database.get(uri_key(TRACK, uri))
    if not record:
        return None
    wrapped = fields(record).get(2)
    if not wrapped:
        return None
    track = fields(fields(wrapped[0])[2][0])
    album = fields(track[3][0]) if track.get(3) else {}
    duration = track.get(7, [0])[0]
    return {
        "uri": uri, "title": text(track, 2),
        "artist": ", ".join(text(fields(artist), 2) for artist in track.get(4, [])),
        "seconds": ((duration >> 1) ^ -(duration & 1)) // 1000, "picture": cover(album),
    }


def item_uris(record):
    contents = record.get(5)
    return [text(fields(item), 1) for item in fields(contents[0]).get(3, [])] if contents else []


def read_playlist(database, uri):
    content = database.get(uri_key(LIST, uri))
    if not content:
        return None
    record = fields(content)
    attributes = fields(record[3][0]) if record.get(3) else {}
    uris = item_uris(record)
    tracks = [track for item in uris if item.startswith(TRACK_URI) and (track := read_track(database, item))]
    picture = IMAGE + attributes[3][0].hex() if attributes.get(3) else next(
        (track["picture"] for track in tracks if track["picture"]), "")
    return {
        "uri": uri, "title": text(attributes, 1), "picture": picture, "tracks": tracks,
        "complete": [track["uri"] for track in tracks] == uris,
    }


def read_playlists(source):
    database = Database(source)
    root = database.first_with(LIST, b":rootlist#")
    if not root:
        return []
    uris = [uri for uri in item_uris(fields(database.get(root))) if uri.startswith(PLAYLIST_URI)]
    playlists = [read_playlist(database, uri) for uri in uris]
    return [playlist for playlist in playlists if playlist and playlist["title"] and playlist["tracks"]]


def playlists():
    source = folder()
    if not source:
        return None
    for attempt in range(ATTEMPTS):
        try:
            return read_playlists(source)
        except READ_ERRORS:
            if attempt == ATTEMPTS - 1:
                return None

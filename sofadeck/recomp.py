import time

from .paths import DATA_HOME

HOME = DATA_HOME / "com.recomplauncher.app"
STALE_AFTER = 6 * 3600
SITE_IS_SLOW = "recomplauncher.com was slow"


def catalog_time():
    try:
        return (HOME / "cache/pc-catalog.json").stat().st_mtime
    except OSError:
        return 0


def catalog_is_stale():
    return time.time() - catalog_time() > STALE_AFTER


def trail_position():
    try:
        return (HOME / "launcher-trail.log").stat().st_size
    except OSError:
        return 0


def gave_up_on_site(position):
    try:
        with (HOME / "launcher-trail.log").open("rb") as file:
            file.seek(position)
            return SITE_IS_SLOW in file.read().decode(errors="replace")
    except OSError:
        return False

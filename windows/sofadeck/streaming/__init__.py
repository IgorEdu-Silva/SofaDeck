from .crunchyroll import Crunchyroll
from .netflix import Netflix
from .windows_vlc import WindowsVlc
from .windows_youtube import WindowsYouTube

LINUX_FOLDER = "~/.local/share/sofadeck"
WINDOWS_FOLDER = r"%LOCALAPPDATA%\sofadeck"

for service in (WindowsYouTube, Netflix, Crunchyroll):
    service.notice = tuple(line.replace(LINUX_FOLDER, WINDOWS_FOLDER) for line in service.notice)

SERVICES = {service.id: service for service in (WindowsYouTube, Netflix, Crunchyroll, WindowsVlc)}

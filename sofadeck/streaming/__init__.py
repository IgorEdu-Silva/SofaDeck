from .crunchyroll import Crunchyroll
from .netflix import Netflix
from .vlc import Vlc
from .youtube import YouTube

SERVICES = {service.id: service for service in (YouTube, Netflix, Crunchyroll, Vlc)}

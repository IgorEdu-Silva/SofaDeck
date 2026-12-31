import subprocess
import sys

from .paths import CONFIG_HOME, PACKAGE

SETTINGS = {"open_at_login", "open_on_connect", "shortcut", "guide_use"}
AUTOSTART = CONFIG_HOME / "autostart/sofadeck.desktop"
SERVICE = "sofadeck-controle.service"
SERVICE_FILE = CONFIG_HOME / "systemd/user" / SERVICE

AUTOSTART_CONTENT = f"""[Desktop Entry]
Type=Application
Name=SofaDeck
Exec=env "PYTHONPATH={PACKAGE.parent}" {sys.executable} -m sofadeck
Icon={PACKAGE / "sofadeck.svg"}
"""

SERVICE_CONTENT = f"""[Unit]
Description=Abre o SofaDeck pelo controle
PartOf=graphical-session.target
After=graphical-session.target

[Service]
Environment="PYTHONPATH={PACKAGE.parent}"
ExecStart={sys.executable} -m sofadeck.watcher
Restart=on-failure

[Install]
WantedBy=graphical-session.target
"""


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def systemctl(*arguments):
    subprocess.run(["systemctl", "--user", *arguments], check=True, capture_output=True, timeout=15)


def set_autostart(enabled):
    if enabled:
        write(AUTOSTART, AUTOSTART_CONTENT)
    else:
        AUTOSTART.unlink(missing_ok=True)


def set_watcher(enabled):
    if enabled:
        write(SERVICE_FILE, SERVICE_CONTENT)
        systemctl("daemon-reload")
        systemctl("enable", SERVICE)
        systemctl("restart", SERVICE)
    elif SERVICE_FILE.exists():
        systemctl("disable", "--now", SERVICE)
        SERVICE_FILE.unlink()
        systemctl("daemon-reload")


def apply(preferences):
    set_autostart(preferences.open_at_login)
    set_watcher(preferences.open_on_connect or bool(preferences.shortcut) or preferences.guide_opens)


def open_detached():
    subprocess.Popen([
        "systemd-run", "--user", "--collect", "--quiet", "--property=ExitType=cgroup",
        f"--setenv=PYTHONPATH={PACKAGE.parent}", sys.executable, "-m", "sofadeck",
    ])

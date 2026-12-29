import subprocess

OPTIONS = {"desligar": "/s", "reiniciar": "/r"}


def request(action):
    result = subprocess.run(
        ["shutdown", OPTIONS[action], "/t", "0"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return result.returncode == 0

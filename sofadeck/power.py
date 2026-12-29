from PySide6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage

METHODS = {"desligar": "logoutAndShutdown", "reiniciar": "logoutAndReboot"}


def request(action):
    shutdown = QDBusInterface("org.kde.Shutdown", "/Shutdown", "org.kde.Shutdown", QDBusConnection.sessionBus())
    return shutdown.call(METHODS[action]).type() == QDBusMessage.MessageType.ReplyMessage

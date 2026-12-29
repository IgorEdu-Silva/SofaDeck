import getpass

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from . import win32

SHELL = "sofadeck"
WATCHER = "sofadeck-controle"
WAIT = 1000


def address(name):
    return f"{name}-{getpass.getuser()}"


def is_open(name):
    socket = QLocalSocket()
    socket.connectToServer(address(name))
    return socket.waitForConnected(WAIT)


def send(name, message):
    socket = QLocalSocket()
    socket.connectToServer(address(name))
    if not socket.waitForConnected(WAIT):
        return False
    socket.write(message.encode())
    socket.waitForBytesWritten(WAIT)
    socket.disconnectFromServer()
    return True


class Instance(QObject):
    received = Signal(str)

    def __init__(self, name, parent=None):
        super().__init__(parent)
        self.name = name
        self.mutex = None
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._connected)

    def acquire(self):
        self.mutex = win32.kernel32.CreateMutexW(None, False, address(self.name))
        if win32.ctypes.get_last_error() == win32.ALREADY_EXISTS:
            self.release()
            return False
        return self.server.listen(address(self.name))

    def release(self):
        self.server.close()
        if self.mutex:
            win32.kernel32.CloseHandle(self.mutex)
            self.mutex = None

    def _connected(self):
        while socket := self.server.nextPendingConnection():
            socket.disconnected.connect(lambda socket=socket: self._read(socket))
            if socket.state() == QLocalSocket.LocalSocketState.UnconnectedState:
                self._read(socket)

    def _read(self, socket):
        message = bytes(socket.readAll().data()).decode(errors="replace")
        socket.deleteLater()
        if message:
            self.received.emit(message)

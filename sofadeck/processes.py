from PySide6.QtCore import QCoreApplication, QProcess

STOP_LIMIT = 500


def stop_with_application(owner):
    def stop():
        for process in owner.findChildren(QProcess):
            process.finished.disconnect()
            process.kill()
            process.waitForFinished(STOP_LIMIT)

    QCoreApplication.instance().aboutToQuit.connect(stop)

"""Owns the sync worker's thread: started after the first sign-in, stopped when the application closes."""

from __future__ import annotations

from PySide6.QtCore import QMetaObject, Qt, QThread

from stockflow.sync.worker import SyncWorker


class SyncRunner:
    def __init__(self, worker: SyncWorker) -> None:
        self.worker = worker
        self.thread = QThread()
        worker.moveToThread(self.thread)
        self.thread.started.connect(worker.start)

    def start(self) -> None:
        if not self.thread.isRunning():
            self.thread.start()

    def stop(self) -> None:
        if not self.thread.isRunning():
            return
        # stop() must run in the worker's thread; a blocking queued call waits for it
        QMetaObject.invokeMethod(self.worker, "stop", Qt.ConnectionType.BlockingQueuedConnection)
        self.thread.quit()
        self.thread.wait(5000)

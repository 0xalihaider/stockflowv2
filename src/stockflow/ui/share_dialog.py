"""The preview before WhatsApp opens: make the link, read the message, send it yourself."""

from __future__ import annotations

import sqlite3
from typing import Any

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services import share_service as share
from stockflow.ui.workers import run_in_background


class ShareDialog(QDialog):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, gateway: Any, doc_id: str, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.conn, self.session, self.gateway, self.doc_id = conn, session, gateway, doc_id
        self.setWindowTitle("Send via WhatsApp")
        self.resize(560, 420)
        self.days = QComboBox()
        for days in share.DAYS:
            self.days.addItem(f"{days} day{'s' if days > 1 else ''}", days)
        self.days.setCurrentIndex(share.DAYS.index(share.DEFAULT_DAYS))
        self.create_btn = self._button("Create secure link", self.make_link)
        self.revoke_btn = self._button("Stop earlier links", self.revoke)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("The message appears here after the link is made.")
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.copy_btn = self._button("Copy message", self.copy)
        self.open_btn = self._button("Open WhatsApp", self.open_whatsapp)
        top = QHBoxLayout()
        top.addWidget(QLabel("Link works for"))
        top.addWidget(self.days)
        top.addWidget(self.create_btn)
        top.addStretch(1)
        top.addWidget(self.revoke_btn)
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        bottom.addWidget(self.copy_btn)
        bottom.addWidget(self.open_btn)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.text)
        layout.addWidget(self.status)
        layout.addLayout(bottom)
        self._ready()

    def _button(self, text: str, slot: Any) -> QPushButton:
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(lambda: slot())
        return button

    def _ready(self) -> None:
        """Say why a link cannot be made, before anything is tried."""
        problem = ""
        try:
            share.require_ready(self.conn, self.session, self.doc_id)
            if self.gateway is None or self.session.user_id is None:
                problem = "No server is connected on this PC, so a secure link cannot be made."
            elif share.photos_waiting(self.conn, self.doc_id):
                self.status.setText("The receipt photo is still uploading. The link shows it once it has arrived.")
        except DomainError as exc:
            problem = str(exc)
        if problem:
            self.status.setText(problem)
        for button in (self.create_btn, self.revoke_btn):
            button.setEnabled(not problem)
        for button in (self.copy_btn, self.open_btn):
            button.setEnabled(bool(self.text.toPlainText()) and not problem)

    def make_link(self) -> None:
        days = self.days.currentData()
        gateway, user, doc_id = self.gateway, self.session.user_id, self.doc_id
        self.create_btn.setEnabled(False)
        self.status.setText("Making the link...")

        def done(link: str) -> None:
            self.text.setPlainText(share.message(self.conn, self.session, doc_id, link, days))
            self.status.setText("Anyone who has this link can view the entry until it expires or you stop it.")
            self.create_btn.setEnabled(True)
            for button in (self.copy_btn, self.open_btn):
                button.setEnabled(True)

        self._task = run_in_background(
            share.create_link,
            gateway.call_rpc,
            gateway.config.supabase_url,
            user,
            doc_id,
            days,
            on_result=done,
            on_error=self._failed,
        )

    def revoke(self) -> None:
        def done(count: int) -> None:
            self.text.clear()
            self.copy_btn.setEnabled(False)
            self.open_btn.setEnabled(False)
            self.status.setText(f"{count} link(s) stopped.")

        self._task = run_in_background(
            share.revoke_links,
            self.gateway.call_rpc,
            self.session.user_id,
            self.doc_id,
            on_result=done,
            on_error=self._failed,
        )

    def _failed(self, reason: str) -> None:
        self.create_btn.setEnabled(True)
        self.status.setText(f"Could not reach the server: {reason}")

    def copy(self) -> None:
        QGuiApplication.clipboard().setText(self.text.toPlainText())
        self.status.setText("Copied.")

    def open_whatsapp(self) -> None:
        url = QUrl.fromEncoded(share.whatsapp_url(self.text.toPlainText()).encode("ascii"))
        if not QDesktopServices.openUrl(url):
            self.copy()
            self.status.setText("WhatsApp could not be opened. The message is copied: paste it into WhatsApp.")

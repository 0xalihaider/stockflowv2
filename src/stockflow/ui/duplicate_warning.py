"""The possible-duplicate question (SYNC-25). The person can always save anyway."""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox, QWidget


def confirm_not_duplicate(parent: QWidget | None, matches: list[str]) -> bool:
    """True to go on saving. Asks only when `services.duplicates.find` returned something."""
    if not matches:
        return True
    answer = QMessageBox.question(
        parent,
        "Possible duplicate",
        "This looks like an entry that is already saved:\n\n" + "\n".join(matches) + "\n\nSave anyway?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return answer == QMessageBox.StandardButton.Yes

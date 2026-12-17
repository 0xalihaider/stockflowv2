"""Make an attached file ready for storage (SYNC-14). Slow: call it off the UI thread.

A picture is turned upright, shrunk to 1600 px on its longer side and saved as WebP quality 80 (ADR-0001). A PDF
(the PRD's Photo field allows one) is kept as it is. The file is named by the SHA-256 of its content.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QImageReader

from stockflow.domain.errors import ValidationError

MAX_SIDE = 1600
QUALITY = 80
MAX_BYTES = 5 * 1024 * 1024  # the server's bucket has the same limit
CONTENT_TYPES = {".webp": "image/webp", ".pdf": "application/pdf"}


@dataclass(frozen=True)
class Prepared:
    sha256: str
    path: Path
    size: int

    @property
    def content_type(self) -> str:
        return CONTENT_TYPES[self.path.suffix]


def _webp(source: Path) -> bytes:
    reader = QImageReader(str(source))
    reader.setAutoTransform(True)  # apply the EXIF rotation; the copy carries no EXIF
    reader.setDecideFormatFromContent(True)
    image = reader.read()
    if image.isNull():
        raise ValidationError("photo", "this file is not a picture or a PDF")
    if max(image.width(), image.height()) > MAX_SIDE:
        image = image.scaled(
            MAX_SIDE, MAX_SIDE, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        )
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "WEBP", QUALITY):  # type: ignore[call-overload]
        raise ValidationError("photo", "this picture could not be converted")
    return bytes(data.data())


def _read(source: Path) -> tuple[bytes, str]:
    try:
        with source.open("rb") as file:
            if file.read(5) != b"%PDF-":
                return _webp(source), ".webp"
            if source.stat().st_size > MAX_BYTES:
                raise ValidationError("photo", "the PDF is larger than 5 MB")
            file.seek(0)
            return file.read(), ".pdf"
    except OSError as exc:
        raise ValidationError("photo", "the file could not be read") from exc


def prepare(source: Path, store: Path) -> Prepared:
    data, suffix = _read(source)
    if len(data) > MAX_BYTES:
        raise ValidationError("photo", "the file is larger than 5 MB")
    digest = hashlib.sha256(data).hexdigest()
    target = store / digest[:2] / f"{digest}{suffix}"
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=target.parent)  # never leave a half-written file in place
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, target)
    return Prepared(digest, target, len(data))

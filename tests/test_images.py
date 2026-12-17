"""Photos are made small and named by their content before they are stored (SYNC-14)."""

import hashlib

import pytest
from PySide6.QtCore import QThread
from PySide6.QtGui import QColor, QImage, QImageIOHandler, QImageReader, QImageWriter

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.images import prepare
from stockflow.ui.workers import run_in_background


def jpeg(path, width, height, *, rotated=False):
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("steelblue"))
    writer = QImageWriter(str(path), b"jpeg")
    if rotated:  # as a phone held upright saves it: sideways pixels plus an EXIF note
        writer.setTransformation(QImageIOHandler.Transformation.TransformationRotate90)
    assert writer.write(image)
    return path


def test_a_large_rotated_photo_comes_out_upright_small_webp(tmp_path):
    source = jpeg(tmp_path / "bill.jpg", 4000, 2000, rotated=True)
    done = prepare(source, tmp_path / "store")

    reader = QImageReader(str(done.path))
    assert bytes(reader.format()) == b"webp"
    assert (reader.size().width(), reader.size().height()) == (800, 1600)
    digest = hashlib.sha256(done.path.read_bytes()).hexdigest()
    assert done.sha256 == digest and done.size == done.path.stat().st_size
    assert done.path == tmp_path / "store" / digest[:2] / f"{digest}.webp"
    assert done.content_type == "image/webp" and source.exists()


def test_small_photos_are_not_enlarged_and_the_same_photo_is_stored_once(tmp_path):
    source = jpeg(tmp_path / "small.jpg", 300, 200)
    first, second = prepare(source, tmp_path / "store"), prepare(source, tmp_path / "store")
    assert first == second and QImageReader(str(first.path)).size().width() == 300
    assert len([p for p in (tmp_path / "store").rglob("*") if p.is_file()]) == 1


def test_a_pdf_is_kept_as_it_is(tmp_path):
    source = tmp_path / "bill.pdf"
    source.write_bytes(b"%PDF-1.7\n%test\n")
    done = prepare(source, tmp_path / "store")
    assert done.path.suffix == ".pdf" and done.path.read_bytes() == source.read_bytes()
    assert done.content_type == "application/pdf"


@pytest.mark.parametrize("name", ["notes.jpg", "missing.jpg"])
def test_something_that_is_not_a_picture_is_refused(tmp_path, name):
    if name == "notes.jpg":
        (tmp_path / name).write_text("not a picture")
    with pytest.raises(ValidationError):
        prepare(tmp_path / name, tmp_path / "store")


def test_a_very_large_pdf_is_refused(tmp_path):
    source = tmp_path / "huge.pdf"
    source.write_bytes(b"%PDF-" + b"0" * (5 * 1024 * 1024))
    with pytest.raises(ValidationError, match="5 MB"):
        prepare(source, tmp_path / "store")


def test_it_runs_off_the_ui_thread(qtbot, tmp_path):
    source = jpeg(tmp_path / "a.jpg", 100, 100)
    threads = []

    def work():
        threads.append(QThread.currentThread())
        return prepare(source, tmp_path / "store")

    results = []
    task = run_in_background(work, on_result=results.append)
    qtbot.waitUntil(lambda: bool(results))
    assert task and threads[0] != QThread.currentThread() and results[0].path.exists()

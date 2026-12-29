"""--debug must not write HTTP headers (session tokens) to the log file."""

import logging

from stockflow.logging_setup import setup_logging


def test_debug_does_not_log_http_headers(tmp_path):
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    try:
        setup_logging(tmp_path, debug=True)
        for name in ("hpack.hpack", "httpcore.http2", "httpx"):
            logging.getLogger(name).debug("authorization: Bearer %s", "not-a-real-token")
        logging.getLogger("stockflow.test").debug("own debug line")
    finally:
        for handler in [h for h in root.handlers if h not in handlers]:
            root.removeHandler(handler)
            handler.close()
        root.setLevel(level)
    text = (tmp_path / "stockflow.log").read_text(encoding="utf-8")
    assert "own debug line" in text and "not-a-real-token" not in text

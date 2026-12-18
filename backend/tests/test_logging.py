"""Unit tests for structured logging system."""

import json
import logging
from pathlib import Path

from app.core.config import Settings
from app.core.logging import setup_logging


def test_json_logging_writes_valid_json(tmp_path: Path) -> None:
    log_path = tmp_path / "policymind.log"
    settings = Settings(
        app_env="test",
        log_level="INFO",
        log_format="json",
        log_file_path=str(log_path),
    )

    logger = setup_logging(settings)
    logger.info("Sprint 1 logging test")

    for handler in logging.getLogger().handlers:
        handler.flush()

    assert log_path.exists()
    lines = [line for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) >= 1
    parsed = json.loads(lines[-1])
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "Sprint 1 logging test"
    assert "timestamp" in parsed

    # Release file handlers before tmp_path cleanup on Windows
    for handler in logging.getLogger().handlers[:]:
        handler.close()
        logging.getLogger().removeHandler(handler)


def test_text_logging_format(tmp_path: Path) -> None:
    log_path = tmp_path / "policymind_text.log"
    settings = Settings(
        app_env="test",
        log_level="DEBUG",
        log_format="text",
        log_file_path=str(log_path),
    )

    logger = setup_logging(settings)
    logger.debug("Plain text log entry")

    for handler in logging.getLogger().handlers:
        handler.flush()

    content = log_path.read_text(encoding="utf-8")
    assert "DEBUG" in content
    assert "Plain text log entry" in content

    for handler in logging.getLogger().handlers[:]:
        handler.close()
        logging.getLogger().removeHandler(handler)

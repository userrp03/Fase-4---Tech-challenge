from __future__ import annotations

import json

import pytest

from medmonitor.config.log_setup import configure_logging, get_logger, redact_sensitive

pytestmark = pytest.mark.unit


def test_redacts_sensitive_fields() -> None:
    event = {
        "event": "calling azure",
        "azure_speech_key": "super-secret",
        "key": "also-secret",
        "access_token": "tok",
        "Authorization": "Bearer x",
    }

    result = redact_sensitive(None, "info", event)

    assert result["azure_speech_key"] == "***"
    assert result["key"] == "***"
    assert result["access_token"] == "***"
    assert result["Authorization"] == "***"
    assert result["event"] == "calling azure"


def test_does_not_redact_fields_that_merely_contain_the_word_key() -> None:
    event = {"event": "pose", "keypoints": 17, "monkey": "ok"}

    result = redact_sensitive(None, "info", event)

    assert result["keypoints"] == 17
    assert result["monkey"] == "ok"


def test_json_output_is_valid_and_redacted(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", json_output=True)

    get_logger("test").info("hello", patient_id="p1", azure_speech_key="super-secret")

    line = capsys.readouterr().out.strip()
    payload = json.loads(line)
    assert payload["event"] == "hello"
    assert payload["patient_id"] == "p1"
    assert payload["azure_speech_key"] == "***"
    assert "super-secret" not in line


def test_level_filters_lower_severity(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("WARNING", json_output=True)

    get_logger("test").info("quiet")
    get_logger("test").warning("loud")

    output = capsys.readouterr().out
    assert "quiet" not in output
    assert "loud" in output

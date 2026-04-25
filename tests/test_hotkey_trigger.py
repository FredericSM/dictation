from __future__ import annotations

import pytest

from dictation.adapters.triggers.pynput_hotkey import HoldKeyTrigger


def test_unknown_key_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Unknown pynput Key name"):
        HoldKeyTrigger({"not_a_real_key": "fr"})


def test_empty_mapping_raises_value_error() -> None:
    with pytest.raises(ValueError, match="at least one key mapping"):
        HoldKeyTrigger({})


def test_valid_keys_accepted() -> None:
    trigger = HoldKeyTrigger({"alt_r": "fr", "cmd_r": "en", "f5": None})
    assert len(trigger._mapping) == 3

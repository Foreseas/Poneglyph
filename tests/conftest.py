"""Keep the tests independent of the user configuration of the machine they run on."""

import pytest


@pytest.fixture(autouse=True)
def _isolated_user_config(tmp_path, monkeypatch):
    monkeypatch.setenv("PONEGLYPH_CONFIG_DIR", str(tmp_path / "no-user-config"))

"""An unexpected error in the Streamlit app shows no traceback and none of the error's own text (#461).

The React app showed "This page didn't load" and nothing else. Streamlit's default, client.showErrorDetails = "full",
shows the person the message and the stack trace, which can carry a database host, a path or part of a query. The
shipped config sets it to "none"; these tests check both the setting and what a person would see.
"""

import tomllib
from pathlib import Path

import pytest
from streamlit import config
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
CONFIG = tomllib.loads((ROOT / "streamlit_app" / ".streamlit" / "config.toml").read_text(encoding="utf-8"))

SECRET = "secret-db-host.internal refused the password for user ada"
FAILING_APP = f'raise RuntimeError("{SECRET}")'


@pytest.fixture
def shipped_client_options():
    """Streamlit's default for the option, then the [client] section of the shipped config.toml on top, as at start-up."""
    before = config.get_option("client.showErrorDetails")
    config.set_option("client.showErrorDetails", "full")  # Streamlit's own default
    for key, value in CONFIG.get("client", {}).items():
        config.set_option(f"client.{key}", value)
    yield
    config.set_option("client.showErrorDetails", before)


def test_the_shipped_config_hides_error_details():
    assert CONFIG.get("client", {}).get("showErrorDetails") == "none"


def test_an_unexpected_error_shows_neither_the_message_nor_a_traceback(shipped_client_options):
    at = AppTest.from_string(FAILING_APP).run()
    assert at.exception, "the app should have failed with the error"
    shown = at.exception[0]
    assert "secret-db-host" not in str(shown.value)
    assert not shown.stack_trace

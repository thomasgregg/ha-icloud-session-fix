"""Tests for Home Assistant."""

from pathlib import Path

# Alias httpx to httpx2 before any test module or fixture imports httpx
import homeassistant  # noqa: F401
from pytest_homeassistant import _paths

_paths.TESTS_DIR = Path(__file__).parent
_paths.CONFIG_DIR = _paths.TESTS_DIR / "testing_config"

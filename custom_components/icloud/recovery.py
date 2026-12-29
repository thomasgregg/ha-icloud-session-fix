"""Optional per-account recovery, without changing Home Assistant's entry schema."""

import shutil
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import STORAGE_KEY

CONF_RECOVER = "use_separate_session"


def session_key(entry_id: str) -> str:
    """Keep the original session directory intact during recovery."""
    return f"icloud_session_fix_{entry_id}"


def status(hass: HomeAssistant, entry_id: str) -> Store[dict[str, bool]]:
    """Only store a sign-in gate here. pyicloud manages its own session files."""
    return Store(hass, 1, f"{session_key(entry_id)}_status", private=True)


async def active_key(hass: HomeAssistant, entry_id: str) -> str:
    """Select the isolated directory only after explicit opt-in."""
    if await status(hass, entry_id).async_load() is not None:
        return session_key(entry_id)
    return STORAGE_KEY


async def async_forget(hass: HomeAssistant, entry_id: str) -> None:
    """Remove only this account's private recovery data on explicit deletion."""
    marker = status(hass, entry_id)
    if await marker.async_load() is None:
        return
    path = Path(marker.path).with_name(session_key(entry_id))
    try:
        await hass.async_add_executor_job(shutil.rmtree, path)
    except FileNotFoundError:
        pass
    await marker.async_remove()

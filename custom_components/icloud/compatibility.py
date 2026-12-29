"""Report the supported Core release through Home Assistant Repairs."""

from homeassistant.const import __version__ as CORE_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN

SUPPORTED_CORE = "2026.12.4"
ISSUE_ID = "icloud_session_fix_compatibility"


@callback
def async_check_version(hass: HomeAssistant) -> bool:
    """Warn before upgrading and refuse to authenticate on untested releases."""
    supported = CORE_VERSION == SUPPORTED_CORE
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_ID,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING if supported else ir.IssueSeverity.ERROR,
        breaks_in_ha_version="2026.12.5" if supported else None,
        translation_key="session_fix_active"
        if supported
        else "session_fix_unsupported",
        translation_placeholders={"version": CORE_VERSION},
        learn_more_url="https://github.com/thomasgregg/ha-icloud-session-fix#removal",
    )
    return supported

"""Guard iCloud setup and warn before leaving stable December Core releases."""

import json
import re
from importlib.metadata import version
from importlib.resources import files
from inspect import signature

from awesomeversion import AwesomeVersion, AwesomeVersionStrategy
from homeassistant.const import STATE_ON
from homeassistant.const import __version__ as CORE_VERSION
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import (
    TrackStates,
    async_track_point_in_utc_time,
    async_track_state_change_filtered,
)
from pyicloud import PyiCloudService

from .const import DOMAIN

PYICLOUD_VERSION = "2026.11.1"
ISSUE_ID = "icloud_session_fix_compatibility"
REMOVAL_URL = "https://github.com/thomasgregg/ha-icloud-session-fix#removal"


def is_supported_release(core: str) -> bool:
    """Accept stable December patches, excluding pre-release and local builds."""
    return re.fullmatch(r"2026\.12\.(?:0|[1-9][0-9]*)", core) is not None


def _runtime_compatible() -> bool:
    """Check the bundled dependency and call signatures without running them."""
    try:
        # The integration loader returns our override, not Core's own manifest.
        native = files("homeassistant.components").joinpath("icloud/manifest.json")
        manifest = json.loads(native.read_text(encoding="utf-8"))
        if (
            not isinstance(manifest, dict)
            or manifest.get("requirements") != [f"pyicloud=={PYICLOUD_VERSION}"]
            or version("pyicloud") != PYICLOUD_VERSION
        ):
            return False
        signature(PyiCloudService).bind(
            None,
            None,
            None,
            with_family=True,
            authenticate=False,
            refresh_interval=None,
            accept_terms=False,
        )
        signature(PyiCloudService._srp_authentication).bind(None, pause_2fa=False)
        signature(async_track_point_in_utc_time).bind(None, None, None)
        signature(async_track_state_change_filtered).bind(None, None, None)
    except AttributeError, ImportError, OSError, TypeError, ValueError:
        return False
    return True


async def async_check_version(hass: HomeAssistant) -> bool:
    """Guard setup, sign-in and reauthentication before contacting Apple."""
    reason = "session_fix_unsupported"
    if is_supported_release(CORE_VERSION):
        if await hass.async_add_executor_job(_runtime_compatible):
            return True
        reason = "session_fix_dependencies"
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_ID,
        is_fixable=False,
        severity=ir.IssueSeverity.ERROR,
        translation_key=reason,
        translation_placeholders={"version": CORE_VERSION},
        learn_more_url=REMOVAL_URL,
    )
    return False


@callback
def async_watch_core_update(hass: HomeAssistant) -> None:
    """Follow Supervisor's Core update entity, including late setup and renames."""
    registry = er.async_get(hass)

    @callback
    def update_notice(event: Event[EventStateChangedData] | None = None) -> None:
        entity_id = registry.async_get_entity_id(
            "update", "hassio", "home_assistant_core_version_latest"
        )
        if event and entity_id and event.data["entity_id"] != entity_id:
            return
        state = hass.states.get(entity_id) if entity_id else None
        latest = state.attributes.get("latest_version") if state else None
        if (
            state is None
            or state.state != STATE_ON
            or not isinstance(latest, str)
            or not latest
            or is_supported_release(latest)
        ):
            ir.async_delete_issue(hass, DOMAIN, ISSUE_ID)
            return
        ir.async_create_issue(
            hass,
            DOMAIN,
            ISSUE_ID,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            breaks_in_ha_version=(
                latest
                if AwesomeVersion(latest).strategy == AwesomeVersionStrategy.CALVER
                else None
            ),
            translation_key="session_fix_active",
            translation_placeholders={"version": latest},
            learn_more_url=REMOVAL_URL,
        )

    # Register once for the component, never once per account or login form.
    async_track_state_change_filtered(
        hass,
        TrackStates(all_states=False, entities=set(), domains={"update"}),
        update_notice,
    )
    update_notice()

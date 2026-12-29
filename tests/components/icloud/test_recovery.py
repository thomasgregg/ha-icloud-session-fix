"""Public recovery controls and upgrade warnings, with simulated accounts."""

from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from homeassistant.const import CONF_PASSWORD
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pyicloud.exceptions import (
    PyiCloud2FARequiredException,
    PyiCloudFailedLoginException,
)
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from requests import Response

from custom_components.icloud import compatibility, recovery
from custom_components.icloud.const import DOMAIN

from .const import MOCK_CONFIG, PASSWORD_2, USERNAME, USERNAME_2
from .test_account import _set_up_entry


async def test_two_accounts_and_interrupted_recovery(
    hass, freezer, mock_icloud_service
):
    """Only the account that opts in waits for manual authentication."""
    healthy = MockConfigEntry(
        domain=DOMAIN,
        data={**MOCK_CONFIG, "username": USERNAME_2},
        unique_id=USERNAME_2,
    )
    healthy.add_to_hass(hass)
    assert await hass.config_entries.async_setup(healthy.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    original = healthy.runtime_data.api
    with (
        patch(
            "custom_components.icloud.account.PyiCloudService",
            side_effect=PyiCloud2FARequiredException(USERNAME, Mock(spec=Response)),
        ) as startup,
        patch(
            "custom_components.icloud.config_flow.ManualSignIn",
            side_effect=PyiCloudFailedLoginException("refused"),
        ) as manual,
    ):
        entry = await _set_up_entry(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        (flow,) = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        flow_id = flow["flow_id"]
        for _ in range(2):
            form = await hass.config_entries.flow.async_configure(flow_id)
            assert form["step_id"] == "reauth_confirm"
        manual.assert_not_called()
        result = await hass.config_entries.flow.async_configure(
            flow_id, user_input={CONF_PASSWORD: "", recovery.CONF_RECOVER: True}
        )
        assert result["errors"] == {"password": "invalid_auth"}
        manual.assert_not_called()
        assert await recovery.active_key(hass, entry.entry_id) == DOMAIN
        result = await hass.config_entries.flow.async_configure(
            flow_id, user_input={CONF_PASSWORD: PASSWORD_2, recovery.CONF_RECOVER: True}
        )
        assert result["errors"] == {"password": "invalid_auth"}
        assert Path(manual.call_args.args[2]).name == recovery.session_key(
            entry.entry_id
        )
        assert await recovery.active_key(hass, healthy.entry_id) == DOMAIN
        assert healthy.runtime_data.api is original
        assert entry.data == MOCK_CONFIG
        hass.config_entries.flow.async_abort(flow_id)
        freezer.tick(timedelta(hours=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert entry.runtime_data.api is None
        assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        startup.assert_called_once()
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        startup.assert_called_once()
        manual.assert_called_once()
        assert len(hass.config_entries.flow.async_progress_by_handler(DOMAIN)) == 1
        assert healthy.runtime_data.api is original


@pytest.mark.parametrize(
    "version", ["2026.12.0", "2026.12.5", "2026.12.10", "2026.12.99"]
)
async def test_supported_patch(hass, version):
    """Future stable patch numbers work with the same dependencies and APIs."""
    with patch.object(compatibility, "CORE_VERSION", version):
        assert await compatibility.async_check_version(hass)
        assert not ir.async_get(hass).async_get_issue(DOMAIN, compatibility.ISSUE_ID)


@pytest.mark.parametrize(
    "version",
    [
        "2026.11.3",
        "2026.12",
        "2026.12.0b1",
        "2026.12.4.dev0",
        "2026.12.5rc1",
        "2026.12.5+local",
        "2026.12.05",
        "2026.12.5.1",
        "2027.1.0",
        "dev",
    ],
)
async def test_incompatible_core(hass, version):
    """Refuse entry setup and both login paths without contacting Apple."""
    with patch.object(compatibility, "CORE_VERSION", version):
        await _assert_blocked(hass, "session_fix_unsupported")


@pytest.mark.parametrize(
    "failure",
    ["changed_pin", "unreadable", "invalid", "installed", "login", "timer"],
)
async def test_incompatible_runtime(hass, failure, monkeypatch):
    """Refuse a December patch when its actual runtime cannot be verified."""
    monkeypatch.setattr(compatibility, "CORE_VERSION", "2026.12.5")
    if failure in ("changed_pin", "unreadable", "invalid"):
        resource = Mock()
        read = resource.return_value.joinpath.return_value.read_text
        if failure == "unreadable":
            read.side_effect = FileNotFoundError
        elif failure == "invalid":
            read.return_value = "{"
        else:
            read.return_value = '{"requirements":["pyicloud==2026.12.1"]}'
        monkeypatch.setattr(compatibility, "files", resource)
    elif failure == "installed":
        monkeypatch.setattr(compatibility, "version", lambda name: "2026.12.1")
    elif failure == "login":
        monkeypatch.setattr(
            compatibility.PyiCloudService, "_srp_authentication", lambda self: None
        )
    else:
        monkeypatch.setattr(compatibility, "async_track_point_in_utc_time", None)

    await _assert_blocked(hass, "session_fix_dependencies")


async def _assert_blocked(hass, reason):
    """Both sign-in paths and startup must stop before creating a client."""
    from custom_components.icloud import async_setup
    from custom_components.icloud.config_flow import IcloudFlowHandler

    with (
        patch("custom_components.icloud.account.PyiCloudService") as service,
        patch("custom_components.icloud.config_flow.ManualSignIn") as manual,
    ):
        assert not await async_setup(hass, {})
        issue = ir.async_get(hass).async_get_issue(DOMAIN, compatibility.ISSUE_ID)
        assert issue.translation_placeholders == {"version": compatibility.CORE_VERSION}
        assert issue.severity == ir.IssueSeverity.ERROR
        assert issue.translation_key == reason
        handler = IcloudFlowHandler()
        handler.hass = hass
        for step in (handler.async_step_user, handler.async_step_reauth):
            result = await step({})
            assert result["reason"] == "session_fix_unsupported"
        service.assert_not_called()
        manual.assert_not_called()


@pytest.mark.parametrize("already_loaded", [False, True])
async def test_core_update_notice(hass, already_loaded):
    """Recognize renamed Supervisor entities and changes after startup."""
    issues = ir.async_get(hass)
    registry = er.async_get(hass)
    core = registry.async_get_or_create(
        "update",
        "hassio",
        "home_assistant_core_version_latest",
        suggested_object_id="os",
    )
    if not already_loaded:
        compatibility.async_watch_core_update(hass)
    hass.states.async_set(
        "update.home_assistant_core_update", "on", {"latest_version": "2027.1.0"}
    )
    await hass.async_block_till_done()
    assert not issues.async_get_issue(DOMAIN, compatibility.ISSUE_ID)
    hass.states.async_set(core.entity_id, "on", {"latest_version": "2027.1.0"})
    if already_loaded:
        compatibility.async_watch_core_update(hass)
    await hass.async_block_till_done()
    issue = issues.async_get_issue(DOMAIN, compatibility.ISSUE_ID)
    assert issue.severity == ir.IssueSeverity.WARNING
    assert issue.breaks_in_ha_version == "2027.1.0"
    assert issue.translation_placeholders == {"version": "2027.1.0"}
    assert await compatibility.async_check_version(hass)
    assert issues.async_get_issue(DOMAIN, compatibility.ISSUE_ID)
    hass.states.async_set(core.entity_id, "on", {"latest_version": "2026.12.10"})
    await hass.async_block_till_done()
    assert not issues.async_get_issue(DOMAIN, compatibility.ISSUE_ID)
    hass.states.async_set(core.entity_id, "on", {"latest_version": "2027.1.0"})
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, compatibility.ISSUE_ID)
    hass.states.async_set(core.entity_id, "off", {"latest_version": "2027.1.0"})
    await hass.async_block_till_done()
    assert not issues.async_get_issue(DOMAIN, compatibility.ISSUE_ID)


async def test_forget_only_opted_in_account(hass, tmp_path):
    """Only remove storage owned by this override."""
    key = recovery.session_key("sample")
    other = tmp_path / "icloud"
    private = tmp_path / key
    for folder in (other, private):
        folder.mkdir()
        (folder / "sample").write_text("simulated")
    with patch.object(
        hass.config, "path", side_effect=lambda *args: str(tmp_path / args[-1])
    ):
        await recovery.async_forget(hass, "sample")
        assert (private / "sample").is_file()
        await recovery.status(hass, "sample").async_save({"confirmed": True})
        await recovery.async_forget(hass, "sample")
        assert not private.is_dir()
        assert (other / "sample").is_file()
        assert await recovery.active_key(hass, "sample") == DOMAIN

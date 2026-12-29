"""Local sign-in gate and storage isolation tests. No network."""

from datetime import timedelta
from pathlib import Path
from unittest.mock import PropertyMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD
from pyicloud.exceptions import PyiCloudFailedLoginException, PyiCloudServiceUnavailable
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.icloud import recovery as local
from custom_components.icloud.config_flow import (
    CONF_CODE_FROM_APPLE_DEVICE,
    CONF_REQUEST_NEW_CODE,
    CONF_VERIFICATION_CODE,
)
from custom_components.icloud.const import DOMAIN

from .const import MOCK_CONFIG, PASSWORD_2, USERNAME


async def blocked(hass):
    entry = MockConfigEntry(
        domain=DOMAIN, data=MOCK_CONFIG, entry_id="isolated_test", unique_id=USERNAME
    )
    entry.add_to_hass(hass)
    await local.status(hass, entry.entry_id).async_save({"confirmed": False})
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.runtime_data.api is None
    (flow,) = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert flow["step_id"] == "reauth_confirm"
    for _ in range(3):
        opened = await hass.config_entries.flow.async_configure(flow["flow_id"])
        assert opened["step_id"] == "reauth_confirm"
        assert not opened.get("errors")
    return entry, flow["flow_id"]


async def test_no_login_on_start_or_failed_reauth(hass, freezer):
    assert await local.active_key(hass, "unrelated") == DOMAIN
    with (
        patch("custom_components.icloud.account.PyiCloudService") as startup,
        patch(
            "custom_components.icloud.config_flow.ManualSignIn",
            side_effect=PyiCloudFailedLoginException("refused"),
        ) as manual,
    ):
        entry, flow = await blocked(hass)
        manual.assert_not_called()
        result = await hass.config_entries.flow.async_configure(
            flow, user_input={CONF_PASSWORD: PASSWORD_2}
        )
        assert result["errors"] == {"password": "invalid_auth"}
        manual.assert_called_once()
        refresh = await hass.config_entries.flow.async_configure(flow)
        assert not refresh.get("errors")
        manual.assert_called_once()
        assert (
            Path(manual.call_args.args[2]).name
            == local.session_key(entry.entry_id)
            != DOMAIN
        )
        assert entry.data == MOCK_CONFIG
        assert await local.status(hass, entry.entry_id).async_load() == {
            "confirmed": False
        }
        freezer.tick(timedelta(hours=8))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        startup.assert_not_called()
        manual.assert_called_once()


@pytest.mark.parametrize(
    ("mfa", "outage"), [(False, False), (True, False), (True, True)]
)
async def test_login_then_poll(hass, freezer, mock_icloud_service, mfa, outage):
    with patch("custom_components.icloud.config_flow.ManualSignIn") as manual:
        entry, flow = await blocked(hass)
        manual.assert_not_called()
        mock_icloud_service.assert_not_called()
        api = manual.return_value
        api.requires_2fa = mfa
        api.requires_2sa = False
        devices = mock_icloud_service.return_value.devices
        if outage:
            type(api).devices = PropertyMock(
                side_effect=[PyiCloudServiceUnavailable("offline"), devices]
            )
        else:
            api.devices = devices
        mock_icloud_service.return_value.requires_2sa = False
        result = await hass.config_entries.flow.async_configure(
            flow, user_input={CONF_PASSWORD: PASSWORD_2}
        )
        if mfa:
            assert result["step_id"] == "verification_code"
            assert await local.status(hass, entry.entry_id).async_load() == {
                "confirmed": False
            }
            mock_icloud_service.assert_not_called()

            def verify(code):
                api.requires_2fa = False
                return code == "123456"

            api.validate_2fa_code.side_effect = verify
            result = await hass.config_entries.flow.async_configure(
                flow,
                user_input={
                    CONF_VERIFICATION_CODE: "123456",
                    CONF_REQUEST_NEW_CODE: False,
                    CONF_CODE_FROM_APPLE_DEVICE: True,
                },
            )
        if outage:
            assert result["step_id"] == "reauth_confirm"
            assert result["errors"] == {"base": "cannot_connect"}
            assert result["data_schema"]({}) == {CONF_PASSWORD: ""}
            assert entry.data == MOCK_CONFIG
            assert await local.status(hass, entry.entry_id).async_load() == {
                "confirmed": False
            }
            mock_icloud_service.assert_not_called()
            result = await hass.config_entries.flow.async_configure(
                flow, user_input={CONF_PASSWORD: PASSWORD_2}
            )
        await hass.async_block_till_done(wait_background_tasks=True)
        if mfa:
            api.validate_2fa_code.assert_called_once_with("123456")
        assert result.get("reason") == "reauth_successful", result.get("step_id")
        assert entry.state is ConfigEntryState.LOADED
        assert await local.status(hass, entry.entry_id).async_load() == {
            "confirmed": True
        }
        assert entry.data[CONF_PASSWORD] == PASSWORD_2
        assert entry.unique_id == USERNAME
        assert len(hass.config_entries.async_entries(DOMAIN)) == 1
        manual.assert_called_once()
        mock_icloud_service.assert_called_once()
        assert Path(manual.call_args.args[2]).name == local.session_key(entry.entry_id)
        assert mock_icloud_service.call_args.args[2] == manual.call_args.args[2]
        api2 = mock_icloud_service.return_value
        with patch.object(api2.devices, "refresh") as refresh:
            freezer.tick(timedelta(minutes=5))
            async_fire_time_changed(hass)
            await hass.async_block_till_done(wait_background_tasks=True)
            refresh.assert_called_once_with(locate=False)


@pytest.mark.parametrize("accepted", [False, True])
async def test_preserve_apple_device_challenge(
    hass, tmp_path, accepted, mock_icloud_service
):
    """Use the installed library's public verification path with mocked delivery endpoints."""
    from pyicloud import PyiCloudService
    from pyicloud.exceptions import PyiCloudAPIResponseException

    def create():
        return PyiCloudService(
            USERNAME,
            PASSWORD_2,
            str(tmp_path),
            authenticate=False,
            refresh_interval=None,
        )

    api = await hass.async_add_executor_job(create)
    api._requires_mfa = True
    with (
        patch(
            "custom_components.icloud.account.PyiCloudService",
            return_value=mock_icloud_service.return_value,
        ) as startup,
        patch.object(
            PyiCloudService, "devices", mock_icloud_service.return_value.devices
        ),
        patch("custom_components.icloud.config_flow.ManualSignIn", return_value=api),
        patch.object(api, "_supports_trusted_device_bridge", return_value=True),
        patch.object(api, "_trusted_device_bridge") as bridge,
        patch.object(
            api,
            "_validate_trusted_device_code",
            side_effect=PyiCloudAPIResponseException("simulated rejection", 400),
        ) as legacy,
        patch.object(api, "trust_session") as trust,
        patch(
            "requests.Session.request", side_effect=AssertionError("unexpected network")
        ),
    ):
        bridge.start.return_value.uses_legacy_trusted_device_verifier = False
        bridge.validate_code.return_value = accepted
        mock_icloud_service.return_value.requires_2sa = False

        def trusted():
            api._requires_mfa = False
            api.data["hsaTrustedBrowser"] = True
            return True

        trust.side_effect = trusted
        entry, flow = await blocked(hass)
        assert await hass.async_add_executor_job(api.request_2fa_code)
        assert api.two_factor_delivery_method == "trusted_device"
        result = await hass.config_entries.flow.async_configure(
            flow, user_input={CONF_PASSWORD: PASSWORD_2}
        )
        assert result["step_id"] == "verification_code"
        result = await hass.config_entries.flow.async_configure(
            flow,
            user_input={
                CONF_VERIFICATION_CODE: "123456",
                CONF_REQUEST_NEW_CODE: False,
                CONF_CODE_FROM_APPLE_DEVICE: True,
            },
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        bridge.validate_code.assert_called_once()
        legacy.assert_not_called()
        if accepted:
            trust.assert_called_once()
            assert result.get("reason") == "reauth_successful", result.get("step_id")
            assert entry.state is ConfigEntryState.LOADED
            assert await local.status(hass, entry.entry_id).async_load() == {
                "confirmed": True
            }
        else:
            assert result["errors"] == {"base": "validate_verification_code"}
            trust.assert_not_called()
            startup.assert_not_called()
            assert await local.status(hass, entry.entry_id).async_load() == {
                "confirmed": False
            }

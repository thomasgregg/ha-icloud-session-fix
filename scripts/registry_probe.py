"""Simulate one boot. The roundtrip runner places this inside the test package."""

import json
import os
from pathlib import Path

import pytest
from homeassistant import loader
from homeassistant.const import Platform
from pytest_homeassistant.common import MockConfigEntry

from .const import DEVICE, LOCATION, USERNAME

data = Path(__file__).with_name("mockregistry.json")


@pytest.fixture(autouse=True)
def restore(hass_storage):
    if os.environ["STAGE"] != "0":
        hass_storage.update(json.loads(data.read_text()))


@pytest.mark.parametrize("load_registries", [False])
async def test_roundtrip(hass, hass_storage, icloud_service, devices_config_entry):
    integration = await loader.async_get_integration(hass, "icloud")
    assert integration.pkg_path == "custom_components.icloud"
    if os.environ["STAGE"] == "1":
        assert (
            Path((await integration.async_get_component()).__file__)
            .resolve()
            .is_relative_to(Path.cwd())
        )
    entry = MockConfigEntry(
        domain="icloud",
        entry_id="fixture_entry",
        unique_id=USERNAME,
        data={**devices_config_entry.data, "username": USERNAME},
    )
    entry.add_to_hass(hass)
    from homeassistant import bootstrap
    from homeassistant.helpers import area_registry as ar
    from homeassistant.helpers import category_registry as cr
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er
    from homeassistant.helpers import floor_registry as fr
    from homeassistant.helpers import issue_registry as ir
    from homeassistant.helpers import label_registry as lr

    dr.async_setup(hass)
    for module in (ar, cr, dr, er, fr, ir, lr):
        await module.async_load(hass)
    hass.data[bootstrap.DATA_REGISTRIES_LOADED] = None
    device_registry = dr.async_get(hass)
    entity_registry = er.async_get(hass)
    if os.environ["STAGE"] != "0":
        old = entity_registry.async_get("device_tracker.my_custom_phone")
        assert old
        device = device_registry.async_get(old.device_id)
        assert device
    else:
        device = device_registry.async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={("icloud", "device1")}
        )
        old = entity_registry.async_get_or_create(
            "device_tracker",
            "icloud",
            "device1",
            suggested_object_id="my_custom_phone",
            config_entry=entry,
            device_id=device.id,
        )
    icloud_service.devices.add({**DEVICE, "location": LOCATION})
    from unittest.mock import patch

    with patch("custom_components.icloud.PLATFORMS", [Platform.DEVICE_TRACKER]):
        if os.environ["STAGE"] == "1":
            from unittest.mock import Mock

            from pyicloud.exceptions import PyiCloud2FARequiredException
            from requests import Response

            from custom_components.icloud.config_flow import (
                CONF_CODE_FROM_APPLE_DEVICE,
                CONF_REQUEST_NEW_CODE,
                CONF_VERIFICATION_CODE,
            )

            with patch("custom_components.icloud.config_flow.ManualSignIn") as manual:
                with patch(
                    "custom_components.icloud.account.PyiCloudService",
                    side_effect=PyiCloud2FARequiredException(
                        USERNAME, Mock(spec=Response)
                    ),
                ):
                    await hass.config_entries.async_setup(entry.entry_id)
                    await hass.async_block_till_done(wait_background_tasks=True)
                (flow,) = hass.config_entries.flow.async_progress_by_handler("icloud")
                assert flow["step_id"] == "reauth_confirm"
                manual.assert_not_called()
                api = manual.return_value
                api.requires_2fa = True
                api.requires_2sa = False
                api.devices = icloud_service.devices
                result = await hass.config_entries.flow.async_configure(
                    flow["flow_id"],
                    user_input={"password": "test_pass", "use_separate_session": True},
                )
                assert result["step_id"] == "verification_code"

                def verify(code):
                    api.requires_2fa = False
                    return code == "123456"

                api.validate_2fa_code.side_effect = verify
                result = await hass.config_entries.flow.async_configure(
                    flow["flow_id"],
                    user_input={
                        CONF_VERIFICATION_CODE: "123456",
                        CONF_REQUEST_NEW_CODE: False,
                        CONF_CODE_FROM_APPLE_DEVICE: True,
                    },
                )
                assert result["reason"] == "reauth_successful"
                await hass.async_block_till_done(wait_background_tasks=True)
                manual.assert_called_once()
                assert (
                    Path(manual.call_args.args[2]).name
                    == "icloud_session_fix_fixture_entry"
                )
                assert entry.runtime_data._icloud_dir.path == manual.call_args.args[2]
                api.validate_2fa_code.assert_called_once_with("123456")
        else:
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done(wait_background_tasks=True)
    tracker = entity_registry.async_get("device_tracker.my_custom_phone")
    assert (
        tracker.id == old.id
        and tracker.device_id == device.id
        and tracker.config_entry_id == entry.entry_id
    )
    assert len(hass.config_entries.async_entries("icloud")) == 1
    assert hass.states.get(tracker.entity_id).attributes["battery"] == 80
    assert [s.entity_id for s in hass.states.async_all("device_tracker")] == [
        tracker.entity_id
    ]
    for registry in (device_registry, entity_registry):
        await registry._store.async_save(registry._data_to_save())
    data.write_text(
        json.dumps(
            {
                key: hass_storage[key]
                for key in ["core.entity_registry", "core.device_registry"]
            }
        )
    )
    print(
        integration.pkg_path,
        "retained",
        tracker.entity_id,
        tracker.id,
        tracker.device_id,
    )

import json
from importlib.metadata import version
from importlib.resources import files

from homeassistant import loader
from homeassistant.const import __version__

from custom_components.icloud import account, compatibility


async def test_real_override(hass):
    integration = await loader.async_get_integration(hass, "icloud")
    assert compatibility.is_supported_release(__version__)
    assert version("pytest-homeassistant") == __version__
    assert await compatibility.async_check_version(hass)
    native = files("homeassistant.components").joinpath("icloud/manifest.json")
    assert json.loads(native.read_text())["requirements"] == ["pyicloud==2026.11.1"]
    assert version("pyicloud") == "2026.11.1"
    assert not integration.is_built_in
    assert integration.pkg_path == "custom_components.icloud"
    assert str(integration.version) == "0.1.0rc3"
    component = await integration.async_get_component()
    assert component.IcloudAccount is account.IcloudAccount
    print("Verified override", integration.pkg_path, __version__, version("pyicloud"))


async def test_locked_new_setup_no_retries_for_day(hass, freezer):
    from datetime import timedelta
    from unittest.mock import Mock, patch

    from pyicloud.exceptions import PyiCloudAccountLockedException
    from pytest_homeassistant.common import async_fire_time_changed

    from .test_account import _reauth_flows, _set_up_entry

    with patch(
        "custom_components.icloud.account.PyiCloudService",
        side_effect=PyiCloudAccountLockedException(-20209, Mock()),
    ) as login:
        entry = await _set_up_entry(hass)
        for _ in range(288):
            freezer.tick(timedelta(minutes=5))
            async_fire_time_changed(hass)
            await hass.async_block_till_done(wait_background_tasks=True)
        login.assert_called_once()
        assert entry.runtime_data.api is None
        assert len(_reauth_flows(hass)) == 1

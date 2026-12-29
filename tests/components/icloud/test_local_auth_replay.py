"""Offline flow-level sign-in checks with synthetic state; no Apple network."""

from unittest.mock import MagicMock, patch
from urllib.parse import urlsplit

import pytest
import requests
from homeassistant.const import CONF_PASSWORD
from pyicloud import PyiCloudService
from pytest_homeassistant.common import MockConfigEntry

from custom_components.icloud.const import DOMAIN

from .const import MOCK_CONFIG, PASSWORD, USERNAME


@pytest.mark.parametrize("previous", [False, True])
async def test_local_reauth_replay(hass, tmp_path, previous):
    events = []

    def response(session, method, url, **kwargs):
        path = urlsplit(url).path
        events.append(path.rsplit("/", 1)[-1])
        res = requests.Response()
        res.url = url
        res.encoding = "utf-8"
        res.status_code = 200
        res.headers["Content-Type"] = "application/json"
        res._content = b"{}"
        if path.endswith("/accountLogin"):
            res.status_code = 421
        elif path.endswith("/authorize/signin"):
            res.headers["Content-Type"] = "text/html"
        elif path.endswith("/signin/init"):
            res.status_code = 400
            res._content = b'{"iteration":0,"serviceErrors":[{"code":"-900007","suppressDismissal":false}]}'
        else:
            raise AssertionError(path)
        return res

    def seed():
        api = PyiCloudService(
            USERNAME, PASSWORD, str(tmp_path), authenticate=False, refresh_interval=None
        )
        if previous:
            api.session.data.update(
                session_token="dummy", session_id="test-session", scnt="test"
            )
            api.session._save_session_data()

    entry = MockConfigEntry(
        domain=DOMAIN, data=MOCK_CONFIG, entry_id="offline", unique_id=USERNAME
    )
    entry.add_to_hass(hass)
    entry.runtime_data = MagicMock(
        api=None, async_run_find_my_job=hass.async_add_executor_job
    )
    with (
        patch.object(requests.Session, "request", response),
        patch("custom_components.icloud.config_flow.Store") as store,
    ):
        store.return_value.path = str(tmp_path)
        await hass.async_add_executor_job(seed)
        result = await entry.start_reauth_flow(hass)
        assert not events
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={CONF_PASSWORD: PASSWORD}
        )
        print(
            "prior state:",
            previous,
            "stages:",
            events,
            "form:",
            result.get("step_id"),
            "feedback:",
            result.get("errors"),
        )
        assert result["errors"] == {"base": "icloud_start_failed"}
        assert events == (["accountLogin"] if previous else []) + [
            "signin",
            "init",
            "init",
        ]
        assert result["step_id"] == "reauth_confirm"

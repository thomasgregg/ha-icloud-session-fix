"""Offline behavior of the pinned Find My client over simulated time."""

from datetime import timedelta
from unittest.mock import MagicMock, Mock, patch

import pytest
from homeassistant.util.dt import utcnow
from pyicloud.exceptions import PyiCloudAuthRequiredException
from pyicloud.services.findmyiphone import FindMyiPhoneServiceManager
from pytest_homeassistant.common import async_fire_time_changed

from .const import DEVICE, USER_INFO, USERNAME
from .test_account import _set_up_entry


@pytest.mark.parametrize("idle", [8, 17])
@pytest.mark.parametrize("keep", [True, False])
async def test_window(hass, freezer, idle, keep):
    last = utcnow()
    events = []
    rejected = []
    session = MagicMock()
    session.cookies = {"X-APPLE-WEBAUTH-TOKEN": "offline-session"}

    def post(url, params, json):
        nonlocal last
        now = utcnow()
        if (now - last) >= timedelta(minutes=idle) and "refreshClient" in url:
            rejected.append(now)
            raise PyiCloudAuthRequiredException(USERNAME, Mock())
        last = now
        events.append(
            (
                now,
                bool(json["clientContext"].get("shouldLocate")),
                url.rsplit("/", 1)[1],
            )
        )
        resp = Mock()
        resp.json.return_value = {
            "serverContext": {"server": "local"},
            "userInfo": USER_INFO,
            "content": [dict(DEVICE)],
        }
        return resp

    session.post.side_effect = post
    manager = FindMyiPhoneServiceManager(
        "https://mock.invalid",
        "https://mock.invalid",
        session,
        {},
        with_family=True,
        refresh_interval=None,
    )
    api = MagicMock(
        requires_2fa=False, requires_2sa=False, devices=manager, session=session
    )
    interval = timedelta(minutes=5 if keep else 30)
    with (
        patch("custom_components.icloud.account.PyiCloudService", return_value=api),
        patch("custom_components.icloud.account.FIND_MY_KEEP_ALIVE_INTERVAL", interval),
    ):
        entry = await _set_up_entry(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        for i in range(96):
            freezer.tick(timedelta(minutes=5))
            async_fire_time_changed(hass)
            await hass.async_block_till_done(wait_background_tasks=True)
        assert manager._monitor is None
        locates = sum(1 for event in events if event[1])
        print(
            f"keep={keep} idle={idle} min accepted={len(events)} active_locates={locates} HA_auth_checks={api.authenticate.call_count} idle_rejections={len(rejected)} library_reauth_calls={session.service.authenticate.call_count}"
        )
        assert api.authenticate.call_count == 16
        assert session.service.authenticate.call_count == (0 if keep else 16)
        assert len(rejected) == (0 if keep else 16)
        if keep:
            assert locates == 16
            assert len(events) == 97
        assert await hass.config_entries.async_unload(entry.entry_id)
        freezer.tick(timedelta(hours=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        assert api.authenticate.call_count == 16
        assert utcnow() - last >= timedelta(hours=1)

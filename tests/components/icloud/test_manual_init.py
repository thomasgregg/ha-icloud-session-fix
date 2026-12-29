"""Replay a user-initiated iCloud sign-in with no external requests."""

import json
from unittest.mock import patch
from urllib.parse import urlsplit

import pytest
import requests
from homeassistant.const import CONF_PASSWORD
from pyicloud import PyiCloudService

from custom_components.icloud import recovery

from .const import PASSWORD  # noqa: TID251
from .test_isolation import blocked  # noqa: TID251

REFUSAL = {
    "iteration": 0,
    "serviceErrors": [{"code": "-900007", "suppressDismissal": False}],
}
LOCK = {"serviceErrors": [{"code": "-20209"}]}
ACCEPT = {
    "salt": "AQID",
    "b": "Ag==",
    "c": "mock",
    "iteration": 1000,
    "protocol": "s2k",
}


@pytest.mark.parametrize(
    ("results", "expected"),
    [
        ([(400, REFUSAL), (200, ACCEPT)], "verification_code"),
        ([(200, ACCEPT)], "verification_code"),
        ([(400, REFUSAL), (400, REFUSAL)], "icloud_start_failed"),
        ([(400, REFUSAL), (403, LOCK)], "account_locked"),
        ([(403, LOCK)], "account_locked"),
        (
            [(400, {"serviceErrors": [{"code": "-900007"}, {"code": "-20209"}]})],
            "account_locked",
        ),
        ([(400, {"serviceErrors": [{"code": "-20101"}]})], "invalid_auth"),
        ([(429, REFUSAL)], "invalid_auth"),
        ([(400, {**REFUSAL, "iteration": 1})], "invalid_auth"),
        ([(400, {**REFUSAL, "iteration": False})], "invalid_auth"),
        ([(400, {**REFUSAL, "iteration": 0.0})], "invalid_auth"),
        ([(400, {**REFUSAL, "iteration": "0"})], "invalid_auth"),
        ([(400, {**REFUSAL, "iteration": None})], "invalid_auth"),
        ([(400, "retry_after")], "invalid_auth"),
        (
            [(200, ACCEPT), (401, {"serviceErrors": [{"code": "-20101"}]})],
            "invalid_auth",
        ),
        ([(400, "malformed")], "invalid_auth"),
        ([(400, {"serviceErrors": None})], "invalid_auth"),
        (
            [(400, {"serviceErrors": [{"code": "-900007"}, {"code": "-1"}]})],
            "invalid_auth",
        ),
        ([(400, REFUSAL), (200, ACCEPT), (400, REFUSAL)], "invalid_auth"),
    ],
)
async def test_manual_init(hass, tmp_path, results, expected):
    """Check the exact request sequence and the resulting HA form."""
    events = []
    responses = iter(results)

    def reply(session, method, url, **kwargs):
        path = urlsplit(url).path.rsplit("/", 1)[-1]
        events.append(path)
        res = requests.Response()
        res.url = url
        res.encoding = "utf-8"
        res.headers["Content-Type"] = "application/json"
        if path == "signin":
            res.status_code = 200
            res._content = b""  # noqa: SLF001
        elif path in ("init", "complete"):
            if path == "init" and events.count("init") == 2:
                assert kwargs["headers"]["scnt"] == "next-step"
            res.status_code, body = next(responses, (409, {"authType": "hsa2"}))
            if body == "retry_after":
                res.headers["Retry-After"] = "120"
                body = REFUSAL
            res.headers["scnt"] = "next-step"
            res._content = (  # noqa: SLF001
                json.dumps(body).encode() if isinstance(body, dict) else b"not-json"
            )
        else:
            raise AssertionError(path)
        return res

    with (
        patch.object(requests.Session, "request", reply),
        patch("custom_components.icloud.config_flow.Store") as store,
        patch.object(PyiCloudService, "_get_mfa_auth_options", return_value={}),
        patch.object(PyiCloudService, "request_2fa_code", return_value=True),
    ):
        store.return_value.path = str(tmp_path)
        _entry, flow = await blocked(hass)
        assert not events
        result = await hass.config_entries.flow.async_configure(
            flow, user_input={CONF_PASSWORD: PASSWORD}
        )
        if expected == "verification_code":
            assert result["step_id"] == expected
        else:
            assert expected in result["errors"].values()
        assert events == ["signin"] + ["init"] * (
            1 + int(len(results) > 1 and results[0][0] == 400)
        ) + ["complete"] * int((200, ACCEPT) in results)
        assert await recovery.status(hass, _entry.entry_id).async_load() == {
            "confirmed": False
        }
        hass.config_entries.flow.async_abort(flow)

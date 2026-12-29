"""One bounded retry of Apple's sign-in initialization for pyicloud 2026.11.1."""

import logging
from typing import Any

from pyicloud import PyiCloudService
from pyicloud.exceptions import (
    PyiCloudAccountLockedException,
    PyiCloudAPIResponseException,
    PyiCloudFailedLoginException,
)
from requests import Response

_LOGGER = logging.getLogger(__name__)
_AUTH = "https://idmsa.apple.com/appleauth/auth"


class SignInStartFailed(PyiCloudFailedLoginException):
    """Apple refused initialization before the password could be checked."""


def _initial_refusal(error: PyiCloudFailedLoginException) -> bool:
    """Require the exact single error on the initial endpoint, never a lock."""
    cause = error.__cause__
    if isinstance(error, PyiCloudAccountLockedException) or not isinstance(
        cause, PyiCloudAPIResponseException
    ):
        return False
    response = cause.response
    if (
        response is None
        or response.status_code != 400
        or response.url != f"{_AUTH}/signin/init"
        or "Retry-After" in response.headers
    ):
        return False
    try:
        body = response.json()
    except ValueError:
        return False
    if not isinstance(body, dict):
        return False
    iteration = body.get("iteration")
    if type(iteration) is not int or iteration != 0:
        return False
    errors = body.get("serviceErrors")
    return (
        isinstance(errors, list)
        and len(errors) == 1
        and isinstance(errors[0], dict)
        and str(errors[0].get("code")) == "-900007"
    )


class ManualSignIn(PyiCloudService):
    """Allow one initialization retry during interactive setup or reauthentication."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Limit recovery to the interactive constructor, never background work."""
        self._manual_start = kwargs.get("authenticate", True)
        try:
            super().__init__(*args, **kwargs)
        finally:
            self._manual_start = False

    def _srp_authentication(self, pause_2fa: bool = False) -> bool:
        if not self._manual_start:
            return super()._srp_authentication(pause_2fa=pause_2fa)
        self._manual_start = False
        # The pinned library combines opening the sign-in page and initializing
        # the login. Reuse just the successful GET within this call, so a second
        # GET cannot reset Apple's continuation header. All POSTs, authentication
        # and verification remain in pyicloud. No shared/global request changes.
        session = self.session
        original_get = session.get
        page: Response | None = None

        def get_page(url: str, **kwargs: Any) -> Response:
            nonlocal page
            if url != f"{_AUTH}/authorize/signin":
                return original_get(url, **kwargs)
            if page is None:
                page = original_get(url, **kwargs)
            return page

        session.get = get_page
        try:
            try:
                return super()._srp_authentication(pause_2fa=pause_2fa)
            except PyiCloudFailedLoginException as exc:
                if not _initial_refusal(exc) or page is None or page.status_code != 200:
                    raise
            _LOGGER.info(
                "Apple returned -900007. Repeating sign-in initialization once"
            )
            try:
                return super()._srp_authentication(pause_2fa=pause_2fa)
            except PyiCloudFailedLoginException as exc:
                if not _initial_refusal(exc):
                    raise
                raise SignInStartFailed(
                    "Apple refused sign-in initialization twice"
                ) from None
        finally:
            del session.get

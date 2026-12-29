# Changes from Home Assistant Core

The baseline is [Apple iCloud in Core 2026.12.4](https://github.com/home-assistant/core/tree/2026.12.4/homeassistant/components/icloud). The component retains the `icloud` domain, config-entry version, platform names, device identifiers, tracker unique IDs and `pyicloud==2026.11.1` dependency. It uses Home Assistant's config flow, verification forms, translated strings and Repairs.

## 1.0.0

First stable release for compatible Home Assistant Core 2026.12.x installations. It includes the sign-in retry, verification fixes, five-minute Find My session refresh and update warnings. The packaged integration is unchanged from the last release candidate apart from its version. Existing entries and session files require no migration.

## Release candidate 3 (0.1.0rc3)

- Accept stable December 2026 patches automatically. Use the same rule for setup and Supervisor update warnings.
- Check the bundled and installed pyicloud dependency and selected API signatures in the executor before setup and interactive sign-in. A failed check blocks sign-in and raises a repair error.
- Keep the tested versions separate from the runtime rule. The suite simulates later patch numbers with both compatible and incompatible environments.
- Prevent overlapping password submissions from replacing a pending sign-in. The first request owns the session waiting for verification.

## Beta 5

- If Apple reports an account lock during sign-in, a device command or verification, Home Assistant discards the session. Closing the form leaves automatic sign-in paused until the entry reloads or Home Assistant restarts.
- When several manual updates are waiting behind one verification request, Home Assistant gives the first one a chance to recover. If recovery fails, the remaining updates leave verification to you.
- A cached device list cannot finish sign-in while an update is waiting to resolve a verification request. The original prompt remains available if Apple rejects the replacement session during login or the first device refresh.
- If you close a sign-in form after a connection error, passive refresh can resume at the next five-minute check. The original location deadline stays in place.

The library can retry authentication after a session rejection, even during a passive refresh. These changes do not guarantee that Apple will keep an account unlocked.

## Beta 4

- A location update can leave Apple waiting for two-step verification even when the update returns normally. Home Assistant now asks you to select a trusted device. If Apple also reports two-factor authentication, you get the code form.
- If a manual update overlaps a verification request, a replacement login alone cannot dismiss the prompt. Home Assistant keeps the original session available for verification until the replacement reads devices successfully or presents its own challenge. An explicit account lock still stops recovery.
- Tests use Home Assistant service calls and simulated time to cover queued updates, cancellation, outages, account locks and the session that receives a verification code.

## Beta 3

- After Apple accepts a code, a failed device lookup could reopen the initial setup form with the account credentials filled in. The [Core follow-up](https://github.com/thomasgregg/core/commit/809864c64408292445bb9d2a93ab7508ff3715a2) resumes reauthentication with a blank password. Initial setup is unchanged.
- The existing entry stays untouched until the lookup succeeds. Opening the form or submitting an empty password does not retry the lookup. Entering the same password can reuse the verified session.
- Tests cover a replacement password, a challenge on an active session and the optional separate session. The last case also checks that automatic sign-in stays paused until recovery succeeds.

## Beta 2

- If the trusted-device list fails to load, the reauthentication form starts with a blank password. Reopening it or submitting an empty password leaves the active session alone. An existing verification challenge can still open directly.
- A manual sign-in can retry initialization once for Apple error `-900007` only when the iteration count is the integer `0`. Values such as `false`, `0.0`, `"0"` and `null` do not qualify.
- The five-minute timer, separate-session option and supported versions are unchanged.

## Upstream work

| Area | Behaviour | Source |
| --- | --- | --- |
| Explicit account lock | Skip the extra session recovery attempt when Apple reports a lock. | [Core #199968](https://github.com/home-assistant/core/pull/199968) |
| Idle Find My sessions | One Home Assistant timer schedules passive refreshes every five minutes between longer location polls. These requests use `locate=False`. They add network activity without requesting additional location fixes. | [Core #200194](https://github.com/home-assistant/core/pull/200194) |
| Sign-in initialization | In a manual sign-in, retry initialization once for HTTP 400 with an integer iteration count of zero and the single service error `-900007`. Respect `Retry-After`. The retry adds no password submission or code validation. | [pyicloud #643](https://github.com/timlaing/pyicloud/pull/643) |
| Reauthentication | Opening the password form does not submit stored credentials. Home Assistant rejects empty passwords locally and preserves an active trusted-device challenge. You can still switch from SMS to a device code. | [Core #200194](https://github.com/home-assistant/core/pull/200194) · [Implementation](custom_components/icloud/config_flow.py) |
| Separate session recovery (override only) | Offer separate session storage per affected account and stop automatic sign-in while recovery is pending. | [Recovery](custom_components/icloud/recovery.py) |

The manual sign-in adapter subclasses the pinned library locally. It temporarily reuses the successful sign-in page response on that one client to preserve the continuation header. It does not patch other integrations or install a fork of the library. It relies on a private pyicloud method, so the pyicloud version remains pinned.

This release uses the [Core session refresh work at 810eec4](https://github.com/home-assistant/core/pull/200194/commits/810eec49f0abc175f3cc0fd77112a9e92d23958c) with adaptations to the December release. The released calendar, reminders, storage sensors and media platforms stay in place. New messages are provided in English and German with Home Assistant's usual translation fallback.

## Interpreting test reports

[Session recovery](https://github.com/home-assistant/core/pull/194290) reacts when a request fails. The five-minute refresh aims to keep an idle session usable before the next location poll. [One tester](https://github.com/home-assistant/core/pull/200194#issuecomment-8182093886) enabled pyicloud's own five-minute refresh manually. [Another](https://github.com/home-assistant/core/pull/200194#issuecomment-8182182753) used development code with pending changes. Neither report establishes how an unmodified release behaves under the same conditions. This release combines several changes, so successful sign-in alone cannot identify which one helped or establish that it prevents account locks.

## Compatibility

This package replaces the entire integration while installed. It can therefore mask later upstream fixes. See the [tested versions and update behavior](README.md#compatibility). A future Core or dependency change could prevent the component from loading at all. Remove the override before leaving the stable 2026.12 series.

## Storage and cleanup

By default pyicloud continues to use the normal iCloud session directory. Opting in uses a separate directory called `icloud_session_fix_<entry_id>` and a private readiness marker called `icloud_session_fix_<entry_id>_status` in Home Assistant's storage directory. The marker contains only a confirmation flag. The directory can contain sensitive Apple session data. Keep it private, including in backups.

Deleting an opted-in account through Home Assistant while this code is running removes that account's recovery files. Do not delete an account to uninstall the workaround. Manual removal of the override leaves the recovery files unused. If you want to retire them after verifying rollback, make a backup, stop Home Assistant and move only the two matching recovery items to secure storage outside the configuration folder. Leave the original `icloud` folder and Home Assistant registries alone.

## Verification

Use Python 3.14 in a clean environment with the pinned test dependencies. The default local test target is 2026.12.4. For another patch, pin both `homeassistant` and `pytest-homeassistant` to that exact version.

The test workflow includes the five baseline patches and a `2026.12.*` job for the latest matching packages. Run the workflow again when a new patch becomes available. Check which versions pip resolved and confirm that the Core and test helper versions match. The same ZIP can be tested without publishing a new build. Review any change to the bundled pyicloud requirement or relevant Core APIs before adapting the override.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
ruff check .
ruff format --check .
python -m pytest -q
python scripts/build.py
python scripts/roundtrip.py
```

The tests use simulated Apple responses. The round-trip check starts three separate test processes, loads the built-in integration, installs the ZIP for a simulated sign-in with verification, then removes it and loads the built-in integration again. The same saved entity and device registries pass between processes. The test checks a renamed phone tracker and its links to the device and account. This is not a live Apple or production upgrade test.

The [build script](scripts/build.py) packages runtime files and translations, checks for private development markers and writes a SHA-256 checksum. It excludes tests, local settings, logs and session data.

## Attribution

Home Assistant Core and its integration tests are distributed under the [Apache License 2.0](LICENSE). See the [component notice](custom_components/icloud/NOTICE.md) for attribution and modifications. This is an independent project with no affiliation with Apple or endorsement from Home Assistant.

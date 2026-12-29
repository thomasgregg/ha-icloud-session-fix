# iCloud Session Fix

**A temporary fix for repeated iCloud sign-in prompts and stalled Find My trackers in Home Assistant.**

When a phone stays home overnight, Home Assistant can go [up to 30 minutes by default](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/const.py) between location checks. Apple’s Find My session can expire in that gap. If Home Assistant [tries to recover the session](https://github.com/home-assistant/core/pull/194290) and fails, it asks you to sign in again. Until then, your home and away automations may be working with an old location.

This integration tries to keep the session alive by contacting Find My every five minutes during longer gaps, **without requesting a new location**. It also handles a separate sign-in error (`-900007`) that can occur before Apple checks your password.

> [!IMPORTANT]
> **If iCloud works for you, keep using the built-in integration.** This community release candidate replaces Apple iCloud for **all accounts** on your Home Assistant installation. It has access to their credentials, sessions and device data. It cannot unlock an account. We don’t yet know whether it prevents account locks.

**RC3 · Home Assistant Core 2026.12.x (stable releases only)**

[Download RC3 (ZIP)](https://github.com/thomasgregg/ha-icloud-session-fix/releases/download/v0.1.0-rc.3/icloud-session-fix.zip) · [Release notes and checksum](https://github.com/thomasgregg/ha-icloud-session-fix/releases/tag/v0.1.0-rc.3) · [Compatibility](#compatibility) · [Installation](#installation) · [Upgrade](#upgrade-from-an-earlier-beta) · [Removal](#removal) · [Changes from Core](CHANGES.md)

## When it may help

The fix for `-900007` shipped in [pyicloud 2026.12.6](https://github.com/timlaing/pyicloud/releases/tag/2026.12.6). [Home Assistant Core 2026.12.4](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/manifest.json) still uses pyicloud 2026.11.1. RC3 includes the workaround without requiring you to change that library.

| What you see | What RC3 does |
| --- | --- |
| Home Assistant asks you to sign in again after a quiet period. | Tries to keep the Find My session active between location checks while polling is enabled. |
| Sign-in fails with `-900007`, even though you can sign in on iCloud.com. | Retries the initial request once for this specific refusal, without resubmitting a password or verification code. |
| You submit your password twice while waiting for a verification code. | Keeps the first verification request active so you can still use the code Apple sent. |
| The device list fails to load after verification during reauthentication. | Returns you to the sign-in prompt with the password field empty. |
| A saved session keeps failing for one account. | Lets you [try a separate session](#signing-in-again) for that account while preserving its original files. |

If Apple reports an account lock, **stop and [restore access with Apple](https://support.apple.com/en-us/102640)**. For a loaded account, automatic sign-in stays paused even if you close the prompt. Reloading the entry or restarting Home Assistant ends that pause.

## Compatibility

RC3 was [tested with simulated Apple responses](https://github.com/thomasgregg/ha-icloud-session-fix/actions/runs/52601088759) on **Core 2026.12.0 through 2026.12.4**. Later stable December patches can use the same ZIP if the compatibility checks pass. Future patch numbers were simulated.

- **For December patches**, RC3 checks the bundled iCloud requirement, the installed `pyicloud==2026.11.1` and selected interfaces at startup and before sign-in. If a check fails, RC3 blocks setup or sign-in and raises a repair error. A changed dependency may only be detected after the update.
- **Before a preview build or a new monthly release**, [remove RC3](#removal). When the Supervisor Core update entity offers such a version, RC3 warns you under **Settings → System → Repairs**. You can still update Core, but RC3 will block iCloud setup on that version. Without that entity, check the target version yourself.
- **Using Beta 5?** [Upgrade to RC3](#upgrade-from-an-earlier-beta) before moving to another stable December patch. Beta 5 only supports Core 2026.12.4.

These checks cannot detect every change in behavior. An import failure can prevent the repair message from appearing. Keep a backup and access to your configuration folder. Home Assistant does not automatically switch back to the built-in integration.

## What you are installing

The ZIP contains a modified copy of Home Assistant’s Apple iCloud integration. It uses your existing iCloud entries, entities and automations. You may need to sign in again. [Removing the folder](#removal) and restarting Home Assistant restores the built-in version.

## Installation

1. Confirm that you are running a [supported Core version](#compatibility). Make a backup and check that you can access your configuration folder even if Home Assistant cannot start.
2. Check your configuration folder for `custom_components/icloud`. **If it already exists, stop.** For an earlier build of this project, follow the [upgrade instructions](#upgrade-from-an-earlier-beta). Otherwise, leave the folder untouched.
3. [Download icloud-session-fix.zip](https://github.com/thomasgregg/ha-icloud-session-fix/releases/download/v0.1.0-rc.3/icloud-session-fix.zip) from the RC3 release assets. Skip GitHub’s source code archives. Extract the ZIP on your computer and open the `custom_components` folder inside it.
4. Copy only the `icloud` folder into `custom_components` in your Home Assistant configuration folder. Create `custom_components` if needed. If your configuration folder is `/config`, you should now have `/config/custom_components/icloud/manifest.json`.
5. Restart Home Assistant. Keep your existing accounts under **Settings → Devices & services → Apple iCloud**. If prompted, [sign in again](#signing-in-again).

Check your trackers and their assignments under **People**. Wait for the first location update before relying on presence automations. Check the [compatibility guidance](#compatibility) before the next Core upgrade.

Use the release ZIP for manual installation. Marketplace can block uninstall while iCloud entries exist. Choosing **Delete and uninstall** would remove the setups you want to keep. See [Home Assistant’s Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/#uninstalling-a-repository).

<a id="upgrade-from-beta-1"></a>

<a id="upgrade-from-beta-1-or-2"></a>

## Upgrade from an earlier beta

Use these steps only if the existing folder came from this project's earlier builds and you are on a [supported Core version](#compatibility).

1. Make a backup and extract the [RC3 ZIP](https://github.com/thomasgregg/ha-icloud-session-fix/releases/download/v0.1.0-rc.3/icloud-session-fix.zip) outside your configuration folder.
2. Move the entire existing `custom_components/icloud` folder outside `custom_components`. Copy the extracted `icloud` folder into its place. Do not merge the folders. Leave your accounts and `.storage` files alone.
3. Check that `custom_components/icloud/manifest.json` shows `0.1.0rc3`, then restart Home Assistant. Check your trackers and wait for a fresh location update before relying on presence automations.

If you need to return to the built-in integration, follow [Removal](#removal).

## Signing in again

Follow Home Assistant's usual reauthentication prompt. If a trusted device already shows a code, leave **Code was shown on an Apple device** enabled and enter that code. For SMS, turn the option off and request a code if needed. Leave **Request a new verification code** off when submitting the code.

If the device list fails to load after verification, wait for the connection to recover. Enter your password again to retry. If the verified session is still valid, Home Assistant can use it without requesting another code.

If the saved session is causing problems, select **Use a separate session for this account** on the reauthentication password form. It is off by default. Opening the form does not submit the stored password. Selecting the option and submitting a nonempty password starts recovery for that account alone.

The original session files stay in place. If you interrupt recovery, automatic sign-in for that account stays paused until you finish. Reopen the reauthentication prompt or reload the entry to resume. Successful sign-in updates the existing account and uses the separate session while this override is installed. Other accounts keep their existing storage.

Stop retrying if Apple reports a lock, declines the start of sign-in twice or keeps asking for new codes. If Apple asks you to accept new terms, complete that on [iCloud.com](https://www.icloud.com/) first. Never share passwords, verification codes, cookies or session files in an issue.

## Removal

1. Move **only** the `icloud` folder provided by this project completely outside `custom_components`. Renaming it inside the same directory is insufficient.
2. Restart Home Assistant. Keep your Apple iCloud accounts in **Devices & services**. Do not delete the entries or the built-in iCloud storage.
3. Confirm that the original trackers are present and any compatibility warning has cleared. Complete native reauthentication if requested. You can now update Core.

Removal restores the bundled code. It cannot undo changes Apple made to a session or reverse a password update. The built-in integration does not use this project's separate session files. If you opted in, see [storage and cleanup](CHANGES.md#storage-and-cleanup).

## Testing idle sessions

Keep your usual polling interval. The five-minute session refresh adds network requests. The underlying library can still try to sign in again if Apple rejects a request. If you manually changed `refresh_interval`, restore the original settings before testing.

If you [report your results](https://github.com/thomasgregg/ha-icloud-session-fix/issues), include your Core and integration versions, maximum polling interval, nights tested with devices at home and whether sign-in prompts returned. Please omit account names, locations, codes and session data.

## Upstream pull requests

Checked on 29 December 2026. A merged change reaches users when a Core release includes it or the required library version.

| Pull request | Status | What it covers |
| --- | --- | --- |
| [Core #200332](https://github.com/home-assistant/core/pull/200332) | Open | Keeps Find My active using pyicloud’s built-in monitor. RC3 uses a Home Assistant timer instead. |
| [Core #200361](https://github.com/home-assistant/core/pull/200361) | Open | Keeps the password field empty if a device read fails after verification. |
| [Core #199968](https://github.com/home-assistant/core/pull/199968) | Merged into `dev` | Skips the extra recovery attempt when Apple explicitly reports a locked account. |
| [pyicloud #643](https://github.com/timlaing/pyicloud/pull/643) | Released in [2026.12.6](https://github.com/timlaing/pyicloud/releases/tag/2026.12.6) | Retries sign-in initialization once for the specific `-900007` response. |
| [Core #200194](https://github.com/home-assistant/core/pull/200194) | Withdrawn in favor of #200332 | Earlier proposal for the timer and verification changes used in this project. |

## Status

The aim is to retire this workaround once the relevant fixes ship in Home Assistant. Before updating, check the [upstream pull requests](#upstream-pull-requests) and the iCloud dependency in your target Core release.

For limitations, compatibility, attribution and reproducible offline tests, see [CHANGES.md](CHANGES.md). Report issues [here](https://github.com/thomasgregg/ha-icloud-session-fix/issues) with your Core version, integration version and a redacted description. Please reproduce problems with the built-in version before reporting them to Home Assistant.

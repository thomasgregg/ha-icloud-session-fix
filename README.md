# iCloud Session Fix

Temporary sign-in and Find My session fixes for the **built-in Apple iCloud integration**.

[Download RC3](https://github.com/thomasgregg/ha-icloud-session-fix/releases/download/v0.1.0-rc.3/icloud-session-fix.zip) · [Release notes and checksum](https://github.com/thomasgregg/ha-icloud-session-fix/releases/tag/v0.1.0-rc.3) · [Compatibility](#compatibility) · [Installation](#installation) · [Upgrade](#upgrade-from-an-earlier-beta) · [Removal](#removal) · [Changes from Core](CHANGES.md)

> [!IMPORTANT]
> This independent build replaces the built-in integration for **all** Apple iCloud accounts on the installation. It has access to the same credentials, sessions and device data. If iCloud already works for you, stay with the built-in integration.

## Compatibility

You can leave this candidate installed for **stable Home Assistant Core 2026.12.x updates** while the required dependencies and interfaces remain compatible. If you use Beta 5, [upgrade to RC3](#upgrade-from-an-earlier-beta) before leaving Core 2026.12.4.

- Automated tests with simulated Apple responses passed on Core 2026.12.0 through 2026.12.4. Later December patches are eligible automatically. A new patch number alone requires no new ZIP.
- At startup and before sign-in, the override checks Core’s bundled iCloud requirement, the installed `pyicloud==2026.11.1` and selected sign-in and scheduling interfaces. It pauses setup and raises a repair error if a check fails. These checks cannot detect every change in behavior.
- Before a preview build or a different monthly release, [remove the override](#removal) or install a compatible build. If the Supervisor Core update entity shows such an update, you’ll see a warning under **Settings → System → Repairs**. Without that entity, check the target version yourself.
- Dependency changes within December can only be detected after updating. A failure during import can prevent even the repair message from appearing. Keep a backup and access to your configuration folder. Home Assistant does not automatically switch back to the built-in integration.

## When it may help

- Apple declines the start of sign-in with `-900007`.
- Home Assistant asks you to sign in repeatedly after Find My sits idle.
- You already have a verification code on a trusted device, but Home Assistant loses the challenge.
- A saved session keeps failing and you want to try signing in separately for one account.

This cannot unlock an Apple Account, prevent every lockout or guarantee that Apple will accept a session. If Apple reports a lock, stop and [restore access with Apple](https://support.apple.com/en-us/102640) first. If Apple asks you to accept new terms, complete that on [iCloud.com](https://www.icloud.com/) first.

## Upstream pull requests

Status was last checked on 29 December 2026. Open each pull request for the latest updates.

| Pull request | Status | What changes |
| --- | --- | --- |
| [Home Assistant Core #199968](https://github.com/home-assistant/core/pull/199968) | **Merged** into `dev` on 28 December 2026 | Skip the extra session recovery attempt when Apple reports a locked account. |
| [Home Assistant Core #200194](https://github.com/home-assistant/core/pull/200194) | **Withdrawn** | Refresh idle Find My sessions between polls without requesting a location. Opening the password form or submitting an empty password no longer triggers sign-in. You can use the code Apple already sent to your trusted device. |
| [pyicloud #643](https://github.com/timlaing/pyicloud/pull/643) | **Merged** | Retry sign-in initialization once for Apple error `-900007`, before Apple checks the password. |
| [Home Assistant Core #200332](https://github.com/home-assistant/core/pull/200332) | **Open** | Tim’s alternative uses the pyicloud monitor. This backport retains the Home Assistant timer. |
| [Home Assistant Core #200361](https://github.com/home-assistant/core/pull/200361) | **Open** | Keep the password field empty if a device read fails after verification. |

Check the actual Core release and its pyicloud dependency before retiring the workaround.

## What you are installing

This candidate is a modified version of Home Assistant’s built-in Apple iCloud integration. It includes fixes for sign-in and Find My sessions.

- After you restart Home Assistant, it loads the modified version for **all configured iCloud accounts**.
- Your existing accounts, entities and automations stay in place. You do not need to add another integration or set up your accounts again.
- [Removing the folder](#removal) and restarting Home Assistant restores the built-in version.

## Installation

1. Confirm that you are running a [supported Core version](#compatibility). Make a backup and check that you can access your configuration folder even if Home Assistant cannot start.
2. Check your configuration folder for `custom_components/icloud`. **If it already exists, stop.** Do not overwrite or merge it with this release candidate.
3. [Download icloud-session-fix.zip](https://github.com/thomasgregg/ha-icloud-session-fix/releases/download/v0.1.0-rc.3/icloud-session-fix.zip) from the RC3 release assets. Extract the ZIP on your computer and open the `custom_components` folder inside it.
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

Follow Home Assistant's usual reauthentication prompt. If it opens directly on the verification step, use the code Apple already sent. Select the corresponding delivery method for a trusted device or SMS.

If the device list fails to load after verification, wait for the connection to recover. Enter your password again to retry. If the verified session is still valid, Home Assistant can use it without requesting another code.

If the saved session is causing problems, select **Use a separate session for this account** on the reauthentication password form. It is off by default. Opening the form does not submit the stored password. Selecting the option and submitting a nonempty password starts recovery for that account alone.

The original session files stay in place. If you interrupt recovery, automatic sign-in for that account stays paused until you finish. Reopen the reauthentication prompt or reload the entry to resume. Successful sign-in updates the existing account and uses the separate session while this override is installed. Other accounts keep their existing storage.

Stop if Apple reports a lock, rejects the second initialization, or repeatedly asks for new codes. Avoid repeated manual attempts. Never share passwords, verification codes, cookies or session files in an issue.

## Removal

1. Move **only** the `icloud` folder provided by this project completely outside `custom_components`. Renaming it inside the same directory is insufficient.
2. Restart Home Assistant. Keep your Apple iCloud accounts in **Devices & services**. Do not delete the entries or the built-in iCloud storage.
3. Confirm that the original trackers are present and any compatibility warning has cleared. Complete native reauthentication if requested. You can now update Core.

Removal restores the bundled code. It cannot undo changes Apple made to a session or reverse a password update. The built-in integration does not use this project's separate session files. If you opted in, see [storage and cleanup](CHANGES.md#storage-and-cleanup).

## Testing idle sessions

This candidate refreshes Find My every five minutes between longer location polls. It adds network requests without asking for a new location. The underlying library can still try to sign in again if Apple rejects a request. If you have manually changed `refresh_interval`, restore the original settings before testing. Keep your usual polling interval.

If you [report your results](https://github.com/thomasgregg/ha-icloud-session-fix/issues), include your Core and integration versions, maximum polling interval, nights tested with devices at home and whether sign-in prompts returned. Please omit account names, locations, codes and session data.

## Status

This is a temporary community backport. The plan is to retire it once the corresponding fixes ship in Home Assistant and pyicloud. Check the [upstream pull requests](#upstream-pull-requests) before installing a newer version.

For limitations, compatibility, attribution and reproducible offline tests, see [CHANGES.md](CHANGES.md). Report issues [here](https://github.com/thomasgregg/ha-icloud-session-fix/issues) with your Core version, integration version and a redacted description. Please reproduce problems with the built-in version before reporting them to Home Assistant.

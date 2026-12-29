<h1 align="center">iCloud Session Fix for Home Assistant</h1>

<div align="center">

**A temporary fix for failed iCloud sign-ins and repeated verification prompts in Home Assistant.**

[![Release candidate 3](https://img.shields.io/badge/release-0.1.0rc3-0969da)](https://github.com/thomasgregg/ha-icloud-session-fix/releases/tag/v0.1.0-rc.3)
[![Home Assistant Core 2026.12.x](https://img.shields.io/badge/Home%20Assistant-2026.12.x-03a9f4)](#compatibility)
[![Tests](https://github.com/thomasgregg/ha-icloud-session-fix/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/thomasgregg/ha-icloud-session-fix/actions/workflows/test.yml)
[![Apache License 2.0](https://img.shields.io/badge/license-Apache%202.0-64748b)](LICENSE)

[How it works](#how-it-works) · [What it fixes](#when-it-may-help) · [Installation](#installation) · [Compatibility](#compatibility)

[Sign-in help](#signing-in-again) · [Update warnings](#update-warnings-and-recovery) · [Recovery and removal](#removal) · [Upstream fixes](#upstream-pull-requests)

</div>

**You can’t sign in at all.** Your Apple Account works on iCloud.com, but Home Assistant won’t finish setup or reconnect your account. [A November 9, 2026 report](https://github.com/home-assistant/core/issues/191374) describes getting a verification code but having nowhere to enter it. [Another report on November 20](https://github.com/timlaing/pyicloud/issues/544) describes sign-in failing before Apple even checks the password.

**You sign in, but it doesn’t last.** Some users [started getting repeated prompts](https://github.com/home-assistant/core/issues/190817) after upgrading from Core 2026.10.4 to [2026.11.0, released November 4, 2026](https://github.com/home-assistant/core/releases/tag/2026.11.0). You approve the sign-in on your iPhone, then Home Assistant asks again a few hours later. Until you sign back in, your tracker may still show you at home after you’ve left.

iCloud Session Fix temporarily replaces the built-in integration. It lets you use a code Apple already sent and retries one specific sign-in error once. It also helps keep Find My connected **without requesting extra locations**.

> [!IMPORTANT]
> **If the built-in integration works for you, keep using it.** This community release candidate replaces Apple iCloud for **all accounts** on your installation. It has access to their credentials, sessions and device data. It cannot unlock an Apple Account, and we don’t yet know whether it prevents account locks.

## How it works

### When you can’t sign in

Apple can reject the very first step of sign-in, before it checks your password or sends a verification code. One such error, `-900007`, can occur during initial setup or when signing back in.

For that specific response, RC3 automatically repeats the initial request **once**. It does not resubmit your password or a verification code. If Apple refuses again, RC3 stops. If Apple reports a locked account, [restore access with Apple](https://support.apple.com/en-us/102640) before trying again.

[Why the built-in integration still needs this fix](#upstream-pull-requests) · [How to finish setup](#installation)

### When you keep getting signed out

When your phone stays at home, Home Assistant can wait [up to 30 minutes by default](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/const.py) between location checks. In Core 2026.10.4, it also contacted Apple’s Find My service every five minutes to keep the connection active. [A change in Core 2026.11.0](https://github.com/home-assistant/core/pull/186146) switched off that background refresh. [Reports of repeated prompts continued in December](https://github.com/home-assistant/core/issues/199435).

Apple can let the session expire during the gap. The next check may then require another login or a new verification code, even when your password hasn’t changed.

**RC3 restores the five-minute refresh without requesting extra locations.** The example below shows the same two location checks with and without the fix.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/find-my-session-dark.svg">
    <img src="docs/images/find-my-session.svg" width="100%" alt="Both versions check location at 0 and 30 minutes. RC3 also refreshes the Find My session at minutes 5, 10, 15, 20 and 25.">
  </picture>
</p>

The refresh runs automatically when polling is enabled. Keep your usual location settings. [See the investigation and user reports](https://github.com/home-assistant/core/issues/190817#issuecomment-7444676689).

## When it may help

| What you see | What RC3 changes |
| --- | --- |
| You can sign in on iCloud.com, but Home Assistant fails with `-900007`. | For a specific error before Apple checks your password, RC3 retries the initial request once. The retry does not resubmit your password or code. |
| You keep getting signed out, often overnight. | Refreshes the idle Find My session. If Apple rejects it, RC3 can try to recover the session before asking you to sign in. |
| You open the sign-in form or leave the password blank. | RC3 does not send your saved password to Apple. If Apple already sent you a code, you can [use that code](#signing-in-again). |
| You submit your password twice while waiting for a code. | Keeps the first verification request active so you can still use the original code. |
| Apple accepts your code, then the device list fails to load. | Keeps you on the existing account’s sign-in form with the password field empty. If the session is still valid, you can retry without a new code. |
| One account keeps failing to sign in. | Lets you [try a separate session](#signing-in-again) for that account while preserving the original files. |

If Apple reports an account lock, **stop and [restore access with Apple](https://support.apple.com/en-us/102640)**. RC3 skips the extra recovery attempt. For a loaded account, automatic sign-in stays paused even if you close the prompt. Reloading the entry or restarting Home Assistant ends that pause.

## Compatibility

RC3 supports **stable Home Assistant Core 2026.12.x** while the required library and interfaces remain compatible. [Automated tests](https://github.com/thomasgregg/ha-icloud-session-fix/actions/runs/52601088759) used simulated Apple responses on Core 2026.12.0 through 2026.12.4. Later patch numbers were simulated. You can keep the same ZIP for compatible December patches.

[Remove RC3](#removal) before installing a preview or another monthly release. Check the target version yourself if [no update warning appears](#update-warnings-and-recovery).

The ZIP contains a modified copy of Home Assistant’s Apple iCloud integration. It uses your existing iCloud entries, entities and automations. You may need to sign in again. [Removing the folder](#removal) and restarting Home Assistant restores the built-in version.

## Installation

**[Download iCloud Session Fix RC3 (ZIP)](https://github.com/thomasgregg/ha-icloud-session-fix/releases/download/v0.1.0-rc.3/icloud-session-fix.zip)** · [Release notes and checksum](https://github.com/thomasgregg/ha-icloud-session-fix/releases/tag/v0.1.0-rc.3)

1. Confirm that you are running a [supported Core version](#compatibility). Make a backup and check that you can access your configuration folder even if Home Assistant cannot start.
2. Check your configuration folder for `custom_components/icloud`. **If it already exists, stop.** Do not merge or overwrite another custom integration.
3. Extract `icloud-session-fix.zip` on your computer and open the `custom_components` folder inside it. Skip GitHub’s source code archives.
4. Copy only the `icloud` folder into `custom_components` in your Home Assistant configuration folder. Create `custom_components` if needed. If your configuration folder is `/config`, open `/config/custom_components/icloud/manifest.json` and confirm that `version` is `0.1.0rc3`.
5. Restart Home Assistant and open **Settings → Devices & services**.

**If you couldn’t finish setup**, check whether your account appears under **Apple iCloud**. If it’s missing, select **Add integration**, search for **Apple iCloud** and [follow the setup prompts](https://www.home-assistant.io/integrations/icloud/#configuration). There’s no separate “iCloud Session Fix” entry to add.

**If the account is already listed**, keep it and [sign in again](#signing-in-again) if prompted. You don’t need to delete or re-add it.

If you use iCloud for presence detection, check the tracker assignments under **People** and wait for a fresh location update before relying on automations.

Use the release ZIP for manual installation. Marketplace can block uninstall while iCloud entries exist. Choosing **Delete and uninstall** would remove the setups you want to keep. See [Home Assistant’s Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/#uninstalling-a-repository).

## Signing in again

**If you already have a code**

If a trusted device already shows a code, leave **Code was shown on an Apple device** enabled and enter that code. For SMS, turn the option off and request a code if needed. Leave **Request a new verification code** off when submitting the code.

**If verification succeeds but your devices won’t load**

Wait for the connection to recover. Enter your password again to retry. If the verified session is still valid, Home Assistant can use it without requesting another code.

**If one account keeps failing**

Select **Use a separate session for this account** on the reauthentication password form. It is off by default. Opening the form does not submit the stored password. Selecting the option and submitting a nonempty password starts recovery for that account alone.

The original session files stay in place. If you interrupt recovery, automatic sign-in for that account stays paused until you finish. Reopen the reauthentication prompt or reload the entry to resume. Successful sign-in updates the existing account and uses the separate session while this override is installed. Other accounts keep their existing storage.

Stop retrying if Apple reports a lock, declines the start of sign-in twice or keeps asking for new codes. If Apple asks you to accept new terms, complete that on [iCloud.com](https://www.icloud.com/) first. Never share passwords, verification codes, cookies or session files in an issue.

## Update warnings and recovery

**Already updated and iCloud won’t load?** [Restore the built-in integration](#removal) on your current Core version. A compatibility error alone is no reason to reset your Apple password or downgrade Home Assistant. [If the dashboard won’t open, start here.](#if-the-dashboard-wont-open)

Home Assistant loads this project’s copy of iCloud first, even after a Core update. If that copy is incompatible, RC3 stops before signing in. Home Assistant does not automatically fall back to its built-in copy.

### Before updating Core

RC3 watches the Core update offered by Supervisor. The warning appears in **Settings → System → Repairs** and does not block the Core update.

| What Supervisor shows | What RC3 does |
| --- | --- |
| No update or a stable December patch such as `2026.12.5` | No advance warning. The warning clears when the offer disappears or changes to a supported version. |
| A preview or another monthly release such as `2027.1.0` | Shows **Check iCloud Session Fix before updating to 2027.1.0** with the offered version. You can stay on the current compatible version. Before upgrading, [remove RC3](#removal), restart and verify iCloud. |
| The Core update entity is missing, disabled, unavailable or does not show the update | No advance warning. Check the target version yourself, especially before manual updates or enabling automatic updates. |

### After updating Core

The update offer only tells RC3 the version number. At startup and before sign-in, RC3 checks Core’s bundled iCloud requirement, the installed `pyicloud==2026.11.1` and selected interfaces. A December patch can therefore fail a check even if there was no advance warning.

- **iCloud Session Fix is incompatible** means the installed Core version is outside the stable December series.
- **iCloud Session Fix failed its compatibility check** means RC3 could not verify the library or required interfaces.
- **No repair, but iCloud failed to load?** An import failure can prevent the repair from appearing. Check **Settings → System → Logs** for `custom_components.icloud`.

For either error or a failed override, follow [Removal](#removal). Dismissing a repair leaves the same code in place.

## Removal

Use these steps before leaving the stable December series or if you already updated with the override installed. They restore the Apple iCloud integration bundled with your **currently installed** Core version.

> [!IMPORTANT]
> Keep the Apple iCloud entries in **Settings → Devices & services**. Leave `.storage` and all session files untouched. Do not select **Delete and uninstall** or remove the entire `custom_components` folder.

1. Keep your last working backup. If Home Assistant is accessible, make a fresh backup too. [Find your configuration directory](https://www.home-assistant.io/docs/configuration/#to-find-the-configuration-directory) under **Settings → System → Repairs → ⋮ → System information**. It contains `configuration.yaml`.
2. With your file editor or file share, move **only this project’s** `custom_components/icloud` folder completely outside `custom_components`. For example, move `/config/custom_components/icloud` to `/config/icloud-rc3-disabled` if that destination is unused. Confirm the original path is gone. Renaming the folder inside `custom_components` is insufficient.
3. [Restart Home Assistant](https://www.home-assistant.io/common-tasks/general/restarting/) from **Settings → System → power icon → Restart Home Assistant**. Reloading the iCloud entry alone will keep the old code in memory.
4. Open **Settings → Devices & services → Apple iCloud**. Check the existing accounts. If prompted, complete the built-in sign-in flow. If you used **Use a separate session for this account**, the built-in integration returns to its original session files and may ask you to verify again. Do not copy session files between folders.
5. Check that the compatibility repair has cleared, the original trackers are available and their assignments under **People** are correct. Wait for a fresh location update before relying on presence automations. If you removed RC3 ahead of a Core update, you can now proceed with that update.

**If iCloud still fails**, confirm the original folder is gone from the active configuration directory and check **Settings → System → Logs** for iCloud errors. If Apple reports a lock or repeatedly asks for codes, stop retrying and [restore access with Apple](https://support.apple.com/en-us/102640). Removing RC3 cannot reverse a password change or unlock an account. See [storage and cleanup](CHANGES.md#storage-and-cleanup) for details about unused recovery files.

### If the dashboard won't open

Use an existing file share, terminal or host access to move the folder as described in step 2. On Home Assistant Container, use the host folder mounted at `/config`. Restart Home Assistant using your normal host controls, then resume at step 4.

To start with custom integrations disabled, follow [Home Assistant’s safe mode guide](https://www.home-assistant.io/docs/troubleshooting_general/#restarting-home-assistant-in-safe-mode). On Home Assistant OS with the Home Assistant CLI available, run `ha core restart --safe-mode`. Safe mode disables **all** custom integrations temporarily. Move the override out of `custom_components` if it is still there, then restart normally and verify the existing accounts and trackers. If you have no file or console access, recover that access first. Use a [backup restore](https://www.home-assistant.io/common-tasks/general/backups/) only as a last resort. It can undo newer changes and bring back the override if the backup included it.

## Upstream pull requests

**Why sign-in can still fail on Core 2026.12.4**

Home Assistant uses a library called pyicloud to talk to Apple. The sign-in fix for `-900007` shipped in [pyicloud 2026.12.6](https://github.com/timlaing/pyicloud/releases/tag/2026.12.6). [Core 2026.12.4 still uses pyicloud 2026.11.1](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/manifest.json). RC3 handles this error locally without requiring you to update the library.

**Why sign-in prompts can still return**

The built-in integration can [recover a saved session during setup](https://github.com/home-assistant/core/releases/tag/2026.12.1), but it still leaves the [background refresh switched off](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/account.py). Recovery helps after Apple rejects a session. The five-minute refresh aims to keep it from expiring in the first place.

Checked on 29 December 2026. A change merged into Home Assistant’s development branch (`dev`) may still be missing from the version you have installed.

| Problem | Upstream change and status | How RC3 handles it |
| --- | --- | --- |
| Apple refuses to start sign-in with `-900007` | [pyicloud #643](https://github.com/timlaing/pyicloud/pull/643) shipped in pyicloud 2026.12.6. | Includes the one-time retry for manual sign-in. |
| An idle Find My session expires | [Core #200332](https://github.com/home-assistant/core/pull/200332) is open. It proposes using pyicloud’s own five-minute refresh. | Uses a Home Assistant timer for the same purpose. |
| A saved session fails when Home Assistant starts | [Core #194535](https://github.com/home-assistant/core/pull/194535) shipped in Core 2026.12.1. | Keeps the built-in recovery attempt during setup. |
| Apple rejects a session during a location check | [Core #194290](https://github.com/home-assistant/core/pull/194290) merged into `dev`. | Tries to recover once during polling when the error allows it. |
| Apple reports that an account is locked | [Core #199968](https://github.com/home-assistant/core/pull/199968) merged into `dev`. | Skips the extra recovery attempt and pauses automatic sign-in for the loaded account. |
| The password form reopens with credentials filled in after verification | [Core #200361](https://github.com/home-assistant/core/pull/200361) is open. | Keeps you in the existing account’s sign-in flow with a blank password field. |

[Core #196917](https://github.com/home-assistant/core/pull/196917) was an earlier proposal for the five-minute refresh. We withdrew [Core #200194](https://github.com/home-assistant/core/pull/200194) in favor of #200332. RC3 retains the timer and verification changes from that work. The separate session option is specific to this project.

## Support

If you still can’t sign in or the prompts return, you can [open an issue](https://github.com/thomasgregg/ha-icloud-session-fix/issues). Include your Core and integration versions and where sign-in stopped or how long it worked. Omit account names, locations, passwords, codes and session data. Please reproduce problems with the built-in integration before reporting them to Home Assistant.

This project is independent of Apple and Home Assistant. The plan is to retire it once the relevant fixes ship in Home Assistant.

[Technical changes and test coverage](CHANGES.md) · [Source attribution](custom_components/icloud/NOTICE.md) · [Apache License 2.0](LICENSE)

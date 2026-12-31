<h1 align="center">iCloud Session Fix for Home Assistant</h1>

<div align="center">

**A temporary fix for failed iCloud sign-ins and repeated verification prompts in Home Assistant.**

[![Latest release](https://img.shields.io/github/v/release/thomasgregg/ha-icloud-session-fix?label=release&color=0969da)](https://github.com/thomasgregg/ha-icloud-session-fix/releases/latest)
[![Home Assistant Core 2026.12.x](https://img.shields.io/badge/Home%20Assistant-2026.12.x-03a9f4)](#compatibility)
[![Tests](https://github.com/thomasgregg/ha-icloud-session-fix/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/thomasgregg/ha-icloud-session-fix/actions/workflows/test.yml)
[![Apache License 2.0](https://img.shields.io/badge/license-Apache%202.0-64748b)](LICENSE)

[How it works](#how-it-works) · [Installation](#installation) · [Sign-in help](#sign-in-and-troubleshooting) · [Core updates](#updating-home-assistant) · [Removal](#removal)

</div>

**Can’t sign in to iCloud from Home Assistant?** Your Apple Account works on iCloud.com, but setup fails before you get a code. Or a code arrives on your iPhone and there’s nowhere to enter it. Users reported [missing verification prompts on November 9, 2026](https://github.com/home-assistant/core/issues/191374) and [sign-in failing before the password check on November 20](https://github.com/timlaing/pyicloud/issues/544).

**Getting signed out a few hours later?** Some users [started seeing repeated prompts](https://github.com/home-assistant/core/issues/190817) after moving from Core 2026.10.4 to [2026.11.0, released November 4, 2026](https://github.com/home-assistant/core/releases/tag/2026.11.0). [Reports continued in December](https://github.com/home-assistant/core/issues/199435). Until you sign back in, your tracker may still show you at home after you’ve left.

iCloud Session Fix temporarily replaces the built-in Apple iCloud integration. It lets you use a code Apple already sent, retries one specific sign-in error and helps keep the Find My session active between location checks.

**If the built-in integration works for you, keep using it.** [Check which fixes have reached Home Assistant](#upstream-fixes).

<a name="when-it-may-help"></a>

## How it works

### When you can’t sign in

Apple can reject the first sign-in request before checking your password or sending a verification code. During setup or reauthentication, the integration retries that request **once** for a specific `-900007` response. The retry never resubmits your password or verification code.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/sign-in-dark.svg">
    <img src="docs/images/sign-in.svg" width="100%" alt="For this -900007 error, built-in iCloud stops. iCloud Session Fix retries once. Sign-in continues if Apple accepts and stops if Apple refuses again.">
  </picture>
</p>

If a code has already arrived, [use the existing code](#sign-in-and-troubleshooting) before requesting another one.

### When you keep getting signed out

When your phone stays at home, Home Assistant can wait [up to 30 minutes by default](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/const.py) between location checks. Core 2026.10.4 refreshed the Find My session every five minutes. [Core 2026.11.0 switched that refresh off](https://github.com/home-assistant/core/pull/186146). If the session expires in the gap, the next check can trigger another sign-in prompt.

**The integration refreshes the session every five minutes without requesting extra locations.** Both rows show the same two location checks.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/find-my-session-dark.svg">
    <img src="docs/images/find-my-session.svg" width="100%" alt="Both versions check location at 0 and 30 minutes. iCloud Session Fix also refreshes the Find My session at minutes 5, 10, 15, 20 and 25.">
  </picture>
</p>

Keep your usual polling settings. The refresh runs automatically while polling is enabled and adds network requests. If Apple rejects a session during a location check, the integration can try to recover it once when the error allows. [Read the investigation and user reports](https://github.com/home-assistant/core/issues/190817#issuecomment-7444676689).

## Before you install

### Compatibility

iCloud Session Fix supports **stable Home Assistant Core 2026.12.x** while the required library and interfaces remain compatible. You can use the same ZIP for compatible December patches. [Remove the custom integration](#removal) before installing a preview or another monthly release, even if [no update warning appears](#updating-home-assistant).

> [!IMPORTANT]
> iCloud Session Fix replaces the built-in integration for **all iCloud accounts** on your installation. It uses your existing entries, entities and automations. You may need to sign in again.

<details>
<summary>Which versions have been tested?</summary>

[Automated tests](https://github.com/thomasgregg/ha-icloud-session-fix/actions/workflows/test.yml) used simulated Apple responses on Core 2026.12.0 through 2026.12.4. Tests for later patches simulated their version numbers. The integration also checks compatibility on your installation. [See how those checks work](#after-updating-core).

</details>

### Privacy

Home Assistant stores your iCloud credentials and session files locally. The integration connects directly to Apple to sign you in, verify your account and sync your iCloud data. It adds no analytics and sends no passwords, verification codes, locations or other iCloud data to this project’s maintainers.

## Installation

**[Download iCloud Session Fix (ZIP)](https://github.com/thomasgregg/ha-icloud-session-fix/releases/latest/download/icloud-session-fix.zip)** · [Release notes and checksum](https://github.com/thomasgregg/ha-icloud-session-fix/releases/latest)

**Already using the built-in Apple iCloud integration?** You won't normally have an `icloud` folder under `custom_components`. That's expected: the built-in integration is part of Home Assistant Core. This ZIP installs a temporary replacement in that folder. You do not need to uninstall Apple iCloud or remove your accounts.

1. Check [compatibility](#compatibility), make a backup and [locate your Home Assistant configuration folder](https://www.home-assistant.io/docs/configuration/#to-find-the-configuration-directory) (the folder containing `configuration.yaml`).
2. Open `custom_components` in your configuration folder, or create it if it doesn't exist.
   - **No `icloud` folder?** Continue to the next step.
   - **Updating iCloud Session Fix?** Move the old `icloud` folder outside `custom_components` first. Keep your entries and session files. **If the folder belongs to another integration or you're unsure, stop.** Never merge folders.
3. Extract `icloud-session-fix.zip` on your computer. Open the `custom_components` folder inside the ZIP. Skip GitHub’s source code archives.
4. Copy only the `icloud` folder from the extracted ZIP into your Home Assistant `custom_components` directory. If your configuration folder is `/config`, the result should look like this:

   ```text
   /config/
   ├── configuration.yaml
   └── custom_components/
       └── icloud/
           ├── manifest.json
           └── ...
   ```

   Check that `manifest.json` shows the version listed in the release notes.
5. Restart Home Assistant and open **Settings → Devices & services**. Home Assistant now loads the temporary replacement instead of its built-in Apple iCloud integration.

- **Apple iCloud account already listed?** Keep it and [sign in again](#sign-in-and-troubleshooting) if prompted.
- **Account missing?** Select **Add integration**, search for **Apple iCloud** and [follow the setup prompts](https://www.home-assistant.io/integrations/icloud/#configuration). There’s no separate “iCloud Session Fix” entry.

If you use presence detection, check the tracker assignments under **People** and wait for a fresh location update before relying on automations.

<details>
<summary>Why install the ZIP manually?</summary>

Marketplace can block uninstall while iCloud entries exist. Choosing **Delete and uninstall** would remove the setups you want to keep. With a manual installation, you can [restore built-in iCloud](#removal) by moving one folder and restarting. [Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/#uninstalling-a-repository)

</details>

<a name="signing-in-again"></a>

## Sign-in and troubleshooting

**Stop retrying** if Apple refuses to start sign-in twice, keeps asking for new codes or reports an account lock. For a locked account, [restore access with Apple](https://support.apple.com/en-us/102640) first. If Apple asks you to accept new terms, complete that on [iCloud.com](https://www.icloud.com/).

<details>
<summary>I already have a verification code</summary>

If a trusted device shows a code, leave **Code was shown on an Apple device** enabled and enter that code. For SMS, turn the option off and request a code if needed. Leave **Request a new verification code** off when submitting the code.

If you submit your password twice while waiting for a device code, the first verification request stays active. Use the original code.

</details>

<details>
<summary>The password form reopened or my devices didn’t load after verification</summary>

Opening the form or leaving the password blank does not send your saved password to Apple. If verification succeeded but the device list failed to load, you return to the same account’s form with the password field empty.

Wait for the connection to recover, then enter your password again. If the verified session is still valid, Home Assistant can reuse it without requesting another code.

</details>

<details>
<summary>One account keeps failing to sign in</summary>

Select **Use a separate session for this account** on the reauthentication password form. This option is off by default. Enter your password and submit the form to start recovery for that account alone.

The original session files stay in place. If you interrupt recovery, automatic sign-in for that account stays paused until you finish. Reopen the prompt or reload the entry to resume. After successful sign-in, the existing account uses the separate session while this integration is installed. Other accounts keep their existing storage.

</details>

<details>
<summary>What happens when Apple reports a locked account?</summary>

The integration skips the extra recovery attempt. For a loaded account, it pauses automatic sign-in until you reload the entry or restart Home Assistant. Closing the prompt leaves the pause in place. Use Apple’s account recovery process to restore access. We haven’t verified whether pausing sign-in prevents future locks.

</details>

<a name="update-warnings-and-recovery"></a>

## Updating Home Assistant

**Already updated and iCloud won’t load?** [Restore built-in iCloud](#removal) on your current Core version. A compatibility error alone is no reason to reset your Apple password or downgrade Home Assistant.

Home Assistant loads this project’s copy of iCloud first, even after an update. If the compatibility check fails, setup stops before sign-in. Home Assistant won’t switch back to its built-in copy automatically.

### Before updating Core

iCloud Session Fix watches the Core update offered by Supervisor. The warning appears in **Settings → System → Repairs** and does not block the update.

| What Supervisor shows | What to expect |
| --- | --- |
| No update or a stable December patch such as `2026.12.5` | No advance warning. An existing warning clears when the offer disappears or changes to a supported version. |
| A preview or another monthly release such as `2027.1.0` | **Check iCloud Session Fix before updating to 2027.1.0** appears with the offered version. You can stay on your current compatible version. Before upgrading, [remove the custom integration](#removal), restart and verify iCloud. |
| The Core update entity is missing, disabled, unavailable or does not show the update | No advance warning. Check the target version yourself, especially before manual updates or enabling automatic updates. |

### After updating Core

A December patch can fail a compatibility check even without advance warning. Supervisor reports the offered version number. The integration can check the new library and interfaces only after the update.

- **iCloud Session Fix is incompatible** means Core is outside the stable December series.
- **iCloud Session Fix failed its compatibility check** means the integration could not verify the library or required interfaces.
- **No repair, but iCloud failed to load?** An import failure can prevent the repair from appearing. Check **Settings → System → Logs** for `custom_components.icloud`.

In any of these cases, [restore built-in iCloud](#removal). Dismissing a repair leaves the same code in place.

<details>
<summary>What does the integration check at startup and before sign-in?</summary>

The integration checks the iCloud dependency specified by Core, verifies that the installed library is `pyicloud==2026.11.1` and checks the interfaces it needs. A change to any of these can make a December patch incompatible.

</details>

## Removal

**Return to built-in Apple iCloud** before leaving the stable December series or if you already updated with the custom integration installed. These steps restore the integration bundled with your current Core version.

> [!IMPORTANT]
> Keep the Apple iCloud entries in **Settings → Devices & services**. Leave `.storage` and all session files untouched. Do not select **Delete and uninstall** or remove the entire `custom_components` folder.

1. **Make a fresh backup** and keep your last working one. [Find your configuration directory](https://www.home-assistant.io/docs/configuration/#to-find-the-configuration-directory) under **Settings → System → Repairs → ⋮ → System information**. It contains `configuration.yaml`.
2. **Move only this project’s `custom_components/icloud` folder** outside `custom_components` using a file editor or file share. For example, move `/config/custom_components/icloud` to `/config/icloud-disabled` if that destination is unused. Confirm the original path is gone. Renaming the folder inside `custom_components` is insufficient.
3. **[Restart Home Assistant](https://www.home-assistant.io/common-tasks/general/restarting/)** from **Settings → System → power icon → Restart Home Assistant**. Reloading the iCloud entry alone will keep the old code in memory.
4. Open **Settings → Devices & services → Apple iCloud**. Sign back in to your existing accounts if prompted. If you used **Use a separate session for this account**, the built-in integration returns to its original session files and may ask you to verify again. Do not copy session files between folders.
5. **Verify your trackers.** Check that the repair has cleared, the original trackers are available and their assignments under **People** are correct. Wait for a fresh location update before relying on presence automations. If you’re preparing for a Core update, you can now proceed.

**If iCloud still fails**, confirm the original folder is gone and check **Settings → System → Logs** for iCloud errors. If Apple reports a lock or repeatedly asks for codes, [stop retrying and follow the sign-in guidance](#sign-in-and-troubleshooting). Removing the custom integration cannot reverse a password change or unlock an account. [Storage and cleanup](CHANGES.md#storage-and-cleanup) explains what happens to unused recovery files.

<a name="upstream-pull-requests"></a>

## Upstream fixes

As of **29 December 2026**, five of the six fixes have merged upstream. Core 2026.12.4 includes the startup fix. iCloud Session Fix covers all six cases.

| Fix | Pull request | Upstream status | Status date | In Core 2026.12.4? |
| --- | --- | --- | --- | :---: |
| Recover a saved session at startup | [Core #194535](https://github.com/home-assistant/core/pull/194535) | 🟢 [Released in Core 2026.12.1](https://github.com/home-assistant/core/releases/tag/2026.12.1) | 7 Dec 2026 | **Yes** |
| Retry sign-in once for Apple error `-900007` | [pyicloud #643](https://github.com/timlaing/pyicloud/pull/643) | 🟢 [Released in pyicloud 2026.12.6](https://github.com/timlaing/pyicloud/releases/tag/2026.12.6) | 29 Dec 2026 | No |
| Recover a session during a location check | [Core #194290](https://github.com/home-assistant/core/pull/194290) | 🔵 Merged into `dev` | 13 Dec 2026 | No |
| Skip recovery for locked accounts | [Core #199968](https://github.com/home-assistant/core/pull/199968) | 🔵 Merged into `dev` | 28 Dec 2026 | No |
| Keep the correct sign-in form after verification | [Core #200361](https://github.com/home-assistant/core/pull/200361) | 🔵 Merged into `dev` | 29 Dec 2026 | No |
| Refresh the Find My session every five minutes | [Core #200332](https://github.com/home-assistant/core/pull/200332) | 🟠 Open | 29 Dec 2026 | No |

Dates refer to the release, the merge into `dev` or the opening of the pull request. [Core 2026.12.4 uses pyicloud 2026.11.1](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/manifest.json), so it doesn’t include the sign-in retry released in pyicloud 2026.12.6.

<details>
<summary>How iCloud Session Fix handles these cases</summary>

- **Startup and polling.** The integration keeps Core’s startup recovery and can try once to recover a rejected session during a location check when the error allows it.
- **Sign-in and verification.** The integration retries the initial request once for a specific `-900007` response without resubmitting your password or code. If device loading fails after verification, you stay in the same account’s sign-in flow with a blank password field.
- **Locked accounts.** The integration skips the extra recovery attempt and pauses automatic sign-in for the loaded account.
- **Find My.** [Core 2026.12.4 disables background refresh](https://github.com/home-assistant/core/blob/2026.12.4/homeassistant/components/icloud/account.py). With polling enabled, iCloud Session Fix uses a Home Assistant timer to refresh the session every five minutes between location checks. This adds network requests without requesting extra locations. [Core #200332](https://github.com/home-assistant/core/pull/200332) proposes using pyicloud’s background monitor.

[Core #196917](https://github.com/home-assistant/core/pull/196917) was an earlier proposal for the five-minute refresh. We withdrew [Core #200194](https://github.com/home-assistant/core/pull/200194) in favor of #200332. This project retains the timer and verification changes from that work. The separate session option is specific to this project.

</details>

## Support

If you still can’t sign in or the prompts return, you can [open an issue](https://github.com/thomasgregg/ha-icloud-session-fix/issues). Include your Core and integration versions and where sign-in stopped or how long it worked. Omit account names, locations, passwords, codes and session data. Please reproduce problems with the built-in integration before reporting them to Home Assistant.

This project is independent of Apple and Home Assistant. The plan is to retire it once the relevant fixes ship in Home Assistant.

[Technical changes and test coverage](CHANGES.md) · [Source attribution](custom_components/icloud/NOTICE.md) · [Apache License 2.0](LICENSE)

# iCloud Session Fix

This independent community build modifies Home Assistant Core 2026.12.4's Apple iCloud integration. Copyright The Home Assistant Authors. Distributed under the Apache License, Version 2.0, included as LICENSE.md.

The original integration is at https://github.com/home-assistant/core/tree/2026.12.4/homeassistant/components/icloud.

The authentication, session, verification, reload and service changes derive from Home Assistant Core development and contributions #199968 and #200194. This build adds optional per-account session isolation, explicit manual sign-in handling, a narrowly scoped sign-in initialization retry, compatibility checks, Repairs and localized messages. It uses the installed pyicloud package. No library code is bundled.

This project is maintained independently of Home Assistant and Apple.

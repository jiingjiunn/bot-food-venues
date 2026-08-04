---
name: telegram-bot-profiles
description: "Configure and inspect Telegram bot tokens per Hermes profile so each profile can use its own bot and behavior."
version: 0.1.0
author: Hermes session implementer
license: MIT
metadata:
  hermes:
    tags: [telegram, gateway, profiles, bot]
    homepage: https://hermes-agent.nousresearch.com/docs/user-guide/messaging/telegram.md
    related_skills: [hermes-agent]
---

# Telegram Bot Profiles

Class-level skill: Hermes can run multiple profiles with independent `TELEGRAM_BOT_TOKEN` values, so each profile can use a different Telegram bot. Use this skill when the user wants to configure per-profile Telegram bots, compare bot tokens across profiles, or make Telegram behavior follow the active profile.

## Quick workflow

1. Verify token storage
   - Each Hermes profile stores `TELEGRAM_BOT_TOKEN` in its own `~/.hermes/profiles/<profile>/.env`.
   - Read across multiple profiles with:
     ```bash
     for p in default bakery food-venues lunch-venues; do
       grep -E "^[^#]*TELEGRAM_BOT_TOKEN=" ~/.hermes/profiles/$p/.env 2>/dev/null || true
     done
     ```

2. Set a bot token for a specific profile
   - The platform supports setting credentials through Hermes:
     ```bash
     export HERMES_HOME=~/.hermes/profiles/<profile>
     hermes config set telegram.bot_token "<token>"
     hermes auth add telegram  # if needed for OAuth/managed flows
     ```
   - If your install prefers direct env editing, write it as:
     - `TELEGRAM_BOT_TOKEN=<token>` in `~/.hermes/profiles/<profile>/.env`
     - Only edit when needed, and never log full token values.

3. Identify which bot a profile uses
   - Sample or search the profile `.env` file:
     - `grep -E "^[^#]*TELEGRAM_BOT_TOKEN=" ~/.hermes/profiles/<profile>/.env`
     - Grep can show partial values for security/review.

4. Restart the gateway for the profile
   ```bash
   hermes -p <profile> gateway run
   ```

## Platform rule

- `TELEGRAM_BOT_TOKEN` is a shared key name, but its payload is profile-scoped via `~/.hermes/profiles/<profile>/.env`.
- Profiles do not need alias setup to own a distinct bot unless the user wants shell-level convenience (`hermes profile alias`).

## Observed pitfalls

- Profile deletion tools may leave behind directory metadata from later deletions, showing stale entries in `hermes profile list`; verify `~/.hermes/profiles/<profile>/` actually exists before assuming a profile still live.
- Some gateway status commands report summary state that may not reflect per-bot isolation; confirm with the token’s actual location under the target profile path.
- Restricting skills from the Telegram menu still relies on config reload/gateway restart; a running gateway can continue serving previously-loaded skill menus until restarted.
- **Telegram enabled flag in config.yaml**: A profile can have `TELEGRAM_BOT_TOKEN` correctly set in `.env` but still not connect to Telegram if `platforms.telegram.enabled: false` in `~/.hermes/profiles/<profile>/config.yaml`. The token alone is not sufficient — you must also verify the platform is enabled in config.yaml. Check with `hermes -p <profile> config show | grep -i telegram` and fix with `hermes -p <profile> config set platforms.telegram.enabled true` followed by a gateway restart.

## Verification

- Confirm with per-profile token listing from step 1 after configuration changes.
- When behavior on Telegram is unexpected, confirm the active gateway is the profile you edited by checking `ps`/processes for `hermes -p <profile> gateway run`.
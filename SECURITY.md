# Security

## Secrets

- Never commit `.env` or `config.json`.
- `config.json` contains **child bot tokens** — treat as a secrets file.
- Rotate any token that was ever committed or shared.

## Access model

| Role | Storage key | Who |
|------|-------------|-----|
| Super-admin | `admins` | IDs from `SUPER_ADMIN_IDS` / `SUPER_ADMIN_ID` in `.env` |
| Registered user | `registered_users` | Anyone who opened the bot in private chat |

On first private message or callback, users are added to `registered_users` only — **not** to `admins`.

Legacy `config.json` where every user was listed under `admins` is migrated automatically: all former `admins` move to `registered_users`; `admins` is reset to super-admin IDs from env.

## Profile isolation

Each user configures **only their own profile** (`profiles[scope][user_id]`). Handlers always use `message.from_user.id` / `query.from_user.id`. Channel and group bindings are unique per bot scope — one channel cannot be linked to two users.

## Bot permissions (Telegram)

- **Channel:** admin with *Edit messages* (footer append).
- **Discussion group:** admin with *Send messages* (auto-replies).

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `BOT_TOKEN` | Yes | Main bot token from @BotFather |
| `SUPER_ADMIN_IDS` | No | Comma-separated Telegram user IDs (default: built-in migration ID) |

## Reporting

If you find a security issue, contact the repository owner privately — do not open a public issue with tokens or live config data.

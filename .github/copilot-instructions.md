# Copilot Instructions

## Build, test, and lint commands

- Install dependencies: `python -m pip install -e '.[dev]'`
- Run the app locally: `read-slack-messages`
- Run all tests: `pytest`
- Run a single test: `pytest tests/test_config.py -k bashrc`
- Run lint: `ruff check .`

## High-level architecture

- The app is a local Python Slack responder built around **Socket Mode**, so it does not require a public webhook URL for development.
- `src/read_slack_messages/config.py` loads secrets from the current environment and falls back to sourcing `~/.bashrc` if required variables are missing.
- `src/read_slack_messages/slack_bot.py` listens for Slack `app_mention`, `message.im`, and App Home-style message payloads, ignores bot/self traffic, and posts the generated reply back into the same conversation.
- `src/read_slack_messages/gemini_client.py` is the Gemini integration layer and keeps responses short by prompt design.
- `src/read_slack_messages/slack_tokens.py` wraps Slack Web API calls and can refresh an expired Slack access token when `SLACK_REFRESH_TOKEN`, `SLACK_CLIENT_ID`, and `SLACK_CLIENT_SECRET` are configured.

## Key conventions

- Local development assumes `SLACK_APP_TOKEN` for Socket Mode plus `SLACK_ACCESS_TOKEN` for the Slack Web API; `SLACK_BOT_TOKEN` is accepted as an alias for the access token.
- The repository's tested Slack manifest uses Socket Mode with bot events `app_home_opened`, `app_mention`, `message.im`, `message.mpim` and user events `message.app_home`, `message.im`.
- `GEMINI_API_KEY` is the primary Gemini secret, but `GEMINI_TOKEN` is accepted as an alias.
- Missing runtime secrets should be loaded from `~/.bashrc` rather than handled through hardcoded defaults or checked-in config files.
- Keep only one running app process during debugging because multiple Socket Mode sessions can split event delivery.
- Channel mentions are answered in a thread; direct messages are answered directly in the same 1:1 conversation.
- Keep Gemini replies short and direct unless the user changes that behavior explicitly.

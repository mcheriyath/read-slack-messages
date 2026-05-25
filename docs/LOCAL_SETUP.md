# Local Setup

## 1. Create the Slack app

Use a Slack app with **Socket Mode** so the app can run locally without a public webhook URL.

### Required Slack configuration

1. Create a Slack app in your workspace.
2. Enable **Socket Mode**.
3. Generate an **App-Level Token** with the `connections:write` scope.
4. Add a bot user to the app.
5. Add these bot token scopes:
   - `app_mentions:read`
   - `im:history`
   - `chat:write`
6. Subscribe to these bot events:
   - `app_mention`
   - `message.im`
7. Install or reinstall the app to the workspace.

For local development, `SLACK_ACCESS_TOKEN` should normally be the app's bot token (`xoxb-...`), and `SLACK_APP_TOKEN` should be the app-level token (`xapp-...`).

## 2. Create a Gemini API key

Create a Gemini API key in Google AI Studio and export it as `GEMINI_API_KEY`.

## 3. Configure environment variables

Add the required variables to `~/.bashrc`:

```bash
export SLACK_APP_TOKEN='xapp-...'
export SLACK_ACCESS_TOKEN='xoxb-...'
export GEMINI_API_KEY='...'
```

### Optional Slack token rotation

If your Slack app uses token rotation, also add:

```bash
export SLACK_REFRESH_TOKEN='xoxe-...'
export SLACK_CLIENT_ID='...'
export SLACK_CLIENT_SECRET='...'
```

Optional:

```bash
export SLACK_PERSIST_TOKENS_TO_BASHRC='true'
```

When `SLACK_PERSIST_TOKENS_TO_BASHRC=true`, refreshed Slack access and refresh tokens are written back into `~/.bashrc` so the next local restart can reuse the latest values.

### Optional Gemini settings

```bash
export GEMINI_MODEL='gemini-3.5-flash'
```

### Optional logging settings

```bash
export LOG_LEVEL='DEBUG'
export SLACK_TRACE_ENABLED='true'
```

`LOG_LEVEL` controls application verbosity. `SLACK_TRACE_ENABLED=true` turns on Slack SDK Socket Mode trace logging in addition to the app's own event and reply logs.

## 4. Install dependencies

```bash
python -m pip install -e '.[dev]'
```

## 5. Start the app

```bash
source ~/.bashrc
read-slack-messages
```

The process stays attached and listens for Slack events until you stop it.

When running, the console logs:

- Socket Mode connect, disconnect, and close events
- Each handled Slack DM or mention with channel/user metadata
- Gemini reply generation attempts
- Successful Slack replies and reply failures

## How replies work

- Direct messages are answered back in the DM conversation
- Channel mentions are answered in a thread under the mentioned message
- Gemini is prompted to keep replies short and direct

## Test and lint commands

```bash
pytest
pytest tests/test_config.py -k bashrc
ruff check .
```

## Troubleshooting

### Missing environment variables

The app first reads the current process environment. If required variables are missing, it automatically runs `source ~/.bashrc` in a subprocess and imports the matching values into the app process.

### Messages are not arriving

Check all of the following:

- Socket Mode is enabled
- `SLACK_APP_TOKEN` is valid
- The bot token has the required scopes
- Event subscriptions include `app_mention` and `message.im`
- The app has been reinstalled after scope changes

### Replies fail after token expiration

If your workspace uses Slack token rotation, provide `SLACK_REFRESH_TOKEN`, `SLACK_CLIENT_ID`, and `SLACK_CLIENT_SECRET`. Without those values, the app can only use the current access token.

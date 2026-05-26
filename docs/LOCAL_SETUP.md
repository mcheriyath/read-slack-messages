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
   - `app_home_opened`
7. Install or reinstall the app to the workspace.

The currently tested app manifest also contains these additional subscriptions:

- **Bot events:** `message.mpim`
- **User events:** `message.app_home`, `message.im`

Those extra subscriptions reflect the current workspace configuration that was debugged live. The responder logic is driven primarily by the bot-facing DM and mention flow.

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

### Optional user token for Slack API testing

If you want to use Slack Web API calls as a user during debugging, add a separate user token:

```bash
export SLACK_USER_AUTH_TOKEN='xoxp-...'
```

The tested user token had these scopes:

- `im:write`
- `im:history`
- `chat:write`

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

- Startup self-check details for Slack auth, workspace, bot identity, and masked token configuration
- Socket Mode connect, disconnect, and close events
- Each handled Slack DM or mention with channel/user metadata
- Gemini reply generation attempts
- Successful Slack replies and reply failures

## How replies work

- Direct messages are answered back in the DM conversation
- Channel mentions are answered in a thread under the mentioned message
- Gemini is prompted to keep replies short and direct

## How to test from Slack

### Manual Slack test

1. Start the app in one terminal.
2. Confirm startup logs show `Slack auth ok`, `Socket Mode connected`, and `Startup self-check passed`.
3. Send a fresh DM to the app in Slack, or invite the app to a channel and send an `@mention`.

### API-based test

You can open the DM channel with the user token:

```bash
BOT_USER_ID=$(curl -sS https://slack.com/api/auth.test \
  -H "Authorization: Bearer $SLACK_ACCESS_TOKEN" \
  | python3 -c 'import sys,json; print(json.load(sys.stdin)["user_id"])')

curl -sS -X POST https://slack.com/api/conversations.open \
  -H "Authorization: Bearer $SLACK_USER_AUTH_TOKEN" \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode "users=$BOT_USER_ID"
```

However, the live debugging session showed that `chat.postMessage` into the app conversation can still appear as an **app-authored** message, which the responder ignores. For that reason, a manual Slack message is the reliable end-to-end test.

### Local code-path test

If Slack event delivery is still unclear, mock the inbound event locally to confirm the responder logic itself is healthy:

```bash
python - <<'PY'
from read_slack_messages.slack_bot import SlackGeminiBot

class FakeResponder:
    def generate_reply(self, text: str) -> str:
        print(f"GEMINI_INPUT={text!r}")
        return "mock reply from gemini"

class FakeTokenManager:
    def api_call(self, method_name: str, **kwargs):
        print(f"SLACK_POST method={method_name} kwargs={kwargs}")
        return {"ok": True, "ts": "123.456"}

bot = SlackGeminiBot.__new__(SlackGeminiBot)
bot._own_user_id = "U0B66A3QR52"
bot._responder = FakeResponder()
bot._token_manager = FakeTokenManager()

event = {
    "type": "message",
    "channel": "D123TEST",
    "channel_type": "im",
    "user": "U36FBLUN6",
    "text": "hello mock slack message",
    "ts": "111.222",
}

bot._handle_event(event)
PY
```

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

- The startup self-check logs `Slack auth ok` and `Socket Mode connected`
- Socket Mode is enabled
- `SLACK_APP_TOKEN` is valid
- The bot token has the required scopes
- Event subscriptions include at least `app_mention`, `message.im`, and `app_home_opened`
- The app has been reinstalled after scope changes
- Only one app process is running at a time
- The app has been invited to the channel before testing `@mentions`

### Curl message appears in Slack but does not trigger a reply

That usually means the API call created an app-authored message rather than a human-authored inbound message. In the live debug session, `chat.postMessage` into the app conversation succeeded but produced a message with the app's `bot_id`/`app_id`, so the responder correctly ignored it.

### Replies fail after token expiration

If your workspace uses Slack token rotation, provide `SLACK_REFRESH_TOKEN`, `SLACK_CLIENT_ID`, and `SLACK_CLIENT_SECRET`. Without those values, the app can only use the current access token.

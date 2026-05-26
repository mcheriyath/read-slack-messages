# Read Slack Messages with Gemini

This project runs a local Python Slack app that listens for direct messages and `@mentions`, generates a short Gemini response, and posts that reply back into Slack.

## What it does

- Connects to Slack over **Socket Mode** for local development
- Reads incoming **Slack DM/App Home conversations** and **app mentions**
- Generates a **short, concise** reply with Gemini
- Posts the response back to the same Slack conversation
- Loads required secrets from environment variables and falls back to sourcing `~/.bashrc` if they are missing from the current process

## Quick start

1. Install Python 3.11+
2. Install dependencies:

   ```bash
   python -m pip install -e '.[dev]'
   ```

3. Add the required environment variables to `~/.bashrc`:

   ```bash
   export SLACK_APP_TOKEN='xapp-...'
   export SLACK_ACCESS_TOKEN='xoxb-...'
   export GEMINI_API_KEY='...'
   ```

4. Reload your shell:

   ```bash
   source ~/.bashrc
   ```

5. Start the app:

   ```bash
   read-slack-messages
   ```

By default the app logs connection lifecycle, received Slack events, Gemini reply generation, and reply posting to the console. For more verbose Slack socket logs:

```bash
export LOG_LEVEL='DEBUG'
export SLACK_TRACE_ENABLED='true'
```

On startup, the app now also logs a self-check summary with the Slack workspace, bot identity, masked token details, and whether the initial Socket Mode `hello` handshake was received.

For the full Slack app setup, including the verified event subscriptions, optional token rotation variables, curl-testing notes, and troubleshooting, see [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md).

## Verified Slack setup notes

- The app uses **Socket Mode**, so there is **no Request URL** for local testing.
- Keep only **one running app process** at a time. Multiple Socket Mode sessions can split event delivery and make debugging misleading.
- In the tested workspace, the app manifest includes:
  - **Bot events:** `app_home_opened`, `app_mention`, `message.im`, `message.mpim`
  - **User events:** `message.app_home`, `message.im`
- For API-driven Slack testing, a separate user token such as `SLACK_USER_AUTH_TOKEN` may be useful, but `chat.postMessage` into the app conversation can still appear as an app-authored message and may not trigger the responder logic.

## Development commands

- Run the app:

  ```bash
  read-slack-messages
  ```

- Run tests:

  ```bash
  pytest
  ```

- Run a single test:

  ```bash
  pytest tests/test_config.py -k bashrc
  ```

- Run lint:

  ```bash
  ruff check .
  ```

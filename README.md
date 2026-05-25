# Read Slack Messages with Gemini

This project runs a local Python Slack app that listens for direct messages and `@mentions`, generates a short Gemini response, and posts that reply back into Slack.

## What it does

- Connects to Slack over **Socket Mode** for local development
- Reads incoming **DMs** and **app mentions**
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

For the full Slack app setup, optional token rotation variables, and troubleshooting, see [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md).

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

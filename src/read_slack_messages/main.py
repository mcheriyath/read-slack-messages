from __future__ import annotations

import logging

from .config import load_settings
from .slack_bot import SlackGeminiBot


def main() -> int:
    settings = load_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    bot = SlackGeminiBot(settings)
    bot.start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

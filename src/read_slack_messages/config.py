from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"


@dataclass(frozen=True)
class Settings:
    slack_app_token: str
    slack_access_token: str
    gemini_api_key: str
    slack_refresh_token: str | None = None
    slack_client_id: str | None = None
    slack_client_secret: str | None = None
    gemini_model: str = DEFAULT_GEMINI_MODEL
    persist_tokens_to_bashrc: bool = False
    log_level: str = "INFO"
    slack_trace_enabled: bool = False
    bashrc_path: Path = Path.home() / ".bashrc"


def load_settings() -> Settings:
    required_names = {
        "SLACK_APP_TOKEN",
        "SLACK_ACCESS_TOKEN",
        "GEMINI_API_KEY",
    }
    optional_names = {
        "SLACK_BOT_TOKEN",
        "SLACK_REFRESH_TOKEN",
        "SLACK_CLIENT_ID",
        "SLACK_CLIENT_SECRET",
        "SLACK_PERSIST_TOKENS_TO_BASHRC",
        "GEMINI_TOKEN",
        "GEMINI_MODEL",
        "LOG_LEVEL",
        "SLACK_TRACE_ENABLED",
    }

    missing = {name for name in required_names if not os.getenv(name)}
    if missing:
        sourced = _load_from_bashrc(required_names | optional_names)
        for name, value in sourced.items():
            if value and not os.getenv(name):
                os.environ[name] = value

    slack_access_token = os.getenv("SLACK_ACCESS_TOKEN") or os.getenv("SLACK_BOT_TOKEN")
    gemini_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_TOKEN")

    missing_after_source = []
    if not os.getenv("SLACK_APP_TOKEN"):
        missing_after_source.append("SLACK_APP_TOKEN")
    if not slack_access_token:
        missing_after_source.append("SLACK_ACCESS_TOKEN")
    if not gemini_api_key:
        missing_after_source.append("GEMINI_API_KEY")

    if missing_after_source:
        missing_list = ", ".join(sorted(missing_after_source))
        raise RuntimeError(
            "Missing required environment variables: "
            f"{missing_list}. Set them in the current environment or in ~/.bashrc."
        )

    return Settings(
        slack_app_token=os.environ["SLACK_APP_TOKEN"],
        slack_access_token=slack_access_token,
        gemini_api_key=gemini_api_key,
        slack_refresh_token=os.getenv("SLACK_REFRESH_TOKEN"),
        slack_client_id=os.getenv("SLACK_CLIENT_ID"),
        slack_client_secret=os.getenv("SLACK_CLIENT_SECRET"),
        gemini_model=os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        persist_tokens_to_bashrc=_as_bool(os.getenv("SLACK_PERSIST_TOKENS_TO_BASHRC")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        slack_trace_enabled=_as_bool(os.getenv("SLACK_TRACE_ENABLED")),
    )


def _load_from_bashrc(var_names: set[str]) -> dict[str, str]:
    command = "source ~/.bashrc >/dev/null 2>&1; env"
    completed = subprocess.run(
        ["bash", "-lc", command],
        check=True,
        capture_output=True,
        text=True,
    )
    exported: dict[str, str] = {}
    for line in completed.stdout.splitlines():
        if "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name in var_names:
            exported[name] = value
    return exported


def _as_bool(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}

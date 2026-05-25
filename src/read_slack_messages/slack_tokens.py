from __future__ import annotations

import logging
import shlex
from pathlib import Path

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from .config import Settings

LOGGER = logging.getLogger(__name__)
REFRESHABLE_ERRORS = {"invalid_auth", "not_authed", "token_expired", "token_revoked"}


class SlackTokenManager:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._access_token = settings.slack_access_token
        self._refresh_token = settings.slack_refresh_token

    @property
    def access_token(self) -> str:
        return self._access_token

    def auth_test(self) -> dict[str, object]:
        return self.api_call("auth_test")

    def api_call(self, method_name: str, **kwargs: object) -> dict[str, object]:
        client = WebClient(token=self._access_token)
        method = getattr(client, method_name)
        try:
            return method(**kwargs).data
        except SlackApiError as exc:
            if self._should_refresh(exc):
                LOGGER.info("Slack access token rejected; attempting refresh.")
                self.refresh_access_token()
                retry_client = WebClient(token=self._access_token)
                retry_method = getattr(retry_client, method_name)
                return retry_method(**kwargs).data
            raise

    def refresh_access_token(self) -> None:
        if not self._refresh_token:
            raise RuntimeError(
                "Slack access token refresh was required, but SLACK_REFRESH_TOKEN is not set."
            )
        if not self._settings.slack_client_id or not self._settings.slack_client_secret:
            raise RuntimeError(
                "Slack token rotation requires SLACK_CLIENT_ID and SLACK_CLIENT_SECRET."
            )

        client = WebClient()
        response = client.oauth_v2_access(
            client_id=self._settings.slack_client_id,
            client_secret=self._settings.slack_client_secret,
            grant_type="refresh_token",
            refresh_token=self._refresh_token,
        ).data

        self._access_token = str(response["access_token"])
        self._refresh_token = str(response["refresh_token"])

        if self._settings.persist_tokens_to_bashrc:
            self._persist_tokens(self._settings.bashrc_path)

    def _persist_tokens(self, bashrc_path: Path) -> None:
        existing = bashrc_path.read_text(encoding="utf-8") if bashrc_path.exists() else ""
        updated = _upsert_export(existing, "SLACK_ACCESS_TOKEN", self._access_token)
        updated = _upsert_export(updated, "SLACK_REFRESH_TOKEN", self._refresh_token or "")
        bashrc_path.write_text(updated, encoding="utf-8")
        LOGGER.info("Persisted refreshed Slack tokens to %s", bashrc_path)

    def _should_refresh(self, exc: SlackApiError) -> bool:
        error = exc.response.get("error")
        return bool(self._refresh_token and error in REFRESHABLE_ERRORS)


def _upsert_export(content: str, name: str, value: str) -> str:
    line = f"export {name}={shlex.quote(value)}"
    lines = content.splitlines()
    replaced = False
    for index, existing in enumerate(lines):
        if existing.startswith(f"export {name}="):
            lines[index] = line
            replaced = True
            break
    if not replaced:
        lines.append(line)
    trailing_newline = "\n" if content.endswith("\n") or not content else ""
    return "\n".join(lines) + trailing_newline

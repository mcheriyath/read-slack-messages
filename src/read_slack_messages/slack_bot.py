from __future__ import annotations

import json
import logging
import threading
from collections.abc import Mapping
from threading import Event

from slack_sdk.socket_mode import SocketModeClient
from slack_sdk.socket_mode.request import SocketModeRequest
from slack_sdk.socket_mode.response import SocketModeResponse
from slack_sdk.web import WebClient

from .config import Settings
from .gemini_client import GeminiResponder
from .message_utils import normalize_event_text, should_handle_event
from .slack_tokens import SlackTokenManager

LOGGER = logging.getLogger(__name__)


class SlackGeminiBot:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._token_manager = SlackTokenManager(settings)
        auth_info = self._token_manager.auth_test()
        self._own_user_id = str(auth_info.get("user_id") or "")
        self._bot_id = str(auth_info.get("bot_id") or "")
        self._team = str(auth_info.get("team") or "")
        self._team_id = str(auth_info.get("team_id") or "")
        self._workspace_url = str(auth_info.get("url") or "")
        self._responder = GeminiResponder(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
        )
        self._shutdown_event = Event()
        self._connected_event = Event()
        self._socket_client = SocketModeClient(
            app_token=settings.slack_app_token,
            web_client=WebClient(token=self._token_manager.access_token),
            trace_enabled=settings.slack_trace_enabled,
            all_message_trace_enabled=settings.slack_trace_enabled,
            on_message_listeners=[self._log_socket_message],
            on_error_listeners=[self._log_socket_error],
            on_close_listeners=[self._log_socket_close],
        )
        self._socket_client.socket_mode_request_listeners.append(self._process_request)

    def start(self) -> None:
        self._log_startup_diagnostics()
        self._socket_client.connect()
        if self._connected_event.wait(timeout=10):
            LOGGER.info("Startup self-check passed: Socket Mode hello received from Slack.")
        else:
            LOGGER.warning(
                "Startup self-check incomplete: no Socket Mode hello received within 10 seconds. "
                "Check SLACK_APP_TOKEN, Socket Mode enablement, and network connectivity."
            )
        self._shutdown_event.wait()

    def _process_request(self, client: SocketModeClient, request: SocketModeRequest) -> None:
        if request.type != "events_api":
            LOGGER.debug("Ignoring non-events Socket Mode request type=%s", request.type)
            return

        client.send_socket_mode_response(SocketModeResponse(envelope_id=request.envelope_id))
        payload = request.payload or {}
        event = payload.get("event", {})
        if not isinstance(event, Mapping):
            LOGGER.warning("Skipping unexpected event payload: %r", payload)
            return
        if not should_handle_event(event, self._own_user_id or None):
            LOGGER.debug("Ignoring event: %s", _summarize_event(event))
            return

        LOGGER.info("Received Slack event: %s", _summarize_event(event))

        threading.Thread(
            target=self._handle_event,
            args=(event,),
            daemon=True,
        ).start()

    def _handle_event(self, event: Mapping[str, object]) -> None:
        channel = str(event["channel"])
        incoming_text = normalize_event_text(str(event.get("text", "")), self._own_user_id or None)
        if not incoming_text:
            LOGGER.info("Ignoring empty Slack message after normalization: %s", _summarize_event(event))
            return

        try:
            LOGGER.info(
                "Generating Gemini reply for channel=%s user=%s text=%r",
                channel,
                event.get("user", "unknown"),
                incoming_text[:200],
            )
            reply = self._responder.generate_reply(incoming_text)
        except Exception:
            LOGGER.exception("Gemini reply generation failed.")
            reply = "I hit an error while drafting a reply. Please try again in a moment."

        message_kwargs: dict[str, object] = {
            "channel": channel,
            "text": reply,
        }
        if event.get("channel_type") not in {"im", "app_home"}:
            message_kwargs["thread_ts"] = event.get("thread_ts") or event["ts"]

        try:
            response = self._token_manager.api_call("chat_postMessage", **message_kwargs)
            LOGGER.info(
                "Posted Slack reply: channel=%s ts=%s thread_ts=%s text=%r",
                channel,
                response.get("ts", "unknown"),
                message_kwargs.get("thread_ts", "dm"),
                reply[:200],
            )
        except Exception:
            LOGGER.exception("Posting reply back to Slack failed.")
            raise

    def _log_socket_message(self, message: str) -> None:
        try:
            payload = json.loads(message)
        except json.JSONDecodeError:
            LOGGER.debug("Socket Mode raw message: %s", message[:500])
            return

        message_type = payload.get("type")
        if message_type == "hello":
            self._connected_event.set()
            connection_info = payload.get("connection_info", {})
            LOGGER.info(
                "Socket Mode connected: app_id=%s num_connections=%s",
                connection_info.get("app_id", "unknown"),
                payload.get("num_connections", "unknown"),
            )
            return
        if message_type == "disconnect":
            LOGGER.warning(
                "Socket Mode disconnect requested: reason=%s debug_info=%s",
                payload.get("reason", "unknown"),
                payload.get("debug_info", {}),
            )
            return
        LOGGER.debug("Socket Mode message type=%s", message_type)

    def _log_socket_error(self, error: Exception) -> None:
        LOGGER.exception("Socket Mode client error", exc_info=error)

    def _log_socket_close(self, code: int, reason: str | None) -> None:
        LOGGER.warning("Socket Mode connection closed: code=%s reason=%s", code, reason or "")

    def _log_startup_diagnostics(self) -> None:
        LOGGER.info(
            "Slack auth ok: team=%s team_id=%s bot_user=%s bot_id=%s workspace_url=%s",
            self._team or "unknown",
            self._team_id or "unknown",
            self._own_user_id or "unknown",
            self._bot_id or "unknown",
            self._workspace_url or "unknown",
        )
        LOGGER.info(
            "Startup config: app_token=%s access_token=%s gemini_model=%s slack_trace=%s",
            _mask_token(self._settings.slack_app_token),
            _mask_token(self._token_manager.access_token),
            self._settings.gemini_model,
            self._settings.slack_trace_enabled,
        )
        LOGGER.info("Starting Slack Socket Mode client.")


def _summarize_event(event: Mapping[str, object]) -> str:
    return (
        f"type={event.get('type')} "
        f"channel={event.get('channel')} "
        f"channel_type={event.get('channel_type')} "
        f"user={event.get('user')} "
        f"thread_ts={event.get('thread_ts')} "
        f"ts={event.get('ts')} "
        f"text={str(event.get('text', ''))[:120]!r}"
    )


def _mask_token(token: str) -> str:
    if len(token) <= 10:
        return "***"
    return f"{token[:6]}...{token[-4:]}"

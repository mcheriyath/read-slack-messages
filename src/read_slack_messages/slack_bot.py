from __future__ import annotations

import logging
import threading
from collections.abc import Mapping
from threading import Event

from slack_sdk.socket_mode import SocketModeClient
from slack_sdk.socket_mode.request import SocketModeRequest
from slack_sdk.socket_mode.response import SocketModeResponse

from .config import Settings
from .gemini_client import GeminiResponder
from .message_utils import normalize_event_text, should_handle_event
from .slack_tokens import SlackTokenManager

LOGGER = logging.getLogger(__name__)


class SlackGeminiBot:
    def __init__(self, settings: Settings) -> None:
        self._token_manager = SlackTokenManager(settings)
        auth_info = self._token_manager.auth_test()
        self._own_user_id = str(auth_info.get("user_id") or "")
        self._responder = GeminiResponder(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
        )
        self._shutdown_event = Event()
        self._socket_client = SocketModeClient(app_token=settings.slack_app_token)
        self._socket_client.socket_mode_request_listeners.append(self._process_request)

    def start(self) -> None:
        LOGGER.info("Starting Slack Socket Mode client.")
        self._socket_client.connect()
        self._shutdown_event.wait()

    def _process_request(self, client: SocketModeClient, request: SocketModeRequest) -> None:
        if request.type != "events_api":
            return

        client.send_socket_mode_response(SocketModeResponse(envelope_id=request.envelope_id))
        payload = request.payload or {}
        event = payload.get("event", {})
        if not isinstance(event, Mapping):
            LOGGER.warning("Skipping unexpected event payload: %r", payload)
            return
        if not should_handle_event(event, self._own_user_id or None):
            return

        threading.Thread(
            target=self._handle_event,
            args=(event,),
            daemon=True,
        ).start()

    def _handle_event(self, event: Mapping[str, object]) -> None:
        channel = str(event["channel"])
        incoming_text = normalize_event_text(str(event.get("text", "")), self._own_user_id or None)
        if not incoming_text:
            LOGGER.info("Ignoring empty Slack message after normalization.")
            return

        try:
            reply = self._responder.generate_reply(incoming_text)
        except Exception:
            LOGGER.exception("Gemini reply generation failed.")
            reply = "I hit an error while drafting a reply. Please try again in a moment."

        message_kwargs: dict[str, object] = {
            "channel": channel,
            "text": reply,
        }
        if event.get("channel_type") != "im":
            message_kwargs["thread_ts"] = event.get("thread_ts") or event["ts"]

        try:
            self._token_manager.api_call("chat_postMessage", **message_kwargs)
        except Exception:
            LOGGER.exception("Posting reply back to Slack failed.")
            raise

from __future__ import annotations

from google import genai


class GeminiResponder:
    def __init__(self, api_key: str, model: str) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def generate_reply(self, incoming_text: str) -> str:
        prompt = (
            "You are replying to a Slack message.\n"
            "Reply in at most two short sentences.\n"
            "Be direct, helpful, and concise.\n"
            "If the message is unclear, ask one short clarifying question.\n\n"
            f"Slack message:\n{incoming_text.strip()}"
        )
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
        )
        reply = (response.text or "").strip()
        if not reply:
            raise RuntimeError("Gemini returned an empty response.")
        return _normalize_reply(reply)


def _normalize_reply(reply: str) -> str:
    compact = " ".join(reply.split())
    if len(compact) <= 500:
        return compact
    return compact[:497].rstrip() + "..."

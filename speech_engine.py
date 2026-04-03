import os
import queue
import threading

import anthropic


class SpeechEngine:
    MODEL = "claude-haiku-4-5-20251001"
    MAX_TOKENS = 30

    def __init__(self):
        self._queue = queue.Queue()
        self._api_key = os.environ.get("ANTHROPIC_API_KEY")

    @property
    def available(self) -> bool:
        return self._api_key is not None

    def speak(self, situation: str):
        if not self.available:
            return
        threading.Thread(target=self._fetch, args=(situation,), daemon=True).start()

    def poll(self):
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    def _fetch(self, situation: str):
        try:
            client = anthropic.Anthropic(api_key=self._api_key)
            message = client.messages.create(
                model=self.MODEL,
                max_tokens=self.MAX_TOKENS,
                messages=[{
                    "role": "user",
                    "content": (
                        "You are Yonder, a small ASCII owl living on someone's desktop. "
                        f"Write ONE short sentence (max 12 words) reacting to: {situation}. "
                        "Be witty, slightly grumpy, or curious. No quotes around the response."
                    ),
                }],
            )
            text = message.content[0].text.strip()
            self._queue.put(text)
        except Exception:
            pass

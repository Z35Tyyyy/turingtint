"""Client for the TuringTint model API on Hugging Face, used by the small Render service."""
from __future__ import annotations

import json
import os
import threading
import time

SPACE_API = "https://keekeee-turingtint.hf.space/gradio_api/call/detect"
MAX_CHARS = 20_000
MAX_RESPONSE_BYTES = 1_000_000
DEADLINE_SECONDS = 75


class DetectorUnavailable(Exception):
    """Carries a message that is safe to show to the visitor."""


class HostedDetector:
    """Sends a passage only when called; the route checks the visitor's consent first."""

    def __init__(self):
        self._slots = threading.BoundedSemaphore(4)

    @property
    def available(self) -> bool:
        return bool(os.getenv("HF_TOKEN", "").strip())

    def _request(self, text: str) -> str:
        import httpx
        headers = {"Authorization": "Bearer " + os.getenv("HF_TOKEN", "").strip()}
        deadline = time.monotonic() + DEADLINE_SECONDS
        with httpx.Client(timeout=httpx.Timeout(60, connect=10), headers=headers,
                          follow_redirects=False, trust_env=False) as client:
            started = client.post(SPACE_API, json={"data": [text]})
            started.raise_for_status()
            event_id = started.json()["event_id"]
            if not isinstance(event_id, str) or not event_id.isalnum():
                raise ValueError("Invalid event id")
            with client.stream("GET", f"{SPACE_API}/{event_id}") as response:
                response.raise_for_status()
                chunks = bytearray()
                for chunk in response.iter_bytes():
                    if time.monotonic() > deadline or len(chunks) + len(chunk) > MAX_RESPONSE_BYTES:
                        raise ValueError("Detector response limit")
                    chunks.extend(chunk)
        return chunks.decode("utf-8")

    def detect(self, text: str) -> dict:
        if not self.available:
            raise DetectorUnavailable("The detector is not configured on this server.")
        if len(text) > MAX_CHARS:
            raise DetectorUnavailable(f"AI signals support at most {MAX_CHARS:,} characters. Shorten the passage to include them.")
        if not self._slots.acquire(blocking=False):
            raise DetectorUnavailable("Several passages are being checked right now. Try again shortly.")
        try:
            stream = self._request(text)
        except Exception:
            raise DetectorUnavailable("The detector is not responding. It may be starting; try again in a minute.") from None
        finally:
            self._slots.release()
        event, data = None, None
        for line in stream.replace("\r\n", "\n").split("\n"):
            if line.startswith("event: "):
                event = line[7:].strip()
            elif line.startswith("data: ") and event in ("complete", "error"):
                data = line[6:]
                break
        try:
            payload = json.loads(data)
            if event == "complete":
                result = payload[0]
                if not isinstance(result["label"], str) or not result["document"]["components"] or not isinstance(result["sentences"]["segments"], list):
                    raise ValueError("Unexpected detector result")
                return result
            detail = payload.get("error") if isinstance(payload, dict) else None
        except Exception:
            detail = None
        if isinstance(detail, str) and "quota" in f"{detail} {payload.get('title', '')}".lower():
            raise DetectorUnavailable("The free daily GPU limit for AI signals is used up. Try again tomorrow.")
        if isinstance(detail, str) and len(detail) <= 200:
            raise DetectorUnavailable(detail)
        raise DetectorUnavailable("The detector could not finish. Try a shorter passage or try again later.")

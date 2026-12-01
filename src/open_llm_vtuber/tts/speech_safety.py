"""Last line of defence: technical errors must never reach TTS.

Errors are logged only. If Aiko needs to acknowledge a hiccup at all, a single
short in-character line is used, rate-limited by a cooldown.
"""

import logging
import re
import time
from typing import Callable, Optional

logger = logging.getLogger(__name__)

FALLBACK_LINE = "Hold on chat, I have way too many Chrome tabs open in my brain right now."

ERROR_SPEECH_RE = re.compile(
    r"(?:"
    r"error calling the chat endpoint|"
    r"rate limit|too many requests|\b429\b|"
    r"traceback|\bexception\b|"
    r"api(?:error| connection)|failed to connect|"
    r"see the logs|wsserverhandshakeerror|"
    r"httpx?\s*[45]\d\d|\b[45]\d\d\s+(?:error|too many requests)"
    r")",
    re.IGNORECASE,
)


class SpeechSafety:
    """Turn error-looking text into silence or one cooldown-limited fallback."""

    def __init__(
        self,
        cooldown: float = 90.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._cooldown = cooldown
        self._clock = clock
        self._last_fallback_at = float("-inf")

    def guard(self, text: str) -> Optional[str]:
        """Return speakable text, the fallback line, or None for silence."""
        if not ERROR_SPEECH_RE.search(text or ""):
            return text

        # Log details for debugging only - never yield them to the avatar.
        logger.info("Suppressed technical error before TTS: %s", text[:200])

        now = self._clock()
        if now - self._last_fallback_at < self._cooldown:
            return None
        self._last_fallback_at = now
        return FALLBACK_LINE

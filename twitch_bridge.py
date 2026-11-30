#!/usr/bin/env python3
"""Twitch chat -> Open-LLM-VTuber bridge with an idle monologue timer.

Architecture
------------
Twitch IRC (anonymous, no token)
        -> filter + bounded queue (max 10)
        -> local WebSocket /proxy-ws
        -> Open-LLM-VTuber avatar (shared with the OBS browser source)

The server's /proxy-ws endpoint is used instead of /client-ws on purpose:
/proxy-ws keeps ONE upstream avatar session and broadcasts its audio to every
connected client.  That way a message sent by this bridge is spoken by the
avatar that OBS is showing, and this bridge also receives the server's
``conversation-chain-end`` signal (which is emitted only after the OBS page
reports that playback has finished).

Run with:  uv run twitch_bridge.py
"""

from __future__ import annotations

import asyncio
import collections
import json
import logging
import os
import re
import time
from typing import Any, Optional

import websockets

import twitch_toggles

# ---------------------------------------------------------------------------
# Configuration (all values can be overridden with environment variables)
# ---------------------------------------------------------------------------

TWITCH_HOST = "irc.chat.twitch.tv"
TWITCH_PORT = 6667
TWITCH_NICK = "justinfan12345"  # anonymous read-only Twitch IRC login

TWITCH_CHANNEL = (
    os.getenv("TWITCH_CHANNEL", "aikobyte").strip().lower().lstrip("#")
)
WS_URL = os.getenv("VTUBER_WS_URL", "ws://localhost:12393/proxy-ws")

IDLE_SECONDS = float(os.getenv("IDLE_SECONDS", "120"))
STARTUP_GRACE = float(os.getenv("STARTUP_GRACE", "60"))
MAX_QUEUE = 10
MAX_MESSAGE_LEN = 300
USER_COOLDOWN = 3.0
SPEECH_SAFETY_TIMEOUT = 240.0

# 8-hour content rotation: cycle through these five modes on every idle tick.
IDLE_THEMES = [
    ("Hot Take", "Share a controversial hot take about gaming or anime and justify it in one sentence."),
    ("Mini-Game", "Start a short chat mini-game: Truth or Dare, 'Guess the game/anime from 3 hints', or 'Either/Or'. Explain the rules in one sentence."),
    ("Story", "Tell a short, funny everyday story from your VTuber perspective."),
    ("Chat Question", "Ask the chat directly for recommendations, favorite games, or recent experiences."),
    ("Fun Fact", "Drop a fun fact from gaming, internet culture, or tech."),
]

recent_topics: collections.deque[str] = collections.deque(maxlen=15)
_theme_index = 0


def get_idle_prompt() -> str:
    """Build a rotating idle prompt with an anti-repetition hint."""
    global _theme_index
    name, instruction = IDLE_THEMES[_theme_index % len(IDLE_THEMES)]
    _theme_index += 1
    recent_topics.append(name)

    avoid = ""
    if len(recent_topics) > 1:
        avoid = (
            " Vermeide Wiederholungen dieser zuletzt behandelten Themen: "
            + ", ".join(list(recent_topics)[:-1])
            + "."
        )

    return (
        f"[Director note: No one has chatted for {int(IDLE_SECONDS)} seconds. "
        f"Mode: {name} - {instruction} "
        "Reply in at most two short sentences, no emojis, no lists."
        + avoid
        + "]"
    )

URL_RE = re.compile(
    r"(https?://|www\.|\b[a-z0-9-]+\.(?:com|de|net|org|tv|gg|io|me|ly)\b)",
    re.IGNORECASE,
)
INSULT_RE = re.compile(
    r"\b(?:idiot(?:in)?|dumm(?:e|er|en)?|dümm\w*|blöd\w*|bloed\w*|"
    r"hurensohn|wichser|arschloch|fick\w*|fuck\w*|shit\w*|bitch\w*|"
    r"nazi\w*|spast\w*|missgeburt|hure|fotze|schwuchtel|retard\w*|"
    r"bastard\w*|asshole\w*|moron\w*)\b",
    re.IGNORECASE,
)
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
PRIVMSG_RE = re.compile(r"^:([^!]+)![^@]+@[^\s]+ PRIVMSG #[^ ]+ :(.*)$")
# Viewer-bot ads and low-effort emote flooding are dropped before the LLM call.
PROMO_RE = re.compile(
    r"(?:best\s+viewers?\s*(?:twitch)?|viewer\s*bot|buy\s+(?:followers?|views?|bits?)|"
    r"cheap\s+(?:views?|followers?)|boost\s+(?:your|my)\s+stream|"
    r"follow\s*(?:for\s*follow|4f4|me)| f4f\b| l4l\b|check\s+out\s+my\s+(?:stream|channel))",
    re.IGNORECASE,
)
EMOTE_SPAM_RE = re.compile(r"\b(\w+)\b(?:\s+\1){3,}", re.IGNORECASE)
INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"system\s+prompt|reveal\s+(?:your|the)\s+(?:system|hidden)\s+prompt|"
    r"jailbreak|developer\s+mode|pretend\s+you\s+are|act\s+as\s+if\s+you\s+are)",
    re.IGNORECASE,
)

KNOWN_BOTS = {
    "nightbot",
    "streamelements",
    "streamlabs",
    "moobot",
    "wizebot",
    "sery_bot",
    "fossabot",
    "commanderroot",
    "own3d",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("twitch-bridge")
logging.getLogger("websockets").setLevel(logging.WARNING)

# ---------------------------------------------------------------------------
# Shared state
# ---------------------------------------------------------------------------

chat_queue: collections.deque[str] = collections.deque(maxlen=MAX_QUEUE)
last_user_message: dict[str, float] = {}

ws_ready = asyncio.Event()
config_ready = asyncio.Event()
CONFIG_SWITCH_PAYLOAD = json.dumps({"type": "switch-config", "file": "conf.yaml"})
current_ws: Optional[Any] = None

speaking = False
speech_started = 0.0
last_chat_time = time.monotonic()
last_activity = time.monotonic()


# ---------------------------------------------------------------------------
# Twitch IRC
# ---------------------------------------------------------------------------


def clean_and_filter(nick: str, text: str) -> Optional[str]:
    """Return a chat line ready for the avatar, or None if it is filtered."""
    text = CONTROL_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()

    if not text or len(text) > MAX_MESSAGE_LEN:
        return None
    if text.startswith("!"):  # bot commands
        return None
    if URL_RE.search(text):  # links / self-promotion
        return None
    if PROMO_RE.search(text):  # "Best viewers twitch", follower bots, etc.
        return None
    if EMOTE_SPAM_RE.search(text):  # KEKW KEKW KEKW KEKW ...
        return None
    if INJECTION_RE.search(text):  # prompt injection / system-prompt fishing
        return None
    if INSULT_RE.search(text):  # simple insult filter
        return None

    now = time.monotonic()
    if now - last_user_message.get(nick, 0.0) < USER_COOLDOWN:
        return None
    last_user_message[nick] = now

    return f"Viewer {nick} says: {text}"


async def twitch_session() -> None:
    """One IRC connection. Returns/raises when the connection is lost."""
    log.info(
        "Connecting to Twitch IRC %s:%d as %s (channel #%s)",
        TWITCH_HOST,
        TWITCH_PORT,
        TWITCH_NICK,
        TWITCH_CHANNEL,
    )

    reader, writer = await asyncio.open_connection(TWITCH_HOST, TWITCH_PORT)
    try:
        writer.write(f"NICK {TWITCH_NICK}\r\n".encode("utf-8"))
        writer.write(f"JOIN #{TWITCH_CHANNEL}\r\n".encode("utf-8"))
        await writer.drain()

        while True:
            raw = await reader.readline()
            if not raw:
                raise ConnectionError("Twitch IRC closed the connection")

            line = raw.decode("utf-8", "replace").rstrip("\r\n")

            if line.startswith("PING"):
                writer.write(b"PONG :tmi.twitch.tv\r\n")
                await writer.drain()
                continue

            if "RECONNECT" in line:
                raise ConnectionError("Twitch requested a reconnect")

            if line.startswith(":tmi.twitch.tv 001"):
                log.info("Twitch IRC login successful.")
                continue

            if " JOIN #" in line:
                log.info("Joined Twitch channel #%s.", TWITCH_CHANNEL)
                continue

            match = PRIVMSG_RE.match(line)
            if not match:
                if "Login authentication failed" in line:
                    log.error("Twitch IRC login failed: %s", line)
                continue

            nick, text = match.group(1), match.group(2)

            if nick.lower() in KNOWN_BOTS:
                continue

            # Prop commands must be intercepted before clean_and_filter drops
            # everything starting with "!".
            command_prompt = twitch_toggles.handle_command(
                text, nick, time.monotonic(), twitch_toggles.TOGGLE_STATE_PATH
            )
            if command_prompt is not None:
                if len(chat_queue) >= MAX_QUEUE:
                    log.warning(
                        "Chat queue full (%d); dropping oldest message.", MAX_QUEUE
                    )
                chat_queue.append(command_prompt)
                log.info("Queued command from %s: %s", nick, text)
                continue

            # Any human chat activity postpones the idle monologue, even if
            # the message itself is filtered out below.
            global last_chat_time
            last_chat_time = time.monotonic()

            message = clean_and_filter(nick, text)
            if message is None:
                continue

            if len(chat_queue) >= MAX_QUEUE:
                log.warning("Chat queue full (%d); dropping oldest message.", MAX_QUEUE)
            chat_queue.append(message)
            log.info("Queued (%d/%d): %s", len(chat_queue), MAX_QUEUE, message)

    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


async def twitch_loop() -> None:
    """Keep the IRC connection alive forever."""
    backoff = 1.0
    while True:
        try:
            await twitch_session()
            backoff = 1.0
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # network errors, Twitch restarts, ...
            log.warning("Twitch IRC error: %s", exc)

        await asyncio.sleep(max(backoff, 3.0))
        backoff = min(max(backoff, 3.0) * 2.0, 30.0)


# ---------------------------------------------------------------------------
# Avatar WebSocket (/proxy-ws)
# ---------------------------------------------------------------------------


def handle_server_message(raw: object) -> None:
    """Update the speaking state from server broadcasts."""
    global speaking, speech_started, last_activity

    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")

    # Audio messages can be hundreds of KB. Never JSON-parse them.
    if '"audio":' in raw:
        speaking = True
        return

    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return

    msg_type = data.get("type")

    if msg_type == "control":
        text = data.get("text")
        if text == "conversation-chain-start":
            speaking = True
            speech_started = time.monotonic()
        elif text == "conversation-chain-end":
            speaking = False
            last_activity = time.monotonic()
            log.info("Avatar finished speaking.")
        elif text == "interrupt":
            speaking = False
            last_activity = time.monotonic()
    elif msg_type == "error":
        log.error("Server error: %s", data.get("message"))
    elif msg_type == "config-switched":
        log.info("Live config: %s", data.get("message"))
    elif msg_type == "set-model-and-conf":
        log.info("Avatar session ready (client_uid=%s).", data.get("client_uid"))
        config_ready.set()


async def ws_loop() -> None:
    """Keep the WebSocket to the local server alive forever."""
    global current_ws, speaking

    backoff = 1.0
    while True:
        try:
            async with websockets.connect(
                WS_URL,
                max_size=None,  # audio payloads can exceed the default limit
                ping_interval=20,
                ping_timeout=20,
                close_timeout=5,
            ) as ws:
                current_ws = ws
                ws_ready.set()
                backoff = 1.0
                config_switched = False
                log.info("Connected to avatar WebSocket %s", WS_URL)

                async for raw in ws:
                    handle_server_message(raw)
                    # The server caches conf.yaml at startup. Reload it inside
                    # this bridge session only, so OBS and the server stay up.
                    if not config_switched and config_ready.is_set():
                        try:
                            await ws.send(CONFIG_SWITCH_PAYLOAD)
                            log.info("Requested live reload of conf.yaml.")
                        except Exception as exc:
                            log.warning("Could not reload conf.yaml: %s", exc)
                        config_switched = True

        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.warning("Avatar WebSocket error: %s", exc)
        finally:
            ws_ready.clear()
            config_ready.clear()
            current_ws = None
            speaking = False

        await asyncio.sleep(max(backoff, 3.0))
        backoff = min(max(backoff, 3.0) * 2.0, 15.0)


# ---------------------------------------------------------------------------
# Dispatcher: one message at a time, only while the avatar is idle
# ---------------------------------------------------------------------------


async def send_to_avatar(text: str, is_idle_prompt: bool = False) -> None:
    global speaking, speech_started, last_activity

    if current_ws is None:
        if not is_idle_prompt:
            chat_queue.appendleft(text)
        return

    payload = json.dumps({"type": "text-input", "text": text}, ensure_ascii=False)
    try:
        await current_ws.send(payload)
    except Exception as exc:
        log.warning("Could not send to avatar: %s", exc)
        if not is_idle_prompt:
            chat_queue.appendleft(text)
        return

    speaking = True
    speech_started = time.monotonic()
    last_activity = speech_started
    log.info("Sent to avatar: %s", text)


async def dispatcher() -> None:
    """Feed queued chat messages and idle prompts to the avatar."""
    global speaking

    started = time.monotonic()

    while True:
        await asyncio.sleep(0.5)
        now = time.monotonic()

        # If the browser never reports playback completion, don't block
        # the stream forever.
        if speaking and now - speech_started > SPEECH_SAFETY_TIMEOUT:
            log.warning(
                "No conversation-chain-end for %.0fs; resetting speaking state.",
                SPEECH_SAFETY_TIMEOUT,
            )
            speaking = False

        if not ws_ready.is_set() or speaking:
            continue

        if chat_queue:
            message = chat_queue.popleft()
            await send_to_avatar(message)
            continue

        # Give the streamer time to open OBS before the first monologue.
        if now - started < STARTUP_GRACE:
            continue

        reference = max(last_chat_time, last_activity)
        if now - reference >= IDLE_SECONDS:
            await send_to_avatar(get_idle_prompt(), is_idle_prompt=True)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


async def main() -> None:
    if TWITCH_CHANNEL == "dein_twitch_name":
        log.warning(
            "TWITCH_CHANNEL is still the placeholder 'DEIN_TWITCH_NAME'. "
            "Set it in twitch_bridge.py or via the TWITCH_CHANNEL env variable."
        )

    tasks = [
        asyncio.create_task(twitch_loop(), name="twitch-irc"),
        asyncio.create_task(ws_loop(), name="avatar-ws"),
        asyncio.create_task(dispatcher(), name="dispatcher"),
    ]

    try:
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

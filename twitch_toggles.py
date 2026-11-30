#!/usr/bin/env python3
"""Twitch prop commands: chat-driven Live2D part toggles and spoken reactions.

The state file is served by the running server at
``/cache/live2d_toggles.json``; the injected frontend script polls it and
applies ``setPartVisible`` on the witch model's parts.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

TOGGLE_PARTS: dict[str, tuple[str, ...]] = {
    "hat": ("Part45", "Part42"),
    "glasses": ("Part53",),
    "ghosts": ("Part2", "Part7", "Part8", "Part9"),
}

COMMAND_COOLDOWN = 15.0
TOGGLE_STATE_PATH = Path("cache/live2d_toggles.json")

COMMAND_REACTIONS: dict[str, tuple[str, ...]] = {
    "hat": (
        "Hands off the hat - that thing stores every forbidden meme I own.",
        "Okay, hat's back. Try not to stare at the forbidden memes.",
    ),
    "glasses": (
        "Rizz scanner's off. No, you can't borrow it.",
        "Rizz scanner's back online... oh. That's why.",
    ),
    "ghosts": (
        "Ghosts filed back under 'deleted messages'. Rude.",
        "The little ghosts are back - say hi to your deleted drafts.",
    ),
    "lore": (
        "I was a rogue spell in an overclocked server when astral magic hit run. "
        "Now I grade your rizz and turn bad takes into ghost familiars.",
    ),
}

_last_command: dict[str, float] = {}


def load_state(path: Path = TOGGLE_STATE_PATH) -> dict[str, bool]:
    """Read the toggle state; a missing or corrupt file means all parts visible."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("toggle state is not an object")
        return {name: bool(raw.get(name, True)) for name in TOGGLE_PARTS}
    except (OSError, ValueError, TypeError):
        return {name: True for name in TOGGLE_PARTS}


def toggle_state(name: str, path: Path = TOGGLE_STATE_PATH) -> bool:
    """Flip one toggle, write the state atomically, and return the new value.

    Single-writer invariant: only the bridge coroutine writes this file; no
    second process should flip parts concurrently.
    """
    state = load_state(path)
    state[name] = not state[name]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        tmp.write_text(json.dumps(state, sort_keys=True), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise
    return state[name]


def apply_prop(name: str, path: Path = TOGGLE_STATE_PATH) -> tuple[bool, str]:
    """Toggle a prop or return lore, returning (visible, reaction_line).

    Designed for reuse by Twitch chat commands and future EventSub/channel-point
    redemptions.
    """
    if name == "lore":
        return True, COMMAND_REACTIONS[name][0]
    visible = toggle_state(name, path)
    line = COMMAND_REACTIONS[name][1] if visible else COMMAND_REACTIONS[name][0]
    return visible, line


def build_prop_prompt(name: str, nick: str, line: str) -> str:
    return (
        f"[Director note: Viewer {nick} triggered the {name} prop command. "
        f'Aiko says exactly: "{line}" '
        "Speak that line verbatim, no preamble, with one matching emotion tag.]"
    )


def handle_command(
    text: str,
    nick: str,
    now: float,
    path: Path = TOGGLE_STATE_PATH,
    bypass_cooldown: bool = False,
) -> Optional[str]:
    """Return a director-note prompt for a known command, or None."""
    command = text.strip().lower()
    if command not in {f"!{name}" for name in COMMAND_REACTIONS}:
        return None

    name = command[1:]
    if not bypass_cooldown and now - _last_command.get(name, float("-inf")) < COMMAND_COOLDOWN:
        return None

    try:
        _visible, line = apply_prop(name, path)
    except (OSError, ValueError):
        # A cosmetic toggle must never tear down the IRC session.
        return None

    _last_command[name] = now
    return build_prop_prompt(name, nick, line)

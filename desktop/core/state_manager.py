"""Canonical state validation, firmware mapping, and UI display labels."""

from typing import Optional

VALID_STATES = frozenset({
    "idle",
    "thinking",
    "working",
    "permission",
    "error",
    "done",
    "offline",
})

FIRMWARE_STATE_MAP = {
    "thinking": "working",
}

UI_STATE_LABELS = {
    "idle": "Waiting for Antigravity",
    "thinking": "Agent Working",
    "working": "Agent Working",
    "permission": "Permission Required",
    "error": "Error Detected",
    "done": "Task Completed",
    "offline": "Offline",
}


def parse_udp_state(raw_message: str) -> Optional[str]:
    """Normalize and validate an incoming UDP state message."""
    message = raw_message.strip().lower()
    if message.startswith("state "):
        message = message[6:].strip()

    if message not in VALID_STATES:
        return None
    return message


def map_state_for_firmware(state: str) -> str:
    """Map desktop-level agent states to firmware-supported states."""
    return FIRMWARE_STATE_MAP.get(state, state)


def format_ui_state(state: Optional[str]) -> str:
    """Convert an internal agent state into a user-friendly status label."""
    if state is None:
        return "Unknown"
    return UI_STATE_LABELS.get(state, "Unknown")

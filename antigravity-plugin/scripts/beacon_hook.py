"""Antigravity lifecycle hook adapter for AI Agent Beacon.

Reads a single Antigravity hook JSON payload from stdin, maps verified
lifecycle events to canonical beacon states, sends the state to the local
UDP backend (127.0.0.1:5055), and always writes `{}` to stdout with exit
code 0 so Antigravity execution is never blocked.
"""

import json
import logging
import socket
import sys
from typing import Any, Optional, TextIO

UDP_HOST = "127.0.0.1"
UDP_PORT = 5055
UDP_TIMEOUT_SECONDS = 0.2

VALID_STATES = frozenset({
    "idle",
    "thinking",
    "working",
    "permission",
    "error",
    "done",
    "offline",
})

logger = logging.getLogger("ai_agent_beacon.hook")


def parse_hook_payload(raw_input: str) -> Optional[dict[str, Any]]:
    """Parse raw stdin text into a JSON object, returning None if invalid."""
    if not raw_input or not raw_input.strip():
        return None
    try:
        data = json.loads(raw_input)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def sanitize_event_summary(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a privacy-safe summary of a hook payload without sensitive fields."""
    event_name = payload.get("hookEventName")
    reason = payload.get("terminationReason")
    error_val = payload.get("error")
    return {
        "hookEventName": event_name if isinstance(event_name, str) else "unknown",
        "terminationReason": reason if isinstance(reason, str) else None,
        "hasError": isinstance(error_val, str) and bool(error_val.strip()),
    }


def map_event_to_state(payload: dict[str, Any]) -> Optional[str]:
    """Map a verified Antigravity hook payload to a canonical beacon state.

    Returns None for unsupported or ambiguous events.
    """
    event_name = payload.get("hookEventName")
    if not isinstance(event_name, str):
        return None

    if event_name == "SessionStart":
        return "idle"

    if event_name == "PreInvocation":
        return "thinking"

    if event_name == "PostToolUse":
        error_val = payload.get("error")
        if isinstance(error_val, str) and error_val.strip():
            return "error"
        return "working"

    if event_name == "Stop":
        reason = payload.get("terminationReason")
        error_val = payload.get("error")

        if reason == "ERROR" or (isinstance(error_val, str) and error_val.strip()):
            return "error"
        if reason == "NO_TOOL_CALL" and payload.get("fullyIdle") is not False:
            return "done"
        if reason == "USER_CANCELED":
            return "idle"
        return None

    return None


def send_udp_state(
    state: str,
    host: str = UDP_HOST,
    port: int = UDP_PORT,
) -> bool:
    """Validate and send a beacon state over loopback UDP.

    Returns True if the datagram was sent, False on validation or socket error.
    """
    if host != "127.0.0.1":
        return False
    if state not in VALID_STATES:
        return False

    sock: Optional[socket.socket] = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(UDP_TIMEOUT_SECONDS)
        sock.sendto(state.encode("utf-8"), (host, port))
        return True
    except OSError:
        return False
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass


def process_stdin(stdin_stream: TextIO = sys.stdin, stdout_stream: TextIO = sys.stdout) -> int:
    """Read hook JSON from stdin, emit mapped UDP state, and write `{}` to stdout."""
    try:
        raw_input = stdin_stream.read()
        payload = parse_hook_payload(raw_input)
        if payload is not None:
            summary = sanitize_event_summary(payload)
            state = map_event_to_state(payload)
            if state is not None:
                sent = send_udp_state(state)
                logger.debug(
                    "Processed event=%s state=%s sent=%s",
                    summary["hookEventName"],
                    state,
                    sent,
                )
            else:
                logger.debug("Ignored unsupported event=%s", summary["hookEventName"])
    except Exception:
        # Never crash or block Antigravity on unexpected hook errors.
        pass

    try:
        stdout_stream.write("{}\n")
        stdout_stream.flush()
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(process_stdin())

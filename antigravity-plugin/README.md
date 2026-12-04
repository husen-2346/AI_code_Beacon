# AI Agent Beacon — Antigravity Plugin

This plugin connects Google Antigravity lifecycle hooks (`hooks.json`) to the AI Agent Beacon desktop service (`127.0.0.1:5055` UDP).

## Supported Hook Events

- `SessionStart` → `idle`
- `PreInvocation` → `thinking` (mapped to `working` by `desktop/beacon_service.py`)
- `PostToolUse` → `working` (or `error` when `error` is non-empty)
- `Stop` → `done` (only on `terminationReason == "NO_TOOL_CALL"` with `fullyIdle` not `false`), `error` (on `terminationReason == "ERROR"` or non-empty `error`), or `idle` (on `terminationReason == "USER_CANCELED"`)

See `docs/ANTIGRAVITY_INTEGRATION.md` for full protocol, installation, and packaging details.

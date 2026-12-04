"""Background UDP-to-serial service for the AI Agent Beacon desktop app."""

import logging
import socket
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Optional

from core.device_detector import detect_esp32
from core.serial_manager import SerialManager
from core.state_manager import parse_udp_state

logger = logging.getLogger("ai_beacon.service")

UDP_HOST = "127.0.0.1"
UDP_PORT = 5055
RECONNECT_INTERVAL_SECONDS = 2.0


@dataclass(frozen=True)
class ServiceSnapshot:
    """Thread-safe snapshot of backend, device, and agent state."""

    service_running: bool
    device_connected: bool
    com_port: Optional[str]
    reconnecting: bool
    agent_state: Optional[str]
    last_event_time: Optional[str]
    error_message: Optional[str]


class BeaconService:
    """Manages the local UDP listener and ESP32 serial connection on a background thread."""

    def __init__(
        self,
        udp_host: str = UDP_HOST,
        udp_port: int = UDP_PORT,
        serial_manager: Optional[SerialManager] = None,
        on_snapshot: Optional[Callable[[ServiceSnapshot], None]] = None,
    ) -> None:
        self._udp_host = udp_host
        self._udp_port = udp_port
        self._serial = serial_manager if serial_manager is not None else SerialManager()
        self._on_snapshot = on_snapshot

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._udp_socket: Optional[socket.socket] = None

        self._auto_detect: bool = True
        self._preferred_port: Optional[str] = None
        self._antigravity_enabled: bool = True

        self._running: bool = False
        self._reconnecting: bool = False
        self._current_state: Optional[str] = None
        self._last_event_time: Optional[str] = None
        self._last_error: Optional[str] = None
        self._last_connect_attempt: float = 0.0

    def configure(
        self,
        auto_detect: bool,
        preferred_port: Optional[str],
        antigravity_enabled: bool = True,
    ) -> None:
        """Update device detection preferences safely."""
        with self._lock:
            port_changed = (
                self._auto_detect != auto_detect or self._preferred_port != preferred_port
            )
            self._auto_detect = auto_detect
            self._preferred_port = preferred_port
            self._antigravity_enabled = antigravity_enabled
            if port_changed and self._serial.is_connected():
                self._serial.disconnect()
                self._last_connect_attempt = 0.0
        self._emit_snapshot()

    def start(self) -> tuple[bool, Optional[str]]:
        """Bind the UDP socket and start the background service loop."""
        with self._lock:
            if self._running:
                return True, None

            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.bind((self._udp_host, self._udp_port))
                sock.settimeout(0.2)
            except OSError as exc:
                sock.close()
                self._last_error = f"Could not bind UDP {self._udp_host}:{self._udp_port}: {exc}"
                logger.error(self._last_error)
                self._emit_snapshot()
                return False, self._last_error

            self._udp_socket = sock
            self._stop_event.clear()
            self._running = True
            self._last_error = None
            self._thread = threading.Thread(target=self._run_loop, name="BeaconServiceThread")
            self._thread.start()

        logger.info("BeaconService started on %s:%s", self._udp_host, self._udp_port)
        self._emit_snapshot()
        return True, None

    def stop(self) -> None:
        """Stop the background loop and close all sockets and serial ports."""
        with self._lock:
            if not self._running and self._thread is None:
                self._serial.disconnect()
                return
            self._stop_event.set()
            thread = self._thread

        if thread is not None and thread.is_alive():
            thread.join(timeout=5.0)

        with self._lock:
            if self._udp_socket is not None:
                try:
                    self._udp_socket.close()
                except OSError:
                    pass
                self._udp_socket = None
            self._serial.disconnect()
            self._running = False
            self._reconnecting = False
            self._thread = None

        logger.info("BeaconService stopped.")
        self._emit_snapshot()

    def restart(self) -> tuple[bool, Optional[str]]:
        """Restart the background service cleanly."""
        self.stop()
        return self.start()

    def send_test_state(self, state: str = "working") -> tuple[bool, str]:
        """Send a test state through the backend serial manager."""
        parsed = parse_udp_state(state)
        if parsed is None:
            return False, f"Unsupported test state: {state}"

        if not self._serial.is_connected():
            with self._lock:
                auto_detect = self._auto_detect
                preferred_port = self._preferred_port
            port = detect_esp32(preferred_port=preferred_port, auto_detect=auto_detect)
            if port is None:
                return False, "No ESP32 device detected."
            ok, err = self._serial.connect(port)
            if not ok:
                return False, f"Failed to connect on {port}: {err}"

        ok, err = self._serial.send_state(parsed)
        if not ok:
            self._emit_snapshot()
            return False, f"Serial write failed: {err}"

        with self._lock:
            self._current_state = parsed
            self._last_event_time = datetime.now().strftime("%H:%M:%S")
        self._emit_snapshot()
        return True, f"Test command (STATE {parsed}) written to {self._serial.connected_port()}."

    def get_snapshot(self) -> ServiceSnapshot:
        """Return a thread-safe snapshot of the current service state."""
        with self._lock:
            return ServiceSnapshot(
                service_running=self._running,
                device_connected=self._serial.is_connected(),
                com_port=self._serial.connected_port(),
                reconnecting=self._reconnecting,
                agent_state=self._current_state,
                last_event_time=self._last_event_time,
                error_message=self._last_error,
            )

    def _emit_snapshot(self) -> None:
        if self._on_snapshot is not None:
            self._on_snapshot(self.get_snapshot())

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self._poll_udp()
            self._manage_serial_connection()

    def _poll_udp(self) -> None:
        sock = self._udp_socket
        if sock is None:
            return
        try:
            data, _ = sock.recvfrom(1024)
            parsed = parse_udp_state(data.decode("utf-8"))
            if parsed is None:
                logger.debug("Ignored invalid UDP state message.")
                return

            with self._lock:
                enabled = self._antigravity_enabled
                if not enabled:
                    return
                self._current_state = parsed
                self._last_event_time = datetime.now().strftime("%H:%M:%S")

            if self._serial.is_connected():
                ok, _ = self._serial.send_state(parsed)
                if not ok:
                    self._serial.disconnect()
            self._emit_snapshot()
        except socket.timeout:
            pass
        except (UnicodeDecodeError, OSError) as exc:
            if not self._stop_event.is_set():
                logger.warning("UDP receive error: %s", exc)

    def _manage_serial_connection(self) -> None:
        with self._lock:
            auto_detect = self._auto_detect
            preferred_port = self._preferred_port
            restore_state = self._current_state or "idle"

        detected_port = detect_esp32(preferred_port=preferred_port, auto_detect=auto_detect)
        current_port = self._serial.connected_port()

        if current_port is not None:
            if detected_port != current_port:
                logger.info("ESP32 disconnected or COM port changed (was %s).", current_port)
                self._serial.disconnect()
                with self._lock:
                    self._reconnecting = True
                self._emit_snapshot()
            return

        if detected_port is None:
            return

        now = time.monotonic()
        if now - self._last_connect_attempt < RECONNECT_INTERVAL_SECONDS:
            return
        self._last_connect_attempt = now

        with self._lock:
            self._reconnecting = True
        self._emit_snapshot()

        ok, err = self._serial.connect(detected_port)
        if ok:
            self._serial.send_state(restore_state)
            with self._lock:
                self._reconnecting = False
                self._last_error = None
        else:
            with self._lock:
                self._reconnecting = False
                self._last_error = err
        self._emit_snapshot()

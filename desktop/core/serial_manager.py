"""Thread-safe serial port management for ESP32 communication."""

import logging
import threading
import time
from typing import Optional

import serial

from core.state_manager import map_state_for_firmware

logger = logging.getLogger("ai_beacon.serial")

BAUD_RATE = 115200
STARTUP_DELAY_SECONDS = 3.0


class SerialManager:
    """Owns the single ESP32 serial connection with thread-safe access."""

    def __init__(
        self,
        baud_rate: int = BAUD_RATE,
        startup_delay: float = STARTUP_DELAY_SECONDS,
    ) -> None:
        self._baud_rate = baud_rate
        self._startup_delay = startup_delay
        self._lock = threading.Lock()
        self._connection: Optional[serial.Serial] = None
        self._port: Optional[str] = None

    def is_connected(self) -> bool:
        """Return True if a serial port is currently open."""
        with self._lock:
            return self._connection is not None and bool(self._connection.is_open)

    def connected_port(self) -> Optional[str]:
        """Return the currently connected COM port name, if any."""
        with self._lock:
            if self._connection is not None and self._connection.is_open:
                return self._port
            return None

    def connect(self, port: str) -> tuple[bool, Optional[str]]:
        """Open a serial connection to the specified COM port."""
        with self._lock:
            if self._connection is not None and self._connection.is_open:
                if self._port == port:
                    return True, None
                self._close_unlocked()

            try:
                conn = serial.Serial(
                    port=port,
                    baudrate=self._baud_rate,
                    timeout=2,
                    write_timeout=2,
                )
                if self._startup_delay > 0:
                    time.sleep(self._startup_delay)
                conn.reset_input_buffer()
                self._connection = conn
                self._port = port
                logger.info("Connected to ESP32 on %s", port)
                return True, None
            except (serial.SerialException, OSError) as exc:
                logger.warning("Serial connection failed on %s: %s", port, exc)
                self._close_unlocked()
                return False, str(exc)

    def disconnect(self) -> None:
        """Close the active serial connection safely."""
        with self._lock:
            if self._port is not None:
                logger.info("Closing serial connection on %s", self._port)
            self._close_unlocked()

    def send_state(self, state: str) -> tuple[bool, Optional[str]]:
        """Write a firmware-mapped STATE command to the connected ESP32."""
        firmware_state = map_state_for_firmware(state)
        command = f"STATE {firmware_state}\n".encode("ascii")

        with self._lock:
            if self._connection is None or not self._connection.is_open:
                return False, "Beacon is not connected."
            try:
                self._connection.write(command)
                self._connection.flush()
                logger.info("Sent serial command: STATE %s", firmware_state)
                return True, None
            except (serial.SerialException, OSError) as exc:
                logger.error("Serial write failed on %s: %s", self._port, exc)
                self._close_unlocked()
                return False, str(exc)

    def _close_unlocked(self) -> None:
        if self._connection is not None:
            try:
                if self._connection.is_open:
                    self._connection.close()
            except (serial.SerialException, OSError):
                pass
        self._connection = None
        self._port = None

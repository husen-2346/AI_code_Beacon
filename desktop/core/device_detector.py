"""Serial device discovery for AI Agent Beacon."""

from dataclasses import dataclass
from typing import Optional

from serial.tools import list_ports

# Verified CP210x USB-to-UART identifiers used by the ESP32 DevKit
ESP32_VID = 0x10C4
ESP32_PID = 0xEA60


@dataclass(frozen=True)
class SerialDeviceInfo:
    """Metadata for a discovered serial COM port."""

    device: str
    description: str
    vid: Optional[int]
    pid: Optional[int]
    is_supported_esp32: bool


def list_serial_devices() -> list[SerialDeviceInfo]:
    """Return all available serial ports with ESP32 support flag."""
    devices: list[SerialDeviceInfo] = []
    for port in list_ports.comports():
        is_supported = port.vid == ESP32_VID and port.pid == ESP32_PID
        devices.append(
            SerialDeviceInfo(
                device=port.device,
                description=port.description or port.device,
                vid=port.vid,
                pid=port.pid,
                is_supported_esp32=is_supported,
            )
        )
    return devices


def detect_esp32(
    preferred_port: Optional[str] = None,
    auto_detect: bool = True,
) -> Optional[str]:
    """Detect the ESP32 COM port via CP210x VID/PID or manual port selection."""
    ports = list_serial_devices()
    available_names = {p.device for p in ports}

    if not auto_detect:
        if preferred_port and preferred_port in available_names:
            return preferred_port
        return None

    for port in ports:
        if port.is_supported_esp32:
            return port.device

    if preferred_port and preferred_port in available_names:
        return preferred_port

    return None

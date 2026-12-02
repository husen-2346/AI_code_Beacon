
"""
AI Beacon - Windows Desktop Service
UDP state receiver + ESP32 USB detection and reconnection.
"""

import socket
import time
from typing import Optional

import serial
from serial.tools import list_ports


# ESP32 USB configuration
ESP32_VID = 0x10C4
ESP32_PID = 0xEA60
BAUD_RATE = 115200

# UDP configuration
UDP_HOST = "127.0.0.1"
UDP_PORT = 5055

# Service configuration
RECONNECT_INTERVAL = 2
STARTUP_DELAY = 3

VALID_STATES = {
    "idle",
    "thinking",
    "working",
    "permission",
    "error",
    "done",
    "offline",
}

FIRMWARE_STATE_MAP = {
    "thinking": "working",
}


def detect_esp32() -> Optional[str]:
    """Find ESP32 using USB hardware identifiers."""
    for port in list_ports.comports():
        if port.vid == ESP32_VID and port.pid == ESP32_PID:
            return port.device
    return None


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


def send_state(connection: serial.Serial, state: str) -> None:
    """Send a firmware-supported state command to the ESP32."""
    firmware_state = map_state_for_firmware(state)
    command = f"STATE {firmware_state}\n"
    connection.write(command.encode("ascii"))
    connection.flush()
    print(f"OLED state: {firmware_state}")


def close_serial(connection: Optional[serial.Serial]) -> None:
    """Safely close the serial connection."""
    if connection is not None:
        try:
            if connection.is_open:
                connection.close()
        except (serial.SerialException, OSError):
            pass


def run_service() -> None:
    connection = None
    connected_port = None
    current_state = "idle"

    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.bind((UDP_HOST, UDP_PORT))
    udp_socket.settimeout(0.2)

    print("AI Beacon Desktop Service started.")
    print(f"Listening for UDP messages on {UDP_HOST}:{UDP_PORT}")
    print("Waiting for ESP32...")

    try:
        while True:

            # Receive agent state from UDP.
            try:
                data, address = udp_socket.recvfrom(1024)
                raw_message = data.decode("utf-8")
                parsed_state = parse_udp_state(raw_message)

                if parsed_state is None:
                    print(f"Ignored invalid state: {raw_message.strip().lower()}")
                else:
                    current_state = parsed_state
                    print(f"Agent state received: {current_state}")

                    if connection is not None and connection.is_open:
                        send_state(connection, current_state)

            except socket.timeout:
                pass
            except (UnicodeDecodeError, OSError) as error:
                print(f"UDP receive error: {error}")

            # Detect and connect to ESP32.
            if connection is None:
                port = detect_esp32()

                if port is not None:
                    try:
                        print(f"ESP32 detected on {port}. Connecting...")

                        connection = serial.Serial(
                            port=port,
                            baudrate=BAUD_RATE,
                            timeout=2,
                            write_timeout=2
                        )

                        connected_port = port
                        time.sleep(STARTUP_DELAY)
                        connection.reset_input_buffer()

                        print(f"Connected successfully on {port}.")
                        send_state(connection, current_state)

                    except (serial.SerialException, OSError) as error:
                        print(f"Connection failed: {error}")
                        close_serial(connection)
                        connection = None
                        connected_port = None
                        time.sleep(RECONNECT_INTERVAL)
                        continue

            # Monitor the connected ESP32.
            if connection is not None:
                detected_port = detect_esp32()

                if detected_port != connected_port:
                    print("ESP32 disconnected or COM port changed.")
                    close_serial(connection)
                    connection = None
                    connected_port = None
                    continue

            # Detect serial write failures.
            # A later iteration will attempt reconnection.
            if connection is not None and not connection.is_open:
                close_serial(connection)
                connection = None
                connected_port = None

    except KeyboardInterrupt:
        print("\nStopping AI Beacon service...")

    finally:
        close_serial(connection)
        udp_socket.close()
        print("Service stopped. Connections closed.")


if __name__ == "__main__":
    run_service()

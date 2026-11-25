
"""
AI Beacon - Windows Desktop Service
Step 4: Automatic ESP32 detection and reconnection.
"""

import time
import serial
from serial.tools import list_ports

ESP32_VID = 0x10C4
ESP32_PID = 0xEA60
BAUD_RATE = 115200

RECONNECT_INTERVAL = 2
STARTUP_DELAY = 3


def detect_esp32():
    """Find ESP32 using USB hardware identifiers."""

    for port in list_ports.comports():
        if port.vid == ESP32_VID and port.pid == ESP32_PID:
            return port.device

    return None


def send_state(connection, state):
    """Send a state command to the ESP32."""

    command = f"STATE {state}\n"
    connection.write(command.encode("ascii"))
    connection.flush()

    print(f"OLED state: {state}")


def run_service():
    """Continuously monitor and reconnect to the ESP32."""

    connection = None
    connected_port = None
    current_state = "idle"

    print("AI Beacon Desktop Service started.")
    print("Waiting for ESP32...")

    try:
        while True:

            # Detect and connect when disconnected.
            if connection is None:
                port = detect_esp32()

                if port is None:
                    time.sleep(RECONNECT_INTERVAL)
                    continue

                try:
                    print(f"ESP32 detected on {port}. Connecting...")

                    connection = serial.Serial(
                        port=port,
                        baudrate=BAUD_RATE,
                        timeout=2,
                        write_timeout=2
                    )

                    connected_port = port

                    # ESP32 may restart when serial opens.
                    time.sleep(STARTUP_DELAY)

                    connection.reset_input_buffer()

                    print(f"Connected successfully on {port}.")

                    # Restore the latest state after reconnection.
                    send_state(connection, current_state)

                except (serial.SerialException, OSError) as error:
                    print(f"Connection failed: {error}")

                    if connection is not None:
                        connection.close()

                    connection = None
                    connected_port = None

                    time.sleep(RECONNECT_INTERVAL)
                    continue

            # Check whether the connected device is still present.
            detected_port = detect_esp32()

            if detected_port != connected_port:
                print("ESP32 disconnected or COM port changed.")

                connection.close()
                connection = None
                connected_port = None

                time.sleep(RECONNECT_INTERVAL)
                continue

            time.sleep(1)

    except KeyboardInterrupt:
        print("\nStopping AI Beacon service...")

    finally:
        if connection is not None and connection.is_open:
            connection.close()

        print("Serial connection closed.")


if __name__ == "__main__":
    run_service()

/*
 * AI Agent Beacon - ESP32 Firmware
 * Displays the current state of your AI Agent (e.g. Antigravity)
 * via Serial commands (e.g. "STATE idle", "STATE thinking", "STATE working").
 *
 * Hardware:
 *  - ESP32 Development Board
 *  - Optional: 0.96" SSD1306 OLED Display (I2C: SDA=21, SCL=22)
 *  - Built-in LED on GPIO 2
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define SCREEN_ADDRESS 0x3C

#define LED_PIN 2

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
bool hasDisplay = false;

String currentState = "idle";
String inputBuffer = "";

void updateDisplay(const String &state) {
  if (!hasDisplay) return;

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  // Header
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println("=== AI BEACON ===");

  // State
  display.setTextSize(2);
  display.setCursor(0, 24);
  String upperState = state;
  upperState.toUpperCase();
  display.println(upperState);

  // Subtitle / indicator
  display.setTextSize(1);
  display.setCursor(0, 52);
  if (state.equalsIgnoreCase("thinking")) {
    display.println("Agent is thinking...");
    digitalWrite(LED_PIN, HIGH);
  } else if (state.equalsIgnoreCase("working")) {
    display.println("Agent executing tasks");
    digitalWrite(LED_PIN, HIGH);
  } else if (state.equalsIgnoreCase("error")) {
    display.println("Check error logs!");
    digitalWrite(LED_PIN, LOW);
  } else {
    display.println("Agent ready / idle");
    digitalWrite(LED_PIN, LOW);
  }

  display.display();
}

void processCommand(const String &cmd) {
  String trimmed = cmd;
  trimmed.trim();

  if (trimmed.startsWith("STATE ")) {
    currentState = trimmed.substring(6);
    currentState.trim();
    Serial.print("ACK: State set to ");
    Serial.println(currentState);
    updateDisplay(currentState);
  } else if (trimmed == "PING") {
    Serial.println("PONG");
  } else {
    Serial.print("UNKNOWN: ");
    Serial.println(trimmed);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  // Initialize OLED
  if (display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {
    hasDisplay = true;
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 20);
    display.println("AI Agent Beacon");
    display.setCursor(0, 36);
    display.println("Initializing...");
    display.display();
    delay(1000);
  } else {
    Serial.println("OLED display not found or disabled. Operating in Serial/LED mode.");
  }

  updateDisplay(currentState);
  Serial.println("AI Beacon ESP32 ready.");
}

void loop() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (inputBuffer.length() > 0) {
        processCommand(inputBuffer);
        inputBuffer = "";
      }
    } else {
      inputBuffer += c;
    }
  }

  // Blink LED if working or thinking
  if (currentState.equalsIgnoreCase("working") || currentState.equalsIgnoreCase("thinking")) {
    static unsigned long lastBlink = 0;
    static bool ledState = false;
    unsigned long interval = currentState.equalsIgnoreCase("thinking") ? 300 : 150;
    if (millis() - lastBlink >= interval) {
      lastBlink = millis();
      ledState = !ledState;
      digitalWrite(LED_PIN, ledState ? HIGH : LOW);
    }
  }
}

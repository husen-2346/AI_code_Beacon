#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SH110X.h>
#include <math.h>

// ============================================================
// AI AGENT BEACON — ESP32 + 128x64 SH1106 I2C OLED
// Serial commands (115200 baud, newline ending):
//   STATE idle
//   STATE working
//   STATE done       (also: happy, finished)
//   STATE error
//   STATE permission
//   STATE offline
// Buzzer: permission=double beep, error=triple beep, done=two-tone,
// offline=long low beep; idle and working are silent.
// Working timer is shown as MM:SS while WORKING.
// ============================================================

#define OLED_WIDTH   128
#define OLED_HEIGHT   64
#define OLED_ADDR    0x3C
#define OLED_SDA      21
#define OLED_SCL      22
#define BUZZER_PIN    25

Adafruit_SH1106G display(OLED_WIDTH, OLED_HEIGHT, &Wire, -1);

enum BeaconState : uint8_t {
  STATE_IDLE,
  STATE_WORKING,
  STATE_DONE,
  STATE_ERROR,
  STATE_PERMISSION,
  STATE_OFFLINE,
  STATE_STARTUP
};

BeaconState currentState = STATE_STARTUP;
const char *stateLabel = "STARTING";

unsigned long stateEnteredAt = 0;
unsigned long lastFrameAt = 0;
unsigned long nextBlinkAt = 0;
unsigned long blinkStartedAt = 0;
unsigned long nextGazeAt = 0;
unsigned long workingStartedAt = 0;

// Non-blocking buzzer pattern state. OLED animation remains frame-driven.
uint16_t buzzerFrequencies[6] = {0};
uint16_t buzzerDurations[6] = {0};
uint8_t buzzerPatternLength = 0;
uint8_t buzzerPatternIndex = 0;
unsigned long buzzerStepEndsAt = 0;
bool buzzerPatternActive = false;

const unsigned long FRAME_INTERVAL_MS = 20;  // target ~50 FPS; OLED transfer may limit this
const unsigned long BLINK_DURATION_MS = 180;

bool blinking = false;
uint8_t extraBlinks = 0;
String serialLine;

// Smoothed animation values
float gazeX = 0.0f, gazeY = 0.0f;
float gazeTargetX = 0.0f, gazeTargetY = 0.0f;
float eyeOpen = 0.0f;        // 0 = closed, 1 = open
float eyeHeight = 15.0f;
float browAmount = 0.0f;
float mouthCurve = 0.0f;     // -1 = frown, 0 = neutral, +1 = smile
float mouthHalfWidth = 7.0f;
float textSlide = 10.0f;
float dividerLength = 0.0f;

float approach(float current, float target, float dtMs, float timeConstantMs) {
  const float alpha = dtMs / (timeConstantMs + dtMs);
  return current + (target - current) * alpha;
}

int iround(float value) {
  return (int)lroundf(value);
}

void scheduleNextBlink() {
  nextBlinkAt = millis() + (unsigned long)random(2200, 4801);
}

void startBuzzerPattern(BeaconState state) {
  buzzerPatternActive = false;
  noTone(BUZZER_PIN);
  buzzerPatternIndex = 0;
  buzzerPatternLength = 0;

  // Each entry is one tone or one silent gap. Patterns are non-blocking.
  if (state == STATE_PERMISSION) {
    const uint16_t f[] = {1800, 0, 1800, 0};
    const uint16_t d[] = {110, 100, 110, 1};
    buzzerPatternLength = 4;
    for (uint8_t i = 0; i < 4; ++i) { buzzerFrequencies[i] = f[i]; buzzerDurations[i] = d[i]; }
  } else if (state == STATE_ERROR) {
    const uint16_t f[] = {700, 0, 700, 0, 700, 0};
    const uint16_t d[] = {180, 110, 180, 110, 260, 1};
    buzzerPatternLength = 6;
    for (uint8_t i = 0; i < 6; ++i) { buzzerFrequencies[i] = f[i]; buzzerDurations[i] = d[i]; }
  } else if (state == STATE_DONE) {
    const uint16_t f[] = {1400, 0, 1900, 0};
    const uint16_t d[] = {110, 100, 180, 1};
    buzzerPatternLength = 4;
    for (uint8_t i = 0; i < 4; ++i) { buzzerFrequencies[i] = f[i]; buzzerDurations[i] = d[i]; }
  } else if (state == STATE_OFFLINE) {
    const uint16_t f[] = {500, 0};
    const uint16_t d[] = {300, 1};
    buzzerPatternLength = 2;
    for (uint8_t i = 0; i < 2; ++i) { buzzerFrequencies[i] = f[i]; buzzerDurations[i] = d[i]; }
  } else {
    return; // IDLE and WORKING are intentionally silent.
  }

  buzzerPatternActive = true;
  if (buzzerFrequencies[0] > 0) tone(BUZZER_PIN, buzzerFrequencies[0]);
  buzzerStepEndsAt = millis() + buzzerDurations[0];
}

void updateBuzzer() {
  if (!buzzerPatternActive || (long)(millis() - buzzerStepEndsAt) < 0) return;

  ++buzzerPatternIndex;
  if (buzzerPatternIndex >= buzzerPatternLength) {
    noTone(BUZZER_PIN);
    buzzerPatternActive = false;
    return;
  }

  const uint16_t frequency = buzzerFrequencies[buzzerPatternIndex];
  if (frequency == 0) noTone(BUZZER_PIN);
  else tone(BUZZER_PIN, frequency);
  buzzerStepEndsAt = millis() + buzzerDurations[buzzerPatternIndex];
}

void setState(BeaconState newState) {
  if (newState == currentState) return;

  currentState = newState;
  stateEnteredAt = millis();
  if (currentState == STATE_WORKING) workingStartedAt = stateEnteredAt;
  startBuzzerPattern(currentState);
  blinking = false;
  extraBlinks = 0;
  gazeTargetX = 0.0f;
  gazeTargetY = 0.0f;
  textSlide = 10.0f;
  dividerLength = 0.0f;

  switch (currentState) {
    case STATE_IDLE:    stateLabel = "IDLE";    break;
    case STATE_WORKING: stateLabel = "WORKING"; break;
    case STATE_DONE:    stateLabel = "DONE";    break;
    case STATE_ERROR:      stateLabel = "ERROR";      break;
    case STATE_PERMISSION: stateLabel = "PERMISSION"; break;
    case STATE_OFFLINE:    stateLabel = "OFFLINE";    break;
    default:            stateLabel = "STARTING"; break;
  }

  scheduleNextBlink();
  nextGazeAt = millis() + 800;
}

void processCommand(String command) {
  command.trim();
  command.toLowerCase();

  if (!command.startsWith("state ")) return;

  String requestedState = command.substring(6);
  requestedState.trim();

  if (requestedState == "idle") {
    setState(STATE_IDLE);
  } else if (requestedState == "working") {
    setState(STATE_WORKING);
  } else if (requestedState == "done" ||
             requestedState == "happy" ||
             requestedState == "finished") {
    setState(STATE_DONE);
  } else if (requestedState == "error") {
    setState(STATE_ERROR);
  } else if (requestedState == "permission" || requestedState == "needs_permission" || requestedState == "needs-permission") {
    setState(STATE_PERMISSION);
  } else if (requestedState == "offline" || requestedState == "disconnected") {
    setState(STATE_OFFLINE);
  } else {
    Serial.print("Unknown state: ");
    Serial.println(requestedState);
  }
}

void readSerialCommands() {
  while (Serial.available() > 0) {
    const char c = (char)Serial.read();

    if (c == '\n' || c == '\r') {
      if (serialLine.length() > 0) {
        processCommand(serialLine);
        serialLine = "";
      }
    } else if (serialLine.length() < 64) {
      serialLine += c;
    } else {
      serialLine = "";  // discard an overlong command safely
    }
  }
}

float blinkClosure(unsigned long now) {
  if (!blinking) return 0.0f;

  float progress = (float)(now - blinkStartedAt) / (float)BLINK_DURATION_MS;
  if (progress < 0.0f) progress = 0.0f;
  if (progress > 1.0f) progress = 1.0f;

  // Close over the first 40%, then reopen over the remaining 60%.
  if (progress < 0.4f) return progress / 0.4f;
  return 1.0f - ((progress - 0.4f) / 0.6f);
}

void updateAnimation(float dtMs) {
  const unsigned long now = millis();
  const unsigned long stateTime = now - stateEnteredAt;

  float targetOpen = 1.0f;
  float targetEyeHeight = 15.0f;
  float targetBrow = 0.0f;
  float targetMouthCurve = 0.0f;
  float targetMouthHalfWidth = 7.0f;
  float gazeTimeConstant = 110.0f;

  switch (currentState) {
    case STATE_STARTUP:
      targetOpen = (stateTime >= 350) ? 1.0f : 0.0f;
      break;

    case STATE_IDLE:
      targetMouthCurve = 0.25f;
      targetEyeHeight = 15.0f + 0.6f * sinf(now * 0.003f);

      if (now >= nextGazeAt) {
        if (random(0, 10) < 3) {
          gazeTargetX = 0.0f;
          gazeTargetY = 0.0f;
        } else {
          gazeTargetX = (float)random(-2, 3);
          gazeTargetY = (float)random(-1, 2);
        }
        nextGazeAt = now + (unsigned long)random(1200, 3201);
      }
      break;

    case STATE_WORKING:
      targetEyeHeight = 12.0f;
      gazeTargetX = 2.5f * sinf(stateTime * 0.0035f);
      gazeTargetY = 0.0f;
      gazeTimeConstant = 45.0f;
      break;

    case STATE_DONE:
      targetOpen = 0.0f;  // closed eyes are drawn as happy arches
      targetMouthCurve = 1.0f;
      targetMouthHalfWidth = 10.0f;
      break;

    case STATE_ERROR:
      targetBrow = 1.0f;
      targetMouthCurve = -1.0f;
      targetMouthHalfWidth = 9.0f;
      break;

    case STATE_PERMISSION:
      // Curious, expectant expression: eyes glance upward and mouth stays neutral.
      targetEyeHeight = 13.0f;
      targetBrow = 0.55f;
      targetMouthCurve = 0.0f;
      targetMouthHalfWidth = 6.0f;
      gazeTargetX = 0.0f;
      gazeTargetY = -2.0f;
      break;

    case STATE_OFFLINE:
      // Offline face: sleepy closed eyes and a small downturned mouth.
      targetOpen = 0.0f;
      targetEyeHeight = 5.0f;
      targetBrow = 0.0f;
      targetMouthCurve = -0.45f;
      targetMouthHalfWidth = 6.0f;
      gazeTargetX = 0.0f;
      gazeTargetY = 0.0f;
      break;
  }

  eyeOpen = approach(eyeOpen, targetOpen, dtMs, 70.0f);
  eyeHeight = approach(eyeHeight, targetEyeHeight, dtMs, 90.0f);
  browAmount = approach(browAmount, targetBrow, dtMs, 110.0f);
  mouthCurve = approach(mouthCurve, targetMouthCurve, dtMs, 120.0f);
  mouthHalfWidth = approach(mouthHalfWidth, targetMouthHalfWidth, dtMs, 120.0f);
  gazeX = approach(gazeX, gazeTargetX, dtMs, gazeTimeConstant);
  gazeY = approach(gazeY, gazeTargetY, dtMs, gazeTimeConstant);
  textSlide = approach(textSlide, 0.0f, dtMs, 80.0f);
  dividerLength = approach(dividerLength, 60.0f, dtMs, 120.0f);

  // Natural blinking is enabled only in IDLE.
  if (currentState == STATE_IDLE && !blinking && now >= nextBlinkAt) {
    blinking = true;
    blinkStartedAt = now;
    extraBlinks = (random(0, 5) == 0) ? 1 : 0;
  }

  if (blinking && now - blinkStartedAt >= BLINK_DURATION_MS) {
    if (extraBlinks > 0) {
      --extraBlinks;
      blinkStartedAt = now;  // immediately begin the occasional second blink
    } else {
      blinking = false;
      scheduleNextBlink();
    }
  }

  // Startup finishes once, then the device stays in IDLE until commanded.
  if (currentState == STATE_STARTUP && stateTime >= 1200) {
    setState(STATE_IDLE);
  }
}

void drawEye(int centerX, int centerY, int width, int height) {
  if (height <= 2) {
    display.drawLine(centerX - width / 2, centerY,
                     centerX + width / 2, centerY, SH110X_WHITE);
    return;
  }

  display.fillRoundRect(centerX - width / 2, centerY - height / 2,
                        width, height, (height < 6) ? 1 : 3, SH110X_WHITE);

  if (height >= 7) {
    const int pupilRadius = 2;
    int maxX = width / 2 - pupilRadius;
    int maxY = height / 2 - pupilRadius - 1;
    if (maxY < 0) maxY = 0;

    const int px = constrain(iround(gazeX), -maxX, maxX);
    const int py = constrain(iround(gazeY), -maxY, maxY);
    display.fillCircle(centerX + px, centerY + py, pupilRadius, SH110X_BLACK);
  }
}

void drawHappyEye(int centerX, int baseY) {
  int previousX = 0;
  int previousY = 0;

  for (int i = -5; i <= 5; ++i) {
    const float u = i / 5.0f;
    const int x = centerX + i;
    const int y = baseY - iround(4.0f * (1.0f - u * u));

    if (i > -5) {
      display.drawLine(previousX, previousY, x, y, SH110X_WHITE);
      display.drawLine(previousX, previousY + 1, x, y + 1, SH110X_WHITE);
    }
    previousX = x;
    previousY = y;
  }
}

void drawMouth() {
  const int centerX = 27;
  const int baseY = 41;
  const int segments = 10;
  int previousX = 0;
  int previousY = 0;

  for (int i = 0; i <= segments; ++i) {
    const float u = (float)i / segments;
    const float s = 2.0f * u - 1.0f;
    const int x = centerX + iround(-mouthHalfWidth + 2.0f * mouthHalfWidth * u);
    const int y = baseY + iround(-2.0f * mouthCurve +
                                 4.0f * mouthCurve * (1.0f - s * s));
    if (i > 0) display.drawLine(previousX, previousY, x, y, SH110X_WHITE);
    previousX = x;
    previousY = y;
  }
}

void drawAntenna() {
  const unsigned long now = millis();
  const unsigned long stateTime = now - stateEnteredAt;
  float sway = 0.0f;
  int tipRadius = 2;
  int tipY = 4;
  bool hollowTip = false;

  switch (currentState) {
    case STATE_IDLE:
      sway = 1.5f * sinf(now * 0.002f);
      break;
    case STATE_WORKING:
      sway = 2.0f * sinf(now * 0.004f);
      tipRadius = (sinf(now * 0.012f) > 0.0f) ? 3 : 2;
      break;
    case STATE_DONE:
      if (stateTime < 700) {
        const float decay = 1.0f - (float)stateTime / 700.0f;
        tipY = 4 - iround(fabsf(sinf(stateTime * 0.012f)) * 3.0f * decay);
      }
      break;
    case STATE_ERROR:
      // One short warning pulse, then a stable outlined alert.
      hollowTip = (stateTime < 700 && ((stateTime / 175) % 2 == 0));
      break;
    case STATE_PERMISSION:
      // Gentle double pulse while waiting for the user to approve access.
      tipRadius = ((stateTime % 1000) < 180 ||
                   ((stateTime % 1000) >= 300 && (stateTime % 1000) < 480)) ? 3 : 2;
      break;
    case STATE_OFFLINE:
      // Hollow antenna tip indicates the agent is disconnected.
      hollowTip = true;
      break;
    default:
      break;
  }

  const int tipX = 29 + iround(sway);
  display.drawLine(29, 11, tipX, tipY + 2, SH110X_WHITE);
  if (hollowTip) display.drawCircle(tipX, tipY, tipRadius, SH110X_WHITE);
  else display.fillCircle(tipX, tipY, tipRadius, SH110X_WHITE);
}

void drawFace() {
  const unsigned long now = millis();
  const unsigned long stateTime = now - stateEnteredAt;

  display.drawRoundRect(2, 11, 54, 47, 8, SH110X_WHITE);
  drawAntenna();

  int shakeX = 0;
  if (currentState == STATE_ERROR && stateTime < 600) {
    const float decay = 1.0f - (float)stateTime / 600.0f;
    shakeX = iround(sinf(stateTime * 0.05f) * 2.0f * decay);
  }

  const int eyeY = 28;
  const int eyeWidth = 11;

  if (currentState == STATE_DONE && eyeOpen < 0.15f) {
    int bob = 0;
    if (stateTime < 500) {
      bob = -iround(sinf(stateTime * 3.14159f / 500.0f) * 2.0f);
    }
    drawHappyEye(16, 27 + bob);
    drawHappyEye(39, 27 + bob);

    display.drawPixel(6, 35, SH110X_WHITE);
    display.drawPixel(8, 35, SH110X_WHITE);
    display.drawPixel(7, 36, SH110X_WHITE);
    display.drawPixel(47, 35, SH110X_WHITE);
    display.drawPixel(49, 35, SH110X_WHITE);
    display.drawPixel(48, 36, SH110X_WHITE);
  } else {
    const float closure = blinkClosure(now);
    const int height = iround(eyeHeight * eyeOpen * (1.0f - closure));
    const int offsetX = iround(gazeX * 0.4f) + shakeX;
    const int offsetY = iround(gazeY * 0.4f);
    drawEye(16 + offsetX, eyeY + offsetY, eyeWidth, height);
    drawEye(39 + offsetX, eyeY + offsetY, eyeWidth, height);
  }

  if (browAmount > 0.05f) {
    const int dy = -iround((1.0f - browAmount) * 4.0f);
    display.drawLine(10, 18 + dy, 21, 21 + dy, SH110X_WHITE);
    display.drawLine(33, 21 + dy, 44, 18 + dy, SH110X_WHITE);
  }

  drawMouth();

  // Keep the warning symbol static after the initial antenna pulse.
  if (currentState == STATE_ERROR) {
    display.drawTriangle(45, 46, 51, 46, 48, 40, SH110X_WHITE);
    display.drawLine(48, 42, 48, 44, SH110X_BLACK);
    display.drawPixel(48, 45, SH110X_BLACK);
  } else if (currentState == STATE_PERMISSION) {
    // Small approval prompt badge inside the lower-right of the face.
    display.drawRoundRect(43, 43, 10, 10, 2, SH110X_WHITE);
    display.drawLine(46, 44, 46, 42, SH110X_WHITE);
    display.drawLine(46, 42, 50, 42, SH110X_WHITE);
    display.drawLine(50, 42, 50, 44, SH110X_WHITE);
    display.drawLine(46, 47, 50, 47, SH110X_WHITE);
    if ((stateTime % 900) < 450) display.fillCircle(48, 50, 1, SH110X_WHITE);
  } else if (currentState == STATE_OFFLINE) {
    // Small disconnected mark beside the closed-eye face.
    display.drawLine(44, 42, 52, 50, SH110X_WHITE);
    display.drawLine(52, 42, 44, 50, SH110X_WHITE);
  }
}

void drawStatus() {
  const unsigned long now = millis();
  const int slide = iround(textSlide);

  display.setTextColor(SH110X_WHITE);
  display.setTextSize(1);
  display.setCursor(63, 17);
  display.print("AGENT");

  const int lineLength = constrain(iround(dividerLength), 0, 60);
  if (lineLength > 0) display.drawLine(63, 27, 63 + lineLength, 27, SH110X_WHITE);

  display.setCursor(63 + slide, 32);
  display.print(stateLabel);

  if (currentState == STATE_WORKING) {
    for (int i = 0; i < 3; ++i) {
      float wave = sinf(now * 0.008f - i * 0.9f);
      if (wave < 0.0f) wave = 0.0f;
      const int y = 47 - iround(wave * 3.0f);
      display.fillCircle(66 + i * 9, y, 2, SH110X_WHITE);
    }
    // Elapsed time for the current WORKING session (MM:SS, wraps after 99:59).
    const unsigned long elapsedSeconds = (now - workingStartedAt) / 1000UL;
    const unsigned int minutes = (unsigned int)((elapsedSeconds / 60UL) % 100UL);
    const unsigned int seconds = (unsigned int)(elapsedSeconds % 60UL);
    char timeText[6];
    snprintf(timeText, sizeof(timeText), "%02u:%02u", minutes, seconds);
    display.setCursor(63, 55);
    display.print(timeText);
  } else {
    display.setCursor(63 + slide, 47);
    if (currentState == STATE_DONE) display.print("SUCCESS");
    else if (currentState == STATE_ERROR) display.print("CHECK");
    else if (currentState == STATE_PERMISSION) display.print("ALLOW?");
    else if (currentState == STATE_OFFLINE) display.print("NO LINK");
    else if (currentState == STATE_IDLE) display.print("READY");
    else display.print("BOOT...");
  }
}

void drawScreen() {
  display.clearDisplay();
  drawFace();
  drawStatus();
  display.display();
}

void setup() {
  Serial.begin(115200);
  pinMode(BUZZER_PIN, OUTPUT);
  noTone(BUZZER_PIN);
  serialLine.reserve(64);
  randomSeed((uint32_t)micros());

  Wire.begin(OLED_SDA, OLED_SCL);
  Wire.setClock(400000);  // use 100000 if your wiring/module is unstable

  if (!display.begin(OLED_ADDR, true)) {
    Serial.println("ERROR: OLED initialization failed. Check wiring/controller.");
    while (true) delay(100);
  }

  display.setRotation(0);
  display.clearDisplay();
  display.setTextColor(SH110X_WHITE);
  display.setTextSize(1);
  display.setCursor(12, 25);
  display.print("AI AGENT BEACON");
  display.setCursor(26, 40);
  display.print("Starting...");
  display.display();

  stateEnteredAt = millis();
  lastFrameAt = stateEnteredAt;
  scheduleNextBlink();
  nextGazeAt = stateEnteredAt + 800;

  Serial.println();
  Serial.println("AI Agent Beacon ready.");
  Serial.println("Send one command per line:");
  Serial.println("STATE idle");
  Serial.println("STATE working");
  Serial.println("STATE done");
  Serial.println("STATE error");
  Serial.println("STATE permission");
  Serial.println("STATE offline");
}

void loop() {
  readSerialCommands();
  updateBuzzer();

  const unsigned long now = millis();
  if (now - lastFrameAt >= FRAME_INTERVAL_MS) {
    float dtMs = (float)(now - lastFrameAt);
    lastFrameAt = now;
    if (dtMs > 100.0f) dtMs = 100.0f;  // prevent a jump after a pause

    updateAnimation(dtMs);
    drawScreen();
  }
}

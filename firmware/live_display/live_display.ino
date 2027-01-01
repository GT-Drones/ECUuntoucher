// Wireless live display for BMWs with an MS41, MS42, MS43 or M5.2 engine computer. It works out by itself which one it is plugged into.
// One sketch for both boards. Pick the board in the Arduino IDE and upload; the role follows from the board:
//   "XIAO_ESP32C3"        -> OBD unit: reads the ECU over the K-line and sends the values over encrypted Bluetooth
//   "ESP32S3 Dev Module"  -> screen: Sunton ESP32-8048S050C, 5 inch 800x480 capacitive touch; needs the LovyanGFX library.
//                            Also set Tools > Flash Size: 16MB and Tools > PSRAM: OPI PSRAM.
// The OBD unit can only send the two read requests in ds2.h. It never writes to the ECU, and nothing sent to it by radio reaches the car.
// Both boards need the NimBLE-Arduino library, version 2; the OBD unit also needs U8g2 for its small screen. How the link is secured: docs/live_display/README.md
#include <Arduino.h>
#include "poller.h"

#if CONFIG_IDF_TARGET_ESP32C3
// ================================ OBD unit ================================
#include <Wire.h>
#include <U8g2lib.h>
#include "radio_obd.h"
#include "small.h"
static const int PIN_VSENSE = 3, PIN_RX = 4, PIN_TX = 5, PIN_LED = 10, PIN_BOOT = 9, PIN_SDA = 6, PIN_SCL = 7;   // XIAO D1, D2, D3, D10, BOOT button, D4, D5
static const float DIVIDER = (100.0f + 10.0f) / 10.0f, DIODE_V = 0.3f;     // R3, R4, and the drop across D2
static const float RUNNING_V = 13.2f;                                     // above this the alternator is charging
static const uint32_t AWAKE_MS = 5 * 60 * 1000UL;                         // give up after this long without an ECU
RTC_DATA_ATTR static bool wasLow = false;                                 // the supply has been below RUNNING_V since we slept

struct KLine {
  void flushInput() { while (Serial1.available()) Serial1.read(); }
  void write(const uint8_t* d, size_t n) { Serial1.write(d, n); Serial1.flush(); }
  int read(uint32_t ms) {
    uint32_t t = millis();
    while (!Serial1.available()) { if (millis() - t >= ms) return -1; delay(1); }
    return Serial1.read();
  }
} kline;
static Poller poller;
static ObdRadio radio;
static uint32_t lastAnswer = 0;

// The 0.91 inch 128x32 screen. The unit works the same without it.
struct Small {
  U8G2_SSD1306_128X32_UNIVISION_F_HW_I2C u8g2{U8G2_R0, U8X8_PIN_NONE, PIN_SCL, PIN_SDA};     // upside down? change U8G2_R0 to U8G2_R2
  bool fitted = false;
  char shown[SMALL_LEN + 1] = "";
  uint32_t last = 0;
  void start() {
    Wire.begin(PIN_SDA, PIN_SCL);
    Wire.beginTransmission(0x3C);
    fitted = Wire.endTransmission() == 0;
    if (!fitted) return;
    u8g2.setBusClock(200000);
    u8g2.begin();
    u8g2.setFont(u8g2_font_inr24_mr);
  }
  void show(const char* s, uint32_t now) {
    if (!fitted || !strcmp(s, shown) || (shown[0] && now - last < 500)) return;      // each update takes about 25 ms, so at most two a second
    strcpy(shown, s); last = now;
    u8g2.clearBuffer();
    u8g2.drawStr((128 - u8g2.getStrWidth(s)) / 2, 28, s);
    u8g2.sendBuffer();
  }
  void off() { if (fitted) u8g2.setPowerSave(1); }
} oled;

static float supply() {
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(PIN_VSENSE);
  return mv / 16.0f / 1000.0f * DIVIDER + DIODE_V;
}
static void sleepNow() {
  oled.off();
  digitalWrite(PIN_LED, LOW);
  esp_sleep_enable_timer_wakeup(5 * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  pinMode(PIN_LED, OUTPUT);
  float v = supply();
  // OBD pin 16 is always live, so when parked this wakes every 5 s, measures the voltage, and sleeps again.
  // It doesn't use the K-line or the radio until the engine is running. Plugging the unit in also starts it.
  if (esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER) {
    if (v < RUNNING_V) wasLow = true;
    if (v < RUNNING_V || !wasLow) sleepNow();
  }
  wasLow = false;
  Serial.begin(115200);
  Serial1.begin(9600, SERIAL_8E1, PIN_RX, PIN_TX);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  oled.start();
  radio.start();
  lastAnswer = millis();
}

void loop() {
  uint32_t now = millis();
  static uint32_t bootHeld = 0;                                     // hold BOOT for 3 seconds to forget the paired screen
  if (digitalRead(PIN_BOOT)) bootHeld = 0;
  else if (!bootHeld) bootHeld = now;
  else if (now - bootHeld > 3000) { ObdRadio::forget(); ESP.restart(); }
  radio.run();
  if (now - lastAnswer > AWAKE_MS) sleepNow();
  char s[SMALL_LEN + 1];
  smallText(s, poller.msg, radio.paired(), radio.lockedOut(), radio.code(), radio.secure, now);
  oled.show(s, now);

  if (!radio.paired()) {                                            // also blink the code; the car isn't read until a screen is paired
    static uint32_t shown = 0, since = 0;
    if (shown != radio.code()) { shown = radio.code(); since = now; Serial.printf("Pairing code: %06lu\n", (unsigned long)shown); }
    digitalWrite(PIN_LED, !radio.lockedOut() && codeLight(shown, now - since));
    delay(5);
    return;
  }
  poller.step(kline);
  LinkMsg& m = poller.msg;
  m.supplyMv = supply() * 1000;
  radio.send(m);
  bool live = m.state == LINK_LIVE;
  digitalWrite(PIN_LED, live && radio.secure ? HIGH : live ? now / 100 % 10 == 0 : now / 250 % 2);   // steady: all good; short flash: no screen; blinking: no ECU
  if (live) lastAnswer = now;
  delay(live ? ecuByLen(m.len)->gapMs : poller.known ? 60 : 200);
}

#elif CONFIG_IDF_TARGET_ESP32S3
// ================================= Screen =================================
#include <lgfx_user/LGFX_Sunton_ESP32-8048S050.h>      // this board's pins and timing, from the library
#include "radio_screen.h"
static LGFX lcd;

struct Gfx {
  void box(int x, int y, int w, int h, uint32_t c) { lcd.fillRect(x, y, w, h, c); }
  // Each text is built in memory and then copied over in one go, so numbers don't flicker.
  void text(int x, int y, int w, int h, const char* s, int px, int al, uint32_t fg, uint32_t bg) {
    LGFX_Sprite cell(&lcd);
    cell.setColorDepth(16);
    cell.setPsram(true);
    if (!cell.createSprite(w, h)) return;
    cell.fillSprite(cell.color888(bg >> 16, bg >> 8, bg));
    const lgfx::IFont* f = px >= 144 ? &fonts::DejaVu72 : px >= 56 ? &fonts::DejaVu56 : px >= 40 ? &fonts::DejaVu40 : px >= 24 ? &fonts::DejaVu24 : &fonts::DejaVu18;
    cell.setFont(f);
    cell.setTextSize(px >= 144 ? 2 : 1);
    cell.setTextColor(cell.color888(fg >> 16, fg >> 8, fg));
    cell.setTextDatum(al < 0 ? middle_left : al ? middle_right : middle_center);
    cell.drawString(s, al < 0 ? 0 : al ? w - 1 : w / 2, h / 2);
    cell.pushSprite(x, y);
  }
} gfx;
static Ui<Gfx> ui(gfx);

static ScreenRadio radio;

void setup() {
  Serial.begin(115200);
  if (!psramFound()) Serial.println("No PSRAM: set Tools > PSRAM to OPI PSRAM and upload again.");
  lcd.init(); lcd.setRotation(0); lcd.setBrightness(255);
  radio.start();
}

void loop() {
  static bool down = false; static uint32_t lastTouch = 0;
  int32_t x, y;
  if (lcd.getTouch(&x, &y)) {                          // act once when the finger lands
    if (!down) { bool was = ui.dim; ui.tap(x, y); if (ui.dim != was) lcd.setBrightness(ui.dim ? 40 : 255); }
    down = true; lastTouch = millis();
  } else if (millis() - lastTouch > 80) down = false;

  if (ui.wantsForget) { ui.wantsForget = false; radio.forget(); }
  if (ui.typed) { radio.pairWith(ui.typed); ui.typed = 0; }

  LinkMsg m;
  bool fresh = radio.latest(m);
  ui.draw(fresh ? &m : nullptr, radio.view());
  delay(10);
}
#else
#error "Pick XIAO_ESP32C3 for the OBD unit or ESP32S3 Dev Module for the screen."
#endif

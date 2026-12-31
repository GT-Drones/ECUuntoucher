// Wireless live display for a BMW MS43 (E46 / E39 / E53 / Z3, M54 engine).
// One sketch for both boards. Pick the board in the Arduino IDE and upload; the role follows from the board:
//   "XIAO_ESP32C3"        -> OBD unit: reads the ECU over the K-line and broadcasts the values (ESP-NOW, no router or phone)
//   "ESP32 Dev Module"    -> screen: ESP32-2432S028R ("cheap yellow display"); needs the LovyanGFX library
// The OBD unit can only send the two read requests in ds2.h. It never writes to the ECU, and it ignores all radio traffic.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "poller.h"

static const uint8_t EVERYONE[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

static bool radioStart() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(LINK_CHANNEL, WIFI_SECOND_CHAN_NONE);
  return esp_now_init() == ESP_OK;
}

#if CONFIG_IDF_TARGET_ESP32C3
// ================================ OBD unit ================================
static const int PIN_VSENSE = 3, PIN_RX = 4, PIN_TX = 5, PIN_LED = 10;   // XIAO D1, D2, D3, D10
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
static uint32_t lastAnswer = 0;

static float supply() {
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(PIN_VSENSE);
  return mv / 16.0f / 1000.0f * DIVIDER + DIODE_V;
}
static void sleepNow() {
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
  if (!radioStart()) { delay(1000); ESP.restart(); }
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, EVERYONE, 6);
  peer.channel = LINK_CHANNEL;
  esp_now_add_peer(&peer);
  lastAnswer = millis();
}

void loop() {
  poller.step(kline);
  LinkMsg& m = poller.msg;
  m.supplyMv = supply() * 1000;
  esp_now_send(EVERYONE, (const uint8_t*)&m, sizeof m);
  digitalWrite(PIN_LED, m.state == LINK_LIVE ? HIGH : (millis() / 250) % 2);   // steady = live data, blinking = no ECU
  if (m.state == LINK_LIVE) { lastAnswer = millis(); delay(15); }
  else delay(poller.known ? 15 : 400);
  if (millis() - lastAnswer > AWAKE_MS) sleepNow();
}

#elif CONFIG_IDF_TARGET_ESP32
// ================================= Screen =================================
#include <LovyanGFX.hpp>
#include "ui.h"

#ifndef CYD_ST7789
#define CYD_ST7789 0        // 1 for the version with two USB sockets, if colours or directions are wrong
#endif

class Lcd : public lgfx::LGFX_Device {
#if CYD_ST7789
  lgfx::Panel_ST7789 panel;
#else
  lgfx::Panel_ILI9341 panel;
#endif
  lgfx::Bus_SPI bus;
  lgfx::Light_PWM light;
 public:
  Lcd() {
    auto b = bus.config();
    b.spi_host = HSPI_HOST; b.freq_write = 40000000; b.freq_read = 16000000;
    b.pin_sclk = 14; b.pin_mosi = 13; b.pin_miso = 12; b.pin_dc = 2;
    bus.config(b); panel.setBus(&bus);
    auto p = panel.config();
    p.pin_cs = 15; p.pin_rst = -1; p.pin_busy = -1; p.panel_width = 240; p.panel_height = 320;
    panel.config(p);
    auto l = light.config();
    l.pin_bl = 21; l.pwm_channel = 7;
    light.config(l); panel.setLight(&light);
    setPanel(&panel);
  }
};
static Lcd lcd;

struct Gfx {
  void box(int x, int y, int w, int h, uint32_t c) { lcd.fillRect(x, y, w, h, c); }
  // Each text is built in memory and then copied over in one go, so numbers don't flicker.
  void text(int x, int y, int w, int h, const char* s, int px, int al, uint32_t fg, uint32_t bg) {
    LGFX_Sprite cell(&lcd);
    cell.setColorDepth(16);
    if (!cell.createSprite(w, h)) return;
    cell.fillSprite(cell.color888(bg >> 16, bg >> 8, bg));
    const lgfx::IFont* f = px >= 52 ? &fonts::DejaVu56 : px >= 32 ? &fonts::DejaVu40 : px >= 24 ? &fonts::DejaVu24 : px >= 18 ? &fonts::DejaVu18 : &fonts::DejaVu12;
    cell.setFont(f);
    cell.setTextColor(cell.color888(fg >> 16, fg >> 8, fg));
    cell.setTextDatum(al < 0 ? middle_left : al ? middle_right : middle_center);
    cell.drawString(s, al < 0 ? 0 : al ? w - 1 : w / 2, h / 2);
    cell.pushSprite(x, y);
  }
} gfx;
static Ui<Gfx> ui(gfx);

static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static LinkMsg inbox;
static uint32_t inboxAt = 0;
static bool inboxAny = false;
static uint8_t sender[6];

static void received(const uint8_t* mac, const uint8_t* d, int n) {
  if (!linkValid(d, n)) return;
  uint32_t now = millis();
  portENTER_CRITICAL(&lock);
  // Follow one OBD unit; change to another only after ten seconds of silence.
  if (!inboxAny || !memcmp(mac, sender, 6) || now - inboxAt > 10000) {
    memcpy(sender, mac, 6); memcpy(&inbox, d, sizeof inbox); inboxAt = now; inboxAny = true;
  }
  portEXIT_CRITICAL(&lock);
}
static const int PIN_TOUCH_IRQ = 36, PIN_TOUCH_CS = 33, PIN_BOOT = 0;

void setup() {
  pinMode(PIN_TOUCH_CS, OUTPUT); digitalWrite(PIN_TOUCH_CS, HIGH);
  pinMode(PIN_TOUCH_IRQ, INPUT); pinMode(PIN_BOOT, INPUT_PULLUP);
  lcd.init(); lcd.setRotation(1); lcd.setBrightness(255);
  if (!radioStart()) { delay(1000); ESP.restart(); }
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)      // the ESP32 board package 3.x changed this callback
  esp_now_register_recv_cb([](const esp_now_recv_info_t* info, const uint8_t* d, int n) { received(info->src_addr, d, n); });
#else
  esp_now_register_recv_cb([](const uint8_t* mac, const uint8_t* d, int n) { received(mac, d, n); });
#endif
}

void loop() {
  static uint32_t downSince = 0; static bool handled = false;
  if (!digitalRead(PIN_TOUCH_IRQ) || !digitalRead(PIN_BOOT)) {             // tap anywhere, or the BOOT button: next page
    if (!downSince) downSince = millis();
    if (!handled && millis() - downSince > 40) { ui.nextPage(); handled = true; }
  } else { downSince = 0; handled = false; }

  LinkMsg m;
  portENTER_CRITICAL(&lock);
  bool fresh = inboxAny && millis() - inboxAt < 1500;                      // older than this counts as no signal
  if (fresh) m = inbox;
  portEXIT_CRITICAL(&lock);
  ui.draw(fresh ? &m : nullptr);
  delay(10);
}
#else
#error "Pick XIAO_ESP32C3 for the OBD unit or ESP32 Dev Module for the screen."
#endif

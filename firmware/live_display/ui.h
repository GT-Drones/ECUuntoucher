// What the 5 inch, 800x480 touchscreen shows. Draws through a small Gfx object, so the same code runs on the display and on a PC.
// Plain ASCII only: the display's fonts have no degree sign.
// Gfx needs: void box(x, y, w, h, color); void text(x, y, w, h, const char*, px, align, fg, bg)  (align -1 left, 0 centre, 1 right)
#pragma once
#include <stdio.h>
#include <math.h>
#include "link.h"
#define LIMIT_OIL_C 130      // my choice, not from the tune: change it if you like
#define LOW_BATTERY_V 12.0f

static const uint32_t C_BG = 0x000000, C_PANEL = 0x15191F, C_TEXT = 0xFFFFFF, C_DIM = 0x9AA7B5, C_ACC = 0x35B6FF, C_WARN = 0xFFB020, C_BAD = 0xFF3B30;
static const int PAGES = 3, TAB_Y = 426;

enum PairView : uint8_t { PAIR_DONE, PAIR_ASK, PAIR_BUSY, PAIR_WRONG, PAIR_NOT_FOUND };

template <class Gfx> struct Ui {
  Gfx& g;
  int page = 0;
  const EcuType* ecu = nullptr;   // the ECU the drawn page belongs to
  struct Cell { char text[24]; uint32_t color; } cache[24];
  int barW = -1; uint32_t barC = 0;
  int shown = -2;            // -3 the pairing screen, -2 nothing, -1 the message screen, 0 and up a page
  explicit Ui(Gfx& gfx) : g(gfx) {}

  bool dim = false;          // night brightness; the sketch sets the backlight from this

  uint32_t typed = 0;        // a complete pairing code, for the sketch to pick up
  bool wantsForget = false;  // the driver asked to pair again

  // A finger went down at x, y. The tabs along the bottom change the page; the button at the top right dims the screen.
  void tap(int x, int y) {
    if (shown == -3) { key(x, y); return; }
    if (shown == -1) {                                      // "Pair again" needs two taps, so a stray touch can't undo the pairing
      if (!canForget || y < 400 || x < 250 || x >= 550) return;
      if (armed) { wantsForget = true; armed = false; } else armed = true;
      return;
    }
    if (shown < 0) return;
    if (y >= TAB_Y - 12) page = x < 268 ? 0 : x < 532 ? 1 : 2;
    else if (y < 60 && x >= 660) { dim = !dim; dimButton(); }
  }

  // m = newest message, or null when none has arrived for a while
  void draw(const LinkMsg* m, PairView pair = PAIR_DONE) {
    if (pair != PAIR_DONE) { pairing(pair); return; }
    if (!m || m->state != LINK_LIVE) { message(m); return; }
    const EcuType* e = ecuByLen(m->len);
    if (shown != page || e != ecu) { ecu = e; frame(m); }
    if (page == 0) drive(m->data); else grid(m->data);
  }

 private:
  uint32_t entry = 0;        // digits typed so far
  bool armed = false, canForget = false, padOn = false;

  static void keyBox(int i, int& x, int& y) { x = 440 + i % 3 * 118; y = 30 + i / 3 * 108; }     // 0-8 are the digits 1-9, 9 is Delete
  void key(int x, int y) {
    if (!padOn) return;
    for (int i = 0; i < 10; i++) {
      int bx, by; keyBox(i, bx, by);
      if (x < bx || y < by || x >= bx + (i == 9 ? 346 : 110) || y >= by + 100) continue;
      if (i == 9) entry /= 10;
      else if (entry < 100000) entry = entry * 10 + i + 1;
      if (entry >= 100000) { typed = entry; entry = 0; padOn = false; }
      return;
    }
  }
  void pairing(PairView v) {
    if (shown != -3) {
      clear(); shown = -3; entry = 0;
      g.text(24, 24, 390, 50, "Pair", 40, -1, C_TEXT, C_BG);
      static const char* const l[5] = {"Plug in the OBD unit and type the", "six digits on its small screen.", "", "No small screen? Count the blinks", "of its green light for each digit."};
      for (int i = 0; i < 5; i++) g.text(24, 90 + i * 30, 400, 28, l[i], 18, -1, C_DIM, C_BG);
      for (int i = 0; i < 10; i++) {
        int x, y; keyBox(i, x, y);
        char d[2] = {(char)('1' + i), 0};
        g.box(x, y, i == 9 ? 346 : 110, 100, C_PANEL);
        g.text(x + 5, y + 20, i == 9 ? 336 : 100, 60, i == 9 ? "Delete" : d, i == 9 ? 24 : 40, 0, C_TEXT, C_PANEL);
      }
    }
    padOn = v != PAIR_BUSY && !typed;
    char s[16] = "";
    for (uint32_t e = 100000, i = 0; i < 6; i++, e /= 10) {                       // typed digits, then a dash for each one missing
      int have = 0; for (uint32_t t = entry; t; t /= 10) have++;
      uint32_t t = entry; for (int k = have - 1 - (int)i; k > 0; k--) t /= 10;
      s[i * 2] = (int)i < have ? '0' + t % 10 : '-'; s[i * 2 + 1] = i < 5 ? ' ' : 0;
    }
    put(0, 24, 262, 400, 60, padOn ? s : "", 40, -1, C_TEXT, C_BG);
    const char* a = v == PAIR_BUSY || typed ? "Connecting..." : entry ? "" : v == PAIR_WRONG ? "That didn't work" : v == PAIR_NOT_FOUND ? "No OBD unit found" : "";
    const char* b = padOn && !entry ? v == PAIR_WRONG ? "The OBD unit now has a new code." : v == PAIR_NOT_FOUND ? "Unplug it, plug it in, try again." : "" : "";
    put(1, 24, 350, 400, 34, a, 24, -1, C_WARN, C_BG);
    put(2, 24, 392, 400, 28, b, 18, -1, C_TEXT, C_BG);
  }

  // Draws a changing text only when it differs from what is on the screen.
  void put(int id, int x, int y, int w, int h, const char* s, int px, int al, uint32_t fg, uint32_t bg) {
    Cell& c = cache[id];
    if (c.color == fg && !strcmp(c.text, s)) return;
    snprintf(c.text, sizeof c.text, "%s", s); c.color = fg;
    g.text(x, y, w, h, s, px, al, fg, bg);
  }
  void clear() { g.box(0, 0, 800, 480, C_BG); memset(cache, 0, sizeof cache); barW = -1; }

  void message(const LinkMsg* m) {
    const char *a, *b;
    char v[24] = "";
    if (!m) { a = "No signal"; b = "Is the OBD unit plugged in?"; }
    else {
      switch (m->state) {
        case LINK_NO_ECU: a = "Ignition off?"; b = "The ECU isn't answering"; break;
        case LINK_KLINE_FAULT: a = "K-line fault"; b = "Check pin 7 and the L9637D"; break;
        case LINK_WRONG_ECU: a = "Unknown ECU"; b = m->ecu; break;
        default: a = "Bad data"; b = "Unplug any other tester"; break;
      }
      snprintf(v, sizeof v, "OBD supply %.1f V", m->supplyMv / 1000.0);
    }
    if (shown != -1) { clear(); shown = -1; armed = false; }
    put(0, 0, 150, 800, 80, a, 56, 0, C_WARN, C_BG);
    put(1, 0, 250, 800, 32, b, 24, 0, C_TEXT, C_BG);
    put(2, 0, 310, 800, 26, v, 18, 0, C_DIM, C_BG);
    canForget = !m;
    if (canForget) put(3, 250, 408, 300, 48, armed ? "Tap again to forget" : "Pair again", 18, 0, armed ? C_WARN : C_TEXT, C_PANEL);
    else if (cache[3].text[0]) { g.box(250, 408, 300, 48, C_BG); cache[3].text[0] = 0; armed = false; }
  }

  void dimButton() {
    g.box(688, 6, 104, 38, C_PANEL);
    g.text(692, 10, 96, 30, dim ? "Bright" : "Dim", 18, 0, C_TEXT, C_PANEL);
  }
  void frame(const LinkMsg* m) {
    static const char* const title[PAGES] = {"Drive", "Engine", "Fuel and cams"};
    clear(); shown = page;
    char id[24]; snprintf(id, sizeof id, "%s %s", ecu->name, m->ecu);
    g.text(16, 10, 300, 30, id, 18, -1, C_DIM, C_BG);
    dimButton();
    for (int i = 0; i < PAGES; i++) {
      bool on = i == page;
      g.box(8 + i * 264, TAB_Y, 256, 48, on ? C_ACC : C_PANEL);
      g.text(12 + i * 264, TAB_Y + 6, 248, 36, title[i], 24, 0, on ? C_BG : C_TEXT, on ? C_ACC : C_PANEL);
    }
    if (page == 0) {
      g.text(20, 254, 200, 26, "rpm", 18, -1, C_DIM, C_BG);
      g.text(580, 254, 200, 26, "km/h", 18, 1, C_DIM, C_BG);
      static const char* const l[4] = {"Coolant C", "Oil C", "Intake air C", "Battery V"};
      for (int i = 0; i < 4; i++) { g.box(8 + i * 198, 290, 190, 124, C_PANEL); g.text(12 + i * 198, 300, 182, 26, l[i], 18, 0, C_DIM, C_PANEL); }
    } else {
      Item it[8]; int n = items(it);
      for (int i = 0; i < n; i++) {
        int x = 8 + (i % 2) * 396, y = 54 + (i / 2) * 92;
        g.box(x, y, 388, 84, C_PANEL);
        g.text(x + 12, y + 8, 190, 26, it[i].label, 18, -1, C_DIM, C_PANEL);
      }
    }
  }

  void drive(const uint8_t* p) {
    char s[24];
    float rpm = value(*ecu, p, V_RPM);
    uint32_t c = rpm >= ecu->rpmMax - 200 ? C_BAD : rpm >= ecu->rpmMax - 800 ? C_WARN : C_ACC;
    int w = (int)(rpm / ecu->rpmMax * 784); if (w > 784) w = 784;
    if (w != barW || c != barC) {
      if (barW < 0) g.box(8, 54, 784, 48, C_PANEL);
      if (c != barC || barW < 0) { if (w) g.box(8, 54, w, 48, c); }
      else if (w > barW) g.box(8 + barW, 54, w - barW, 48, c);
      if (barW > w) g.box(8 + w, 54, barW - w, 48, C_PANEL);
      barW = w; barC = c;
    }
    snprintf(s, sizeof s, "%d", (int)rpm);
    put(0, 16, 114, 400, 134, s, 144, -1, c == C_ACC ? C_TEXT : c, C_BG);
    bool noSpeed = missing(*ecu, p, V_SPEED);
    if (noSpeed) strcpy(s, "--"); else snprintf(s, sizeof s, "%d", (int)value(*ecu, p, V_SPEED));
    put(1, 480, 114, 304, 134, s, 144, 1, noSpeed ? C_DIM : C_TEXT, C_BG);
    temp(2, 12, p, V_COOLANT, LIMIT_COOLANT_C, 60);
    temp(3, 210, p, V_OIL, LIMIT_OIL_C, 60);
    temp(5, 408, p, V_INTAKE, 1000, -100);
    float v = value(*ecu, p, V_BATT);
    snprintf(s, sizeof s, "%.1f", v);
    put(4, 606, 334, 182, 70, s, 56, 0, v < LOW_BATTERY_V ? C_BAD : C_TEXT, C_PANEL);
  }
  void temp(int id, int x, const uint8_t* p, Value which, int limit, int cold) {
    char s[24] = "--";
    float v = value(*ecu, p, which);
    bool gone = missing(*ecu, p, which);
    if (!gone) snprintf(s, sizeof s, "%d", (int)lroundf(v));
    uint32_t c = gone ? C_DIM : v >= limit ? C_BAD : v < cold ? C_ACC : C_TEXT;      // blue while the engine is cold
    put(id, x, 334, 182, 70, s, 56, 0, c, C_PANEL);
  }

  struct Item { const char* label; Value v; const char* fmt; };
  // The values this ECU sends, for the page being shown, without gaps for the ones it doesn't.
  int items(Item (&out)[8]) const {
    const Item t[2][8] = {
      {{"Air mass kg/h", V_AIR, "%.0f"}, {ecu->loadLabel, V_LOAD, ecu->f[V_LOAD].size == 1 ? "%.2f" : "%.0f"}, {ecu->throttleLabel, V_THROTTLE, "%.1f"}, {"Pedal deg", V_PEDAL, "%.1f"},
       {"Ignition deg", V_IGN, "%.1f"}, {"Injection ms", V_INJ, "%.2f"}, {"Intake air C", V_INTAKE, "%.0f"}, {"Radiator out C", V_RAD, "%.0f"}},
      {{"Trim bank 1 %", V_LAM1, "%+.1f"}, {"Trim bank 2 %", V_LAM2, "%+.1f"}, {"Intake cam deg", V_CAM_IN, "%.1f"}, {"Exhaust cam deg", V_CAM_EX, "%.1f"},
       {"Idle valve %", V_IDLE, "%.1f"}, {"Fan %", V_FAN, "%.0f"}, {"Air pressure hPa", V_BARO, "%.0f"}, {"Battery V", V_BATT, "%.1f"}}};
    int n = 0;
    for (const Item& it : t[page - 1]) if (ecu->f[it.v].size) out[n++] = it;
    return n;
  }
  void grid(const uint8_t* p) {
    Item its[8]; int n = items(its);
    for (int i = 0; i < n; i++) {
      const Item& it = its[i]; char s[24] = "--";
      bool gone = missing(*ecu, p, it.v);
      float v = value(*ecu, p, it.v);
      if (it.v == V_LAM1 || it.v == V_LAM2) v = (v - 1) * 100;                      // 1.00 = no correction
      if (!gone) snprintf(s, sizeof s, it.fmt, v);
      put(i, 200 + (i % 2) * 396, 62 + (i / 2) * 92, 184, 68, s, 40, 1, gone ? C_DIM : C_TEXT, C_PANEL);
    }
  }
};

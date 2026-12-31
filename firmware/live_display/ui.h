// What the 320x240 screen shows. Draws through a small Gfx object, so the same code runs on the display and on a PC.
// Plain ASCII only: the display's fonts have no degree sign.
// Gfx needs: void box(x, y, w, h, color); void text(x, y, w, h, const char*, px, align, fg, bg)  (align -1 left, 0 centre, 1 right)
#pragma once
#include <stdio.h>
#include <math.h>
#include "link.h"
#include "limits.h"
#define LIMIT_OIL_C 130      // my choice, not from the tune: change it if you like
#define LOW_BATTERY_V 12.0f

static const uint32_t C_BG = 0x000000, C_PANEL = 0x15191F, C_TEXT = 0xFFFFFF, C_DIM = 0x9AA7B5, C_ACC = 0x35B6FF, C_WARN = 0xFFB020, C_BAD = 0xFF3B30;
static const int PAGES = 3;

template <class Gfx> struct Ui {
  Gfx& g;
  int page = 0;
  struct Cell { char text[24]; uint32_t color; } cache[24];
  int barW = -1; uint32_t barC = 0;
  int shown = -2;            // -2 nothing, -1 the message screen, 0 and up a page
  explicit Ui(Gfx& gfx) : g(gfx) {}

  void nextPage() { page = (page + 1) % PAGES; }

  // m = newest message, or null when none has arrived for a second
  void draw(const LinkMsg* m) {
    if (!m || m->state != LINK_LIVE) { message(m); return; }
    const uint8_t* p = m->data;
    if (shown != page) frame(m);
    if (page == 0) drive(p); else grid(p);
  }

 private:
  // Draws a changing text only when it differs from what is on the screen.
  void put(int id, int x, int y, int w, int h, const char* s, int px, int al, uint32_t fg, uint32_t bg) {
    Cell& c = cache[id];
    if (c.color == fg && !strcmp(c.text, s)) return;
    snprintf(c.text, sizeof c.text, "%s", s); c.color = fg;
    g.text(x, y, w, h, s, px, al, fg, bg);
  }
  void clear() { g.box(0, 0, 320, 240, C_BG); memset(cache, 0, sizeof cache); barW = -1; }

  void message(const LinkMsg* m) {
    const char *a, *b;
    char v[24] = "";
    if (!m) { a = "No signal"; b = "Is the OBD unit plugged in?"; }
    else {
      switch (m->state) {
        case LINK_NO_ECU: a = "Ignition off?"; b = "The ECU isn't answering"; break;
        case LINK_KLINE_FAULT: a = "K-line fault"; b = "Check pin 7 and the L9637D"; break;
        case LINK_WRONG_ECU: a = "Not an MS43"; b = m->ecu; break;
        default: a = "Bad data"; b = "Unplug any other tester"; break;
      }
      snprintf(v, sizeof v, "OBD supply %.1f V", m->supplyMv / 1000.0);
    }
    if (shown != -1) { clear(); shown = -1; }
    put(0, 0, 70, 320, 44, a, 32, 0, C_WARN, C_BG);
    put(1, 0, 120, 320, 28, b, 18, 0, C_TEXT, C_BG);
    put(2, 0, 200, 320, 24, v, 14, 0, C_DIM, C_BG);
  }

  void frame(const LinkMsg* m) {
    static const char* const title[PAGES] = {"Drive", "Engine", "Fuel and cams"};
    clear(); shown = page;
    g.text(8, 2, 160, 20, title[page], 14, -1, C_TEXT, C_BG);
    char id[24]; snprintf(id, sizeof id, "MS43 %s", m->ecu);
    g.text(160, 2, 118, 20, id, 12, 1, C_DIM, C_BG);
    for (int i = 0; i < PAGES; i++) g.box(286 + i * 10, 9, 6, 6, i == page ? C_ACC : 0x3A424C);
    if (page == 0) {
      g.text(12, 126, 120, 18, "rpm", 14, -1, C_DIM, C_BG);
      g.text(188, 126, 120, 18, "km/h", 14, 1, C_DIM, C_BG);
      static const char* const l[3] = {"Coolant C", "Oil C", "Battery V"};
      for (int i = 0; i < 3; i++) { g.box(6 + i * 104, 154, 100, 80, C_PANEL); g.text(8 + i * 104, 160, 96, 18, l[i], 13, 0, C_DIM, C_PANEL); }
    } else {
      for (int i = 0; i < 8; i++) {
        int x = 6 + (i % 2) * 156, y = 26 + (i / 2) * 53;
        g.box(x, y, 152, 49, C_PANEL);
        g.text(x + 6, y + 2, 140, 16, item(i).label, 12, -1, C_DIM, C_PANEL);
      }
    }
  }

  // A temperature byte of 0 means -48 degrees: the sensor isn't connected.
  static bool missing(const uint8_t* p, const Field& f) { return f.size == 1 && f.add == -48 && fieldRaw(p, f) == 0; }

  void drive(const uint8_t* p) {
    char s[24];
    float rpm = fieldValue(p, F_RPM);
    uint32_t c = rpm >= LIMIT_RPM - 200 ? C_BAD : rpm >= LIMIT_RPM - 800 ? C_WARN : C_ACC;
    int w = (int)(rpm / LIMIT_RPM * 308); if (w > 308) w = 308;
    if (w != barW || c != barC) {
      if (barW < 0) g.box(6, 28, 308, 30, C_PANEL);
      if (c != barC || barW < 0) { if (w) g.box(6, 28, w, 30, c); }
      else if (w > barW) g.box(6 + barW, 28, w - barW, 30, c);
      if (barW > w) g.box(6 + w, 28, barW - w, 30, C_PANEL);
      barW = w; barC = c;
    }
    snprintf(s, sizeof s, "%d", (int)rpm);
    put(0, 8, 66, 180, 60, s, 52, -1, c == C_ACC ? C_TEXT : c, C_BG);
    snprintf(s, sizeof s, "%d", (int)fieldValue(p, F_SPEED));
    put(1, 192, 66, 120, 60, s, 52, 1, C_TEXT, C_BG);
    temp(2, 8, p, F_COOLANT, LIMIT_COOLANT_C);
    temp(3, 112, p, F_OIL, LIMIT_OIL_C);
    float v = fieldValue(p, F_BATT);
    snprintf(s, sizeof s, "%.1f", v);
    put(4, 216, 182, 96, 44, s, 34, 0, v < LOW_BATTERY_V ? C_BAD : C_TEXT, C_PANEL);
  }
  void temp(int id, int x, const uint8_t* p, const Field& f, int limit) {
    char s[24] = "--";
    float v = fieldValue(p, f);
    bool gone = missing(p, f);
    if (!gone) snprintf(s, sizeof s, "%d", (int)lroundf(v));
    uint32_t c = gone ? C_DIM : v >= limit ? C_BAD : v < 60 ? C_ACC : C_TEXT;      // blue while the engine is cold
    put(id, x, 182, 96, 44, s, 34, 0, c, C_PANEL);
  }

  struct Item { const char* label; const Field* f; const char* fmt; };
  Item item(int i) const {
    static const Item t[2][8] = {
      {{"Air mass kg/h", &F_AIR, "%.0f"}, {"Load mg/stroke", &F_LOAD, "%.0f"}, {"Throttle deg", &F_THROTTLE, "%.1f"}, {"Pedal deg", &F_PEDAL, "%.1f"},
       {"Ignition deg", &F_IGN, "%.1f"}, {"Injection ms", &F_INJ, "%.2f"}, {"Intake air C", &F_INTAKE, "%.0f"}, {"Radiator out C", &F_RAD, "%.0f"}},
      {{"Fuel trim bank 1 %", &F_LAM1, "%+.1f"}, {"Fuel trim bank 2 %", &F_LAM2, "%+.1f"}, {"Intake cam deg", &F_CAM_IN, "%.1f"}, {"Exhaust cam deg", &F_CAM_EX, "%.1f"},
       {"Idle valve %", &F_IDLE, "%.1f"}, {"Fan %", &F_FAN, "%.0f"}, {"Air pressure hPa", &F_BARO, "%.0f"}, {"Battery V", &F_BATT, "%.1f"}}};
    return t[page - 1][i];
  }
  void grid(const uint8_t* p) {
    for (int i = 0; i < 8; i++) {
      Item it = item(i); char s[24] = "--";
      bool gone = missing(p, *it.f);
      float v = fieldValue(p, *it.f);
      if (it.f == &F_LAM1 || it.f == &F_LAM2) v = (v - 1) * 100;                    // 1.00 = no correction
      if (!gone) snprintf(s, sizeof s, it.fmt, v);
      put(i, 12 + (i % 2) * 156, 44 + (i / 2) * 53, 140, 29, s, 24, 1, gone ? C_DIM : C_TEXT, C_PANEL);
    }
  }
};

// PC test: a simulated ECU, the link message, the decoding of a real MS43 reply, and the screen (written out as SVG).
//   g++ -std=c++17 -Wall -Wextra -o /tmp/live_test test/test.cpp && /tmp/live_test /tmp
#include <cassert>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include "../poller.h"
#include "../ui.h"
#include "../pairing.h"
#include "../small.h"

// The reply Kurt's 7519308 gave on the bench (findings/23).
static const uint8_t REAL[41] = {0,0,0,0,0,0xc0,0xcc,0,0,0,0,0,0,0xb0,0,0,0,0,0x19,0x9a,0xb0,0x78,0x76,0x80,0,0x80,0,0,0,0,0,0,0,7,0,7,0,0,0x2f,0x61,0x75};

static const EcuType &MS41 = ECUS[0], &MS42 = ECUS[1], &MS43 = ECUS[2], &M52 = ECUS[3];
// MS41 replies published by others (findings/25), the data bytes only.
static const std::vector<uint8_t> MS41_IDLE = {0x02,0xBF,0x00,0x26,0x17,0xAB,0x4E,0x41,0x59,0x02,0x49,0x07,0x24,0x6A,0x88,0x22,0x7F,0x80,0x00,0x80,0x00,0x38,0x38,0xCE,0xCE},
  MS41_2000 = {0x07,0xC3,0x00,0x34,0x13,0x95,0x5C,0x36,0x78,0x01,0xF7,0x00,0xE0,0x87,0x8C,0x1C,0x80,0x80,0x00,0x80,0x00,0x37,0x37,0xC2,0xC2},
  // An MS42 log from felle64/mslink: engine off, cold.
  MS42_OFF = {0,0,0,0,0,0,0,87,92,82,71,176,0,0,33,164,143,161,160,120,118,128,0,128,0,0,0,0,0,0,0,0,0,0};
struct Ecu {                       // answers like an MS43, with faults that can be switched on
  std::vector<uint8_t> rx; size_t pos = 0;
  std::vector<uint8_t> live{REAL, REAL + 41};
  bool echo = true, on = true, corrupt = false, refuse = false, cut = false;
  int writes = 0;
  void flushInput() { rx.clear(); pos = 0; }
  void write(const uint8_t* d, size_t n) {
    writes++;
    bool id = n == 4 && !memcmp(d, DS2_IDENT, 4), lv = n == 5 && !memcmp(d, DS2_LIVE, 5);
    assert(id || lv);              // nothing but the two read requests may ever be sent
    if (echo) rx.insert(rx.end(), d, d + n);
    if (!on || !echo) return;
    std::string s = "7519308xxxx";
    std::vector<uint8_t> pl = id ? std::vector<uint8_t>(s.begin(), s.end()) : live, r{0x12, (uint8_t)(refuse ? 4 : pl.size() + 4), (uint8_t)(refuse ? 0xFF : 0xA0)};
    if (!refuse) r.insert(r.end(), pl.begin(), pl.end());
    uint8_t x = 0; for (uint8_t b : r) x ^= b;
    r.push_back(corrupt ? x ^ 1 : x);
    if (cut) r.resize(r.size() - 3);
    rx.insert(rx.end(), r.begin(), r.end());
  }
  int read(uint32_t) { return pos < rx.size() ? rx[pos++] : -1; }
};

struct Svg {
  std::string s; int boxes = 0, texts = 0;
  void reset() { s.clear(); boxes = texts = 0; }
  static std::string col(uint32_t c) { char b[8]; snprintf(b, 8, "#%06x", (unsigned)c); return b; }
  void box(int x, int y, int w, int h, uint32_t c) {
    assert(x >= 0 && y >= 0 && w >= 0 && x + w <= 800 && y + h <= 480); boxes++;
    char b[200]; snprintf(b, 200, "<rect x='%d' y='%d' width='%d' height='%d' fill='%s'/>", x, y, w, h, col(c).c_str()); s += b;
  }
  void text(int x, int y, int w, int h, const char* t, int px, int al, uint32_t fg, uint32_t bg) {
    for (const char* c = t; *c; c++) assert(*c >= 32 && *c < 127);      // the display's fonts have nothing else
    box(x, y, w, h, bg); boxes--; texts++;
    char b[400]; snprintf(b, 400, "<text x='%d' y='%g' font-size='%d' text-anchor='%s' fill='%s'>%s</text>", al < 0 ? x : al ? x + w : x + w / 2, y + h / 2.0 + px * .36, px, al < 0 ? "start" : al ? "end" : "middle", col(fg).c_str(), t); s += b;
  }
};
static void put16(std::vector<uint8_t>& d, int at, double v) { int r = (int)lround(v); d[at] = r >> 8; d[at + 1] = r & 255; }
static bool near(float a, double b) { return fabs(a - b) < 0.02; }

int main(int argc, char** argv) {
  std::string out = argc > 1 ? argv[1] : ".";
  // request checksums
  for (auto r : {std::vector<uint8_t>(DS2_IDENT, DS2_IDENT + 4), std::vector<uint8_t>(DS2_LIVE, DS2_LIVE + 5)}) { uint8_t x = 0; for (uint8_t b : r) x ^= b; assert(!x && r[1] == r.size()); }
  // the real reply decodes to the values the toolbox showed for it
  assert(near(value(MS43, REAL, V_BARO), 1005.75) && near(value(MS43, REAL, V_BATT), 11.93) && value(MS43, REAL, V_CAM_IN) == 126 && value(MS43, REAL, V_CAM_EX) == -105);
  assert(near(value(MS43, REAL, V_LAM1), 1) && near(value(MS43, REAL, V_THROTTLE), 90.36) && value(MS43, REAL, V_COOLANT) == -48);

  auto run = [](Ecu& e, Poller& p, int n) { while (n--) p.step(e); };
  { Ecu e; Poller p; run(e, p, 2); assert(p.msg.state == LINK_LIVE && !strcmp(p.msg.ecu, "7519308") && !memcmp(p.msg.data, REAL, 41) && linkValid((uint8_t*)&p.msg, sizeof p.msg));
    e.corrupt = true; run(e, p, 2); assert(p.msg.state == LINK_LIVE); run(e, p, 1); assert(p.msg.state == LINK_BAD_DATA && p.msg.len == 0);
    e.corrupt = false; run(e, p, 2); assert(p.msg.state == LINK_LIVE);
    e.on = false; run(e, p, 3); assert(p.msg.state == LINK_NO_ECU); e.on = true; run(e, p, 2); assert(p.msg.state == LINK_LIVE); }
  { Ecu e; e.echo = false; Poller p; run(e, p, 1); assert(p.msg.state == LINK_KLINE_FAULT); }
  { Ecu e; e.refuse = true; Poller p; run(e, p, 1); assert(p.msg.state == LINK_BAD_DATA); }
  { Ecu e; e.cut = true; Poller p; run(e, p, 1); assert(p.msg.state == LINK_BAD_DATA); }
  { Ecu e; e.live.resize(30); Poller p; run(e, p, 2); assert(p.msg.state == LINK_WRONG_ECU && p.msg.len == 0); }        // a length we don't know
  { LinkMsg m; linkInit(m); assert(!linkValid((uint8_t*)&m, sizeof m - 1)); m.magic[3] = '9'; assert(!linkValid((uint8_t*)&m, sizeof m)); }

  // the other ECUs: every field fits in its reply, and the lengths differ
  for (const EcuType& a : ECUS) {
    assert(a.len <= LIVE_MAX && ecuByLen(a.len) == &a);
    for (const Field& f : a.f) assert(f.at + (f.size == 2 || f.size == -2 ? 2 : 1) <= a.len);
  }
  assert(value(MS41, MS41_IDLE.data(), V_RPM) == 703 && near(value(MS41, MS41_IDLE.data(), V_BATT), 12.95) && near(value(MS41, MS41_IDLE.data(), V_INJ), 3.12) && near(value(MS41, MS41_IDLE.data(), V_LAM1), 1));
  assert(value(MS41, MS41_2000.data(), V_RPM) == 1987 && near(value(MS41, MS41_2000.data(), V_IGN), 21.16) && near(value(MS41, MS41_2000.data(), V_IDLE), 52.95));
  { float last = 200; for (int r = 3; r < 253; r++) { uint8_t p[25] = {}; p[7] = p[6] = r; float t = value(MS41, p, V_COOLANT); assert(t <= last && t > -50 && t < 143); last = t; } }     // colder as the voltage rises
  { uint8_t p[25] = {}; p[7] = 0; p[6] = 255; assert(missing(MS41, p, V_COOLANT) && missing(MS41, p, V_INTAKE)); p[7] = 65; assert(near(value(MS41, p, V_COOLANT), 80.80)); p[7] = 31; assert(near(value(MS41, p, V_COOLANT), 111.20)); }
  assert(near(value(MS42, MS42_OFF.data(), V_COOLANT), 21) && near(value(MS42, MS42_OFF.data(), V_OIL), 17.28) && near(value(MS42, MS42_OFF.data(), V_INTAKE), 17.25));
  { uint8_t p[54] = {}; p[18] = 75; p[23] = 184; p[28] = 0x93; assert(value(M52, p, V_RPM) == 3000 && value(M52, p, V_COOLANT) == 90 && near(value(M52, p, V_BATT), 13.86) && missing(M52, p, V_SPEED) && missing(M52, p, V_INTAKE)); }

  // screen, with made-up driving values
  std::vector<uint8_t> d(REAL, REAL + 41);
  put16(d, 0, 3420); d[2] = 87; put16(d, 3, 28 / 0.00183105); put16(d, 5, 31 / 0.00183105); put16(d, 7, 212 * 4); d[9] = 92; d[10] = 184; d[11] = 181; d[12] = 164; d[13] = 114;
  put16(d, 14, 6.4 / 0.00533333); put16(d, 31, 344 / 0.02119478); put16(d, 23, 34078); put16(d, 25, 32113); d[40] = 137;
  Ecu e; e.live = d; Poller p; run(e, p, 2); p.msg.supplyMv = 13900;
  Svg g; Ui<Svg> ui(g);
  auto save = [&](const char* n) { std::ofstream(out + "/" + n + ".svg") << "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 800 480' width='800' height='480' font-family='DejaVu Sans'>" << g.s << "</svg>"; };
  ui.draw(&p.msg); save("drive"); assert(g.s.find(">3420<") != std::string::npos && g.s.find(">90<") != std::string::npos);
  g.reset(); ui.draw(&p.msg); assert(g.boxes == 0 && g.texts == 0);                    // nothing changed, nothing redrawn
  LinkMsg hot = p.msg; put16(d, 0, LIMIT_RPM - 100); memcpy(hot.data, d.data(), 41);
  ui.tap(400, 450); g.reset(); ui.draw(&p.msg); save("engine"); assert(ui.page == 1);
  ui.tap(400, 200); assert(ui.page == 1 && !ui.dim); ui.tap(740, 20); assert(ui.dim); ui.tap(740, 20); assert(!ui.dim);      // only the buttons react
  ui.tap(700, 450); g.reset(); ui.draw(&p.msg); save("fuel"); assert(ui.page == 2);
  ui.tap(100, 450); g.reset(); ui.draw(&hot); save("limit"); assert(g.s.find("#ff3b30") != std::string::npos);
  ui.tap(400, 450); g.reset(); ui.draw(nullptr); save("nosignal");                        // page changed and signal lost at once: old values must go
  assert(g.s.find("width='800' height='480'") != std::string::npos && g.s.find("No signal") != std::string::npos);
  LinkMsg off = p.msg; off.state = LINK_NO_ECU; g.reset(); ui.draw(&off); assert(g.s.find("Ignition off?") != std::string::npos);
  memcpy(hot.data, REAL, 41); Ui<Svg> ui2(g); g.reset(); ui2.draw(&hot); assert(g.s.find(">--<") != std::string::npos && g.s.find("-48") == std::string::npos);
  // each other ECU: name, its own values, no gaps, and a change of car redraws the page
  auto show = [&](std::vector<uint8_t> pl, int pg, const char* file) { Ecu x; x.live = pl; Poller q; run(x, q, 2); assert(q.msg.state == LINK_LIVE && linkValid((uint8_t*)&q.msg, sizeof q.msg)); q.msg.supplyMv = 13900;
    if (pg) ui2.tap(100 + pg * 264, 450); else ui2.tap(100, 450);
    ui2.draw(&q.msg); g.reset(); Ui<Svg> fresh(g); fresh.tap(0, 0); fresh.page = pg; fresh.draw(&q.msg); if (file) save(file); return g.s; };
  auto has = [](const std::string& s, const char* t) { return s.find(t) != std::string::npos; };
  std::string s = show(MS41_2000, 0, "ms41"); assert(has(s, ">MS41 7519308<") && has(s, ">1987<") && has(s, ">--<"));
  s = show(MS41_2000, 1, "ms41_engine"); assert(!has(s, "Air mass") && !has(s, ">--<") && has(s, ">21.2<"));
  s = show(MS42_OFF, 0, "ms42"); assert(has(s, ">MS42 ") && has(s, ">21<"));
  std::vector<uint8_t> m5(54); m5[18] = 75; m5[19] = 60; m5[21] = 70; m5[22] = 92; m5[23] = 184; m5[28] = 147;
  s = show(m5, 0, "m52"); assert(has(s, ">M5.2 ") && has(s, ">3000<") && has(s, ">13.9<")); s = show(m5, 1, "m52_engine"); assert(has(s, "Load ms") && has(s, ">3.50<") && !has(s, "Ignition"));
  { LinkMsg a = p.msg, b = p.msg; b.len = 34; Ui<Svg> w(g); w.draw(&a); g.reset(); w.draw(&b); assert(has(g.s, ">MS42 ")); }
  // pairing code: valid, and the light blinks exactly that code
  uint32_t seed = 7; auto rnd = [&] { seed = seed * 1664525u + 1013904223u; return seed ^ (seed >> 15); };
  for (int n = 0; n < 200; n++) {
    uint32_t code = codeNew(rnd), got = 0; assert(codeOk(code));
    int blinks = 0; bool was = false; uint32_t dark = 0;
    for (uint32_t t = 1010; ; t += 10) {                                             // from the end of the flicker to the next one
      bool on = codeLight(code, t);
      if (on && !was) { if (dark > 1000 && blinks) { got = got * 10 + blinks; blinks = 0; } if (got >= 100000) break; blinks++; }
      dark = on ? 0 : dark + 10; was = on;
    }
    assert(got == code);
  }
  assert(!codeOk(12345) && !codeOk(120456) && !codeOk(1234567));

  // pairing screen
  Ui<Svg> u(g); g.reset(); u.draw(nullptr, PAIR_ASK); save("pair");
  auto press = [&](int d) { int i = d ? d - 1 : 9; u.tap(445 + i % 3 * 118, 35 + i / 3 * 108); u.draw(nullptr, PAIR_ASK); };
  for (int k : {4, 7, 9, 0, 1, 9, 2}) press(k);
  assert(!u.typed); g.reset(); press(6); assert(u.typed == 471926);
  u.tap(445, 35); u.typed = 0; g.reset(); u.draw(nullptr, PAIR_BUSY); u.tap(445, 35); u.draw(nullptr, PAIR_WRONG); assert(!u.typed && g.s.find("didn't work") != std::string::npos);
  // forgetting needs two taps, on the button, and only without a signal
  u.draw(nullptr); u.tap(400, 430); assert(!u.wantsForget); u.draw(nullptr); u.tap(100, 430); assert(!u.wantsForget); u.tap(400, 430); assert(u.wantsForget);
  u.wantsForget = false; u.draw(&off); u.tap(400, 430); u.tap(400, 430); assert(!u.wantsForget);
  // the OBD unit's small screen: always one to six characters, and the right ones
  auto small = [](const LinkMsg& m, bool paired, bool locked, bool conn, uint32_t t) { char b[7]; smallText(b, m, paired, locked, 471926, conn, t); assert(b[0]); return std::string(b); };
  LinkMsg sm = p.msg;                                                               // 3420 rpm, 90 C, 14.0 V
  assert(small(off, false, false, false, 0) == "471926" && small(off, false, true, false, 0) == "REPLUG" && small(off, true, false, true, 0) == "NO ECU");
  assert(small(sm, true, false, true, 0) == "R 3420" && small(sm, true, false, true, 2000) == "T 90C" && small(sm, true, false, true, 4000) == "V 14.0" && small(sm, true, false, true, 6000) == "R 3420");
  assert(small(sm, true, false, false, 6000) == "NO BT");
  sm.data[10] = 0; assert(small(sm, true, false, true, 2000) == "T --"); sm.data[10] = 220; assert(small(sm, true, false, true, 2000) == "T 117C"); sm.data[10] = 20; assert(small(sm, true, false, true, 2000) == "T -33C");
  sm.state = LINK_KLINE_FAULT; assert(small(sm, true, false, true, 0) == "K LINE"); sm.state = LINK_WRONG_ECU; assert(small(sm, true, false, true, 0) == "ECU ??"); sm.state = LINK_BAD_DATA; assert(small(sm, true, false, true, 0) == "BAD");
  puts("all checks passed");
}

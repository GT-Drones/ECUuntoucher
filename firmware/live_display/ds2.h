// DS2 over the K-line: the two read-only requests, and what the MS43 answers. No Arduino code here, so it is tested on a PC.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

static const uint8_t DS2_IDENT[] = {0x12, 0x04, 0x00, 0x16};          // "who are you"
static const uint8_t DS2_LIVE[]  = {0x12, 0x05, 0x0B, 0x03, 0x1F};    // "general values"
// These are the only two frames this project can send. Neither changes anything in the ECU.

enum Ds2Result : uint8_t { DS2_OK, DS2_NO_ECHO, DS2_NO_REPLY, DS2_BAD_REPLY, DS2_REFUSED };

// Port needs: void flushInput(); void write(const uint8_t*, size_t); int read(uint32_t timeoutMs) (-1 on timeout).
// The K-line is one wire, so everything sent comes straight back first. No echo means the wiring or transceiver is at fault.
template <class Port>
Ds2Result ds2Ask(Port& port, const uint8_t* req, size_t reqLen, uint8_t* payload, size_t cap, size_t& len) {
  len = 0;
  port.flushInput();
  port.write(req, reqLen);
  for (size_t i = 0; i < reqLen; i++) {
    int b = port.read(50);
    if (b < 0) return DS2_NO_ECHO;
    if (b != req[i]) return DS2_BAD_REPLY;                              // someone else is talking
  }
  int addr = port.read(300);
  if (addr < 0) return DS2_NO_REPLY;
  int total = port.read(50);
  if (addr != req[0] || total < 4) return DS2_BAD_REPLY;
  int ack = port.read(50);
  if (ack < 0) return DS2_BAD_REPLY;
  uint8_t x = addr ^ total ^ ack;
  size_t n = total - 4;
  bool fits = n <= cap;
  for (size_t i = 0; i < n; i++) {
    int b = port.read(50);
    if (b < 0) return DS2_BAD_REPLY;
    if (fits) payload[i] = b;
    x ^= b;
  }
  int chk = port.read(50);
  if (chk < 0 || chk != x || !fits) return DS2_BAD_REPLY;
  if (ack != 0xA0) return DS2_REFUSED;
  len = n;
  return DS2_OK;
}

// ---- MS43 "general values": 41 data bytes. Positions and scales: findings/23_MS43_live_layout.md ----
static const size_t MS43_LEN = 41;
struct Field { uint8_t at; int8_t size; float mul, add; };             // size -2 = signed 16 bit, high byte first
static const Field F_RPM{0, 2, 1, 0}, F_SPEED{2, 1, 1, 0}, F_PEDAL{3, 2, 0.00183105f, 0}, F_THROTTLE{5, 2, 0.00183105f, 0},
    F_AIR{7, 2, 0.25f, 0}, F_INTAKE{9, 1, 0.75f, -48}, F_COOLANT{10, 1, 0.75f, -48}, F_OIL{11, 1, 0.79607843f, -48},
    F_RAD{12, 1, 0.75f, -48}, F_IGN{13, 1, -0.375f, 72}, F_INJ{14, 2, 0.00533333f, 0}, F_IDLE{18, 2, 0.00152588f, 0},
    F_CAM_IN{20, 1, 0.375f, 60}, F_CAM_EX{21, 1, -0.375f, -60}, F_LAM1{23, 2, 1.52588e-05f, 0.5f}, F_LAM2{25, 2, 1.52588e-05f, 0.5f},
    F_LOAD{31, 2, 0.02119478f, 0}, F_FAN{37, 1, 0.390625f, 0}, F_BARO{38, 2, 0.08292149f, 0}, F_BATT{40, 1, 0.10196078f, 0};

inline int32_t fieldRaw(const uint8_t* p, const Field& f) {
  if (f.size == 1) return p[f.at];
  int32_t v = p[f.at] * 256 + p[f.at + 1];
  return f.size < 0 && v > 32767 ? v - 65536 : v;
}
inline float fieldValue(const uint8_t* p, const Field& f) { return fieldRaw(p, f) * f.mul + f.add; }

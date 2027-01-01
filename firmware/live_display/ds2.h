// DS2 over the K-line: the two read-only requests, and the check of what comes back. No Arduino code here, so it is tested on a PC.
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

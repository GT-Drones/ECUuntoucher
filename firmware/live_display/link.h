// The radio message from the OBD unit to the screen. The raw ECU reply is sent as it is; the screen does the maths.
#pragma once
#include "ds2.h"
#include "ecus.h"

static const char LINK_SERVICE[] = "6a1d0001-7c3e-4b52-9f0e-3d5e8a2c4b43", LINK_VALUE[] = "6a1d0002-7c3e-4b52-9f0e-3d5e8a2c4b43";
enum LinkState : uint8_t { LINK_LIVE, LINK_NO_ECU, LINK_KLINE_FAULT, LINK_WRONG_ECU, LINK_BAD_DATA };

struct __attribute__((packed)) LinkMsg {
  char magic[4];            // "BLD2"; change the number if this struct changes
  uint8_t state;            // LinkState
  uint8_t len;              // bytes used in data; also says which ECU it is
  uint16_t supplyMv;        // voltage at the OBD plug, measured by the OBD unit
  char ecu[8];              // part number, zero-terminated
  uint8_t data[LIVE_MAX];
};

inline void linkInit(LinkMsg& m) { memset(&m, 0, sizeof m); memcpy(m.magic, "BLD2", 4); m.state = LINK_NO_ECU; }
inline bool linkValid(const uint8_t* d, int n) {
  if (n != (int)sizeof(LinkMsg) || memcmp(d, "BLD2", 4)) return false;
  const LinkMsg* m = (const LinkMsg*)d;
  return m->state <= LINK_BAD_DATA && m->ecu[7] == 0 && (m->state != LINK_LIVE || ecuByLen(m->len));
}

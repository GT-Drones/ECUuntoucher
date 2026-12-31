// Decides what to ask the ECU next and what to tell the screen. No Arduino code here, so it is tested on a PC.
#pragma once
#include "link.h"

struct Poller {
  LinkMsg msg;
  bool known = false;       // the ECU has identified itself since we last lost it
  uint8_t misses = 0;
  Poller() { linkInit(msg); }

  template <class Port> void step(Port& port) {
    uint8_t buf[251]; size_t n;
    if (!known) {
      Ds2Result r = ds2Ask(port, DS2_IDENT, sizeof DS2_IDENT, buf, sizeof buf, n);
      if (r != DS2_OK || n < 7) { fail(r); return; }
      for (int i = 0; i < 7; i++) msg.ecu[i] = buf[i] >= 32 && buf[i] < 127 ? buf[i] : '?';
      msg.ecu[7] = 0; known = true; misses = 0;
      return;                                                           // state changes once values arrive
    }
    Ds2Result r = ds2Ask(port, DS2_LIVE, sizeof DS2_LIVE, buf, sizeof buf, n);
    if (r == DS2_OK && n == MS43_LEN) {
      memcpy(msg.data, buf, n); msg.len = n; msg.state = LINK_LIVE; misses = 0;
    } else if (r == DS2_OK) {                                           // another ECU family: its layout differs, so show nothing
      msg.state = LINK_WRONG_ECU; msg.len = 0; known = false;
    } else fail(r);
  }

 private:
  void fail(Ds2Result r) {
    if (known && ++misses < 3) return;                                  // one bad frame is normal; keep the last values briefly
    known = false; misses = 0; msg.len = 0;
    msg.state = r == DS2_NO_ECHO ? LINK_KLINE_FAULT : r == DS2_NO_REPLY ? LINK_NO_ECU : LINK_BAD_DATA;
  }
};

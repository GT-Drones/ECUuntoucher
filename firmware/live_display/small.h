// What the OBD unit's own small screen shows: one line of six characters. No Arduino code here, so it is tested on a PC.
#pragma once
#include <stdio.h>
#include <math.h>
#include "link.h"

static const int SMALL_LEN = 6;

// Before pairing: the code. After: a fault, or rpm (R), coolant (T) and battery (V) for two seconds each.
inline void smallText(char (&out)[SMALL_LEN + 1], const LinkMsg& m, bool paired, bool lockedOut, uint32_t code, bool connected, uint32_t now) {
  char s[24];
  if (lockedOut) strcpy(s, "REPLUG");
  else if (!paired) snprintf(s, sizeof s, "%06lu", (unsigned long)code);
  else if (m.state == LINK_LIVE) {
    const EcuType& e = *ecuByLen(m.len);
    int i = now / 2000 % (connected ? 3 : 4);
    if (i == 0) snprintf(s, sizeof s, "R %d", (int)value(e, m.data, V_RPM));
    else if (i == 1 && missing(e, m.data, V_COOLANT)) strcpy(s, "T --");                 // no sensor
    else if (i == 1) snprintf(s, sizeof s, "T %dC", (int)lroundf(value(e, m.data, V_COOLANT)));
    else if (i == 2) snprintf(s, sizeof s, "V %.1f", value(e, m.data, V_BATT));
    else strcpy(s, "NO BT");                                                               // the 5 inch screen isn't connected
  } else strcpy(s, m.state == LINK_NO_ECU ? "NO ECU" : m.state == LINK_KLINE_FAULT ? "K LINE" : m.state == LINK_WRONG_ECU ? "ECU ??" : "BAD");
  snprintf(out, sizeof out, "%.6s", s);
}

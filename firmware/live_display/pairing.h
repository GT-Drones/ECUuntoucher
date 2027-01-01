// The one-time pairing code: six digits from 1 to 9, blinked by the OBD unit's green light. No Arduino code here, so it is tested on a PC.
#pragma once
#include <stdint.h>

static const int CODE_LEN = 6;

inline bool codeOk(uint32_t c) {
  int n = 0;
  for (; c; c /= 10, n++) if (c % 10 == 0) return false;
  return n == CODE_LEN;
}
// rnd: a function returning 32 random bits
template <class Rnd> uint32_t codeNew(Rnd rnd) {
  uint32_t c = 0;
  for (int i = 0; i < CODE_LEN; i++) {
    uint32_t r;
    do r = rnd(); while (r >= 4294967295u / 9 * 9);      // so that every digit is equally likely
    c = c * 10 + r % 9 + 1;
  }
  return c;
}
// Whether the light is on, t milliseconds after the code started. It flickers, pauses, blinks each digit, then starts over.
inline bool codeLight(uint32_t code, uint32_t t) {
  const uint32_t FLICKER = 1000, GAP = 1500, BLINK = 400;
  uint32_t digit[CODE_LEN], total = FLICKER + GAP;
  for (int i = CODE_LEN - 1; i >= 0; i--, code /= 10) { digit[i] = code % 10; total += digit[i] * BLINK + GAP; }
  t %= total;
  if (t < FLICKER) return t / 50 % 2 == 0;
  t -= FLICKER;
  if (t < GAP) return false;
  t -= GAP;
  for (int i = 0; i < CODE_LEN; i++) {
    if (t < digit[i] * BLINK) return t % BLINK < BLINK / 2;
    t -= digit[i] * BLINK;
    if (t < GAP) return false;
    t -= GAP;
  }
  return false;
}

// The four ECUs this display reads, and where each value sits in their "general values" reply. No Arduino code here, so it is tested on a PC.
// All four take the same two requests. The reply length is fixed by the ECU's program and differs for each, so it says which one is answering.
// Sources: MS42 and MS43 findings/23, M5.2 findings/03, MS41 findings/25.
#pragma once
#include <math.h>
#include "limits.h"

// How to read a value: 1 = one byte, 2 = two bytes high byte first, -2 = the same but signed, 0 = this ECU doesn't send it,
// T_COOL and T_AIR = an MS41 temperature, sent as the raw sensor voltage.
struct Field { uint8_t at; int8_t size; float mul, add; };
enum Value : uint8_t { V_RPM, V_SPEED, V_PEDAL, V_THROTTLE, V_AIR, V_INTAKE, V_COOLANT, V_OIL, V_RAD, V_IGN, V_INJ, V_IDLE, V_CAM_IN, V_CAM_EX,
                       V_LAM1, V_LAM2, V_LOAD, V_FAN, V_BARO, V_BATT, VALUES };
static const int8_t T_COOL = 10, T_AIR = 11;

struct EcuType {
  const char* name;
  uint8_t len;            // data bytes in the reply
  uint8_t gapMs;          // pause before the next request
  int rpmMax;             // where the rpm bar ends and turns red
  const char *loadLabel, *throttleLabel;
  Field f[VALUES];
};

static const float TRIM = 1.52588e-05f, PCT16 = 0.00152588f, VOLT = 0.10196078f;
static const Field NONE{0, 0, 0, 0};
static const EcuType ECUS[] = {
  {"MS41", 25, 60, 6496, "Load mg/stroke", "Throttle deg",                                    // limiter: stock 1406464 file, manual
   {{0, 2, 1, 0}, {2, 1, 1, 0}, NONE, {3, 1, 0.47f, 0}, NONE, {6, T_AIR, 0, 0}, {7, T_COOL, 0, 0}, NONE, NONE, {8, 1, 0.373f, -23.6f},
    {9, 2, 0.00534f, 0}, {13, 2, PCT16, 0}, {15, 1, 0.3745f, 0}, NONE, {17, 2, TRIM, 0.5f}, {19, 2, TRIM, 0.5f}, {4, 2, 0.021195f, 0}, NONE, NONE, {16, 1, VOLT, 0}}},
  {"MS42", 34, 15, 6528, "Load mg/stroke", "Throttle deg",                                    // limiter: stock 0110C6 file, manual
   {{0, 2, 1, 0}, {2, 1, 1, 0}, {3, 1, 0.46862f, 0}, {4, 1, 0.46862f, 0}, {5, 2, 0.25f, 0}, {7, 1, 0.75f, -48}, {8, 1, 0.75f, -48}, {9, 1, 0.79607843f, -48}, {10, 1, 0.75f, -48}, {11, 1, -0.375f, 72},
    {12, 2, 0.004f, 0}, {16, 2, PCT16, 0}, NONE, NONE, {21, 2, TRIM, 0.5f}, {23, 2, TRIM, 0.5f}, {29, 2, 0.02119478f, 0}, NONE, NONE, {20, 1, VOLT, 0}}},
  {"MS43", 41, 15, LIMIT_RPM, "Load mg/stroke", "Throttle deg",                               // limiter: your own tune, limits.h
   {{0, 2, 1, 0}, {2, 1, 1, 0}, {3, 2, 0.00183105f, 0}, {5, 2, 0.00183105f, 0}, {7, 2, 0.25f, 0}, {9, 1, 0.75f, -48}, {10, 1, 0.75f, -48}, {11, 1, 0.79607843f, -48}, {12, 1, 0.75f, -48}, {13, 1, -0.375f, 72},
    {14, 2, 0.00533333f, 0}, {18, 2, PCT16, 0}, {20, 1, 0.375f, 60}, {21, 1, -0.375f, -60}, {23, 2, TRIM, 0.5f}, {25, 2, TRIM, 0.5f}, {31, 2, 0.02119478f, 0}, {37, 1, 0.390625f, 0}, {38, 2, 0.08292149f, 0}, {40, 1, VOLT, 0}}},
  {"M5.2", 54, 15, 6200, "Load ms", "Throttle %",                                             // limiter: my choice, not from a file. The rpm comes in steps of 40.
   {{18, 1, 40, 0}, NONE, NONE, {19, 1, 0.390625f, 0}, NONE, {22, 1, 0.75f, -48}, {23, 1, 0.75f, -48}, NONE, NONE, NONE,
    NONE, NONE, NONE, NONE, NONE, NONE, {21, 1, 0.05f, 0}, NONE, NONE, {28, 1, 0.094309f, 0}}}};
static const size_t LIVE_MAX = 54;

inline const EcuType* ecuByLen(size_t len) {
  for (const EcuType& e : ECUS) if (e.len == len) return &e;
  return nullptr;
}

// The MS41's own sensor tables (ip_tco__v_tco, ip_tia__v_tia): voltage reading against 0.75 x - 48 degrees. The same in all four MS41 files checked.
static const uint16_t MS41_COOL_V[16] = {58, 126, 161, 206, 263, 333, 416, 509, 705, 793, 866, 921, 961, 987, 1003, 1013};      // 10 bit; the reply carries the top 8
static const uint8_t MS41_COOL_T[16] = {254, 211, 198, 185, 171, 158, 145, 131, 104, 91, 78, 64, 51, 37, 24, 11};
static const uint16_t MS41_AIR_V[16] = {11, 24, 35, 51, 66, 85, 107, 132, 158, 183, 204, 222, 235, 243, 249, 252};              // 8 bit
static const uint8_t MS41_AIR_T[16] = {252, 211, 191, 171, 158, 145, 131, 118, 104, 91, 78, 64, 51, 37, 24, 11};
inline float sensorTemp(const uint16_t* v, const uint8_t* t, float raw) {
  float x = t[15];
  if (raw <= v[0]) x = t[0];
  else for (int i = 1; i < 16; i++) if (raw <= v[i]) { x = t[i - 1] + (raw - v[i - 1]) * (t[i] - t[i - 1]) / (float)(v[i] - v[i - 1]); break; }
  return x * 0.75f - 48;
}

inline int32_t fieldRaw(const uint8_t* p, const Field& f) {
  if (f.size != 2 && f.size != -2) return p[f.at];
  int32_t v = p[f.at] * 256 + p[f.at + 1];
  return f.size < 0 && v > 32767 ? v - 65536 : v;
}
inline float value(const EcuType& e, const uint8_t* p, Value v) {
  const Field& f = e.f[v];
  if (f.size == T_COOL) return sensorTemp(MS41_COOL_V, MS41_COOL_T, p[f.at] * 4);
  if (f.size == T_AIR) return sensorTemp(MS41_AIR_V, MS41_AIR_T, p[f.at]);
  return f.size ? fieldRaw(p, f) * f.mul + f.add : 0;
}
// True when there is nothing to show: this ECU doesn't send the value, or the temperature sensor is unplugged or shorted.
inline bool missing(const EcuType& e, const uint8_t* p, Value v) {
  const Field& f = e.f[v];
  if (!f.size) return true;
  if (f.size >= T_COOL && p[f.at] < 3) return true;
  return (v == V_COOLANT || v == V_OIL || v == V_INTAKE || v == V_RAD) && value(e, p, v) <= -38;
}

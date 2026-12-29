// ============================================================================
//  eeprom_programmer.ino — bench serial-EEPROM programmer firmware
//  Pairs with the BMW DME Toolbox "Pogo-pin EEPROM programmer" (Web Serial).
//  Arduino framework: builds on AVR (Uno/Nano/Pro Mini) and RP2040 (Pico,
//  arduino-pico core). USB CDC serial @ 115200.
//
//  ---------------------------------------------------------------------------
//  VOLTAGE / IN-CIRCUIT SAFETY  — READ BEFORE PROBING
//  ---------------------------------------------------------------------------
//  * Match the EEPROM's logic level. On a 3.3 V board use a 3.3 V MCU (Pico).
//    A 5 V Arduino driving a 3.3 V chip can damage it — level-shift or use a
//    3.3 V board for pogo work.
//  * In-circuit, the EEPROM shares its bus with the ECU's main processor.
//    Reading reliably usually means the ECU is otherwise UNPOWERED (the chip
//    sipping power only through your probe) or the main CPU held in reset, so
//    the two masters don't fight the bus. Do not back-power the whole ECU
//    through the programmer.
//  * Always "Read & back up" first in the page; that .bin is your only undo.
//
//  ---------------------------------------------------------------------------
//  WIRING
//  ---------------------------------------------------------------------------
//  SPI (M95xxx):  SCK, MOSI(DI), MISO(DO) = hardware SPI pins; CS = pin below.
//                 Tie /HOLD and /WP high (to Vcc) on the chip.
//  I2C (24Cxx):   SDA, SCL = hardware I2C pins; add 4.7k pull-ups if the board
//                 doesn't. A0..A2 per the chip (usually GND).
//  Microwire (93C86): NOT pin-compatible with the 95-series. READ ONLY here.
//                 chip 1 S  -> CS pin (active HIGH)   chip 5 VSS -> GND
//                 chip 2 C  -> SCK pin                chip 6 ORG -> as the board has it
//                 chip 3 D  -> MOSI pin               chip 7 DU  -> leave alone
//                 chip 4 Q  -> MISO pin               chip 8 VCC -> 5 V (plain 93C86
//                 is a 4.5-5.5 V part; only -W/-R versions run lower).
//                 Put 1k in series with S, C, D and Q for in-circuit reads.
//
//  ---------------------------------------------------------------------------
//  PROTOCOL (both directions)
//    frame = 0x02, cmd, lenLo, lenHi, payload[len], sum8
//    sum8  = (cmd + lenLo + lenHi + payload bytes) & 0xFF
//    reply cmd = cmd|0x80 on success, cmd|0xC0 + [errByte] on failure
//    0x01 PING                      -> ASCII id
//    0x02 CONFIG  bus,p1,p2,p3,pgLo,pgHi
//         SPI: [0, mode, addrBitsLo, addrBitsHi, pageLo, pageHi]
//         I2C: [1, i2cAddr, addrBits, 0,          pageLo, pageHi]
//         Microwire: [2, 0, 0, 0, 0, 0]  (x8/x16 is detected on every read)
//    0x03 READ    addrLo,addrMid,addrHi, lenLo,lenHi   -> bytes
//    0x04 WRITE   addrLo,addrMid,addrHi, data...       -> ack (page+WIP handled)
//                                                      refused on Microwire
// ============================================================================

#include <SPI.h>
#include <Wire.h>

static const uint8_t  CS_PIN   = 10;      // SPI chip-select (change to taste)
static const uint32_t SPI_HZ   = 1000000; // 1 MHz — gentle for pogo contacts

// error codes
enum { E_SUM = 1, E_CMD = 2, E_TIMEOUT = 3, E_PARAM = 4,
       E_QLOW = 5,      // Microwire: Q is held low before the chip should drive it
       E_NOCHIP = 6,    // Microwire: no dummy 0 bit, so no chip is answering
       E_READONLY = 7 };

// current chip config
struct Cfg {
  uint8_t  bus      = 0;    // 0 = SPI, 1 = I2C, 2 = Microwire
  uint8_t  mode     = 0;    // SPI mode
  uint16_t addrBits = 16;
  uint16_t page     = 32;
  uint8_t  i2cAddr  = 0x50;
} cfg;

static const uint16_t RXBUF = 288, TXBUF = 300;
uint8_t rx[RXBUF], tx[TXBUF];

// ---- framed I/O ------------------------------------------------------------
int readByte(uint32_t toMs) {
  uint32_t t = millis();
  while (!Serial.available()) { if (millis() - t > toMs) return -1; }
  return Serial.read();
}

// read one full frame into rx[]; returns cmd and sets *len, or -1 on timeout,
// or -2 on checksum error (cmd still in rx for the error reply).
int readFrame(uint16_t *len, uint8_t *cmdOut) {
  int b;
  do { b = readByte(50); if (b < 0) return -1; } while (b != 0x02);   // resync to STX
  int cmd = readByte(200); if (cmd < 0) return -1;
  int ll  = readByte(200); if (ll  < 0) return -1;
  int lh  = readByte(200); if (lh  < 0) return -1;
  uint16_t n = (uint16_t)ll | ((uint16_t)lh << 8);
  if (n > RXBUF) return -1;
  uint8_t sum = (uint8_t)(cmd + ll + lh);
  for (uint16_t i = 0; i < n; i++) {
    int d = readByte(200); if (d < 0) return -1;
    rx[i] = (uint8_t)d; sum = (uint8_t)(sum + d);
  }
  int chk = readByte(200); if (chk < 0) return -1;
  *len = n; *cmdOut = (uint8_t)cmd;
  return ((uint8_t)chk == sum) ? cmd : -2;
}

void reply(uint8_t cmd, const uint8_t *payload, uint16_t n, bool ok) {
  uint8_t rc = ok ? (cmd | 0x80) : (cmd | 0xC0);
  uint8_t sum = (uint8_t)(rc + (n & 0xFF) + ((n >> 8) & 0xFF));
  Serial.write(0x02); Serial.write(rc);
  Serial.write(n & 0xFF); Serial.write((n >> 8) & 0xFF);
  for (uint16_t i = 0; i < n; i++) { Serial.write(payload[i]); sum = (uint8_t)(sum + payload[i]); }
  Serial.write(sum);
  Serial.flush();
}
void replyErr(uint8_t cmd, uint8_t code) { reply(cmd, &code, 1, false); }
void replyOk(uint8_t cmd)                { reply(cmd, nullptr, 0, true); }

// ---- SPI 95xxx -------------------------------------------------------------
#define SPI_WREN 0x06
#define SPI_RDSR 0x05
#define SPI_READ 0x03
#define SPI_WRITE 0x02

bool spiOn = false;
void spiBegin() { pinMode(CS_PIN, OUTPUT); digitalWrite(CS_PIN, HIGH); SPI.begin(); spiOn = true; }
inline void csLow()  { digitalWrite(CS_PIN, LOW); }
inline void csHigh() { digitalWrite(CS_PIN, HIGH); }
void spiCfg() { SPI.beginTransaction(SPISettings(SPI_HZ, MSBFIRST, cfg.mode)); }
void spiEnd() { SPI.endTransaction(); }

// send instruction + address, honouring 9-bit (A8 in opcode) and 16/24-bit forms
void spiSendAddr(uint8_t baseInstr, uint32_t addr) {
  uint8_t instr = baseInstr;
  if (cfg.addrBits <= 8)        { SPI.transfer(instr); SPI.transfer(addr & 0xFF); }
  else if (cfg.addrBits == 9)   { if (addr & 0x100) instr |= 0x08; SPI.transfer(instr); SPI.transfer(addr & 0xFF); }
  else if (cfg.addrBits <= 16)  { SPI.transfer(instr); SPI.transfer((addr >> 8) & 0xFF); SPI.transfer(addr & 0xFF); }
  else                          { SPI.transfer(instr); SPI.transfer((addr >> 16) & 0xFF); SPI.transfer((addr >> 8) & 0xFF); SPI.transfer(addr & 0xFF); }
}
bool spiWaitWIP(uint32_t toMs) {
  uint32_t t = millis();
  for (;;) {
    spiCfg(); csLow(); SPI.transfer(SPI_RDSR); uint8_t s = SPI.transfer(0); csHigh(); spiEnd();
    if (!(s & 0x01)) return true;
    if (millis() - t > toMs) return false;
  }
}
void spiRead(uint32_t addr, uint16_t n, uint8_t *out) {
  spiCfg(); csLow(); spiSendAddr(SPI_READ, addr);
  for (uint16_t i = 0; i < n; i++) out[i] = SPI.transfer(0);
  csHigh(); spiEnd();
}
bool spiWritePage(uint32_t addr, const uint8_t *data, uint16_t n) {
  spiCfg(); csLow(); SPI.transfer(SPI_WREN); csHigh(); spiEnd();
  spiCfg(); csLow(); spiSendAddr(SPI_WRITE, addr);
  for (uint16_t i = 0; i < n; i++) SPI.transfer(data[i]);
  csHigh(); spiEnd();
  return spiWaitWIP(50);
}

// ---- I2C 24xx --------------------------------------------------------------
// 1-byte word address + block-select bits in the control byte (24C02/04/08/16),
// or 2-byte word address when addrBits >= 16 (24C32+).
uint8_t i2cDev(uint32_t addr) {
  if (cfg.addrBits >= 16) return cfg.i2cAddr;
  return cfg.i2cAddr | ((addr >> 8) & 0x07);
}
void i2cSetPtr(uint32_t addr) {
  Wire.beginTransmission(i2cDev(addr));
  if (cfg.addrBits >= 16) Wire.write((addr >> 8) & 0xFF);
  Wire.write(addr & 0xFF);
}
bool i2cRead(uint32_t addr, uint16_t n, uint8_t *out) {
  uint16_t done = 0;
  while (done < n) {
    uint16_t chunk = n - done; if (chunk > 32) chunk = 32;  // Wire buffer friendly
    i2cSetPtr(addr + done);
    if (Wire.endTransmission(false) != 0) return false;
    uint8_t got = Wire.requestFrom((int)i2cDev(addr + done), (int)chunk);
    for (uint8_t i = 0; i < got && done < n; i++) out[done++] = Wire.read();
    if (got == 0) return false;
  }
  return true;
}
bool i2cWaitAck(uint32_t addr, uint32_t toMs) {   // ack-polling after a page write
  uint32_t t = millis();
  while (millis() - t < toMs) {
    Wire.beginTransmission(i2cDev(addr));
    if (Wire.endTransmission() == 0) return true;
  }
  return false;
}
bool i2cWritePage(uint32_t addr, const uint8_t *data, uint16_t n) {
  i2cSetPtr(addr);
  for (uint16_t i = 0; i < n; i++) Wire.write(data[i]);
  if (Wire.endTransmission() != 0) return false;
  return i2cWaitAck(addr, 50);
}

// ---- Microwire 93C86 (read only) -------------------------------------------
// Bit-banged on the same pins as SPI. The only instruction ever sent is READ
// (start 1, opcode 10): there is deliberately no EWEN/WRITE/ERASE code here, and
// the chip powers up write-disabled. The chip drives a dummy 0 on Q with the last
// address bit; that shows both that it is alive and whether ORG selects x16
// (10 address bits) or x8 (11). Until then Q floats, held high by our pull-up.
static const uint8_t MW_CLK = SCK, MW_D = MOSI, MW_Q = MISO;
static const uint32_t MW_BYTES = 2048;

void mwBegin() {
  if (spiOn) { SPI.end(); spiOn = false; }
  digitalWrite(CS_PIN, LOW); pinMode(CS_PIN, OUTPUT);     // S is active HIGH: idle low
  pinMode(MW_CLK, OUTPUT); digitalWrite(MW_CLK, LOW);
  pinMode(MW_D, OUTPUT);   digitalWrite(MW_D, LOW);
  pinMode(MW_Q, INPUT_PULLUP);
}
uint8_t mwClock(uint8_t d) {               // one clock; returns Q after the rising edge
  digitalWrite(MW_D, d ? HIGH : LOW); delayMicroseconds(3);
  digitalWrite(MW_CLK, HIGH);         delayMicroseconds(3);
  uint8_t q = digitalRead(MW_Q) ? 1 : 0;
  digitalWrite(MW_CLK, LOW);
  return q;
}
void mwEnd() { digitalWrite(CS_PIN, LOW); digitalWrite(MW_D, LOW); delayMicroseconds(3); }

// Start a READ at a word address with `bits` address bits. 0 = chip answered.
uint8_t mwStart(uint16_t a, uint8_t bits) {
  digitalWrite(CS_PIN, HIGH); delayMicroseconds(3);
  uint8_t q = mwClock(1); q &= mwClock(1); q &= mwClock(0);
  for (int8_t i = bits - 1; i > 0; i--) q &= mwClock((a >> i) & 1);
  if (!q) { mwEnd(); return E_QLOW; }
  if (mwClock(a & 1)) { mwEnd(); return E_NOCHIP; }
  return 0;
}
uint8_t mwByte() { uint8_t v = 0; for (uint8_t i = 0; i < 8; i++) v = (v << 1) | mwClock(0); return v; }

// x16 words are stored high byte first, the order the chip clocks them out.
uint8_t mwRead(uint32_t addr, uint16_t n, uint8_t *out) {
  if (addr + n > MW_BYTES) return E_PARAM;
  uint8_t bits = 10, e = mwStart(0, 10);
  if (e == E_NOCHIP) { bits = 11; e = mwStart(0, 11); }
  if (e) return e;
  mwEnd();
  for (uint16_t i = 0; i < n; ) {
    uint32_t a = addr + i;
    e = mwStart(bits == 10 ? a >> 1 : a, bits);
    if (e) return e;
    if (bits == 11) out[i++] = mwByte();
    else {
      uint8_t hi = mwByte(), lo = mwByte();
      if (!(a & 1)) out[i++] = hi;
      if (i < n) out[i++] = lo;
    }
    mwEnd();
  }
  return 0;
}

// ---- page-aware write (splits across page boundaries defensively) ----------
bool writeAll(uint32_t addr, const uint8_t *data, uint16_t n) {
  uint16_t off = 0, pg = cfg.page ? cfg.page : 16;
  while (off < n) {
    uint32_t a = addr + off;
    uint16_t room = pg - (a % pg);           // bytes left in this physical page
    uint16_t chunk = n - off; if (chunk > room) chunk = room;
    bool ok = (cfg.bus == 0) ? spiWritePage(a, data + off, chunk)
                             : i2cWritePage(a, data + off, chunk);
    if (!ok) return false;
    off += chunk;
  }
  return true;
}

// ---- command dispatch ------------------------------------------------------
void handle(uint8_t cmd, uint16_t len) {
  switch (cmd) {
    case 0x01: {                                   // PING
      const char *id = "BMW-EE-PROG v2 (SPI95/I2C24/MW93-RO)";
      reply(cmd, (const uint8_t *)id, strlen(id), true);
      break;
    }
    case 0x02: {                                   // CONFIG
      if (len < 6) { replyErr(cmd, E_PARAM); break; }
      cfg.bus  = rx[0];
      cfg.page = (uint16_t)rx[4] | ((uint16_t)rx[5] << 8);
      if (cfg.bus > 2)  { cfg.bus = 0; replyErr(cmd, E_PARAM); break; }
      if (cfg.bus == 2) mwBegin();
      else if (cfg.bus == 0) { cfg.mode = rx[1]; cfg.addrBits = (uint16_t)rx[2] | ((uint16_t)rx[3] << 8); spiBegin(); }
      else              { cfg.i2cAddr = rx[1]; cfg.addrBits = rx[2] ? rx[2] : 8; Wire.begin(); }
      replyOk(cmd);
      break;
    }
    case 0x03: {                                   // READ
      if (len < 5) { replyErr(cmd, E_PARAM); break; }
      uint32_t a = (uint32_t)rx[0] | ((uint32_t)rx[1] << 8) | ((uint32_t)rx[2] << 16);
      uint16_t n = (uint16_t)rx[3] | ((uint16_t)rx[4] << 8);
      if (n > TXBUF) n = TXBUF;
      if (cfg.bus == 2) {
        uint8_t e = mwRead(a, n, tx);
        if (e) replyErr(cmd, e); else reply(cmd, tx, n, true);
        break;
      }
      bool ok = true;
      if (cfg.bus == 0) spiRead(a, n, tx); else ok = i2cRead(a, n, tx);
      if (ok) reply(cmd, tx, n, true); else replyErr(cmd, E_TIMEOUT);
      break;
    }
    case 0x04: {                                   // WRITE
      if (cfg.bus == 2) { replyErr(cmd, E_READONLY); break; }
      if (len < 4) { replyErr(cmd, E_PARAM); break; }
      uint32_t a = (uint32_t)rx[0] | ((uint32_t)rx[1] << 8) | ((uint32_t)rx[2] << 16);
      bool ok = writeAll(a, rx + 3, len - 3);
      if (ok) replyOk(cmd); else replyErr(cmd, E_TIMEOUT);
      break;
    }
    default: replyErr(cmd, E_CMD);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(CS_PIN, INPUT);              // idle level depends on the chip: set by CONFIG
}

void loop() {
  uint16_t len; uint8_t cmd;
  int r = readFrame(&len, &cmd);
  if (r == -1) return;                 // timeout / partial — just wait
  if (r == -2) { replyErr(cmd, E_SUM); return; }
  handle((uint8_t)cmd, len);
}

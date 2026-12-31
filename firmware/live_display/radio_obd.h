// OBD unit side of the Bluetooth link. It serves one read-only value and accepts one paired screen.
#pragma once
#include <NimBLEDevice.h>
#include "link.h"
#include "pairing.h"

class ObdRadio : NimBLEServerCallbacks {
 public:
  volatile bool secure = false;           // the paired screen is connected and the link is encrypted
  uint32_t code() const { return code_; }
  bool paired() const { return paired_; }
  bool lockedOut() const { return !paired_ && fails_ >= 5; }

  void start() {
    NimBLEDevice::init("");
    secureSettings(BLE_HS_IO_DISPLAY_ONLY);
    paired_ = NimBLEDevice::getNumBonds() > 0;
    code_ = codeNew(esp_random);
    NimBLEServer* s = NimBLEDevice::createServer();
    s->setCallbacks(this, false);
    s->advertiseOnDisconnect(false);
    NimBLEService* v = s->createService(LINK_SERVICE);
    value_ = v->createCharacteristic(LINK_VALUE, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::READ_ENC | NIMBLE_PROPERTY::READ_AUTHEN | NIMBLE_PROPERTY::NOTIFY, sizeof(LinkMsg));
    s->start();
    NimBLEDevice::getAdvertising()->addServiceUUID(LINK_SERVICE);
  }
  // Call often. Keeps the unit findable, and hangs up on anyone who hasn't proved who they are.
  void run() {
    if (handle_ != NONE) {
      if (!secure && millis() - since_ > 35000) NimBLEDevice::getServer()->disconnect(handle_);
      return;
    }
    NimBLEAdvertising* a = NimBLEDevice::getAdvertising();
    if (a->isAdvertising() || lockedOut()) return;
    if (paired_) {                        // once paired, only the paired screen may connect
      NimBLEDevice::whiteListAdd(NimBLEDevice::getBondedAddress(0));
      a->setScanFilter(true, true);
    }
    a->start();
  }
  void send(const LinkMsg& m) { if (secure) value_->notify((const uint8_t*)&m, sizeof m, handle_); }
  static void forget() { NimBLEDevice::deleteAllBonds(); }

  // Bonding, protection against a man in the middle, and Secure Connections with 128-bit keys only.
  static void secureSettings(uint8_t io) {
    NimBLEDevice::setSecurityAuth(true, true, true);
    ble_hs_cfg.sm_sc_only = 1;            // refuse the older, crackable way of pairing
    NimBLEDevice::setSecurityIOCap(io);
  }
  static bool good(const NimBLEConnInfo& c) { return c.isEncrypted() && c.isAuthenticated() && c.isBonded() && c.getSecKeySize() == 16; }

 private:
  static const uint16_t NONE = 0xFFFF;
  volatile uint16_t handle_ = NONE;
  volatile uint32_t since_ = 0, code_ = 0;
  volatile int fails_ = 0;
  volatile bool paired_ = false;
  NimBLECharacteristic* value_ = nullptr;

  void onConnect(NimBLEServer*, NimBLEConnInfo& c) override { since_ = millis(); secure = false; handle_ = c.getConnHandle(); }
  void onDisconnect(NimBLEServer*, NimBLEConnInfo&, int) override {
    if (!secure && !paired_) { fails_ = fails_ + 1; code_ = codeNew(esp_random); }   // every code gets one try
    secure = false; handle_ = NONE;
  }
  uint32_t onPassKeyDisplay() override {
    if (paired_) return codeNew(esp_random);                                       // never shown, so nobody can answer it
    return code_;
  }
  void onAuthenticationComplete(NimBLEConnInfo& c) override {
    if (good(c)) { paired_ = true; secure = true; }
    else NimBLEDevice::getServer()->disconnect(c.getConnHandle());
  }
};

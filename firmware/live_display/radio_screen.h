// Screen side of the Bluetooth link. Runs in its own task, because connecting takes seconds and the screen must keep responding.
#pragma once
#include <NimBLEDevice.h>
#include "link.h"
#include "pairing.h"
#include "ui.h"

class ScreenRadio : NimBLEClientCallbacks {
 public:
  void start() { xTaskCreatePinnedToCore([](void* me) { ((ScreenRadio*)me)->task(); }, "radio", 8192, this, 1, nullptr, 0); }
  void pairWith(uint32_t code) { code_ = code; view_ = PAIR_BUSY; }
  void forget() { forget_ = true; }
  PairView view() const { return view_; }
  // Copies the newest message; false when none came in the last 1.5 seconds.
  bool latest(LinkMsg& m) {
    portENTER_CRITICAL(&lock_);
    bool fresh = any_ && millis() - at_ < 1500;
    if (fresh) m = inbox_;
    portEXIT_CRITICAL(&lock_);
    return fresh;
  }

 private:
  volatile uint32_t code_ = 0;
  volatile bool forget_ = false;
  volatile PairView view_ = PAIR_DONE;
  portMUX_TYPE lock_ = portMUX_INITIALIZER_UNLOCKED;
  LinkMsg inbox_; uint32_t at_ = 0; bool any_ = false;

  void onPassKeyEntry(NimBLEConnInfo& c) override {
    uint32_t code = code_;
    code_ = 0;
    if (code) NimBLEDevice::injectPassKey(c, code);
    else NimBLEDevice::getClientByHandle(c.getConnHandle())->disconnect();         // nobody typed a code, so don't pair
  }
  void received(const uint8_t* d, size_t n) {
    if (!linkValid(d, n)) return;
    portENTER_CRITICAL(&lock_);
    memcpy(&inbox_, d, sizeof inbox_); at_ = millis(); any_ = true;
    portEXIT_CRITICAL(&lock_);
  }

  void task() {
    NimBLEDevice::init("");
    NimBLEDevice::setSecurityAuth(true, true, true);                                // bonding, man-in-the-middle protection, Secure Connections
    ble_hs_cfg.sm_sc_only = 1;                                                      // refuse the older, crackable way of pairing
    NimBLEDevice::setSecurityIOCap(BLE_HS_IO_KEYBOARD_ONLY);
    NimBLEClient* client = NimBLEDevice::createClient();
    client->setClientCallbacks(this, false);
    client->setConnectionParams(12, 24, 0, 300);
    client->setConnectTimeout(5000);
    if (!NimBLEDevice::getNumBonds()) view_ = PAIR_ASK;
    for (;;) {
      if (forget_) { NimBLEDevice::deleteAllBonds(); forget_ = false; code_ = 0; view_ = PAIR_ASK; }
      bool bonded = NimBLEDevice::getNumBonds() > 0;
      if (bonded) view_ = PAIR_DONE;
      else if (!code_) { if (view_ == PAIR_DONE || view_ == PAIR_BUSY) view_ = PAIR_ASK; delay(50); continue; }

      NimBLEScanResults found = NimBLEDevice::getScan()->getResults(1500);
      const NimBLEAdvertisedDevice* best = nullptr;
      for (int i = 0; i < found.getCount(); i++) {
        const NimBLEAdvertisedDevice* d = found.getDevice(i);
        if (!d->isAdvertisingService(NimBLEUUID(LINK_SERVICE))) continue;
        if (bonded ? d->getAddress() == NimBLEDevice::getBondedAddress(0) : !best || d->getRSSI() > best->getRSSI()) best = d;
      }
      if (!best) { if (!bonded) { code_ = 0; view_ = PAIR_NOT_FOUND; } continue; }
      bool ok = client->connect(best) && client->secureConnection() && secure(client->getConnInfo());
      if (ok) {
        NimBLERemoteService* s = client->getService(LINK_SERVICE);
        NimBLERemoteCharacteristic* v = s ? s->getCharacteristic(LINK_VALUE) : nullptr;
        ok = v && v->subscribe(true, [this](NimBLERemoteCharacteristic*, uint8_t* d, size_t n, bool) { received(d, n); });
        if (ok) view_ = PAIR_DONE;
        while (ok && client->isConnected() && !forget_) delay(50);
      } else if (!bonded) { code_ = 0; view_ = PAIR_WRONG; }
      if (client->isConnected()) client->disconnect();
      for (int i = 0; i < 40 && client->isConnected(); i++) delay(50);
    }
  }
  static bool secure(const NimBLEConnInfo& c) { return c.isEncrypted() && c.isAuthenticated() && c.isBonded() && c.getSecKeySize() == 16; }
};

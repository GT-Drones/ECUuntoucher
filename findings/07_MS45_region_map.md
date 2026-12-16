# MS45.0 flash region map  (derived from full + partial reads)

Source reads (part 0044560, WB30480):
  Flash.bin   1,048,576 B (0x100000)  full flash
  _partial    118,784 B  (0x1D000)    cal/tune partial (Z4 M54B30 Manual)
  partial#2   118,784 B               cal/tune partial (X3 M54B30 Automatic)
  MPC.bin     458,752 B  (0x70000)    program image (did NOT map cleanly - format/alignment differs; not used)

## Confirmed
CALIBRATION / TUNE region base = 0x040000.
  - Z4 partial maps to full flash 0x040000..0x05519C : 86428/86428 bytes IDENTICAL.
  - X3 partial (different car) also anchors at base 0x040000.
  => cal/tune region is 0x040000..0x060000 (128K sector); data fills
     0x040000..0x05519C, erased to 0x060000. Model-independent.

## Derived map (1 MB)
  0x000000..0x040000   program/code + BOOT (boot = protected start sector)
  0x040000..0x060000   CALIBRATION / TUNE   <-- CONFIRMED
  0x060000..0x0D38D4   program / maps (dense)
  0x0D38D4..0x0F8000   erased / unused
  0x0F8000..0x100000   tail (data + erased)

Erase-gap sector boundaries seen in full flash (0xFF runs):
  0x016934, 0x01FBB1, 0x037F94, 0x0387EC->0x040000, 0x05519C->0x060000,
  0x0D38D4->0x0F8000, 0x0FA6E0->0x0FFF40   (0x20000-aligned programming blocks)

## Driver status
  cal/tune write (0x040000..0x060000): address map CONFIRMED + KWP2000 job
    shape confirmed. Still requires checksum/signature correction on the image
    and a read-back verify before trusting. Can move toward verified for THIS
    region only.
  full-flash / boot: NOT armed. Boot-sector boundary inside 0x000000..0x040000
    not pinned; bootloader needs bootmode (ground boot pin), not KWP2000.

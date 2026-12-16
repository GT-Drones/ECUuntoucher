# MS45.0 DME — reverse-engineering findings

ECU: BMW MS45.0 (Siemens/Continental), M54 engine (E46/E83/Z4), part 0044560 / WB30480.
Source files: full flash (1 MB), MPC program image (448 KB), cal partials (116 KB).

===========================================================================
## 1. Architecture  (CORRECTED)

MS45.0 is a **PowerPC** ECU (MPC5xx-class), big-endian. NOT C167 (earlier
assumption was wrong). Evidence:
  - Full flash starts 4B F0 00 02 (PPC branch); MPC image starts with a PPC
    exception-vector table (48.. branches + 60000000 nops).
  - On-chip interrupt controller (SIU) registers at 0x2FC010 / 0x2FC014.
  - Interrupt dispatcher at 0x102F4 uses LZCOUNT for priority + rfi.

===========================================================================
## 2. Flash region map (1 MB)  — see 07_MS45_region_map.md

  0x000000..0x040000  program/code + BOOT (boot = protected start)
  0x040000..0x060000  CALIBRATION / TUNE   <-- CONFIRMED (two partials map
                        byte-exact here; data 0x040000..0x05519C)
  0x060000..0x0D38D4  program / maps
  0x0D38D4..0x0F8000  erased/unused
  0x0F8000..0x100000  tail

Cal/tune base 0x040000 is model-independent (Z4 Manual + X3 Auto both match).

===========================================================================
## 3. The table-read engine  (KEY FINDING)

Every map in this ECU is read by two routines working together:

### axis_lookup_frac  @ 0x0CCC8   (called 151x - the most-used function)
  1-D axis breakpoint search + linear interpolation fraction.
  IN : param_1 = axis/breakpoint table  [0]=count N, [1..N]=breakpoints (ASC)
       param_2 = input value (RPM / load / temp ...)
  OUT: RAM[r13-0x2BEA] = cell index ; RAM[r13-0x2BF0] = 16-bit frac (0..FFFF)
  Clamps at both ends (frac=0). frac = (in-bp_lo)*0x10000/(bp_hi-bp_lo).

### map_interp2d  @ 0x0D1C0   (called 107x)
  2-D bilinear interpolation of a row-major byte map.
  IN : param_1 = map base address (in cal region)
       RAM[r13-0x2BEA]=X idx, [r13-0x2BF0]=X frac   (row axis)
       RAM[r13-0x2BEB]=Y idx, [r13-0x2BEE]=Y frac   (column axis)
       RAM[r13-0x2BEC]=row stride (= columns per row)
  cell = base + X_idx*stride + Y_idx
  3 paths: exact / 1-D / full bilinear.
  fixed-point interp: lo + (delta*frac>>16) + round_bit ; handles -ve deltas.
  OUT: interpolated byte (& 0xFF).

### add_sat16  @ 0x0C6E4   (called 129x)
  Saturating unsigned 16-bit add: min(a+b, 0xFFFF). Fixed-point glue.

=> To extract a real map: find callers of map_interp2d (0x0D1C0). Each caller
   sets up the axes via two axis_lookup_frac calls and passes param_1 = the
   map's cal address. From a caller you get: map base + dimensions (stride &
   axis counts) + which inputs feed the axes (= what the map is).

===========================================================================
## 4. Other identified functions

  0x6DE1C  OBD monitor / fault debounce state machine. r13-offsets = live RAM
           state; r2-offsets = CALIBRATION thresholds (tunable debounce/trip
           limits: r2-0x6856, -0x6864, -0x6869, -0x68c0..c2, -0x213c, -0x35d3/4).
           State var at r13-0x4080 (values 0..9). NOT fuel/ign math.
  0x102F4  external-interrupt dispatcher (SIU IC @ 0x2FC010/14; ISR vector
           table at PTR_FUN_0000B14C -> timer/ADC/crank handlers = real-time
           fuel & ignition scheduling).
  hot cluster 0x0B000..0x0D000 = integer helpers (lookup/interp/sat math).

Register convention: r13 = RAM/variable base (small-data), r2 = calibration/
constant base. r2 & r13 are established in startup code (near true reset,
in the 0xFFF7xxxx region - outside this 448 KB image).

===========================================================================
## 5. Files
  MPC_ms45_ppc.asm       full big-endian PowerPC disassembly (~105,700 insns)
  MPC_ms45_funcmap.txt   955 functions, call graph, hot + FP-heavy routines
  07_MS45_region_map.md  flash region map detail

===========================================================================
## 6. Next step (not yet done)
  Pull one caller of map_interp2d (0x0D1C0) that calls axis_lookup_frac twice
  -> yields a fully defined map (base addr, size, axes, inputs) ready for
  TunerPro/WinOLS. Load the .bin in Ghidra (PowerPC:BE:32, base 0x0) for xrefs.

## Honest limits
  - The MPC image is a DIFFERENT software level than the full read (no byte
    match) -> good for structure, not for addresses in YOUR dump.
  - Cal->flash address needs r2's runtime value (from startup code).
  - Flash driver: cal/tune region shape+address confirmed; full/boot not
    armed (boot needs bootmode). verified stays conservative.

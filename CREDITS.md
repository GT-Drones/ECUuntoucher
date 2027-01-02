# Credits

The outside projects and people behind parts of this toolbox, and the licence of each where one is recorded.

## Licence notices that must stay

These licences require their notice to travel with the files. The full texts are in `xdf/`, and inside the definition files themselves. Keep both if you copy or republish the definitions.

| Files in `xdf/` | Source | Licence |
|---|---|---|
| `MS41.*` | [ms4x-net/ms41](https://github.com/ms4x-net/ms41) v1.0, MS4X Dev Team. Modified | [GPL-3.0](xdf/LICENSE-GPL-3.0.txt) |
| `MS42_0110C6_*` | [ms4x-net/ms42](https://github.com/ms4x-net/ms42) v1.3, MS4X Dev Team. Modified | [GPL-3.0](xdf/LICENSE-GPL-3.0.txt) |
| `MS43_43*` | [ms4x-net/ms43](https://github.com/ms4x-net/ms43) v1.16, MS4x Dev Team. Modified | [GPL-3.0](xdf/LICENSE-GPL-3.0.txt) |
| `MS43X001_64kb` | [ms4x-net/MS43X-Custom-Firmware](https://github.com/ms4x-net/MS43X-Custom-Firmware), MS4x Dev Team. Modified | [GPL-3.0](xdf/LICENSE-GPL-3.0.txt) |
| `BMS46_*`, `BMS43_BE00`, and `tools/bms46_maps.json` | [Bartek0x00/BMS46-Wiki](https://github.com/Bartek0x00/BMS46-Wiki), © 2025 Bartek0x00, and [emdzej/bms46-wiki](https://github.com/emdzej/bms46-wiki), © 2026 emdzej | [MIT](xdf/LICENSE-BMS46.txt) |
| `MSS52_1601_kmalinich`, and part of the names in `MSS52_0201` | [kmalinich/MSS52-XDF](https://github.com/kmalinich/MSS52-XDF), © 2019 Ken Malinich | MIT, text inside `MSS52_1601_kmalinich` |

## Used here, no licence recorded

This project has no note of a licence for these. That isn't permission: check with the source before you republish them.

| Used for | Source |
|---|---|
| M5.2 map names and scalings | [ba114/M5.2](https://github.com/ba114/M5.2) and contributors |
| MSS54 `hwNNNN` definitions | OpenSource MSS54 Project |
| MSS54 definitions for E30 swaps | Justin Ooms |
| Older Motronic definitions, included as supplied | Raul the Aryan, Evilm3666 and others; some name no author |
| MSS50 addresses and scales | [Rustle333/MSS50](https://github.com/Rustle333/MSS50), compared with a definition by Raul |
| MS45 addresses, sizes and scalings (titles are our own) | [pazi88/Siemens_ms45_RR-definitions](https://github.com/pazi88/Siemens_ms45_RR-definitions) |
| MS41 addresses for `0942`, `0960` and `0912` | [Diolum/Siemens-MS41-definitive-definitions](https://github.com/Diolum/Siemens-MS41-definitive-definitions) v1.6 |
| MS43 EWS-delete bytes | [ayyo42069/MS43EWSPATCHER](https://github.com/ayyo42069/MS43EWSPATCHER) |
| MS42 EWS-delete bytes | [ayyo42069/MS42EWSPATCHER](https://github.com/ayyo42069/MS42EWSPATCHER) |

## Facts and cross-checks

| Topic | Source |
|---|---|
| MS43 flash commands, unlock, address map and faster baud | `grantUser/ms4x-flasher` (a decompile of the MS4x Flasher), and `emdzej/ms42-wiki` with the nfsx DS2 notes |
| MS42 memory layout, battery voltage byte | ms4x.net (MS42 page and Logger.S); the Arduino DS2 library for comparison |
| MS41 checksums | [gbeaty/ms41-checksum](https://github.com/gbeaty/ms41-checksum), [kimfreding/Siemens_MS41_Checksum](https://github.com/kimfreding/Siemens_MS41_Checksum), [CAATZ/MS41-BSL-Unbricker](https://github.com/CAATZ/MS41-BSL-Unbricker), Diolum (above) |
| MS41 live data | [jjshoots/e36cli](https://github.com/jjshoots/e36cli), which collects work from the RomRaider forum |
| MS41 programming pin | [OpenMS41](https://sites.google.com/site/openms41/read-write-ms41/enable-write) |
| MS45 checksums | `terraphantm/MS45-Flasher`, `dader34/ms45-emu`, `temoprime-dev/torquex`, ms4x.net |
| MSS5x checksums and layout | [emdzej/mss5x-wiki](https://github.com/emdzej/mss5x-wiki) (MIT), [saildot4k/MSS54-XDFs](https://github.com/saildot4k/MSS54-XDFs) with `checksum.pl` by p0lar |
| M1.7 | [marvin6197/motronic-m17-m42](https://github.com/marvin6197/motronic-m17-m42) (documents CC BY 4.0, tools MIT), [theodorechapman/grokathon](https://github.com/theodorechapman/grokathon) |
| M3.1 and M3.3.1 | [matiss/motronic-checksum](https://github.com/matiss/motronic-checksum) (MIT), [NomecOne/BMW-DME-M3.3.1](https://github.com/NomecOne/BMW-DME-M3.3.1) (its AGPL-3.0 definition is not copied), [rustle333/m3.3.1](https://github.com/rustle333/m3.3.1), the community [M3.3.1 sheet](https://docs.google.com/spreadsheets/d/1VseRUjv0rCux27Zhj9VFZbR-7iODh_PXcO4c1uwBE7c) with tests by olafu and others |
| M5.2 programming voltage and pins | [BimmerTuningTools](https://www.bimmertuningtools.com/pinouts/m5-2/), BMW's [1998 Z3 wiring manual](https://www.porterbility.co.uk/Files/PDF/e36z3_98.pdf) |
| EWS delete background | RomRaider forum, [sprytnyk/mscoder](https://github.com/sprytnyk/mscoder), saildot4k (above) |

## Reads used for testing

Not copied into this project unless `dumps/` lists them: [kaivyy/apexecuvault](https://github.com/kaivyy/apexecuvault), [ms4x-net/alpina](https://github.com/ms4x-net/alpina), [OpenMS41/pyms41](https://github.com/OpenMS41/pyms41), [davidkerny/E30_MS41](https://github.com/davidkerny/E30_MS41), [YulCmr/MSS54_HP_CSL_Clone_info_gathering](https://github.com/YulCmr/MSS54_HP_CSL_Clone_info_gathering), [MttS00/Bosch-Motronic-M1.7.2-Suite](https://github.com/MttS00/Bosch-Motronic-M1.7.2-Suite), `ady-zaporojanu/BMS46-Q28G-Research`, `aybGhzz/BMW_ECUs`, `shariarpapon/ms45.1-tuning`, `rkneeshaw/MS45.1-ESS-TS2`. The 16 stock MS42 files in `dumps/` are the ones in ms4x-net/ms42.

## Optional helper

`ecutool.py fault-text` needs `decoderPrg.py` from the BimmerDaten project (GPL-3.0). It is not included here. Put it next to `ecutool.py`.

## More detail

Each file in `findings/` says what was taken from where, and what was checked here.

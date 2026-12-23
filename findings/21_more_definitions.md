# More map definitions: MS42, MS43, MS45, MS41 and MSS52

## The test
MS42, MS43 and MS45 store the number of points directly in front of every axis, in the same width as
the axis values (low byte first on MS42 and MS43, high byte first on MS45). A definition whose axis
addresses are right finds the right number in front of every axis. The page runs this test when one
of these definitions is loaded. Constants have no such number, so it does not prove them.

## MS42 and MS43
Source: ms4x-net/ms42 v1.3 and ms4x-net/ms43 v1.16, GPL-3.0. Built by `tools/build_ms4x_xdf.py`.

| Software | Axes that match | Real files |
|---|---|---|
| MS42 0110C6 | 404 of 404 | 17 |
| MS43 430037 | 554 of 554 after the correction below | 2 |
| MS43 430055 | 577 of 577 | 1 |
| MS43 430056 | 579 of 579 | 3 |
| MS43 430069 | 604 of 604 | 18 |
| MS43 430064, 430066 | not checked | none available |

A definition for the wrong version scores far lower: about 10% in most pairs, 65% between 430055 and
430056, and 12 of 404 for 0110C6 on a 0110AD file.

In 430037 two axes sat one byte too low in the source: `ldp_ftl__t_rough_leak_test` is at 0x477E
(was 0x477D) and `ldp_vs__amp_raw_cor` at 0x4206 (was 0x4205). Both real files show it.

These replace the older MS43 definitions, which were of unknown origin.

## MS45
Source of the facts: pazi88/Siemens_ms45_RR-definitions, which has a RomRaider list for several
families and two A2L-derived XDFs. The project states no licence, so its files are not copied here.
`tools/ms45_maps.json` holds only addresses, sizes, scalings and Siemens labels, under our own titles.

| Family | Distinct reads | Items |
|---|---|---|
| 4570LO00S | 33 | 82 |
| 4570LN00S | 7 | 80 |
| 4560BO00S | 39 | 82 |
| 4560BN00S | 5 | 71 |

For every item: the point count in front of each axis matches and the axis rises in every read, and
the values decode to a sensible range. For 4570LO00S and 4560BO00S the two sources give the same
table address. Corrected against the source list for 4560BN00S: the gear axis is at 0x5251 (not
0x526F) and the cranking fuel table at 0x6BE4 (not 0x6BE5). Its injector dead time table is left out,
because the pressure axis could not be placed.

**Correction.** The first 4570LO00S definition here called 0x5F44 and 0x5F46 the vehicle speed
limiter. The A2L names them `c_vs_sp_cru_max_k` and `_m`, the highest cruise control set speeds. The
speed limiter is `c_vs_max`, one byte at 0x1944. The "RPM limiter map" at 0x60D4 was six separate
limiters over gear, now listed one by one.

The families 4560BL00S, 4560BL30S, 4560BM00S, 4570LL00S, 4570LL30S and 4570LM00S have no definition.

Saving an edited map now corrects the MS45 CRC-32 and MO3 sum. Before, the page refused every such save.

## MS41 0643, 0659 and 0985
Built like the others (`findings/12_MS41_maps.md`), with the layouts taken from the addresses in
Diolum/Siemens-MS41-definitive-definitions. The same method gives exactly the layouts already checked
on real files for 0942, 0960 and 0912. No real file of these three was available. In 0659, 46
addresses have no counterpart or a different shape and are left out. The page's axis-pointer test
shows on your own file whether the tables line up.

## MSS52 1601
Source: kmalinich/MSS52-XDF, MIT, made for 1601 D409 and D444. Built by `tools/build_mss52_xdf.py`. No real 1601 file was available. The
main fuel and ignition maps sit at the same addresses as in the `hw1301` definition, which has another
author. Eight of its 319 items have scalings the page can't show.

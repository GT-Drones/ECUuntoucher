# Cases for the OBD unit and the 5 inch screen

Seven printed parts. Nothing here has been printed or fitted yet, so print the OBD case first as a cheap fit test
and measure the marked sizes on your
real boards. `source/` holds the part files of the 3D design.

![Cases](cases.png)

**Changed on 1 January 2027:** the first OBD case was drawn with its board mirrored, which put the USB opening, the light hole and the hooks on the wrong side. Don't use `obd_case_*.stl` or `print_ASA_other_parts.3mf` from before that date. The screen pod parts did not change.

![Screen pod, pulled apart](exploded_pod.png)

![OBD unit, pulled apart](exploded_obd.png)

## Print

| File | Plastic | Walls, infill | Grams |
|---|---|---|---|
| `obd_case_bottom.stl`, `obd_case_lid.stl` | ASA | 4, 40% | 20 |
| `screen_bezel.stl`, `screen_rear_shell.stl` | ASA | 4, 30% | 102 |
| `screen_sun_hood.stl` | ASA | 3, 30% | 26 |
| `screen_tilt_arm.stl` | Polycarbonate (PC) | 6, 50% | 27 |
| `screen_dash_foot.stl` | Polycarbonate (PC) | 6, 40% | 74 |

The two `.3mf` files hold the same parts laid out with these settings. No part needs supports the way it is laid out.
Do not use PLA: a dash in the sun gets hotter than PLA can take.

## Screws

| Where | What |
|---|---|
| Screen board to bezel | 4 x M3 x 8 mm self-tapping |
| 12 V board to rear shell | 4 x M3 x 6 mm self-tapping |
| Rear shell to bezel, from behind | 4 x M3 x 12 mm self-tapping |
| Hood, one each side | 2 x M3 x 8 mm self-tapping |
| Tilt arm to rear shell | 4 x M4 x 12 mm bolts and plain nuts (nuts sit inside the shell) |
| Tilt pivot | 1 x M5 x 50 mm bolt, 2 washers, 1 locking nut |
| Foot to the car | 4 x M4 countersunk screws, or automotive double-sided foam tape over the whole base |
| OBD case, from below | 2 x M2 x 16 mm self-tapping |

Also a strip of 0.5 mm foam tape between the screen glass and the bezel.

## Put it together

1. OBD unit: lay the board and plug in the bottom half, with the plug's groove on the front wall. Hook the lid in at
   the rear, fold it down onto the groove, then fit the two screws. The groove takes the pull, not the solder joints.
2. Screen: screw the board into the bezel, glass forward. Fit the four M4 nuts and the 12 V board in the rear shell.
   Bring the car cable in through the round hole and tie it to the board. Plug in the screen, then close the shell.
3. Bolt the tilt arm on, clamp it in the foot with the M5 bolt, set the angle and tighten.
4. To mount it flat on a panel instead, leave out the arm and foot and use the same four holes, 56 x 26 mm apart.

Keep it clear of airbags (the passenger airbag usually opens through the dash top) and out of your view of the road.

## Measure these first

- **Screen glass height above its board**: drawn as 5 mm. The maker's drawing does not give it (`glass_h` in `bezel`).
- **Middle of the little screen's lit area**: drawn 23 mm from the board edge at its pin end, which is `view_y` = 21 mm in `obd_lid`.
- **OBD plug**: drawn from the maker's drawing. A plug from another maker may have a different groove.

## What was checked

- No parts overlap in the 3D model, through the whole tilt range of 5 degrees down to 25 degrees up.
- Estimated strength, foot and arm in PC: a 60 N (6 kg) sideways knock on the pod, factors 4.6 and 4.2 (aim 2).
  Its own weight for 500 hours at 80 C, about 28 for each (aim 2), but that heat figure is extrapolated.
- The foot in ASA did not pass the hot check (factor about 0.9), which is why the foot and arm are PC.
- Not checked: a real print, vibration, a crash, the tape, the screws, or the heat of the electronics inside.
  Have someone qualified check the mount before it goes in a car.

"""Build the three Bosch M5.2 (BMW M44) map definitions in xdf/ from the dumps in dumps/.

Table names, scalings and scalar addresses come from the RomRaider definitions by ba114 and
contributors (github.com/ba114/M5.2). The names in TRACED come from following each map through the
ECU's program instead. Map addresses, sizes and axes are read from the ECU's own map directory.
How both work: findings/11_M52_maps.md

    python tools/build_m52_xdf.py
"""
import gzip
import os
import zlib
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SIZE = 0x4000                       # the 16 KB calibration; ECU address = offset + 0x8000

# axis source byte (the ECU's RAM address of the input) -> name, unit, equation, decimals
RPM, LOAD = ("Engine speed", "rpm", "x*40", 0), ("Load", "ms", "x*0.05", 2)
ECT, IAT = ("Coolant temperature", "°C", "x*0.75-48", 0), ("Intake air temperature", "°C", "x*0.75-48", 0)
AXES = {0x6C: RPM, 0x71: LOAD, 0x73: ECT, 0x6F: IAT,
        0x74: ("Battery voltage", "V", "x*0.094309", 1), 0x68: ("Throttle position", "%", "x*0.390625", 1),
        0x6B: ("Air flow", "kg/h", "x*4", 0), 0x6D: ("Idle speed error", "rpm", "x*10", 0),
        0x6E: ("Engine speed drop rate", "raw", "x", 0), 0xAD: ("Idle speed target", "rpm", "x*10", 0),
        0xD4: ("Mixture factor", "128 = neutral", "x", 0), 0xD8: ("Manifold pressure ratio", "ratio", "x*0.00390625", 2),
        0xDA: ("Ignition efficiency", "%", "x*0.390625", 0)}
SENSOR_V = ("Sensor voltage", "V", "x*0.019608", 2)
THROTTLE = ("Throttle position", "%", "x*0.390625", 1)
AIRFLOW = ("Air flow", "kg/h", "x*0.5", 0)
# inputs the program puts in the scratch byte 0xE0 just before it reads a map
SPEED = ("Vehicle speed", "km/h", "x*1.25", 0)
FINE_RPM = ("Engine speed", "rpm", "x*10", 0)
CALC_LOAD = ("Calculated load", "ms", "x*0.05", 2)
FROM_OPTIMAL = ("Ignition retard from optimal", "°", "x*0.75", 1)
EFFICIENCY = ("Ignition efficiency", "%", "x*0.390625", 0)

DEG = ("°BTDC", "x*0.75-45", 2)
FUEL = ("factor", "x*0.0078125", 3)
IDLE = ("rpm", "x*10", 0)
TEMP = ("°C", "x*0.75-48", 2)
RETARD = ("° retard", "x*0.75", 2)
PCT = ("%", "x*0.390625", 2)

IGN, FUELC, IDLEC, KNOCK = "Ignition Timing", "Fuel", "Idle Speed Target", "Knock"
KFWK = "Total correction = this table multiplied by the matching ECT/IAT Compensation table."
# name -> (category, (unit, equation, decimals), description, axis overrides {position: axis})
MAPS = {
    "ECT Sensor Scaling": ("Sensors Scaling", TEMP, "Coolant temperature sensor curve.", {0: SENSOR_V}),
    "IAT Sensor Scaling": ("Sensors Scaling", TEMP, "Intake air temperature sensor curve.", {0: SENSOR_V}),
    "Fuel Scalar - Idle": (FUELC, FUEL, "Idle fuel multiplier. Higher is richer.", {}),
    "Fuel Scalar - Part Throttle - 1": (FUELC, FUEL, "Part load fuel multiplier, cold engine. Higher is richer. The ECU blends from this map to number 2 as the coolant warms, using Fuel Scalar - Part Throttle - Warm Blend.", {}),
    "Fuel Scalar - Part Throttle - 2": (FUELC, FUEL, "Part load fuel multiplier, warm engine. Higher is richer. This is the one in use once Fuel Scalar - Part Throttle - Warm Blend reaches 100%.", {}),
    "Injector Dead Time": (FUELC, ("ms", "x*0.012", 3), "Injector opening delay by battery voltage.", {}),
    "Fuel Restore - RPM": ("Deceleration", ("rpm", "x*40", 0), "Below this engine speed the injectors come back on during overrun fuel cut.", {}),
    "Ignition Timing - Full Load": (IGN, DEG, "Ignition map at full load.", {}),
    "Ignition Timing - Part Load - Variant 1": (IGN, DEG, "Part load ignition map. On EU versions this is the cold engine map, and the ECU blends to Variant 2 as the coolant warms. The USA version has only this one.", {}),
    "Ignition Timing - Part Load - Variant 2": (IGN, DEG, "Part load ignition map for a warm engine, fully in use once Ignition Timing - Part Load - Warm Blend reaches 100%.", {}),
    "Ignition Timing - Part Load - Knock Limited - Variant 1": (IGN, DEG, "Part load ignition map used when knock limited. Cold engine on EU versions, blended like the normal maps.", {}),
    "Ignition Timing - Part Load - Knock Limited - Variant 2": (IGN, DEG, "Part load ignition map used when knock limited, warm engine.", {}),
    "Ignition Timing - Base - ECT/IAT Compensation - Nominal": (IGN, ("° crank", "x*-0.75", 2), KFWK, {}),
    "Ignition Timing - Base - ECT/IAT Compensation - Multiplicative": (IGN, ("factor", "x*0.00390625", 2), KFWK, {}),
    "Ignition Timing - Optimal": (IGN, DEG, "Best-torque ignition angle, used by the torque calculation.", {}),
    "Engine torque at optimal ignition angle": ("Torque", ("Nm", "x*2", 0), "Indicated engine torque.", {}),
    "Closed Loop - Maximum Load": ("Closed Loop", ("ms", "x*0.05", 2), "Short term fuel trim is off above this load.", {}),
    "Calculated TPS": ("Throttle", PCT, "Virtual throttle angle from the bypass correction.", {1: AIRFLOW}),
    "Calculated Load": ("Alpha-N", ("ms", "x*0.05", 2), "Load worked out from throttle and engine speed (Alpha-N).", {1: THROTTLE}),
    "Alpha-N IAT Compensation": ("Alpha-N", FUEL, "Multiplier on the Alpha-N load.", {}),
    "Idle Speed - AT in D/R": (IDLEC, IDLE, "Automatic in Drive or Reverse.", {}),
    "Idle Speed - AT in D/R (A/C on)": (IDLEC, IDLE, "Automatic in Drive or Reverse, A/C compressor on.", {}),
    "Idle Speed - MT or AT in P/N": (IDLEC, IDLE, "Manual, or automatic in Park or Neutral.", {}),
    "Idle Speed - Catalyst Heating": (IDLEC, IDLE, "While catalyst heating is active.", {}),
    "Idle Speed - MT or AT in P/N (A/C on)": (IDLEC, IDLE, "Manual, or automatic in Park or Neutral, with the A/C on. The ECU uses the higher of this and the plain target.", {}),
    "Idle Speed - While Starting": (IDLEC, IDLE, "Target while the ECU is still in its starting mode.", {}),
    "Idle Speed - Start Air Threshold": (IDLEC, IDLE, "Not a target. While starting, below this engine speed the idle valve is held at its starting position.", {}),
    "Minimum Knock Retard": (KNOCK, RETARD, "Smallest retard applied when knock is detected.", {}),
    "Maximum Knock Retard": (KNOCK, RETARD, "Largest retard applied when knock is detected.", {}),
}
EU_MAPS = {1: "IAT Sensor Scaling", 2: "ECT Sensor Scaling", 38: "Fuel Scalar - Idle", 40: "Fuel Scalar - Part Throttle - 1",
           41: "Fuel Scalar - Part Throttle - 2", 60: "Fuel Restore - RPM", 77: "Ignition Timing - Full Load",
           91: "Ignition Timing - Part Load - Variant 1", 92: "Ignition Timing - Part Load - Variant 2",
           93: "Ignition Timing - Part Load - Knock Limited - Variant 1", 94: "Ignition Timing - Part Load - Knock Limited - Variant 2",
           95: "Ignition Timing - Base - ECT/IAT Compensation - Nominal", 96: "Ignition Timing - Base - ECT/IAT Compensation - Multiplicative",
           110: "Maximum Knock Retard", 111: "Minimum Knock Retard", 121: "Injector Dead Time", 153: "Closed Loop - Maximum Load",
           163: "Idle Speed - AT in D/R", 164: "Idle Speed - AT in D/R (A/C on)", 165: "Idle Speed - MT or AT in P/N",
           166: "Idle Speed - Catalyst Heating", 167: "Idle Speed - MT or AT in P/N (A/C on)", 168: "Idle Speed - While Starting",
           169: "Idle Speed - Start Air Threshold",
           181: "Calculated TPS", 182: "Calculated Load", 183: "Alpha-N IAT Compensation",
           202: "Engine torque at optimal ignition angle", 203: "Ignition Timing - Optimal"}
US_MAPS = {1: "IAT Sensor Scaling", 2: "ECT Sensor Scaling", 34: "Fuel Scalar - Idle", 35: "Fuel Scalar - Part Throttle - 1",
           36: "Fuel Scalar - Part Throttle - 2", 47: "Fuel Restore - RPM", 74: "Ignition Timing - Part Load - Variant 1",
           75: "Ignition Timing - Part Load - Knock Limited - Variant 1", 76: "Ignition Timing - Base - ECT/IAT Compensation - Nominal",
           77: "Ignition Timing - Base - ECT/IAT Compensation - Multiplicative", 91: "Maximum Knock Retard", 92: "Minimum Knock Retard",
           102: "Injector Dead Time", 133: "Closed Loop - Maximum Load", 145: "Idle Speed - AT in D/R",
           146: "Idle Speed - AT in D/R (A/C on)", 147: "Idle Speed - MT or AT in P/N", 148: "Idle Speed - MT or AT in P/N (A/C on)",
           149: "Idle Speed - Start Air Threshold", 161: "Calculated TPS", 162: "Calculated Load", 163: "Alpha-N IAT Compensation",
           178: "Engine torque at optimal ignition angle", 179: "Ignition Timing - Optimal"}
# Maps named by following them through the ECU's program, not by any published definition.
# (EU entry, USA entry, title, category, scale, description, axis overrides). A description starting with "?" is a
# weaker match, and gets the LIKELY wording.
LIKELY = "Likely, not certain. "
RAW, RAWF = ("raw", "x", 0), ("raw factor", "x", 0)
RPM40, LOADS = ("rpm", "x*40", 0), ("ms", "x*0.05", 2)
ADDED = ("° added", "x*0.75-45", 2)
STARTC, WARM, TRANS, OVERRUN, IDLEV, KATT = "Starting", "Warm-up Enrichment", "Transient Fuel", "Deceleration", "Idle Valve", "Catalyst Temperature Model"
CLOSED, PURGE, INJT, TORQUE, ALPHA, MISF, O2 = "Closed Loop", "Tank Venting", "Injection Timing", "Torque", "Alpha-N", "Misfire Detection", "O2 Sensors"
TRACED = [
    (27, 24, "Start - Restart Speed", STARTC, RPM40, "Below this engine speed the ECU goes back to its starting mode.", {}),
    (28, 25, "Start - End Speed", STARTC, RPM40, "Above this engine speed the start is over and normal fuelling takes over.", {}),
    (29, 26, "Start - Falling Back Speed", STARTC, RPM40, "?Second, lower speed limit checked while starting.", {}),
    (25, 23, "Start Injection - Base Quantity", STARTC, RAWF, "Base cranking fuel by coolant temperature. Higher is richer.", {}),
    (26, None, "Start Injection - IAT Addition", STARTC, RAWF, "Added to the base quantity.", {}),
    (30, 27, "Start Injection - Factor Cold Start", STARTC, RAWF, "Multiplies the cranking fuel on a normal start.", {}),
    (33, None, "Start Injection - Factor Hot Start", STARTC, RAWF, "Used instead of the cold start factor when the engine is already hot.", {}),
    (34, 30, "Start Injection - Factor Repeated Start", STARTC, RAWF, "?Used on a hot start when the engine was started shortly before.", {}),
    (31, 28, "Start Injection - Factor by Ignition Count", STARTC, RAWF, "Lowers the cranking fuel the longer the engine cranks.", {0: ("Ignitions since cranking began", "count", "x", 0)}),
    (32, 29, "Start Injection - Factor by Engine Speed", STARTC, RAWF, "Lowers the cranking fuel as the engine picks up speed.", {}),
    (35, 31, "Start Injection - First Pulse", STARTC, RAWF, "?Factor for the first injection when the starter turns.", {}),
    (36, 32, "Start Injection - First Pulse, Repeated Start", STARTC, RAWF, "?As First Pulse, when the engine was started shortly before.", {}),
    (37, 33, "Start Injection - Speed and IAT Correction", STARTC, FUEL, "?Neutral in the stock file.", {}),
    (9, 10, "After-start Enrichment - Coolant", WARM, RAWF, "Extra fuel right after the start, fading out. Higher is richer.", {}),
    (8, 9, "After-start Enrichment - IAT Factor", WARM, RAWF, "Multiplies the coolant value under some start conditions.", {}),
    (10, None, "After-start Enrichment - Hot Start", WARM, RAWF, "Used instead when the engine was already hot at the start.", {}),
    (18, 16, "Warm-up Enrichment - Coolant", WARM, RAWF, "Extra fuel while cold, off idle. Multiplied by the speed and load factor.", {}),
    (17, 15, "Warm-up Enrichment - Speed and Load Factor", WARM, RAWF, "Multiplies the coolant value.", {}),
    (16, 14, "Warm-up Enrichment - Coolant, Set 2", WARM, RAWF, "Second set. What selects it is probably catalyst heating.", {}),
    (15, 13, "Warm-up Enrichment - Speed and Load Factor, Set 2", WARM, RAWF, "Second set. What selects it is probably catalyst heating.", {}),
    (20, 18, "Warm-up Enrichment - Coolant, Late", WARM, RAWF, "Takes over from the normal warm-up maps after the time in Warm-up Enrichment - Switch Time.", {}),
    (19, 17, "Warm-up Enrichment - Speed and Load Factor, Late", WARM, RAWF, "Multiplies the late coolant value.", {}),
    (21, 19, "Warm-up Enrichment - Third Factor, Late", WARM, RAWF, "Third factor in the late set. The second axis is not identified.", {}),
    (22, 20, "Warm-up Enrichment - Switch Time", WARM, RAW, "Running time after which the late warm-up maps take over. Time unit not known.", {}),
    (14, 12, "Warm-up Enrichment - Idle", WARM, RAWF, "Extra fuel while cold, at idle or on the overrun.", {}),
    (13, None, "Warm-up Enrichment - Idle Speed Factor, Above Target", WARM, RAWF, "?Multiplies the idle value by how far the idle speed is off.", {}),
    (12, None, "Warm-up Enrichment - Idle Speed Factor, Below Target", WARM, RAWF, "?Multiplies the idle value by how far the idle speed is off.", {}),
    (11, 11, "Warm-up Enrichment - Idle, Set 2", WARM, RAWF, "Second idle map. What selects it is probably catalyst heating.", {}),
    (39, None, "Fuel Scalar - Idle, Fallback", FUELC, FUEL, "Used at idle instead of Fuel Scalar - Idle when one of two faults is stored.", {0: FINE_RPM}),
    (42, 37, "Fuel Scalar - Part Throttle - Warm Blend", FUELC, PCT, "Share of the warm part throttle map. 0% is all cold map, 100% all warm map.", {}),
    (None, 38, "Fuel Scalar - Full Load", FUELC, FUEL, "Full load fuel multiplier, used instead of the part throttle maps. Higher is richer.", {}),
    (4, 6, "Late Ignition Enrichment - Threshold, Part Load", FUELC, RAW, "?Ignition later than this for long enough adds fuel, which protects the catalyst.", {}),
    (5, 7, "Late Ignition Enrichment - Threshold, Full Load", FUELC, RAW, "?As above, at full load.", {}),
    (174, 156, "Air Flow Correction by Air Flow and IAT", "Sensors Scaling", FUEL, "Multiplies the air flow meter signal.", {}),
    (173, None, "Air Flow Correction by Speed and Throttle", "Sensors Scaling", FUEL, "Multiplies the air flow meter signal. Neutral in the stock file.", {}),
    (175, 157, "Load Limit - Base", "Load", RAW, "Highest load the ECU will accept from the air flow meter. Multiplied by the coolant factor.", {}),
    (176, 158, "Load Limit - Coolant Factor", "Load", FUEL, "Multiplies the load limit.", {}),
    (177, 159, "Load Filter", "Load", RAW, "?How fast the load follows the air flow signal.", {}),
    (189, 168, "Transient Fuel - Acceleration", TRANS, RAWF, "Extra fuel when the load rises. Higher is richer.", {}),
    (190, 169, "Transient Fuel - Deceleration", TRANS, RAWF, "Fuel taken away when the load falls.", {}),
    (193, 170, "Transient Fuel - Acceleration 2, Speed Factor", TRANS, RAWF, "?Second acceleration term, multiplied by its coolant factor.", {}),
    (195, 172, "Transient Fuel - Acceleration 2, Coolant Factor", TRANS, RAWF, "?Second acceleration term.", {}),
    (194, 171, "Transient Fuel - Deceleration 2, Speed Factor", TRANS, RAWF, "?Second deceleration term, multiplied by its coolant factor.", {}),
    (196, 173, "Transient Fuel - Deceleration 2, Coolant Factor", TRANS, RAWF, "?Second deceleration term.", {}),
    (197, 174, "Transient Fuel - Initial Boost", TRANS, RAWF, "?Starting value of a factor on the acceleration terms, which then fades.", {}),
    (61, 48, "Fuel Restore - RPM - Drop Rate Addition", OVERRUN, RPM40, "Added to Fuel Restore - RPM, so the fuel comes back earlier when the speed drops quickly.", {}),
    (62, None, "Overrun Fuel Cut - Maximum Load", OVERRUN, LOADS, "Off idle, the fuel cut needs a load below this.", {}),
    (63, 49, "Overrun Fuel Cut - Catalyst Temperature Limit", OVERRUN, RAW, "No fuel cut above this value of the ECU's calculated catalyst temperature.", {}),
    (64, 50, "Overrun Fuel Cut - Delay", OVERRUN, RAW, "Wait before the fuel is cut. Time unit not known.", {}),
    (65, 51, "Overrun Fuel Cut - Delay, Set 2", OVERRUN, RAW, "As above, for a second condition that is not identified.", {}),
    (66, 52, "Overrun Fuel Cut - Ignition Step 1", OVERRUN, RETARD, "?Ignition retard around the fuel cut, to soften it.", {}),
    (67, 53, "Overrun Fuel Cut - Ignition Step 2", OVERRUN, RETARD, "?Ignition retard around the fuel coming back.", {}),
    (68, 54, "Overrun Fuel Cut - Ignition Step 1, Set 2", OVERRUN, RETARD, "?As step 1, for a second condition that is not identified.", {}),
    (69, 55, "Overrun Fuel Cut - Ignition Step 2, Set 2", OVERRUN, RETARD, "?As step 2, for a second condition that is not identified.", {}),
    (90, None, "Ignition Timing - Part Load - Warm Blend", IGN, PCT, "Share of the Variant 2 (warm) maps. 0% is all Variant 1, 100% all Variant 2.", {}),
    (70, 56, "Ignition Timing - IAT Correction", IGN, ADDED, "Added at full load, or at high load above a set engine speed.", {}),
    (71, 57, "Ignition Timing - Speed Correction", IGN, ADDED, "Added to every ignition angle.", {}),
    (72, 58, "Ignition Timing - Cranking - Speed", IGN, ADDED, "Cranking angle is the sum of the cranking tables.", {}),
    (73, 59, "Ignition Timing - Cranking - Coolant", IGN, ADDED, "Added while cranking.", {}),
    (74, None, "Ignition Timing - Cranking - IAT", IGN, ADDED, "Added while cranking.", {}),
    (75, 60, "Ignition Timing - Idle - MT or AT in P/N", IGN, DEG, "Ignition map at idle and on the overrun.", {}),
    (76, 61, "Ignition Timing - Idle - AT in D/R", IGN, DEG, "Ignition map at idle and on the overrun, automatic in Drive or Reverse.", {}),
    (79, 63, "Ignition Timing - Idle - Fallback", IGN, DEG, "Used at idle when one of two faults is stored.", {0: FINE_RPM}),
    (80, 64, "Ignition Timing - Idle - Special", IGN, DEG, "Used at idle under a condition that is not identified.", {0: FINE_RPM}),
    (78, 62, "Ignition Timing - Idle - Coolant Correction, MT or AT in P/N", IGN, ADDED, "Added at idle.", {}),
    (81, 65, "Ignition Timing - Idle - Coolant Correction, AT in D/R", IGN, ADDED, "Added at idle, automatic in Drive or Reverse.", {}),
    (84, 68, "Ignition Timing - Part Load - Coolant Correction", IGN, ADDED, "Added at part load below a set speed and load.", {}),
    (82, 66, "Catalyst Heating - Ignition, Idle, MT or AT in P/N", IGN, ADDED, "Ignition change after the start, fading out. 0 means not used.", {}),
    (83, 67, "Catalyst Heating - Ignition, Idle, AT in D/R", IGN, ADDED, "Ignition change after the start, fading out. 0 means not used.", {}),
    (85, 69, "Catalyst Heating - Ignition, Part Load", IGN, ADDED, "Ignition change after the start, fading out. Multiplied by its speed and load factor. The second axis is not identified.", {}),
    (87, 71, "Catalyst Heating - Ignition, Speed and Load Factor", IGN, ("factor", "x*0.00390625", 2), "Multiplies the part load value.", {}),
    (86, 70, "Catalyst Heating - Ignition, Part Load, Set 2", IGN, ADDED, "Second set, chosen by the same flag as the second warm-up set.", {}),
    (88, 72, "Catalyst Heating - Ignition, Speed and Load Factor, Set 2", IGN, ("factor", "x*0.00390625", 2), "Multiplies the set 2 value.", {}),
    (89, 73, "Catalyst Heating - Ignition Hold Time", IGN, RAW, "Time before the ignition change starts to fade. Time unit not known.", {}),
    (108, 89, "Knock Control - Minimum Load", KNOCK, LOADS, "Knock control works above this load.", {}),
    (109, 90, "Knock Retard - Recovery Delay", KNOCK, RAW, "Number of ignitions without knock before a cylinder gets timing back.", {}),
    (113, 94, "Knock Sensor - Signal Too High Limit", KNOCK, RAW, "?Knock sensor check: a signal above this is counted towards a fault.", {}),
    (114, 95, "Knock Sensor - Signal Too Low Limit", KNOCK, RAW, "?Knock sensor check: a signal below this is counted towards a fault.", {}),
    (116, 97, "Knock Adaptation - Lower Load Boundary", KNOCK, LOADS, "Splits the learned knock retard into load ranges.", {}),
    (117, 98, "Knock Adaptation - Upper Load Boundary", KNOCK, LOADS, "Splits the learned knock retard into load ranges.", {}),
    (124, 105, "Injection Timing - Idle", INJT, RAW, "?Angle at which injection happens, at idle.", {}),
    (125, 106, "Injection Timing - Full Load", INJT, RAW, "?Angle at which injection happens, at full load.", {}),
    (130, 108, "Injection Timing - Part Load", INJT, RAW, "?Angle at which injection happens, at part load. The one in use in the stock file.", {}),
    (129, None, "Injection Timing - Part Load, Second Map", INJT, RAW, "?Blended with the first map. Not used in the stock file.", {}),
    (128, None, "Injection Timing - Part Load, Blend", INJT, PCT, "?100% is all first map. The down axis is not identified.", {}),
    (122, 103, "Injection Timing - Coolant Correction", INJT, RAW, "?Added at part and full load. 128 is neutral.", {}),
    (147, 127, "Closed Loop - Speed and Load Map 1", CLOSED, RAW, "?Closed loop setting read together with map 2. Exact role not known.", {}),
    (148, 128, "Closed Loop - Speed and Load Map 2", CLOSED, RAW, "?Closed loop setting read together with map 1. Exact role not known.", {}),
    (150, 130, "Closed Loop - Load Window, Upper", CLOSED, LOADS, "?Upper end of a load window the lambda control checks. Above it the tank venting valve opens fully.", {}),
    (152, 132, "Closed Loop - Load Window, Lower", CLOSED, LOADS, "?Lower end of a load window the lambda control checks.", {}),
    (225, None, "Rear O2 Trim - Target", CLOSED, RAW, "?Rear O2 sensor value the ECU steers towards. Only matters with a rear sensor fitted.", {}),
    (227, None, "Rear O2 Trim - Step", CLOSED, RAW, "?How fast the rear sensor trim moves.", {}),
    (228, None, "Rear O2 Trim - Maximum Load", CLOSED, LOADS, "?The rear sensor trim works below this load.", {}),
    (229, None, "Rear O2 Trim - Minimum Load", CLOSED, LOADS, "?The rear sensor trim works above this load.", {}),
    (134, 114, "O2 Sensor Heater - Front", O2, RAW, "?Heater control by battery voltage.", {}),
    (135, 115, "O2 Sensor Heater - Rear", O2, RAW, "?Heater control by battery voltage. This one also waits for a warm catalyst.", {}),
    (142, 122, "Catalyst Temperature - Base", KATT, RAW, "Steady temperature by air flow. The corrections are added to it.", {}),
    (137, 117, "Catalyst Temperature - Mixture Correction", KATT, RAW, "Correction for a mixture away from neutral.", {}),
    (139, 119, "Catalyst Temperature - Ignition Correction", KATT, RAW, "Correction for late ignition.", {}),
    (143, 123, "Catalyst Temperature - Correction Factor", KATT, RAWF, "Multiplies the mixture and ignition corrections, by air flow.", {}),
    (144, 124, "Catalyst Temperature - Time Constant 1", KATT, RAW, "How fast the calculated temperature changes.", {}),
    (146, 126, "Catalyst Temperature - Time Constant 2", KATT, RAW, "How fast the calculated temperature changes.", {}),
    (136, 116, "Catalyst Temperature - Gas Share", KATT, RAWF, "?How much of the exhaust temperature reaches the catalyst, by air flow.", {}),
    (138, 118, "Catalyst Temperature - Road Speed Cooling", KATT, RAWF, "Cooling by road speed.", {0: SPEED}),
    (140, 120, "Catalyst Temperature - Reaction Heat, Mixture", KATT, RAW, "?Heat made inside the catalyst. The lower of this and the ignition one counts.", {}),
    (141, 121, "Catalyst Temperature - Reaction Heat, Ignition", KATT, RAW, "?Heat made inside the catalyst. The lower of this and the mixture one counts.", {}),
    (154, 134, "Manifold Pressure Ratio", PURGE, PCT, "?Estimated manifold pressure as a share of outside pressure, for the tank venting valve.", {1: CALC_LOAD}),
    (155, 135, "Purge Valve - Flow by Pressure Ratio", PURGE, RAW, "?Valve flow by pressure ratio: flat, then falling to nothing as the pressures become equal.", {}),
    (161, 143, "Purge Valve - Speed and Load Map", PURGE, RAW, "?Valve opening by speed and load.", {}),
    (162, 144, "Idle Speed - Target Ramp", IDLEC, RAW, "How fast the idle target moves to a new value.", {}),
    (170, 150, "Idle Valve - Starting Position", IDLEV, RAW, "Used below Idle Speed - Start Air Threshold.", {}),
    (172, 154, "Idle Valve - Battery Voltage Correction", IDLEV, RAW, "Opens the valve further when the voltage is low.", {}),
    (171, 151, "Idle Valve - Learning Load Limit", IDLEV, LOADS, "?Load limit checked by the idle control.", {}),
    (47, 40, "Idle Valve - Starting Air, Coolant", IDLEV, RAW, "Idle air while starting. Higher is more air.", {}),
    (48, None, "Idle Valve - Starting Air, Speed", IDLEV, RAW, "Added to the coolant value.", {}),
    (49, 41, "Idle Valve - Base Air", IDLEV, RAW, "Idle air by speed and coolant temperature. Higher is more air.", {}),
    (50, 42, "Idle Valve - Base Air During Fuel Cut", IDLEV, RAW, "Used instead while the overrun fuel cut is active.", {}),
    (51, None, "Idle Valve - Road Speed Correction, AT in D/R", IDLEV, RAW, "Subtracted from the base air.", {0: SPEED}),
    (52, None, "Idle Valve - A/C Addition", IDLEV, RAW, "?Air added in Drive or Reverse with the A/C on. Zero in the stock file.", {}),
    (53, None, "Idle Valve - Catalyst Heating Addition", IDLEV, RAW, "Air added while the catalyst heating idle is active. Zero in the stock file.", {}),
    (54, None, "Idle Valve - Retard Compensation", IDLEV, RAW, "Air added to make up for catalyst heating ignition retard. 128 is neutral.", {0: ("Ignition retard", "raw", "x", 0)}),
    (55, 43, "Idle Valve - Air Filter", IDLEV, RAW, "How fast the idle air follows its target.", {}),
    (56, 44, "Idle Valve - Air Filter After Start", IDLEV, RAW, "As above, right after the start.", {}),
    (57, 45, "Idle Valve - Drive Engaged Addition", IDLEV, RAW, "Air added with the automatic in Drive or Reverse.", {}),
    (58, 46, "Idle Valve - Drive Engaged Timer", IDLEV, RAW, "?Time linked to engaging Drive or Reverse.", {}),
    (59, None, "Idle Valve - Throttle Closing Air", IDLEV, RAW, "Air kept in when the throttle closes, fading out (dashpot).", {}),
    (212, 188, "Idle Valve - Air by Torque Demand", IDLEV, RAW, "?Replaces the normal idle air while torque control is active.", {1: ("Torque demand", "raw", "x", 0)}),
    (180, None, "Alpha-N - Full Throttle Threshold", ALPHA, PCT, "Above this throttle the ECU uses the load calculated from throttle and speed.", {}),
    (186, None, "Calculated TPS - Speed Factor", "Throttle", FUEL, "Multiplies Calculated TPS. Neutral in the stock file.", {}),
    (187, 166, "Alpha-N Learning - Maximum Throttle", ALPHA, PCT, "Calculated and measured load are compared below this throttle.", {}),
    (188, 167, "Alpha-N Learning - Minimum Throttle", ALPHA, PCT, "Calculated and measured load are compared above this throttle.", {}),
    (184, 164, "Alpha-N - Filter, Rising Load", ALPHA, RAW, "How fast the calculated load may rise.", {0: CALC_LOAD}),
    (185, 165, "Alpha-N - Filter, Falling Load", ALPHA, RAW, "How fast the calculated load may fall.", {0: CALC_LOAD}),
    (204, 180, "Ignition Efficiency", TORQUE, PCT, "Torque left when ignition is later than Ignition Timing - Optimal.", {0: FROM_OPTIMAL}),
    (210, 186, "Ignition Retard for Wanted Efficiency", TORQUE, RETARD, "The reverse of Ignition Efficiency: how much retard gives a wanted torque.", {0: EFFICIENCY}),
    (206, 182, "Torque Loss - Friction and Pumping", TORQUE, RAW, "?Torque lost inside the engine.", {}),
    (205, 181, "Torque Loss - Coolant Addition", TORQUE, RAW, "?Extra torque loss when cold.", {}),
    (207, 183, "Torque Loss - A/C Compressor", TORQUE, RAW, "?Torque taken by the compressor.", {}),
    (209, 185, "Torque Reduction - Ignition Limit 1", TORQUE, RAW, "?Latest ignition allowed when torque is cut. Angle scale not confirmed.", {}),
    (211, 187, "Torque Reduction - Ignition Limit 2", TORQUE, RAW, "?Second limit read together with limit 1. Angle scale not confirmed.", {}),
    (201, 177, "Intake Flap (DISA) - Switch Speed", "Intake", RPM40, "?Above this engine speed the ECU switches an output, only with a warm engine.", {}),
    (219, 193, "Misfire - Roughness Threshold 1", MISF, RAW, "?Engine roughness above this counts as a misfire.", {}),
    (220, 194, "Misfire - Roughness Threshold 2", MISF, RAW, "?Second roughness threshold.", {}),
    (221, 195, "Misfire - Coolant Addition", MISF, RAW, "?Added to roughness threshold 1.", {}),
    (217, 191, "Misfire - Threshold Limit", MISF, RAW, "?Highest value the roughness threshold can reach.", {}),
    (218, 192, "Misfire - Minimum Load", MISF, LOADS, "?Misfire detection is off below this load.", {}),
]
for eu, us, title, cat, scale, desc, over in TRACED:
    assert title not in MAPS and eu not in EU_MAPS and us not in US_MAPS, title
    MAPS[title] = (cat, scale, LIKELY + desc[1:] if desc[0] == "?" else desc, over)
    if eu:
        EU_MAPS[eu] = title
    if us:
        US_MAPS[us] = title
# Entries that share a separate axis entry instead of carrying their own: entry -> axis entry.
# "sep" is the one map whose two axes are the two entries before it.
EU_SHARED = {"axes": {97: 16, 105: 10, 115: 10}, "curves": {**{i: 97 for i in range(98, 105)}, **{i: 105 for i in range(106, 113)}, 116: 115, 117: 115},
             "plain": (113, 114), "sep": (131, 132, 133), "knock": 101}
US_SHARED = {"axes": {78: 16, 86: 10, 96: 10}, "curves": {**{i: 78 for i in range(79, 86)}, **{i: 86 for i in range(87, 94)}, 97: 96, 98: 96},
             "plain": (94, 95), "sep": (109, 110, 111), "knock": 82}

VERSIONS = [
    dict(hw="40", market="EURO", ecu="0261203667", dump="EU_m5.2_fullread.bin", directory=0xD32, maps=EU_MAPS, shared=EU_SHARED,
         config=0x5AD, ready=0x788, idle=0xACE, full=0xAD2, rpm=0x6D0, maf=0xADA, faults=(0x4C8, 76), fuel=0x900),
    dict(hw="34", market="EURO", ecu="0261203667", dump="EU_318ti_Compact_partial.bin", directory=0xD30, maps=EU_MAPS, shared=EU_SHARED,
         config=0x5AD, ready=0x786, idle=0xACC, full=0xAD0, rpm=0x6CE, maf=0xAD8, faults=(0x4C8, 76), fuel=0x8FE),
    dict(hw="23", market="USA", ecu="0261203668", dump="USA_z3_1.9L_fullread.bin", directory=0xC44, maps=US_MAPS, shared=US_SHARED,
         config=0x5DF, ready=0x7C6, idle=0x9E5, full=0x9E9, rpm=0x714, maf=0x9EE, faults=(0x4F2, 79), fuel=None),
]


def calibration(name):
    d = open(os.path.join(ROOT, "dumps", name), "rb").read()
    return d if len(d) == SIZE else d[0x8000:0x8000 + SIZE]


def directory(d, at):
    """Map start offsets. The directory's first word is its own address; the rest ascend."""
    word = lambda o: d[o] | d[o + 1] << 8
    assert word(at) == at + 0x8000, "map directory not found"
    out = [at]
    while 0x8000 + out[-1] < word(at + 2 * len(out)) < 0x8000 + SIZE:
        out.append(word(at + 2 * len(out)) - 0x8000)
    return out


def breakpoints(d, at, n):
    """Axis steps are stored as differences counted back from 256."""
    out, v = [], 256
    for i in range(n - 1, -1, -1):
        v -= d[at + i]
        out.insert(0, v)
    return out


def header(d, at):
    """(input, address of the steps, breakpoints) of the axis header at `at`."""
    n = d[at + 1]
    pts = breakpoints(d, at + 2, n)
    assert 2 <= n <= 32 and pts[0] >= 0 and all(b > a for a, b in zip(pts, pts[1:])), f"bad axis at 0x{at:X}"
    return d[at], at + 2, pts


def evaluate(eq, x):
    return eval(eq, {"__builtins__": {}}, {"x": x})


def fmt(v, dp):
    return f"{v:.{dp}f}"


def embedded(at, bits, rows=1, cols=1, stride=0):
    return (f'<EMBEDDEDDATA mmedtypeflags="0x2" mmedaddress="0x{at:X}" mmedelementsizebits="{bits}" '
            f'mmedrowcount="{rows}" mmedcolcount="{cols}"' + (f' mmedmajorstridebits="{stride}"' if stride else "") + "/>")


class Xdf:
    def __init__(self, v):
        self.v, self.cats, self.items, self.titles = v, {}, [], set()

    def begin(self, tag, title, desc, cat):
        assert title not in self.titles, title
        self.titles.add(title)
        c = self.cats.setdefault(cat, len(self.cats) + 1)
        uid = zlib.crc32(f"{self.v['hw']}/{title}".encode()) & 0xFFFFFF
        return (f'<{tag} uniqueid="0x{uid:X}"><title>{escape(title)}</title><description>{escape(desc)}</description>'
                f'<CATEGORYMEM index="0" category="{c}"/>')

    def const(self, title, desc, cat, at, bits, unit, eq, dp):
        self.items.append(self.begin("XDFCONSTANT", title, desc, cat) + f"<units>{escape(unit)}</units>" + embedded(at, bits)
                          + f'<decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFCONSTANT>')

    def table(self, title, desc, cat, at, rows, cols, unit, eq, dp, x="", y="", bits=8):
        self.items.append(self.begin("XDFTABLE", title, desc, cat) + x + y + '<XDFAXIS id="z">' + embedded(at, bits, rows, cols)
                          + f'<units>{escape(unit)}</units><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFAXIS></XDFTABLE>')

    def write(self):
        v = self.v
        head = (f'<XDFHEADER><flags>0x1</flags><fileversion>1.0</fileversion><deftitle>BMW M44 Bosch M5.2 hw {v["hw"]} ({v["market"]}, {v["ecu"]})</deftitle>'
                '<description>Names and scalings from the RomRaider definitions by ba114 and contributors (github.com/ba114/M5.2); map addresses and axes read from '
                "the ECU's own map directory. Bosch axes are stored as differences, which plain XDF cannot express: the page reads them live from BOSCHAXIS, and the "
                'labels hold the stock breakpoints for other editors.</description>'
                '<author>ba114 and contributors; this project</author><BASEOFFSET offset="0" subtract="0"/>'
                '<DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="1" float="0"/>'
                f'<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x{SIZE:X}" regionflags="0x0" name="Calibration" desc="16 KB at 0x8000 in a full read"/>'
                + "".join(f'<CATEGORY index="{i - 1}" name="{escape(n)}"/>' for n, i in self.cats.items()) + "</XDFHEADER>")
        out = os.path.join(ROOT, "xdf", f'M5.2_hw{v["hw"]}_{v["ecu"]}_{v["market"]}.xdf.gz')
        text = f'<?xml version="1.0" encoding="utf-8"?>\n<XDFFORMAT version="1.50">{head}{"".join(self.items)}</XDFFORMAT>'
        with open(out, "wb") as f:
            f.write(gzip.compress(text.encode("utf-8"), 9, mtime=0))
        return os.path.basename(out)


def labels(letter, unit, values):
    return (f'<XDFAXIS id="{letter}"><units>{escape(unit)}</units><indexcount>{len(values)}</indexcount>'
            + "".join(f'<LABEL index="{i}" value="{escape(str(s))}"/>' for i, s in enumerate(values)) + "</XDFAXIS>")


def bosch(letter, head, axis=None):
    src, at, pts = head
    name, unit, eq, dp = axis or AXES.get(src) or (f"Input 0x{src:02X}", "raw", "x", 0)
    vals = [fmt(evaluate(eq, p), dp) for p in pts]
    return (labels(letter, f"{name}, {unit}", vals)[:-len("</XDFAXIS>")]
            + f'<BOSCHAXIS address="0x{at:X}" input="0x{src:02X}" count="{len(pts)}"/><MATH equation="{eq}"/></XDFAXIS>')


def axis_name(head):
    return AXES.get(head[0], (f"input 0x{head[0]:02X}",))[0].lower()


def build(v):
    d, x = calibration(v["dump"]), Xdf(v)
    maps, sh = directory(d, v["directory"]), v["shared"]
    x.const("Configuration Byte", "Bit 2 (value 4): rear O2 sensor enabled. Bit 6 (value 64): automatic gearbox maps. The other bits are not identified.",
            "Configurations", v["config"], 8, "decimal", "x", 0)
    x.table("OBD2 Readiness Monitors", "One byte per readiness monitor. The meaning of the values is not confirmed.", "Configurations", v["ready"], 1, 6,
            "raw", "x", 0, labels("x", "Monitor", ["EGR", "O2 heater", "O2 sensor", "Secondary air", "Evaporative", "Catalyst"]))
    at, n = v["faults"]
    codes = (f'<XDFAXIS id="y">{embedded(at, 8, 1, n, 16)}<units>Fault code</units><indexcount>{n}</indexcount><MATH equation="x"/></XDFAXIS>')
    x.table("Fault Codes", "Fault number and a second byte for each fault slot.", "Fault codes", at, n, 2, "raw", "x", 0, labels("x", "Byte", ["Code", "Second byte"]))
    x.table("Fault Lamp Byte per Fault Code", "One byte per fault slot, listed by fault code. 0 is reported to switch the warning lamp off for that fault.",
            "Fault codes", at + 2 * n, n, 1, "raw", "x", 0, labels("x", "Byte", ["Value"]), codes)
    assert at + 3 * n == v["config"] - 1 + (v["hw"] == "23"), "fault tables do not end at the configuration byte"
    x.const("RPM limiter", "Rev limit.", "Limiters", v["rpm"], 16, "rpm", "x*0.25", 0)
    x.const("RPM limiter (VSS Error)", "Rev limit when there is no road speed signal.", "Limiters", v["rpm"] + 2, 16, "rpm", "x*0.25", 0)
    x.table("Idle Detection", "Throttle below this counts as idle.", "Throttle", v["idle"], 1, 4, *PCT, labels("x", "Engine speed, rpm", [800, 1120, 1440, 1760]))
    x.table("Full Load Detection", "Throttle above this counts as full load.", "Throttle", v["full"], 1, 4, *PCT, labels("x", "Engine speed, rpm", [800, 2080, 3360, 4640]))
    x.table("MAF Scaling", "Air flow meter curve, 256 points laid out 16 x 16.", "Sensors Scaling", v["maf"], 16, 16, "kg/h", "x*0.212", 2,
            labels("x", "Volts, added to the row", [fmt(i * 5 / 256, 2) for i in range(16)]), labels("y", "Volts", [fmt(i * 80 / 256, 2) for i in range(16)]), bits=16)

    if v["fuel"]:       # the EU program reads this one directly, so it is not in the map directory
        x.table("Fuel Scalar - Full Load", MAPS["Fuel Scalar - Full Load"][2], FUELC, v["fuel"], 1, 78, *FUEL,
                labels("x", "Engine speed, rpm", range(800, 800 + 78 * 80, 80)))

    named, other = 0, 0
    for i in range(1, len(maps)):
        start = maps[i]
        length = (maps[i + 1] if i + 1 < len(maps) else len(d)) - start
        if i in sh["axes"] or i in sh["sep"][:2]:
            assert length == 2 + d[start + 1]
            continue
        cols_head, rows_head = None, None
        if i in sh["curves"]:
            cols_head, at = header(d, maps[sh["curves"][i]]), start
            assert length == len(cols_head[2])
        elif i == sh["sep"][2]:
            rows_head, cols_head, at = header(d, maps[i - 2]), header(d, maps[i - 1]), start
            assert length == len(rows_head[2]) * len(cols_head[2])
        elif i in sh["plain"]:
            at = start
        else:
            cols_head = header(d, start)
            at = start + 2 + len(cols_head[2])
            if i + 1 == len(maps):
                assert at + len(cols_head[2]) <= len(d)
            elif at + len(cols_head[2]) != start + length:      # not one axis and its values, so a second axis follows
                rows_head, cols_head = cols_head, header(d, at)
                at = cols_head[1] + len(cols_head[2])
                assert at + len(rows_head[2]) * len(cols_head[2]) == start + length, f"map {i} does not fill its slot"
        k = i - sh["knock"]
        if 0 <= k < 4:
            if k == 0:
                x.table("Knock Detection Factor", "Knock threshold factor, one curve per cylinder. Cylinders are in stored order, which may be firing order.",
                        KNOCK, at, 4, len(cols_head[2]), "factor", "x*0.015625", 2, bosch("x", cols_head), labels("y", "Cylinder", [1, 2, 3, 4]))
                named += 1
            continue
        rows, cols = len(rows_head[2]) if rows_head else 1, len(cols_head[2]) if cols_head else length
        if i in v["maps"]:
            title = v["maps"][i]
            cat, scale, desc, over = MAPS[title]
            named += 1
        else:
            what = " x ".join(axis_name(h) for h in (rows_head, cols_head) if h) or "no axis"
            title, cat, scale, over = f"Map {i:03d}: {what} ({rows}x{cols})", "Unidentified maps", ("raw", "x", 0), {}
            desc = "Found through the ECU's map directory. What it controls is not known, so the values are raw bytes."
            other += 1
        last = 1 if rows_head else 0
        x.table(title, desc, cat, at, rows, cols, *scale, bosch("x", cols_head, over.get(last)) if cols_head else "",
                bosch("y", rows_head, over.get(0)) if rows_head else "")
    return x.write(), named, other, len(x.items)


if __name__ == "__main__":
    for version in VERSIONS:
        name, named, other, total = build(version)
        print(f"{name}: {total} items ({named} named maps, {other} unidentified maps)")

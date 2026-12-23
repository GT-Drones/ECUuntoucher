"""What each map of a Bosch Motronic M1.7 program does, by group and place in the program's own lists.

Used by build_m17_xdf.py. Read from the 8051 program of software 1267356346 (E30 175), 1267357982 (E36 277) and
1267358700 (E36 0261203660) and compared with the others; findings/14_M17.md says how. A None is a slot that is
empty or whose use isn't clear; its map stays under "Unidentified maps".
"""
import re

FUELC, IGNC, IDLEC, OVERC, LAMC, KNOCKC, SENSC, OUTC = (
    "Fuel", "Ignition Timing", "Idle Speed", "Overrun Fuel Cut", "Lambda and Canister Purge", "Knock Control", "Sensors", "Switched Outputs")
RAW, FUEL = ("raw", "x", 0), ("factor", "x*0.0078125", 3)
IDLE, SPEED, SPEEDUP = ("rpm", "x*10", 0), ("rpm", "x*40", 0), ("rpm added", "x*40", 0)
TEMP, RETARD = ("°C", "x*0.633-31.6", 1), ("° retard", "x*0.75", 2)
SENSOR = ("Sensor reading", "raw", "x", 0)
VEHICLE = ("Vehicle speed", "raw", "x", 0)
TURNS, COUNTER = ("Engine turns since start", "raw", "x", 0), ("Counter that runs after the start", "raw", "x", 0)
SPEEDERR, SPEEDFALL = ("Difference from the target speed", "rpm", "x*10", 0), ("Fall in engine speed", "raw", "x", 0)
MAIN = ("The ECU holds several sets and picks one by its coding byte. The set marked default is used unless bit 4 is set, "
        "or bit 2 is set with bit 3 clear; coding 0x80 and 0xC0 use it. High load and low load are two halves of one map: they share a load point.")
MAIN3660 = ("The ECU holds several sets and picks one by its coding byte. The set marked default is the one that coding 0x80 uses, "
            "which both known software versions have. ")
EARLY = " Name from the 1267356378 definition; matched to this map by its place in the program's list and its axes."
ADDED = " Added to the ignition angle; 0 is no change and a higher number is earlier."


def name_maps(r):
    old, full = not r.modern, r.full               # full: 0261203660
    m40 = r.modern and not full and r.sig(r.lookup(13)[0][0]) == "load5"
    shift = int(full)                              # 0261203660 has one more group in front
    ign, cut, fuel = 2 + shift, 3 + shift, 4 + shift

    # The gearbox slots at the end of the ignition list hold one value everywhere: "no correction", which is 0 degrees.
    neutral = {r.d[r.shape(m)[2]] for row in r.lookup(ign)[-1:] for m in row}
    assert neutral in ({30}, {60}), neutral
    r.offset = neutral.pop() * 0.75
    deg = ("° BTDC", f"x*0.75-{r.offset:g}", 2)
    corr = ("° change", f"x*0.75-{r.offset:g}", 2)

    main_maps(r, ign, fuel, deg)
    r.name_group(0, [("04..", "Temperature Sensor Curve" + (" - Coolant" if full else ""), SENSC, TEMP,
                      "Turns the " + ("coolant" if full else "coolant and intake air") + " sensor reading into temperature.", SENSOR)]
                 + [("04..", "Temperature Sensor Curve - Intake Air", SENSC, TEMP, "Turns the intake air sensor reading into temperature.", SENSOR)] * full)

    # Starting
    stall = ("iat4", "Start - Speed Below Which Start Mode Returns", FUELC, SPEED, "Below this engine speed the ECU goes back to start mode.", None)
    ends = ("ect[36]", "Start - Speed Where Start Mode Ends", FUELC, SPEED, "Above this engine speed the ECU leaves start mode.", None)
    less = ("ect2", "Start - Speed Where Start Fuel Is Reduced", FUELC, SPEED,
            "Above this engine speed, still in start mode, the start fuel is reduced.", None)
    load = ("ect6", "Start - Load Value", FUELC, RAW, "The load the ECU works with while starting, in place of the measured one.", None)
    r.name_group(1, [stall] * old + [load] * full + [ends, less])

    name_ignition(r, ign, old, full, deg, corr)
    name_fuel(r, fuel, old, full)

    r.name_group(cut, [
        ("ect[46]", "Overrun Cut - Fuel Resume Speed", OVERC, SPEED, "The fuel comes back when the engine falls to this speed with the throttle closed.", None),
        ("9F4", "Overrun Cut - Earlier Resume on Fast Speed Drop", OVERC, SPEEDUP, "Raises the resume speed when the engine speed falls quickly.", SPEEDFALL),
        ("rpm4", "Overrun Cut - Load Limit", OVERC, RAW, "Fuel is only cut below this load.", None)])
    resume = ("rpm4", "Overrun Cut - Ignition Retard on Resume", OVERC, RETARD,
              "Later ignition when the fuel comes back; the program then returns to the normal angle in steps.", None)
    if old:
        r.name_group(cut, [None] * 3 + [resume])

    name_air(r, 5 + shift, 6 + shift, old, full)
    name_idle(r, 9 if old else 10 + shift, old, full)
    lam = 8 if old else 9 + shift
    decay = ("iat4 ect4", "Fuel - After-Start Enrichment Decay Rate", FUELC, RAW, "How fast the after-start enrichment is taken away.", None)
    r.name_group(lam - 1, [decay])
    r.name_group(lam, [
        None, None, None,
        ("rpm6", "Lambda Control - Load Limit", LAMC, RAW, "Lambda control works below this load.", None),
        ("rpm4 load4", "Lambda Control - Delay After Step", LAMC, RAW, "Waiting time after a step of the lambda control.", None),
        ("rpm[48]", "Lambda Adaptation - Load Limit", LAMC, RAW, "Load limit for learning the fuel correction.", None),
        ("rpm6", "Canister Purge - Load Limit", LAMC, RAW, "Load limit for the canister purge valve.", None),
        ("rpm6 load6", "Canister Purge - Valve Opening", LAMC, RAW, "Drive of the canister purge valve.", None)])

    if r.modern:
        angles = [
            ("rpm2", "Ignition - Start", IGNC, deg, "Ignition angle while starting.", None),
            ("rpm8 load3", "Ignition - Idle", IGNC, deg, "Ignition angle at idle." + EARLY, None)]
        slow = ("034", "Ignition - Idle Correction, Speed Too Low", IGNC, corr, "Steadies the idle through the ignition." + ADDED, SPEEDERR)
        fast = ("034", "Ignition - Idle Correction, Speed Too High", IGNC, corr, "Steadies the idle through the ignition." + ADDED, SPEEDERR)
        idle = ("rpm4 load3", "Fuel - Idle", FUELC, FUEL, "Fuel factor at idle." + EARLY, None)
        if full:
            flag = " Used in place of the normal idle map when a flag inside the program is set; what sets it is not known."
            r.name_group(8, [resume] + angles + [
                ("rpm8", "Ignition - Idle, Alternative", IGNC, deg, "Ignition angle at idle by speed only." + flag, None),
                ("rpm16", "Ignition - Full Load - Hot Intake Air", IGNC, deg, "Ignition angle at full load with hot intake air.", None),
                ("rpm16", "Ignition - Full Load - Cool Intake Air", IGNC, deg, "Ignition angle at full load with cool intake air.", None),
                ("iat6", "Ignition - Weight of the Hot Intake Air Maps", IGNC, ("share", "x/256", 2),
                 "Blends the part load and full load maps: 0 uses the cool intake air map only, 1 the hot intake air map only.", None),
                slow, fast, idle,
                ("rpm8", "Fuel - Idle, Alternative", FUELC, FUEL, "Fuel factor at idle by speed only." + flag, None),
                ("ect8", "Ignition - Delay After Start Before Idle Correction", IGNC, RAW, "Waiting time after the start before the ignition steadies the idle.", None)])
        else:
            r.name_group(7, [resume] + angles + [
                ("rpm16", "Ignition - Full Load", IGNC, deg, "Ignition angle at full load." + EARLY, None), slow, fast, idle]
                + [("rpm16", "Fuel - Full Load", FUELC, FUEL, "Fuel factor at full load." + EARLY, None)] * m40)

    out = ("A switched output of the ECU changes when the {} passes this value. What is wired to it is not known{}.")
    r.name_group(11 if old else 12, [("rpm4", "Switched Output 1 - Load Limit", OUTC, RAW, out.format("load", ""), None)]
                 + [("load6", "Switched Output 2 - Speed Limit", OUTC, SPEED, out.format("engine speed", "; the intake flap is a guess"), None)]
                 * (r.modern and not m40))
    name_throttle(r, old, full, m40)
    if r.modern and not m40:
        name_knock(r, full)


def main_maps(r, ign, fuel, deg):
    """The part load maps, which the coding byte picks from short lists."""
    base = r.groups[8 if r.full else 7][0] if r.modern else None
    fuel_note = "Fuel factor on the measured load; 1.000 is no change and higher is richer. "
    ign_note = "Ignition angle; a higher number is earlier. "
    if r.full:
        # two ignition maps per set, blended by intake air temperature; one fuel map per set
        for i, pair in enumerate(r.short_lists(ign, base, 2)):
            for m, half in zip(pair, ("Hot Intake Air", "Cool Intake Air")):
                assert r.sig(m) == "rpm16 load14"
                r.name(m, f"Ignition - Part Load - {half} - Set {i + 1}" + " (default)" * (i == 0), IGNC, deg,
                       ign_note + MAIN3660 + "The angle used lies between the hot and the cool map, by intake air temperature.", None)
        sets = r.short_lists(fuel, base, 1)
        for i, (m,) in enumerate(sets):
            assert r.sig(m) == "rpm12 load12"
            r.name(m, f"Fuel - Part Load - Set {i + 1}" + " (default)" * (i == 1), FUELC, FUEL, fuel_note + MAIN3660.strip(), None)
        return
    for group, label, cat, scale, what in ((fuel, "Fuel - Part Load", FUELC, FUEL, fuel_note), (ign, "Ignition - Part Load", IGNC, deg, ign_note)):
        pairs = r.main_sets(group, base or r.groups[group][0])
        for i, pair in enumerate(dict.fromkeys(pairs)):
            blank = all(not any(r.values(m)) for m in pair)
            for m, half in zip(pair, ("High Load", "Low Load")):
                r.name(m, f"{label} - {half} - Set {i + 1}" + (" (default)" if pair == pairs[-1] else ""), cat, scale,
                       what + MAIN + (" This set is empty (all zero) in this software." if blank else ""), None)


def name_ignition(r, group, old, full, deg, corr):
    speed = ("rpm4", "Ignition - Correction by Engine Speed", IGNC, corr, "Always applied." + ADDED, None)
    overrun = ("ect3", "Ignition - Idle and Overrun Correction by Coolant", IGNC, corr, "Applied with the throttle closed." + ADDED, None)
    air = ("iat4", "Ignition - Intake Air Temperature Correction", IGNC, corr, "Applied at high load." + ADDED, None)
    cold = ("ect[36]", "Ignition - Coolant Correction at Low Speed and Load", IGNC, corr, ADDED.strip(), None)
    hot = ("ect[34] iat[46]", "Ignition - Hot Engine Retard", IGNC, RETARD,
           "Later ignition for a hot engine and hot intake air. Multiplied by the weight maps.", None)
    weight = "How much of the hot engine retard is used."
    part = ("rpm1[26] load7", "Ignition - Hot Engine Retard Weight, Part Load", IGNC, RAW, weight, None)
    wide = ("rpm16", "Ignition - Hot Engine Retard Weight, Full Load", IGNC, RAW, weight, None)
    limit, late = "When the ignition is retarded by more than this, the ECU adds fuel to keep the exhaust cool.", RETARD
    if full:                                      # compared with the finished angle, which the program counts from 144 = 0 degrees downwards
        assert r.d[0x4310] == 144
        limit, late = "When the ignition angle is later than this, the ECU adds fuel to keep the exhaust cool.", ("° BTDC", "108-x*0.75", 2)
    dwell = ("rpm12 bat[78]", "Ignition - Coil Dwell", IGNC, RAW, "Coil charging by engine speed and battery voltage." + EARLY, None)
    gears = [("rpm4", f"Ignition - Gear Change {n}", IGNC, deg, "Ignition angle while the automatic gearbox asks for less torque during a gear change.", None)
             for n in (1, 2)]
    if old:
        r.name_group(group, [
            speed, ("rpm2", "Ignition - Start", IGNC, deg, "Ignition angle while starting.", None),
            ("ect2", "Ignition - Start Correction by Coolant", IGNC, corr, "Applied while starting." + ADDED, None), None,
            ("rpm4", "Ignition - Idle and Overrun Correction by Speed", IGNC, corr, "Applied with the throttle closed." + ADDED, None), overrun,
            ("rpm8 load3", "Ignition - Idle", IGNC, deg, "Ignition angle at idle." + EARLY, None), None,
            ("rpm16", "Ignition - Full Load", IGNC, deg, "Ignition angle at full load." + EARLY, None), air, None, air, cold, hot, part, wide,
            ("rpm6 load5", "Ignition - Retard Limit Before Enrichment", IGNC, RETARD, limit, None),
            ("034", "Ignition - Idle Correction, Speed Too Low", IGNC, corr, "Steadies the idle through the ignition." + ADDED, SPEEDERR),
            ("034", "Ignition - Idle Correction, Speed Too High", IGNC, corr, "Steadies the idle through the ignition." + ADDED, SPEEDERR), dwell] + gears)
        return
    safe = "Ignition angle used in place of the normal maps when knock control is switched off or has a fault. The hot engine retard still applies."
    r.name_group(group, [
        speed, ("ect[25]", "Ignition - Start Correction by Coolant", IGNC, corr, "Applied while starting." + ADDED, None),
        ("ect5", "Ignition - After-Start Correction Duration", IGNC, RAW, "How long the after-start corrections below are used.", None),
        ("ect5", "Ignition - After-Start Correction, Idle", IGNC, corr, "Applied at idle for a while after the start." + ADDED, None), overrun,
        ("rpm6 load6", "Ignition - After-Start Correction Weight, Part Load", IGNC, RAW, "How much of the after-start part load correction is used.", None),
        ("ect(5|10)", "Ignition - After-Start Correction, Part Load", IGNC, corr, "Applied at part load for a while after the start." + ADDED, None),
        cold, air, hot, part, wide]
        + [("rpm16 load14", "Ignition - Part Load Without Knock Control", IGNC, deg, safe, None),
           ("rpm16", "Ignition - Full Load Without Knock Control", IGNC, deg, safe, None)] * full
        + [("rpm(6|8|10) load[58]", "Ignition - Retard Limit Before Enrichment, Part Load", IGNC, late, limit, None),
           ("rpm(6|10)", "Ignition - Retard Limit Before Enrichment, Full Load", IGNC, late, limit, None), dwell] + gears)


def name_fuel(r, group, old, full):
    raw = lambda sig, title, desc, axis=None: (sig, title, FUELC, RAW, desc, axis)
    trim = raw("3A3", "Fuel - CO Adjuster Trim", "Fuel trim by the CO adjuster on cars without a lambda sensor.")
    limit = raw("rpm[48]|ect[46]", "Fuel - Maximum Load", "The measured load is limited to this.")
    dead = raw("bat4", "Fuel - Injector Dead Time", "Injector opening delay by battery voltage." + EARLY)
    filters = [raw("rpm6", f"Fuel - Load Filter, {when}", "How quickly the ECU follows a change in load; higher is quicker.")
               for when in ("Driving", "Idle Standing", "Idle Moving")]
    accel = [raw("rpm[34] load4", "Fuel - Acceleration Enrichment", "Extra fuel when the load rises, by engine speed and load. Multiplied by the coolant map."),
             raw("ect[56]", "Fuel - Acceleration Enrichment by Coolant", "Extra fuel when the load rises, by coolant temperature.")]
    extra = raw("ect6", "Fuel - Extra Injection by Coolant", "Fuel of the extra injection when the throttle opens suddenly.")
    position = "Where in the engine cycle the injection sits."
    air = ("rpm(8|10) iat5|iat5", "Fuel - Intake Air Temperature Correction", FUELC, FUEL, "Fuel factor for air density; 1.000 is no change.", None)
    warm = raw("ect[68]", "Fuel - Engine Temperature Enrichment", "Extra fuel while the engine is cold." + EARLY)
    share = "How much of the engine temperature enrichment is used."
    weight = raw(r"rpm(3 load3|[67] load7)", "Fuel - Engine Temperature Enrichment Weight", share)
    idle = [raw("ect[68]", "Fuel - Engine Temperature Enrichment, Idle", "Extra fuel at idle while the engine is cold."),
            raw("load2", "Fuel - Engine Temperature Enrichment Weight, Idle", share)]
    after = [raw("ect[56]", "Fuel - After-Start Enrichment", "Extra fuel after a start; it is then taken away step by step."),
             raw("iat4", "Fuel - Hot Restart Enrichment by Intake Air", "Extra fuel after starting a hot engine."),
             raw("9D4", "Fuel - Hot Restart Enrichment by Time", "Extra fuel after starting a hot engine.", COUNTER)]
    turns = raw("5A[23]", "Fuel - Start Fuel by Engine Turns", "Factor on the start fuel.", TURNS)
    speed = raw("rpm2", "Fuel - Start Fuel by Engine Speed", "Factor on the start fuel.")
    start = [raw("ect[56]", "Fuel - Start Fuel", "Fuel while starting, by coolant temperature."), turns, speed,
             raw("iat4", "Fuel - Hot Start Fuel by Intake Air", "Fuel while starting a hot engine."), speed,
             raw("9D4", "Fuel - Hot Start Fuel by Time", "Factor on the start fuel of a hot engine.", COUNTER)]
    if old:
        r.name_group(group, [trim, limit, dead] + filters + accel + [extra, raw("ect6 036", "Fuel - Injection Position", position), air, None, warm, weight]
                     + idle + after + [("rpm4 load3", "Fuel - Idle", FUELC, FUEL, "Fuel factor at idle." + EARLY, None),
                                       ("rpm16", "Fuel - Full Load", FUELC, FUEL, "Fuel factor at full load." + EARLY, None)]
                     + start[:1] + start[1:])
        return
    first = [trim, raw("ect6", "Fuel - Acceleration Enrichment Decay Step", "How much of the acceleration enrichment is taken away in each step.")]
    if full:
        first.append(raw("ect6", "Fuel - Load Filter, After Start", "How quickly the ECU follows a change in load just after the start; higher is quicker."))
    first += [limit, dead] + filters + accel + [extra]
    hold = raw("rpm4", "Fuel - Acceleration Enrichment Hold Time", "Steps before the acceleration enrichment starts to be taken away.")
    drop = raw("ect4", "Fuel - Acceleration Enrichment First Drop", "Share of the acceleration enrichment that is taken away first.")
    driving = raw("rpm6 036", "Fuel - Injection Position", position)
    sigs = [r.sig(row[0]) if row[0] else "" for row in r.lookup(group)]
    at = next(i for i, s in enumerate(sigs) if i > 9 and re.fullmatch(air[0], s))
    if sigs[len(first)] == "rpm4":                 # 0261203660, 1267357626 and later
        first += [hold, drop, driving, raw("ect4", "Fuel - Injection Position, Idle", position)]
    else:
        first += [driving, hold] + [drop] * (sigs[len(first) + 2] == "ect4")
    if full:
        first += [None, None, raw("ect5", "Fuel - After-Start Warm-Up Duration", "How long the after-start pair of enrichment maps is used.")]
    assert len(first) == at, (len(first), at, sigs)
    timed = sigs[at + 3] != "" and "load7" in sigs[at + 3]
    late = [raw("rpm7 load7", "Fuel - Engine Temperature Enrichment Weight, After Start", share),
            raw("ect5", "Fuel - Engine Temperature Enrichment, After Start", "Extra fuel for a cold engine in the first time after the start.")] * timed
    r.name_group(group, first + [air, warm, weight] + late + idle + after + start)


def name_air(r, limits, air, old, full):
    add = lambda sig, title, desc, axis=None: (sig, title, IDLEC, RAW, desc, axis)
    r.name_group(limits, [add("bat5", "Idle Air - Battery Voltage Factor", "Corrects the drive of the idle valve for battery voltage.")] + [
        add("iat4|ect5 iat5", "Idle Air - Learned Value at Start", "Starting value of the learned idle air."),
        add("ect4", "Idle Air - Learning Limit", "Highest idle air at which the ECU learns.")] * (not full))
    drive = add("ect[46]", "Idle Air - Extra in Drive", "Extra air with the automatic gearbox in a drive gear.")
    rate = "How fast the extra air for the drive gear changes."
    tail = [drive, add("ect6", "Idle Air - Rate of the Drive Change", rate)]
    if full:
        tail = [add("ect6", "Idle Air - Rate Out of Drive", rate), add("ect6", "Idle Air - Rate Into Drive", rate), drive]
    if r.modern:
        rows = r.lookup(air)
        if len(rows) > 7 + full and rows[7 + full][0]:
            tail.append(add("load5", "Idle Air - Extra by Load", "Extra air by load.") if r.sig(rows[7][0]) == "load5" else
                        add("A45", "Idle Air - Extra by Vehicle Speed", "Extra air by vehicle speed.", VEHICLE))
        if full:
            tail.append(add("354", "Idle Air - Extra After Start", "Extra air for a while after the start."))
    r.name_group(air, [
        add("rpm4( iat2)?", "Idle Air - Extra for A/C", "Extra air while the air conditioning runs."),
        add("rpm[46] ect[46]", "Idle Air - Base", "Air through the idle valve by engine speed and coolant temperature."),
        add("rpm4 ect[46]", "Idle Air - Overrun", "Air through the idle valve while the fuel is cut on overrun."),
        add("ect[56]", "Idle Air - Start by Coolant", "Air through the idle valve while starting. Added to the other start map."),
        add("rpm3|iat4", "Idle Air - Start", "Air through the idle valve while starting. Added to the coolant map.")] + tail)


def name_idle(r, group, old, full):
    raw = lambda sig, title, desc, axis=None: (sig, title, IDLEC, RAW, desc, axis)
    target = lambda sig, title, desc: (sig, title, IDLEC, IDLE, desc, None)
    step = "Strength of the slow part of the idle control."
    delay = raw("ect4", "Idle Control - Delay After Start", "Time after the start in which the idle control may not take air away.")
    r.name_group(group, [
        raw("ect4", "Idle Control - Target Fall Rate After Start", "How fast the target speed comes down after the start."),
        target("ect[46]", "Idle Control - Start Speed", "Idle control begins above this engine speed while starting."),
        target("ect4", "Idle Speed Target - Automatic in Drive", "Target idle speed with the automatic gearbox in a drive gear."),
        target("ect4", "Idle Speed Target - Automatic in Drive, A/C On", "Target idle speed in a drive gear with the air conditioning on."),
        target("ect4", "Idle Speed Target - Manual or Neutral", "Target idle speed for a manual gearbox, or an automatic in park or neutral."),
        raw("034", "Idle Control - Integral Step, Speed Too Low", step, SPEEDERR), raw("034", "Idle Control - Integral Step, Speed Too High", step, SPEEDERR),
        raw("034", "Idle Control - Proportional Step, Speed Too Low", "Extra air at once when the speed is below the target.", SPEEDERR),
        raw("ect4", "Idle Control - Load Limit", "Load limit for the idle control.")]
        + ([delay] if full else [raw("rpm4", "Idle Control - Extra Air on Stability Request", "Extra air while an outside control unit asks for it; "
                                     "that this is the stability control is a guess.")] + [delay] * (len(r.lookup(group)) > 10 and r.sig(r.lookup(group)[10][0]) == "ect4")))


def name_throttle(r, old, full, m40):
    load = ("load5", "Fuel - Extra Injection by Load", FUELC, RAW, "Factor on the extra injection when the throttle opens suddenly.", None)
    r.name_group(12 if old else 13 if m40 else 14, [load] + [
        ("rpm5 325", "Fuel - Extra Injection by Throttle Step", FUELC, RAW, "Factor on the extra injection by engine speed and size of the throttle movement.",
         ("Throttle movement", "raw", "x", 0))] * old)
    r.name_group(13 if old else 14 if m40 else 15, [
        ("rpm3", "Throttle - Idle Limit", SENSC, RAW, "Below this throttle opening the ECU counts the throttle as closed.", None),
        ("rpm[36]", "Throttle - Full Load Limit", SENSC, RAW, "Above this throttle opening the ECU uses the full load maps.", None)]
        + [("rpm6 30[67]", "Fuel - Extra Injection by Throttle Step", FUELC, RAW,
            "Factor on the extra injection by engine speed and size of the throttle movement.", ("Throttle movement", "raw", "x", 0))] * (not old and not m40))
    if old or m40:
        r.name_group(14 if old else 15, [("rpm8", "Ignition - Acceleration Correction Trigger", IGNC, RAW,
                                          "Smallest rise of the air flow meter reading that starts the short ignition correction on acceleration.", None)])


def name_knock(r, full):
    k = lambda sig, title, desc, scale=RAW: (sig, "Knock Control - " + title, KNOCKC, scale, desc, None)
    window = "Multiplied by the time between two ignitions to set the listening window of the knock sensor. That 1 is its start and 2 its length is a guess."
    recover = "Ignitions without knock before one step of retard is taken back."
    out = [k("rpm8", "Listening Window 1", window), k("rpm8", "Listening Window 2", window),
           k("rpm8", "Lowest Reference Level", "The background noise level used for comparison is never taken lower than this."),
           k("rpm8", "Load Threshold", "Knock control works above this load. 255 switches it off."),
           k("rpm8", "Recovery Time", recover)]
    if full:
        out.append(k("rpm8", "Recovery Time, Alternative", recover + " Used when a flag inside the program is set."))
    out += [k("rpm8", "Maximum Retard", "Retard per cylinder is limited to this.", RETARD),
            k("rpm7", "Throttle Step for the Acceleration Correction", "Throttle movement that starts the short ignition correction on acceleration."),
            k("rpm8", "Retard Step", "Retard added for each knock.", RETARD),
            k("rpm8", "Highest Reference Level Below Threshold", "Limits the background noise level while knock control is not active."),
            k("rpm8", "Lowest Coolant Temperature", "Knock control works above this coolant temperature.", TEMP)]
    out += [k("rpm8", f"Sensor Check Level {n}", "Used by the check of the knock sensor signal.") for n in (1, 2)]
    out += [k("rpm8", f"Reference Range {n}", "Divides the background noise level into ranges, each with its own sensitivity.") for n in (1, 2, 3)]
    out += [k("rpm8", "Sensor Voltage, Highest", "Resting signal above this is stored as a fault."),
            k("rpm8", "Sensor Voltage, Lowest", "Resting signal below this is stored as a fault.")]
    r.name_group(13, out)

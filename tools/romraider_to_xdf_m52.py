import re, sys, json, gzip
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xesc

SRC = "/home/claude/work/fetch_xdf/M5.2/M5.2 ECU Definitions.xml"
OUT_DIR = "/home/claude/work/conv/out"
import os
os.makedirs(OUT_DIR, exist_ok=True)

BITS = {"uint8": 8, "int8": 8, "uint16": 16, "int16": 16}

def load_sanitized(path):
    data = open(path, encoding="utf-8-sig").read()
    data = data.replace("&deg;", "°").replace("&micro;", "µ")
    data = re.sub(r"<!DOCTYPE[^\[]*\[.*?\]>", "", data, flags=re.S)
    return data

root = ET.fromstring(load_sanitized(SRC))
roms = root.findall("rom")
base_rom = roms[0]
child_roms = roms[1:]
assert base_rom.find("romid").findtext("xmlid") == "BMWM5.2BASE"

def axis_subtables(table_el):
    """Return dict: 'X'/'Y' -> axis element, for direct children named X/Y Axis or Static X/Y Axis."""
    out = {}
    for t in table_el.findall("table"):
        ty = t.get("type", "")
        if ty in ("X Axis", "Static X Axis"):
            out["X"] = (t, ty.startswith("Static"))
        elif ty in ("Y Axis", "Static Y Axis"):
            out["Y"] = (t, ty.startswith("Static"))
    return out

def flags_for(storagetype, endian):
    bits = BITS.get(storagetype, 8)
    signed = storagetype.startswith("int")
    lsb = (endian == "little")
    flags = (1 if signed else 0) | (2 if lsb else 0)
    return bits, flags

def dec_places(fmt):
    if fmt and "." in fmt:
        return len(fmt.split(".", 1)[1])
    return 0

def safe_expr(expr):
    if expr is None:
        return None
    if not re.match(r"^[0-9eE.+\-*/()\sXx]*$", expr):
        return None
    return expr

def has_bosch_subtract(el):
    if el is None:
        return False
    return el.get("dataLayout") == "bosch_subtract"

# Index base tables by name (top-level, i.e. direct children of <rom>)
base_tables = {}
for t in base_rom.findall("table"):
    name = t.get("name")
    if name:
        base_tables.setdefault(name, t)

def build_xdf_for_rom(rom_el, out_name, cal_size):
    rid = rom_el.find("romid")
    xmlid = rid.findtext("xmlid")
    ecuid = rid.findtext("ecuid")
    market = rid.findtext("market")
    submodel = rid.findtext("submodel") or ""
    model = rid.findtext("model") or ""

    # child overrides indexed by name -> element (top-level only)
    child_tables = {}
    for t in rom_el.findall("table"):
        name = t.get("name")
        if name:
            child_tables.setdefault(name, t)

    cats = {}
    def cat_index(name):
        if not name:
            return None
        if name not in cats:
            cats[name] = len(cats) + 1
        return cats[name]

    items_xml = []
    stats = {"const": 0, "table": 0, "skipped_no_addr": 0, "skipped_bosch_subtract": 0,
             "skipped_switch": 0, "skipped_bitwise": 0, "skipped_unhandled": 0}

    for name, base_t in base_tables.items():
        ttype = base_t.get("type")
        if ttype == "BitwiseSwitch":
            stats["skipped_bitwise"] += 1
            continue
        if ttype == "Switch":
            stats["skipped_switch"] += 1
            continue
        if ttype not in ("2D", "3D"):
            stats["skipped_unhandled"] += 1
            continue

        if name in ("Diagnostic Trouble Codes", "Diagnostic Trouble Codes - 668",
                    "Malfunction Illumination Lamp", "Malfunction Illumination Lamp - 668"):
            # Skip: would otherwise bake in BMW'''s own fault-code description text, which this
            # project does not copy into published artifacts (same rule as elsewhere in this toolchain).
            stats.setdefault("skipped_fault_text", 0)
            stats["skipped_fault_text"] += 1
            continue

        child_t = child_tables.get(name)
        addr_txt = child_t.get("storageaddress") if child_t is not None else base_t.get("storageaddress")
        if not addr_txt:
            stats["skipped_no_addr"] += 1
            continue
        addr = int(addr_txt, 16)

        storagetype = base_t.get("storagetype", "uint8")
        endian = base_t.get("endian", "little")
        bits, flags = flags_for(storagetype, endian)

        sizex = int(base_t.get("sizex", "1"))
        sizey = int(base_t.get("sizey", "1"))
        count = sizex * sizey

        scaling = base_t.find("scaling")
        expr = safe_expr(scaling.get("expression")) if scaling is not None else "x"
        units = (scaling.get("units") if scaling is not None else "") or ""
        fmt = scaling.get("format") if scaling is not None else None
        dp = dec_places(fmt)
        desc = base_t.findtext("description") or ""
        category = base_t.get("category")
        catidx = cat_index(category)

        base_axes = axis_subtables(base_t)
        child_axes = axis_subtables(child_t) if child_t is not None else {}

        # bosch_subtract guard: skip table entirely if either axis in base or child uses it
        skip_bs = False
        for k in ("X", "Y"):
            if has_bosch_subtract(base_axes.get(k, (None,))[0]) or has_bosch_subtract(child_axes.get(k, (None,))[0]):
                skip_bs = True
        if skip_bs:
            stats["skipped_bosch_subtract"] += 1
            continue

        if count == 1:
            # scalar constant
            o = f'<XDFCONSTANT uniqueid="0x{abs(hash((name, xmlid))) & 0xFFFFFF:06X}">'
            o += f"<title>{xesc(name)}</title><description>{xesc(desc)}</description><units>{xesc(units)}</units>"
            if catidx:
                o += f'<CATEGORYMEM index="0" category="{catidx}"/>'
            o += f'<EMBEDDEDDATA mmedaddress="0x{addr:X}" mmedelementsizebits="{bits}" mmedtypeflags="0x{flags:X}"/>'
            o += f'<decimalpl>{dp}</decimalpl>'
            if expr:
                o += f'<MATH equation="{xesc(expr)}"/>'
            o += "</XDFCONSTANT>"
            items_xml.append(o)
            stats["const"] += 1
            continue

        # real table: build axes
        def build_axis(dim, n):
            """dim: 'X' or 'Y'; n: element count for this axis. Returns xml axis-id letter + axis xml, or None if unused."""
            info = base_axes.get(dim)
            cinfo = child_axes.get(dim)
            aid = "x" if dim == "X" else "y"
            if info is None:
                return None  # no axis element at all -> page defaults to index labels
            axis_el, is_static = info
            axis_bits, axis_flags = bits, flags
            a_storagetype = axis_el.get("storagetype")
            a_endian = axis_el.get("endian")
            if a_storagetype:
                axis_bits, axis_flags = flags_for(a_storagetype, a_endian or "little")
            a_scaling = axis_el.find("scaling")
            a_expr = safe_expr(a_scaling.get("expression")) if a_scaling is not None else "x"
            a_units = (a_scaling.get("units") if a_scaling is not None else "") or ""
            a_fmt = a_scaling.get("format") if a_scaling is not None else None
            a_dp = dec_places(a_fmt)

            # does the (possibly overridden) axis have its own storage address?
            c_axis_el = cinfo[0] if cinfo else None
            a_addr_txt = (c_axis_el.get("storageaddress") if c_axis_el is not None else None) or axis_el.get("storageaddress")

            xml = f'<XDFAXIS id="{aid}" uniqueid="0x0">'
            if a_addr_txt:
                a_addr = int(a_addr_txt, 16)
                xml += f'<EMBEDDEDDATA mmedaddress="0x{a_addr:X}" mmedelementsizebits="{axis_bits}" mmedtypeflags="0x{axis_flags:X}" mmedrowcount="1" mmedcolcount="{n}"/>'
                xml += f"<units>{xesc(a_units)}</units><indexcount>{n}</indexcount>"
                if a_expr:
                    xml += f'<MATH equation="{xesc(a_expr)}"/>'
            elif is_static:
                data_labels = [d.text.strip() if d.text else "" for d in axis_el.findall("data")]
                xml += f"<units>{xesc(a_units)}</units><indexcount>{n}</indexcount>"
                for i in range(n):
                    val = data_labels[i] if i < len(data_labels) else str(i)
                    xml += f'<LABEL index="{i}" value="{xesc(val)}"/>'
            else:
                # formula-only axis over raw index 0..n-1, no file storage
                xml += f"<units>{xesc(a_units)}</units><indexcount>{n}</indexcount>"
                if a_expr and re.match(r"^[0-9eE.+\-*/()\sXx]*$", a_expr):
                    fn = eval("lambda x: (" + a_expr.replace("x", "__x__").replace("X", "__x__").replace("__x__", "x") + ")")
                    for i in range(n):
                        try:
                            v = fn(i)
                            xml += f'<LABEL index="{i}" value="{round(v, max(a_dp,2))}"/>'
                        except Exception:
                            xml += f'<LABEL index="{i}" value="{i}"/>'
                # else: leave unlabeled -> page defaults to i+1
            xml += "</XDFAXIS>"
            return xml

        x_xml = build_axis("X", sizex) if sizex > 1 or ttype == "2D" else None
        y_xml = build_axis("Y", sizey) if sizey > 1 and ttype == "3D" else None

        z_xml = f'<XDFAXIS id="z" uniqueid="0x0">'
        z_xml += f'<EMBEDDEDDATA mmedaddress="0x{addr:X}" mmedelementsizebits="{bits}" mmedtypeflags="0x{flags:X}" mmedrowcount="{sizey}" mmedcolcount="{sizex}"/>'
        z_xml += f"<units>{xesc(units)}</units><decimalpl>{dp}</decimalpl>"
        if expr:
            z_xml += f'<MATH equation="{xesc(expr)}"/>'
        z_xml += "</XDFAXIS>"

        o = f'<XDFTABLE uniqueid="0x{abs(hash((name, xmlid))) & 0xFFFFFF:06X}" flags="0x0">'
        o += f"<title>{xesc(name)}</title><description>{xesc(desc)}</description>"
        if catidx:
            o += f'<CATEGORYMEM index="0" category="{catidx}"/>'
        if x_xml:
            o += x_xml
        if y_xml:
            o += y_xml
        o += z_xml
        o += "</XDFTABLE>"
        items_xml.append(o)
        stats["table"] += 1

    cat_xml = "".join(f'<CATEGORY index="{i}" name="{xesc(n)}"/>' for n, i in cats.items())
    header = (
        '<XDFHEADER>'
        '<flags>0x1</flags><fileversion>0.1</fileversion>'
        f'<deftitle>{xesc(model)} {xesc(submodel)} (hw {xmlid}, {xesc(market)})</deftitle>'
        f'<description>Converted from RomRaider format (ba114/M5.2, M5.2 ECU Definitions.xml) to TunerPro XDF for this page. '
        f'ECU 0261{xesc(ecuid[-6:]) if ecuid else ""}. Ignition-timing tables using an undocumented "bosch_subtract" data layout were left out rather than guessed.</description>'
        '<author>ba114 and contributors (M5.2 project); converted by this project</author>'
        '<BASEOFFSET offset="0" subtract="0"/>'
        '<DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="1" float="0"/>'
        f'<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x{cal_size:X}" regionflags="0x0" name="Binary File" desc="This region describes the bin file edited by this XDF"/>'
        + cat_xml +
        '</XDFHEADER>'
    )
    xml = f'<?xml version="1.0" encoding="utf-8"?>\n<XDFFORMAT version="1.50">{header}{"".join(items_xml)}</XDFFORMAT>'

    out_path = os.path.join(OUT_DIR, out_name)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(xml)
    return stats, len(xml)

CAL_SIZE = 0x4000  # 16KB partial calibration region, confirmed base offset 0x8000 in the 128KB full dump

results = {}
for r in child_roms:
    xmlid = r.find("romid").findtext("xmlid")
    ecuid = r.find("romid").findtext("ecuid")
    market = r.find("romid").findtext("market")
    fname = f"M5.2_hw{xmlid}_{ecuid}_{market}.xdf"
    stats, size = build_xdf_for_rom(r, fname, CAL_SIZE)
    results[fname] = stats
    print(fname, stats, f"{size} bytes")

print(json.dumps(results, indent=2))

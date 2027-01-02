#!/usr/bin/env python3
"""Checks `ecutool.py preset` for the M5.2 tune: it applies, fixes the calibration checksum,
is idempotent, and refuses the wrong version or family. Run from the repository root:

    python3 findings/26_M52_flash_scripts/verify_m52_preset_cli.py

The M5.2 addressing used by `preset` is the same as the web page's; that the two produce
identical bytes is proven separately by findings/26_M52_flash_scripts/verify_m52_preset.js.
"""
import importlib.util, os, subprocess, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STOCK = os.path.join(ROOT, "dumps", "EU_m5.2_fullread.bin")
MS42 = os.path.join(ROOT, "dumps", "Siemens_MS42_0110C6_E46_M52TUB28_EU3_LHD.bin")
ENV = {**os.environ, "ECUTOOL_ACCEPT_TERMS": "1"}

fails = 0
def ok(cond, msg):
    global fails
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        fails += 1

def run(*args):
    return subprocess.run([sys.executable, "-I", os.path.join(ROOT, "ecutool.py"), "preset", *args],
                          cwd=ROOT, env=ENV, capture_output=True, text=True)

# Load ecutool as a module for cs_status, without running its CLI.
spec = importlib.util.spec_from_file_location("ecutool_mod", os.path.join(ROOT, "ecutool.py"))
E = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(E)
except SystemExit:
    pass

tmp = tempfile.mkdtemp()
out = os.path.join(tmp, "tuned.bin")

# 1. Apply to a stock M5.2 full read.
r = run(STOCK, "--out", out)
ok(r.returncode == 0 and "9 map(s) changed" in r.stdout, "applies the 9-map M5.2 tune to a stock read")
ok("Calibration checksum" in r.stdout, "corrects the calibration checksum")
if os.path.exists(out):
    d = open(out, "rb").read()
    cal = [ok_ for b, s, c, ok_ in E.cs_status(d) if b["name"] == "Calibration" or b.get("cal")]
    ok(all(cal), "every calibration checksum verifies after the tune")

# 2. Idempotent.
out2 = os.path.join(tmp, "tuned2.bin")
r = run(out, "--out", out2)
ok("already holds all the preset's values" in r.stdout, "re-applying reports nothing to do")

# 3. Strict gate: a changed gated map is refused.
mut = os.path.join(tmp, "mut.bin")
b = bytearray(open(STOCK, "rb").read()); b[0x86d0] ^= 0xFF; open(mut, "wb").write(bytes(b))
r = run(mut, "--out", os.path.join(tmp, "z.bin"))
ok(r.returncode != 0 and "Preset refused" in r.stderr, "refuses a file whose gated map is not a known factory value")

# 4. No preset for another family.
r = run(MS42, "--out", os.path.join(tmp, "z.bin"))
ok(r.returncode != 0 and "no built-in performance preset for MS42" in r.stderr, "refuses a family with no preset")

# 5. Never overwrites the input.
r = run(STOCK, "--out", STOCK)
ok(r.returncode != 0 and "must differ from the input" in r.stderr, "refuses to overwrite the original file")

print(f"\n{fails} check(s) FAILED" if fails else "\nAll checks passed.")
sys.exit(1 if fails else 0)

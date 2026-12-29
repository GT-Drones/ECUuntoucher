#!/usr/bin/env python3
"""ecutool_gui.py - basic classic-style GUI. Needs: pyserial, flashrom."""
import contextlib, hashlib, io, os, stat, subprocess, threading, types
import ecutool   # shared checksum / K-line code (keep ecutool.py in the same folder)
import tkinter as tk
from tkinter import filedialog, messagebox

PROFILES = {
    "MS42 - E46 M52TU (328i)":  {"proto": "ds2", "addr": 0x12, "prog": "ch341a_spi", "chip": ""},
    "MS41 - E36 M52 6-cyl":     {"proto": "ds2", "addr": 0x12, "prog": "ch341a_spi", "chip": ""},
    "MS43 - E46/E39 M54, Z3/Z4": {"proto": "ds2", "addr": 0x12, "prog": "ch341a_spi", "chip": ""},
    "S54 - E46 M3 / M coupe (MSS54)": {"proto": None, "addr": None, "prog": "ch341a_spi", "chip": ""},
    "MSS50 - E36 M3 3.2 (S50B32)": {"proto": None, "addr": None, "prog": "ch341a_spi", "chip": ""},
    "M5.2 - Bosch M44 4-cyl":   {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
    "BMS43 - M43 4-cyl":       {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
    "BMS46 - M43 4-cyl":       {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
    "M1.7 - E30/E36 4-cyl":     {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
    "M1.x - M20, M30, M70 V12": {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
    "M3.x - M50, M60 V8, E36 M3": {"proto": None, "addr": None, "prog": "ch341a_spi", "chip": ""},
    "MS40 - M50TU 2.0":         {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BMW ECU Tool v1.0")
        self.configure(bg="#d4d0c8")
        self.resizable(False, False)
        bg = "#d4d0c8"

        # --- ECU profile ---
        f = tk.LabelFrame(self, text=" ECU Type ", bg=bg, padx=6, pady=6)
        f.grid(row=0, column=0, columnspan=2, sticky="we", padx=8, pady=6)
        self.profile = tk.StringVar(value=list(PROFILES)[0])
        tk.OptionMenu(f, self.profile, *PROFILES).pack(anchor="w", fill="x")

        # --- Settings ---
        s = tk.LabelFrame(self, text=" Settings ", bg=bg, padx=6, pady=6)
        s.grid(row=1, column=0, columnspan=2, sticky="we", padx=8)
        tk.Label(s, text="Chip (flashrom name):", bg=bg).grid(row=0, column=0, sticky="w")
        self.chip = tk.Entry(s, width=24)
        self.chip.grid(row=0, column=1, padx=4, pady=2)
        tk.Label(s, text="COM port:", bg=bg).grid(row=1, column=0, sticky="w")
        self.port = tk.Entry(s, width=24)
        self.port.insert(0, "COM3")
        self.port.grid(row=1, column=1, padx=4, pady=2)
        tk.Label(s, text="Save as:", bg=bg).grid(row=2, column=0, sticky="w")
        self.out = tk.Entry(s, width=24)
        self.out.insert(0, "ecu_dump")
        self.out.grid(row=2, column=1, padx=4, pady=2)

        # --- Buttons ---
        b = tk.Frame(self, bg=bg)
        b.grid(row=2, column=0, columnspan=2, pady=6)
        for text, cmd in [("Read EEPROM x3", self.dump), ("Read Ident", self.ident),
                          ("Compare Files...", self.diff), ("Exit", self.destroy)]:
            tk.Button(b, text=text, width=14, command=cmd).pack(side="left", padx=3)
        b2 = tk.Frame(self, bg=bg)
        b2.grid(row=3, column=0, columnspan=2, pady=2)
        for text, cmd in [("Inspect File...", self.inspect), ("Basic Maps...", self.maps),
                          ("Live Values", self.live),
                          ("Read Faults", self.faults), ("Patch File...", self.patch)]:
            tk.Button(b2, text=text, width=14, command=cmd).pack(side="left", padx=3)

        # --- Log ---
        self.log = tk.Text(self, width=64, height=14, bg="white", state="disabled")
        self.log.grid(row=4, column=0, padx=8, pady=4)
        sb = tk.Scrollbar(self, command=self.log.yview)
        sb.grid(row=4, column=1, sticky="ns", pady=4)
        self.log.config(yscrollcommand=sb.set)

        self.status = tk.Label(self, text="Ready", bd=1, relief="sunken", anchor="w", bg=bg)
        self.status.grid(row=5, column=0, columnspan=2, sticky="we")

    def say(self, msg):
        self.log.config(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def cur(self):
        return PROFILES[self.profile.get()]

    def run_bg(self, fn):
        threading.Thread(target=fn, daemon=True).start()

    # --- Actions ---
    def dump(self):
        chip, out, p = self.chip.get().strip(), self.out.get().strip(), self.cur()
        if not chip:
            return messagebox.showwarning("Chip", "Enter the chip name (see 'flashrom -L').")

        def work():
            self.status.config(text="Reading...")
            hashes = []
            try:
                for i in range(3):
                    path = f"{out}_read{i}.bin"
                    subprocess.run(["flashrom", "-p", p["prog"], "-c", chip, "-r", path],
                                   check=True, capture_output=True)
                    hashes.append(sha(path))
                    self.say(f"Read {i+1}/3: {hashes[-1][:32]}...")
            except Exception as e:
                self.say(f"ERROR: {e}")
                self.status.config(text="Failed")
                return
            if len(set(hashes)) == 1:
                golden = f"{out}_BACKUP.bin"
                os.replace(f"{out}_read0.bin", golden)
                os.chmod(golden, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
                self.say(f"OK - 3 identical reads. Backup saved: {golden}")
                self.status.config(text="Done")
            else:
                self.say("MISMATCH - check wiring, voltage, MCU interference.")
                self.status.config(text="Mismatch")
        self.run_bg(work)

    def ident(self):
        p = self.cur()
        if p["proto"] != "ds2":
            return messagebox.showinfo("Ident", "Protocol not confirmed for this ECU yet.")
        try:
            import serial
            s = serial.Serial(self.port.get().strip(), 9600, bytesize=8,
                              parity=serial.PARITY_EVEN, stopbits=1, timeout=1)
            body = bytes([p["addr"], 4, 0])
            c = 0
            for x in body:
                c ^= x
            req = body + bytes([c])
            s.write(req)
            s.read(len(req))  # discard K-line echo
            r = s.read(64)
            s.close()
            self.say("Ident: " + r.hex(" "))
            self.say("ASCII: " + repr(r))
        except Exception as e:
            self.say(f"ERROR: {e}")

    def _capture(self, fn, *args):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                fn(*args)
        except SystemExit as e:
            if e.code:
                buf.write(str(e.code) + "\n")
        except Exception as e:
            buf.write(f"ERROR: {e}\n")
        for line in buf.getvalue().splitlines():
            self.say(line)

    def inspect(self):
        f = filedialog.askopenfilename(title="Dump to inspect", filetypes=[("Binary", "*.bin"), ("All", "*.*")])
        if f:
            self._capture(ecutool.cmd_inspect, types.SimpleNamespace(file=f))

    def maps(self):
        f = filedialog.askopenfilename(title="MS42 or MS43 file", filetypes=[("Binary", "*.bin"), ("All", "*.*")])
        if f:
            c = filedialog.askopenfilename(title="Stock file to compare with (Cancel to only list the maps)",
                                           filetypes=[("Binary", "*.bin"), ("All", "*.*")])
            self._capture(ecutool.cmd_maps, types.SimpleNamespace(file=f, compare=c or None))

    def live(self):
        a = types.SimpleNamespace(port=self.port.get().strip(), all=True)
        self.run_bg(lambda: self._capture(ecutool.cmd_live, a))

    def faults(self):
        if not messagebox.askyesno("Read faults", "Fault reading is experimental and has not been tested on a car.\nIt reads only; nothing is cleared.\n\nContinue?"):
            return
        a = types.SimpleNamespace(port=self.port.get().strip())
        self.run_bg(lambda: self._capture(ecutool.cmd_faults, a))

    def patch(self):
        PatchDialog(self)

    def diff(self):
        a = filedialog.askopenfilename(title="First file")
        b = a and filedialog.askopenfilename(title="Second file")
        if not (a and b):
            return
        x, y = open(a, "rb").read(), open(b, "rb").read()
        self.say(f"Compare: {os.path.basename(a)} vs {os.path.basename(b)}")
        if len(x) != len(y):
            self.say(f"Size differs: {len(x)} vs {len(y)}")
        n, start, found = min(len(x), len(y)), None, 0
        for i in range(n + 1):
            d = i < n and x[i] != y[i]
            if d and start is None:
                start = i
            elif not d and start is not None:
                self.say(f"  0x{start:06X} - 0x{i-1:06X}  ({i-start} bytes)")
                found += 1
                start = None
        self.say("Files identical." if not found and len(x) == len(y) else f"{found} difference block(s).")


class PatchDialog(tk.Toplevel):
    """Checkbox binary-patcher. Uses the same engine as the CLI and the web page:
    version-locked, expected-original guard, program/boot checksum auto-fix,
    calibration bypass, template/unverified refusal, _mon acknowledgement."""
    BG = "#d4d0c8"

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("Apply binary patches")
        self.configure(bg=self.BG)
        self.resizable(False, False)
        self.binpath = self.pspath = self.ps = self.d = None
        self.vars = {}

        ff = tk.Frame(self, bg=self.BG)
        ff.pack(fill="x", padx=8, pady=6)
        self.binlbl = tk.Label(ff, text="Bin: (none)", bg=self.BG, anchor="w", width=48)
        self.binlbl.grid(row=0, column=0, sticky="w")
        tk.Button(ff, text="Browse bin...", command=self.pick_bin).grid(row=0, column=1, padx=4)
        self.pslbl = tk.Label(ff, text="Patchset: (none)", bg=self.BG, anchor="w", width=48)
        self.pslbl.grid(row=1, column=0, sticky="w")
        tk.Button(ff, text="Browse patchset...", command=self.pick_ps).grid(row=1, column=1, padx=4)

        self.listf = tk.LabelFrame(self, text=" Patches ", bg=self.BG, padx=6, pady=6)
        self.listf.pack(fill="x", padx=8)

        of = tk.Frame(self, bg=self.BG)
        of.pack(fill="x", padx=8, pady=4)
        self.force, self.mon = tk.IntVar(), tk.IntVar()
        tk.Checkbutton(of, text="Allow unverified patches (your own bench-tested bytes only)",
                       variable=self.force, bg=self.BG, anchor="w").pack(fill="x", anchor="w")
        tk.Checkbutton(of, text="I understand a patch may touch the un-recomputable _mon region",
                       variable=self.mon, bg=self.BG, anchor="w").pack(fill="x", anchor="w")

        bf = tk.Frame(self, bg=self.BG)
        bf.pack(pady=6)
        self.applybtn = tk.Button(bf, text="Apply selected...", command=self.apply, state="disabled")
        self.applybtn.pack(side="left", padx=4)
        tk.Button(bf, text="Close", command=self.destroy).pack(side="left", padx=4)
        self.status = tk.Label(self, text="", bd=1, relief="sunken", anchor="w", bg=self.BG)
        self.status.pack(fill="x")

        dp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patches", "ms43_patches.json")
        if os.path.exists(dp):
            self.load_ps(dp)
        else:
            self.render()

    def pick_bin(self):
        f = filedialog.askopenfilename(title="Target bin", filetypes=[("Binary", "*.bin"), ("All", "*.*")])
        if f:
            self.binpath, self.d = f, open(f, "rb").read()
            self.binlbl.config(text="Bin: " + os.path.basename(f))
            self.render()

    def pick_ps(self):
        f = filedialog.askopenfilename(title="Patchset JSON", filetypes=[("JSON", "*.json"), ("All", "*.*")])
        if f:
            self.load_ps(f)

    def load_ps(self, f):
        try:
            self.ps, self.pspath = ecutool.load_patchset(f), f
            self.pslbl.config(text="Patchset: " + os.path.basename(f))
            self.render()
        except Exception as e:
            messagebox.showerror("Patchset", str(e))

    def render(self):
        for w in self.listf.winfo_children():
            w.destroy()
        self.vars = {}
        if not self.ps:
            tk.Label(self.listf, text="Load a bin and a patchset.", bg=self.BG).pack(anchor="w")
            return
        d = self.d
        if d:
            v = ecutool.detect_version(d)
            hdr = f"Target: {v['family']} / {v['cal_ver']} ({len(d)} bytes)"
        else:
            hdr = "No bin loaded - load one above."
        tk.Label(self.listf, text=hdr, bg=self.BG, anchor="w").pack(fill="x", anchor="w")
        for p in self.ps.get("patches", []):
            comp = ecutool.patch_complete(p)
            applicable = True
            tags = []
            if d:
                ok, why = ecutool.patch_applies_to(d, p)
                tags.append("applies" if ok else "N/A: " + why)
                applicable = ok
            tags.append("verified" if p.get("verified") else "UNVERIFIED")
            tags.append("payload set" if comp else "TEMPLATE (no bytes)")
            if d and applicable and comp:
                bad = ecutool.patch_check_originals(d, p)
                tags.append("originals OK" if not bad else "ORIGINAL-MISMATCH @0x%X" % bad[0][0]["_off"])
            var = tk.IntVar()
            self.vars[p["id"]] = var
            state = "normal" if (comp and (not d or applicable)) else "disabled"
            tk.Checkbutton(self.listf, variable=var, state=state, bg=self.BG, anchor="w", justify="left",
                           wraplength=470,
                           text="%s  [%s]\n    %s" % (p["name"], " · ".join(tags), p.get("description", ""))
                           ).pack(fill="x", anchor="w")
        self.applybtn.config(state=("normal" if d else "disabled"))

    def apply(self):
        if not (self.d and self.ps):
            return
        sel = [pid for pid, var in self.vars.items() if var.get()]
        if not sel:
            return messagebox.showwarning("Patch", "Tick at least one patch.")
        try:
            new, report = ecutool.apply_patchset(self.d, self.ps, sel,
                                                 bool(self.force.get()), bool(self.mon.get()))
        except ValueError as e:
            self.parent.say("PATCH ABORT: " + str(e))
            self.status.config(text="Aborted")
            return messagebox.showerror("Patch aborted", str(e))
        out = filedialog.asksaveasfilename(
            title="Save patched bin", defaultextension=".bin",
            initialfile=os.path.splitext(os.path.basename(self.binpath))[0] + "_patched.bin",
            filetypes=[("Binary", "*.bin")])
        if not out:
            return
        if os.path.abspath(out) == os.path.abspath(self.binpath):
            return messagebox.showerror("Patch", "Output must differ from the input; the original is your backup.")
        open(out, "wb").write(new)
        self.parent.say("PATCH %s:" % os.path.basename(self.binpath))
        for line in report:
            self.parent.say("  " + line)
        self.parent.say("Saved " + out + "  SHA-256 " + hashlib.sha256(new).hexdigest())
        self.status.config(text="Patched OK")
        messagebox.showinfo("Patched", "Wrote:\n%s\n\nProgram/boot checksums fixed. Flashing stays a "
                            "separate bench/OBD step; keep your original as the backup." % out)


def accept_terms_once():
    """Show the disclaimer/privacy once, with two checkboxes; store acceptance."""
    if os.path.exists(ecutool.ACCEPT_MARK) or os.environ.get("ECUTOOL_ACCEPT_TERMS") == "1":
        return True
    win = tk.Tk(); win.title("BMW DME Toolbox — accept to continue"); win.resizable(False, False)
    msg = ("Disclaimer — USE AT YOUR OWN RISK\n\n"
           'Provided "AS IS", with no warranty. The author and GT Drones accept no '
           "responsibility and no liability for any damage or loss — bricked or non-starting "
           "ECUs, a desynchronised immobiliser (EWS/ISN), damaged chips or hardware, lost or "
           "incorrect data, or vehicle damage. Several features are experimental and unverified "
           "on real hardware. Only work on hardware you own or are authorised to work on, keep "
           "verified backups, and comply with all applicable laws (emissions and road-legality "
           "included).\n\n"
           "Privacy: files are processed locally and are never uploaded.\n"
           "Full text: DISCLAIMER.md and PRIVACY.md.")
    tk.Label(win, text=msg, justify="left", wraplength=470, padx=16, pady=12).pack()
    d, p, out = tk.IntVar(), tk.IntVar(), {"ok": False}
    btn = tk.Button(win, text="Accept & continue", state="disabled")
    def upd(*_): btn.config(state=("normal" if d.get() and p.get() else "disabled"))
    tk.Checkbutton(win, text="I accept the disclaimer — I use this at my own risk and the author / "
                   "GT Drones are not responsible for any damage", variable=d, command=upd,
                   wraplength=450, justify="left", anchor="w").pack(fill="x", padx=16, anchor="w")
    tk.Checkbutton(win, text="I have read the privacy statement", variable=p, command=upd,
                   anchor="w").pack(fill="x", padx=16, anchor="w")
    def ok():
        out["ok"] = True
        try: open(ecutool.ACCEPT_MARK, "w").write("accepted\n")
        except OSError: pass
        win.destroy()
    btn.config(command=ok); btn.pack(pady=12)
    win.protocol("WM_DELETE_WINDOW", win.destroy)  # closing the window = decline
    win.mainloop()
    return out["ok"]


if __name__ == "__main__":
    if accept_terms_once():
        App().mainloop()

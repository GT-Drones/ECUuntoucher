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
    "M5.2 - Bosch M44 4-cyl":   {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
    "M1.7 - E36 4-cyl":         {"proto": None,  "addr": None, "prog": "ch341a_spi", "chip": ""},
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
        for text, cmd in [("Inspect File...", self.inspect), ("Live Values", self.live),
                          ("Read Faults", self.faults)]:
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

    def live(self):
        a = types.SimpleNamespace(port=self.port.get().strip(), all=True)
        self.run_bg(lambda: self._capture(ecutool.cmd_live, a))

    def faults(self):
        if not messagebox.askyesno("Read faults", "Fault reading is experimental and has not been tested on a car.\nIt reads only; nothing is cleared.\n\nContinue?"):
            return
        a = types.SimpleNamespace(port=self.port.get().strip())
        self.run_bg(lambda: self._capture(ecutool.cmd_faults, a))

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

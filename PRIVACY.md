# Privacy statement

**BMW DME Toolbox** — last updated December 2026.

The toolbox is a single static web page. It is designed to run entirely on your
own device, and it is built so that your files never leave your computer. The
companion hardware in this repository — the bench EEPROM programmer and the
wireless live display — likewise keeps everything local: it talks only to the
chip or ECU in front of it, and the live display's Bluetooth link is encrypted
and reaches only the one screen you pair it with. Nothing is sent off-device.

## What the tool does with your data

- **Everything runs locally in your browser.** Dumps (`.bin`), map definitions
  (`.xdf`), and any file you open are read and edited in-page using the browser's
  own file APIs. They are **never uploaded** to any server, and there is no
  backend to upload them to.
- **No accounts, no analytics, no tracking, no cookies, no ads.** The page sets
  no tracking cookies and loads no third-party analytics or advertising scripts.
- **Notes** you type in the Notes tab are stored only in your browser's local
  storage, on your device, keyed by ECU type. They are not transmitted anywhere.
  Clearing your browser data removes them.
- **Serial / hardware access** (K-line cable, EEPROM programmer) uses the
  browser's Web Serial API and talks **only to the device you explicitly select**
  when the browser prompts you. No data from the ECU or chip is sent off-device;
  backups you create are saved straight to your own downloads folder.
- **Downloads** (edited files, backups) are produced in-browser and saved locally
  by you. The project never receives a copy.

## Hosting

The page is distributed as static files (e.g. via GitHub Pages). The static host
that serves the files may automatically log standard technical request data such
as IP address, timestamp and user-agent as part of delivering the page — this is
the host's logging, governed by the host's own privacy policy, and is outside the
control of this project. If you prefer to avoid even that, download the files and
open `index.html` locally; the tool works fully offline.

## Third-party data you supply

Some optional command-line features (`fault-text`, `hw-lookup`) read BMW data
files that **you** provide at run time (e.g. `MS420DS0.prg`, `HWNR.DA2`). These
are read from your own disk and are never bundled, uploaded or redistributed by
this project.

## Changes

This statement may be updated as the project changes. Material changes will be
reflected in this file in the repository history.

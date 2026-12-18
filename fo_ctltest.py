"""Control test harness for a new type: press an input event, see what changed.

For each step: simvars + screenshot before -> SetInputEvent -> wait -> simvars + screenshot after.
Prints the simvars that changed and the bounding box of the changed pixels (overlays masked out), and saves
a side-by-side crop to shots/ctl_<name>_<value>.png. Run with a Python that has Pillow + numpy
(C:/Python39/python.exe); the window (fo-window.cmd) must be running for `fo get` and `fo shot`.

    python fo_ctltest.py [--view pedestal] NAME VALUE [NAME VALUE ...]
"""
import os
import re
import subprocess
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fo_input import InputEvents  # noqa: E402

FO = os.path.join(HERE, "fo.cmd")
SHOT = os.path.join(HERE, "shots", "full.png")
SIMVARS = [
    ("ELECTRICAL MASTER BATTERY", "bool"), ("GENERAL ENG MASTER ALTERNATOR:1", "bool"),
    ("AVIONICS MASTER SWITCH", "bool"), ("ELECTRICAL MAIN BUS VOLTAGE", "volts"),
    ("LIGHT LANDING", "bool"), ("LIGHT NAV", "bool"), ("LIGHT STROBE", "bool"), ("LIGHT BEACON", "bool"),
    ("LIGHT TAXI", "bool"), ("LIGHT PANEL", "bool"),
    ("GENERAL ENG RPM:1", "rpm"), ("GENERAL ENG COMBUSTION:1", "bool"),
    ("GENERAL ENG THROTTLE LEVER POSITION:1", "percent"), ("GENERAL ENG MIXTURE LEVER POSITION:1", "percent"),
    ("GENERAL ENG PROPELLER LEVER POSITION:1", "percent"), ("PROP BETA:1", "degrees"),
    ("RECIP ENG LEFT MAGNETO:1", "bool"), ("RECIP ENG RIGHT MAGNETO:1", "bool"),
    ("GENERAL ENG FUEL PUMP SWITCH:1", "bool"), ("GENERAL ENG FUEL VALVE:1", "bool"),
    ("FUEL TANK SELECTOR:1", "number"), ("RECIP ENG COWL FLAP POSITION:1", "percent"),
    ("CANOPY OPEN", "percent"), ("EXIT OPEN:0", "percent"), ("PITOT HEAT", "bool"),
    ("BRAKE PARKING POSITION", "bool"), ("GEAR HANDLE POSITION", "bool"), ("GEAR TOTAL PCT EXTENDED", "percent"),
    ("FLAPS HANDLE INDEX", "number"), ("SPOILERS HANDLE POSITION", "percent"), ("ELEVATOR TRIM PCT", "percent"),
    ("TRANSPONDER STATE:1", "number"), ("TRANSPONDER CODE:1", "number"), ("TRANSPONDER IDENT:1", "bool"),
    ("COM ACTIVE FREQUENCY:1", "mhz"), ("COM STANDBY FREQUENCY:1", "mhz"), ("COM VOLUME:1", "percent"),
    ("KOHLSMAN SETTING MB:1", "millibars"), ("AUTOPILOT MASTER", "bool"),
]


def fo(cmd):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run(["cmd", "/c", FO, cmd], capture_output=True, env=env, cwd=HERE)
    return r.stdout.decode("utf-8", "replace").replace("\r", "")


def simvars():
    out = fo("; ".join(f'get "{n}" {u}' for n, u in SIMVARS))
    vals = {}
    for m in re.finditer(r"^(.+?) = (\S+)$", out, re.M):
        try:
            vals[m.group(1).strip()] = round(float(m.group(2)), 2)
        except ValueError:
            pass
    return vals


def shot():
    fo("shot full")
    im = np.asarray(Image.open(SHOT).convert("L"), dtype=np.int16)
    return im


def mask(a):
    """Blank out moving / overlay areas: compass (top left), dev overlay (top right), bottom data bar."""
    h, w = a.shape
    a = a.copy()
    a[: int(h * 0.31), : int(w * 0.16)] = 0
    a[: int(h * 0.52), int(w * 0.79):] = 0
    a[int(h * 0.94):, :] = 0
    return a


def blocks(d, cell=40):
    h, w = d.shape
    h2, w2 = h // cell * cell, w // cell * cell
    return d[:h2, :w2].reshape(h2 // cell, cell, w2 // cell, cell).sum(axis=(1, 3))


def diff_box(a, b, noise=None, thr=40, cell=40, min_cell=25):
    """Box around the 40-px cells that changed (cells that also changed with no action - `noise` - are ignored)."""
    c = blocks(np.abs(mask(a) - mask(b)) > thr, cell)
    if noise is not None:
        n = blocks(np.abs(mask(noise[0]) - mask(noise[1])) > thr // 2, cell) > 3
        # dilate the noise by one cell
        n2 = n.copy()
        n2[1:] |= n[:-1]; n2[:-1] |= n[1:]; n2[:, 1:] |= n[:, :-1]; n2[:, :-1] |= n[:, 1:]
        c[n2] = 0
    hot = c >= min_cell
    if not hot.any():
        return None, int(hot.sum())
    ys, xs = np.nonzero(hot)
    return (int(xs.min() * cell), int(ys.min() * cell), int((xs.max() + 1) * cell),
            int((ys.max() + 1) * cell)), int(hot.sum())


def step(ie, name, value, wait=1.5):
    a0 = shot()
    s0, a = simvars(), shot()
    ie.set(name, value)
    time.sleep(wait)
    s1, b = simvars(), shot()
    changed = {k: (s0.get(k), s1[k]) for k in s1 if s0.get(k) is not None and abs(s1[k] - s0[k]) > 0.01
               and k not in ("GENERAL ENG RPM:1", "ELECTRICAL MAIN BUS VOLTAGE")}
    rpm = (s0.get("GENERAL ENG RPM:1"), s1.get("GENERAL ENG RPM:1"))
    if rpm[0] is not None and rpm[1] is not None and abs(rpm[1] - rpm[0]) > 300:
        changed["GENERAL ENG RPM:1"] = rpm
    box, npx = diff_box(a, b, noise=(a0, a))
    try:
        rv = ie.get(name, timeout=1.0)
    except Exception:
        rv = "?"
    if box:
        x0, y0, x1, y1 = box
        pad = 40
        x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
        x1, y1 = min(a.shape[1], x1 + pad), min(a.shape[0], y1 + pad)
        ca = Image.fromarray(a[y0:y1, x0:x1].clip(0, 255).astype("uint8"))
        cb = Image.fromarray(b[y0:y1, x0:x1].clip(0, 255).astype("uint8"))
        sheet = Image.new("L", (ca.width * 2 + 10, ca.height), 255)
        sheet.paste(ca, (0, 0))
        sheet.paste(cb, (ca.width + 10, 0))
        sheet.thumbnail((1400, 700))
        sheet.save(os.path.join(HERE, "shots", f"ctl_{name}_{value:g}.png"))
    print(f"{name} = {value:g} | read back {rv} | cells {npx} box {box} | simvars {changed or '-'}", flush=True)
    return changed, box


def main(argv):
    if argv[:1] == ["--view"]:
        print(fo(f"look {argv[1]} stay").strip().splitlines()[-1])
        argv = argv[2:]
        time.sleep(1.0)
    ie = InputEvents()
    ie.refresh()
    for i in range(0, len(argv) - 1, 2):
        step(ie, argv[i], float(argv[i + 1]))


if __name__ == "__main__":
    main(sys.argv[1:])

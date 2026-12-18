"""
CJ4 Copilot - virtual first officer for MSFS 2024 (SimConnect).

Callouts (English, Windows TTS) + optional actions: gear, flaps, landing lights.
Console commands while running:
    v 104 108 117   set V1 VR V2
    min 250         set minimums (feet AGL)
    auto on|off     enable/disable actions (gear/flaps/lights)
    voice on|off    mute/unmute
    status          print current values
    q               quit
"""
import argparse
import base64
import logging
import subprocess
import sys
import threading
import time

from SimConnect import SimConnect, Request, Event

logging.basicConfig(level=logging.CRITICAL)


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ---------------------------------------------------------------- voice
class Voice:
    def __init__(self, voice_name, rate):
        self.enabled = True
        script = f"""
$ProgressPreference = 'SilentlyContinue'
[Console]::InputEncoding = New-Object System.Text.UTF8Encoding $false
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {{ $s.SelectVoice('{voice_name}') }} catch {{}}
$s.Rate = {int(rate)}
while ($true) {{
  $l = [Console]::In.ReadLine()
  if ($l -eq $null) {{ break }}
  if ($l.StartsWith('!')) {{ $s.SpeakAsyncCancelAll(); $l = $l.Substring(1) }}
  if ($l) {{ [void]$s.SpeakAsync($l) }}
}}
"""
        enc = base64.b64encode(script.encode("utf-16-le")).decode()
        self.p = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", enc],
            stdin=subprocess.PIPE, text=True, encoding="utf-8",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def say(self, text, urgent=False):
        if not self.enabled or self.p.poll() is not None:
            return
        try:
            self.p.stdin.write(("!" if urgent else "") + text + "\n")
            self.p.stdin.flush()
        except OSError:
            pass

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=3)
        except Exception:
            self.p.kill()


# ---------------------------------------------------------------- sim
VARS = {
    "on_ground": ("SIM ON GROUND", "Bool"),
    "ias": ("AIRSPEED INDICATED", "Knots"),
    "gs": ("GROUND VELOCITY", "Knots"),
    "vs": ("VERTICAL SPEED", "Feet per minute"),
    "alt": ("INDICATED ALTITUDE", "Feet"),
    "ra": ("PLANE ALT ABOVE GROUND MINUS CG", "Feet"),
    "gear": ("GEAR HANDLE POSITION", "Bool"),
    "retractable": ("IS GEAR RETRACTABLE", "Bool"),
    "flaps": ("FLAPS HANDLE INDEX", "Number"),
    "ap_alt": ("AUTOPILOT ALTITUDE LOCK VAR", "Feet"),
    "g": ("G FORCE", "GForce"),
    "lights": ("LIGHT LANDING", "Bool"),
}
REQUIRED = ("on_ground", "ias", "vs", "alt", "ra")


class Sim:
    def __init__(self):
        self.sm = SimConnect()
        self.req = {k: Request((n.encode(), u.encode()), self.sm, _time=0, _attemps=20)
                    for k, (n, u) in VARS.items()}
        self.td_req = Request((b"PLANE TOUCHDOWN NORMAL VELOCITY", b"Feet per second"),
                              self.sm, _time=0, _attemps=20)
        self.events = {}

    def read(self):
        d = {k: r.value for k, r in self.req.items()}
        if any(d[k] is None for k in REQUIRED):
            return None
        for k in ("gear", "retractable", "flaps", "lights", "on_ground"):
            d[k] = int(round(d[k] or 0))
        d["g"] = d["g"] or 1.0
        d["gs"] = d["gs"] or 0.0
        return d

    def touchdown_fpm(self):
        v = self.td_req.value
        return None if v is None else abs(v) * 60.0

    def send(self, name):
        ev = self.events.get(name)
        if ev is None:
            ev = self.events[name] = Event(name.encode(), self.sm)
        ev()

    def close(self):
        try:
            self.sm.exit()
        except Exception:
            pass


# ---------------------------------------------------------------- copilot
class Copilot:
    def __init__(self, a, sim, voice):
        self.a, self.sim, self.voice = a, sim, voice
        self.prev = None
        self.airborne = False
        self.climb_out = False          # after liftoff / go-around until flaps up
        self.departure = False          # after liftoff until 3 000 ft AGL or approach config: no approach logic
        self.pos_rate_done = False
        self.flaps_up_done = False
        self.to_called = set()
        self.landed = False             # on rollout after a landing
        self.rollout_flaps_done = False
        self.td_time = None
        self.td_fpm = None
        self.td_maxg = 0.0
        self.min_ra = None
        self.gear_down_done = False
        self.alt_armed = False
        self.alt_target = None
        self.last_warn = {}
        self.band_armed = {}            # (altitude, "up"|"down") -> a crossing call is armed (hysteresis)
        self.build_ra_calls()

    # -- helpers
    def build_ra_calls(self):
        m = self.a.minimums
        calls = [(2500, "twenty five hundred"), (1000, "one thousand"), (500, "five hundred"),
                 (100, "one hundred"), (50, "fifty"), (40, "forty"), (30, "thirty"),
                 (20, "twenty"), (10, "ten")]
        calls = [c for c in calls if abs(c[0] - m) > 25 and abs(c[0] - (m + 100)) > 25]
        calls += [(m + 100, "approaching minimums"), (m, "minimums")]
        self.ra_calls = sorted(calls, reverse=True)
        self.ra_armed = {h: True for h, _ in self.ra_calls}

    def say(self, text, ru=None, urgent=False):
        log(f"🗣  {text}" + (f"   ({ru})" if ru else ""))
        self.voice.say(text, urgent)

    def glider(self):
        """No engine: no gear up on the tow, no go-around, no 'add power' advice (the window overrides this with
        the sim's ENGINE TYPE as well)."""
        return getattr(self.a, "engine", "") == "none"

    def heli(self):
        """Helicopter: its own callouts (heli_step). The window overrides this with the sim's CATEGORY."""
        return False

    def vtol(self):
        """An airplane that hovers (profile vtol: the Midnight eVTOL) - flown by the helicopter rules here."""
        return bool(getattr(self.a, "vtol", False))

    def act(self, event, text, ru):
        if self.a.auto:
            self.sim.send(event)
            self.say(text, ru + " — выполнено")
        else:
            self.say(text, ru)

    def warn(self, key, text, ru, every=5.0):
        now = time.time()
        if now - self.last_warn.get(key, 0) >= every:
            self.last_warn[key] = now
            self.say(text, ru, urgent=True)

    @staticmethod
    def crossed_up(prev, cur, x):
        return prev < x <= cur

    @staticmethod
    def crossed_down(prev, cur, x):
        return prev > x >= cur

    BAND = 300      # ft: a crossing call re-arms only after the aircraft is this far on the other side

    def crossing(self, prev, cur, x):
        """'up' / 'down' / None: an altitude crossing that is called once. KSFO-KLAX 09.12: the AP held 10 000 ft
        within a few feet and "TEN THOUSAND, LANDING LIGHTS ON" came three times a second (lights switched x3)."""
        memo = getattr(self, "_cross_memo", None)
        if memo is None or memo[0] != (prev, cur):      # one answer per altitude per step (TA = TL = 18 000)
            memo = self._cross_memo = ((prev, cur), {})
        if x in memo[1]:
            return memo[1][x]
        memo[1][x] = way = self._crossing(prev, cur, x)
        return way

    def _crossing(self, prev, cur, x):
        arm = self.band_armed
        if cur < x - self.BAND:
            arm[(x, "up")] = True
        if cur > x + self.BAND:
            arm[(x, "down")] = True
        for way, hit in (("up", self.crossed_up(prev, cur, x)), ("down", self.crossed_down(prev, cur, x))):
            if hit and arm.get((x, way), True):
                arm[(x, "up")] = arm[(x, "down")] = False
                return way
        return None

    def transition(self):
        """(TA, TL) in use; the window overrides this with the region / the captain's «fo ta»."""
        return self.a.ta, self.a.tl

    def fl100_lights(self):
        """Landing lights off / on at 10 000 ft. The window calls the setting fl100_lights ("lights" in the window
        cfg is the aircraft profile's light switches); this console tool keeps --no-lights."""
        v = getattr(self.a, "fl100_lights", None)
        if v is None:
            v = getattr(self.a, "lights", True)
        return bool(v) and not isinstance(v, dict)

    def landing_lights(self, d):
        """True / False, or None when the aircraft does not report its landing light switch."""
        return bool(d["lights"])

    def touchdown_report(self, d, now):
        """After the G peak settles."""
        if self.td_time is not None and not getattr(self, "td_announced", True):
            self.td_maxg = max(self.td_maxg, d["g"])
            if now - self.td_time > 1.5:
                self.td_announced = True
                f = self.td_fpm
                rating, ru = (("butter", "масло") if f < 120 else
                              ("smooth", "мягко") if f < 240 else
                              ("firm", "жёстковато") if f < 400 else
                              ("hard landing", "жёстко") if f < 600 else
                              ("very hard landing", "очень жёстко"))
                self.say(f"touchdown, {int(round(f))} feet per minute, {rating}",
                         f"касание {int(round(f))} ft/min, {self.td_maxg:.2f} G — {ru}")

    HELI_OFF = 2.0      # s off the ground before it counts as a liftoff (light on the skids it hops)

    def heli_step(self, d, p, now):
        """Helicopter: no V1 / rotate, no gear / flaps / go-around / minimums - a hover goes up and down all the time.
        Left: liftoff, touchdown report, height callouts in a descent, VNE (it drops with altitude)."""
        a = self.a
        if d["on_ground"]:
            self.off_at = None
            if not p["on_ground"] and self.airborne:
                self.airborne = False
                self.td_time, self.td_announced = now, False
                self.td_fpm = self.sim.touchdown_fpm() or abs(p["vs"])
                self.td_maxg = d["g"]
            self.touchdown_report(d, now)
            return
        if not self.airborne:
            if getattr(self, "off_at", None) is None:
                self.off_at = now
            elif now - self.off_at >= self.HELI_OFF:
                self.airborne = True
                log("Отрыв")
        ra, vs, ias = d["ra"], d["vs"], d["ias"]
        if vs < -150:
            for h, txt in self.ra_calls:
                if h <= 500 and "minimums" not in txt and self.ra_armed[h] and self.crossed_down(p["ra"], ra, h):
                    self.ra_armed[h] = False
                    self.say(txt, f"{h} ft", urgent=h <= 100)
        for h, _ in self.ra_calls:
            if not self.ra_armed[h] and ra > h + max(20, h * 0.2):
                self.ra_armed[h] = True
        vne = getattr(a, "vne", 0)
        if vne:
            vne -= getattr(a, "vne_per_1000", 0) * max(d["alt"], 0) / 1000.0
            if ias > vne or (ias > p["ias"] and ias > vne - 5):
                self.warn("vne", "overspeed", f"IAS {ias:.0f} — VNE {vne:.0f}, ручку плавно на себя", every=4)

    # -- main step
    def step(self, d):
        p = self.prev
        self.prev = d
        if p is None:
            self.airborne = not d["on_ground"]
            log("Состояние: " + ("в воздухе" if self.airborne else "на земле"))
            return
        a = self.a
        now = time.time()
        retract = d["retractable"] == 1
        glider = self.glider()

        # ---------- discontinuity (flight loading, slew, skip): values jump between two 0.1 s samples.
        # Without this the loading screen produced "eighty knots / V1 / rotate" at the gate.
        if abs(d["ias"] - p["ias"]) > 25 or abs(d["alt"] - p["alt"]) > 1500:
            self.airborne = not d["on_ground"]
            self.landed = False
            self.climb_out = False
            self.departure = False
            self.td_time = None
            self.min_ra = None
            self.to_called = {80, a.v1, a.vr} if d["on_ground"] and d["ias"] >= 30 else set()
            for h, _ in self.ra_calls:
                self.ra_armed[h] = d["ra"] > h
            return

        if self.heli() or self.vtol():
            self.heli_step(d, p, now)
            return

        # ---------- liftoff / touchdown transitions
        if p["on_ground"] and not d["on_ground"] and d["ias"] > 40:
            bounce = self.td_time is not None and now - self.td_time < 5
            self.airborne = True
            self.landed = False
            if bounce:
                self.say("bounce", "козление")
            else:
                self.climb_out = True
                self.departure = True
                self.pos_rate_done = False
                self.flaps_up_done = False
                self.min_ra = None
                self.gear_down_done = False
                log("Отрыв")
            self.td_time = None

        if not p["on_ground"] and d["on_ground"] and self.airborne:
            self.airborne = False
            self.climb_out = False
            self.departure = False
            self.landed = True
            self.rollout_flaps_done = False
            self.td_time = now
            self.td_fpm = self.sim.touchdown_fpm() or abs(p["vs"])
            self.td_maxg = d["g"]
            self.td_announced = False

        self.touchdown_report(d, now)

        # ---------- ground: takeoff roll & rollout
        if d["on_ground"]:
            if d["ias"] < 30:
                self.to_called.clear()
            if not self.landed:
                for spd, txt in ((80, "eighty knots"), (a.v1, "vee one"), (a.vr, "rotate")):
                    if spd not in self.to_called and self.crossed_up(p["ias"], d["ias"], spd):
                        self.to_called.add(spd)
                        self.say(txt, {"eighty knots": "80 узлов", "vee one": "V1",
                                       "rotate": "подъём носа"}[txt], urgent=True)
            else:
                if self.crossed_down(p["ias"], d["ias"], 60):
                    self.say("sixty knots", "60 узлов")
                if (d["gs"] < 30 and not self.rollout_flaps_done and d["flaps"] > 0
                        and self.td_time is not None and now - self.td_time > 5):
                    self.rollout_flaps_done = True
                    self.act("FLAPS_UP", "flaps up", "закрылки убраны")
                if d["gs"] < 5:
                    self.landed = False      # parked / ready for next takeoff
            return

        # ---------- airborne
        ra, vs, ias = d["ra"], d["vs"], d["ias"]

        # positive rate, gear up (a glider on the tow: the pilot raises the gear when he decides)
        if self.climb_out and not self.pos_rate_done and vs > 300 and ra > 30 and not glider:
            self.pos_rate_done = True
            if retract and d["gear"] == 1:
                self.act("GEAR_UP", "positive rate, gear up", "положительная вертикальная, шасси убраны")
            else:
                self.say("positive rate", "положительная вертикальная")

        # departure ends at 3 000 ft AGL, or when the crew configures for landing again (gear down / flaps out
        # after they were up). EDRZ 07.12: a VS dip over rising terrain at RA 840 gave "gear not down" + "go around".
        if self.departure:
            if d["flaps"] == 0 and p["flaps"] == 0:
                self.dep_clean = True
            if (ra > 3000 or (getattr(self, "dep_clean", False) and d["flaps"] > 0 and p["flaps"] > 0)
                    or (retract and d["gear"] == 1 and p["gear"] == 0)):
                self.departure = False
        else:
            self.dep_clean = False

        # flaps: one-sample spikes of FLAPS HANDLE INDEX (EDRZ 07.12: "flaps up" + "flap speed" at 248 kt clean)
        # are ignored - act only on a value seen twice in a row
        flaps = d["flaps"] if d["flaps"] == p["flaps"] else min(d["flaps"], p["flaps"])
        # flaps up on climb-out at VT (FMC flap retraction speed), or early, with a margin, if the speed runs
        # towards VFE at low height. EDRZ 07.12: retracted at 137 kt with VT 140 -> "low speed".
        # an aircraft without a profile has no VFE / VLE / V2 (0 or []): no limit warnings, no automatic flaps up
        vfe_now = a.vfe[min(flaps, len(a.vfe)) - 1] if flaps >= 1 and a.vfe else 999
        vt = max(a.v2 + 10, getattr(a, "vt", 0) or 0) if a.v2 or getattr(a, "vt", 0) else 0
        if (self.climb_out and not self.flaps_up_done and flaps > 0 and vs > 0 and getattr(a, "auto_flaps", True)
                and ((vt and ra > a.flaps_up_agl and ias >= vt) or (ra > 100 and ias >= vfe_now - 12))):
            self.flaps_up_done = True
            self.act("FLAPS_UP", "flaps up", "закрылки убраны")
        if self.climb_out and (ra > 3000 or vs < -500 or (self.flaps_up_done and d["flaps"] == 0)):
            self.climb_out = False

        # speed limits: warn 5 kt before the limit while accelerating, and always above it
        accel = ias - p["ias"] > 0
        if a.vle and retract and d["gear"] == 1 and (ias > a.vle or (accel and ias > a.vle - 5)):
            self.warn("gear_spd", "gear speed", f"IAS {ias:.0f} — предел шасси {a.vle}, РУД назад")
        if flaps >= 1 and (ias > vfe_now or (accel and ias > vfe_now - 5)):
            self.warn("flap_spd", "flap speed", f"IAS {ias:.0f} — предел закрылков {vfe_now}, РУД назад")
        vne = getattr(a, "vne", 0)
        if vne and (ias > vne or (accel and ias > vne - 5)):
            self.warn("vne", "overspeed", f"IAS {ias:.0f} — VNE {vne}, "
                      + ("тангаж вверх, щитки" if glider else "РУД назад"), every=4)

        # 10,000 ft and transition (once per crossing: see crossing())
        way = self.crossing(p["alt"], d["alt"], 10000)
        ll = self.landing_lights(d)         # None = unknown (switch type): just set it
        if way == "up":
            if a.auto and self.fl100_lights() and ll is not False:
                self.sim.send("LANDING_LIGHTS_OFF")
                self.say("ten thousand, landing lights off", "10 000, посадочные фары выключены")
            else:
                self.say("ten thousand", "10 000")
        elif way == "down":
            if a.auto and self.fl100_lights() and not ll:
                self.sim.send("LANDING_LIGHTS_ON")
                self.say("ten thousand, landing lights on", "10 000, посадочные фары включены")
            else:
                self.say("ten thousand", "10 000")
        # with the FO window's routine on, the window sets BARO itself and reports it
        routine = getattr(a, "routine", False)
        ta, tl = self.transition()
        if ta and not routine and self.crossing(p["alt"], d["alt"], ta) == "up":
            self.say("transition altitude, set standard", f"высота перехода {ta}: поставь STD")
        if tl and not routine and self.crossing(p["alt"], d["alt"], tl) == "down":
            self.say("transition level, set Q N H", f"эшелон перехода: поставь QNH")

        # one thousand to go
        tgt = d["ap_alt"]
        if tgt is not None and tgt > 100:      # ALT SEL 0 (no AP, glider): "one thousand to go" below 1 000 ft MSL
            if self.alt_target is None or abs(tgt - self.alt_target) > 50:
                self.alt_target = tgt
                self.alt_armed = abs(tgt - d["alt"]) > 1100
            dist = tgt - d["alt"]
            if abs(dist) > 1100:
                self.alt_armed = True
            elif self.alt_armed and abs(dist) <= 1000 and dist * vs > 0 and abs(vs) > 300:
                self.alt_armed = False
                self.say("one thousand to go", f"1000 до заданной высоты {int(tgt)}")

        # approach: radio callouts. EDRZ 09.12: "approaching minimums" in level flight 1 500 ft over hills (VS
        # wobbling around -200 as RA fell over rising ground) - a real descent only
        if not self.climb_out and not self.departure and vs < -300:
            for h, txt in self.ra_calls:
                if self.ra_armed[h] and self.crossed_down(p["ra"], ra, h):
                    self.ra_armed[h] = False
                    self.say(txt, f"{h} ft", urgent=h <= 100)
        for h, _ in self.ra_calls:
            if not self.ra_armed[h] and ra > h + max(100, h * 0.2):
                self.ra_armed[h] = True

        # approach: gear
        if not self.climb_out and not self.departure and retract and not glider and vs < -300 and d["gear"] == 0:
            if (a.auto_gear_down and not self.gear_down_done and ra < a.gear_down_agl
                    and ias <= a.vle and d["flaps"] >= 1):
                self.gear_down_done = True
                self.act("GEAR_DOWN", "gear down", "шасси выпущены")
            elif ra < 1000:
                self.warn("gear", "gear not down", "ШАССИ НЕ ВЫПУЩЕНЫ", every=4)
        if ra > 2500:
            self.gear_down_done = False

        # go-around (not a glider: low down it sinks, then climbs in a thermal - that is not a go-around)
        if not self.climb_out and not self.departure and not glider:
            if ra < 1500 and (vs < -300 or self.min_ra is not None):
                self.min_ra = ra if self.min_ra is None else min(self.min_ra, ra)
            elif ra > 3000:
                self.min_ra = None
            if self.min_ra is not None and vs > 500 and ra > self.min_ra + 100:
                self.min_ra = None
                self.climb_out = True
                self.pos_rate_done = True
                self.flaps_up_done = False
                self.gear_down_done = False
                self.say("go around", "уход на второй круг")
                if a.auto and d["flaps"] >= 2 and getattr(a, "auto_flaps", True):
                    self.sim.send("FLAPS_DECR")
                    labels = getattr(a, "flap_labels", None) or []
                    name = labels[d["flaps"] - 1] if d["flaps"] - 1 < len(labels) else ""
                    self.say(f"flaps {name}".strip(), f"закрылки {name or 'на одно положение'}")
                if retract and d["gear"] == 1:
                    self.act("GEAR_UP", "positive rate, gear up", "шасси убраны")


# ---------------------------------------------------------------- console
def console(cp, stop):
    for line in sys.stdin:
        w = line.strip().lstrip("﻿").lower().split()
        if not w:
            continue
        try:
            if w[0] in ("q", "quit", "exit"):
                stop.set()
                return
            if w[0] == "v" and len(w) == 4:
                cp.a.v1, cp.a.vr, cp.a.v2 = map(int, w[1:])
                log(f"V1 {cp.a.v1}  VR {cp.a.vr}  V2 {cp.a.v2}")
            elif w[0] == "min" and len(w) == 2:
                cp.a.minimums = int(w[1])
                cp.build_ra_calls()
                log(f"Минимумы {cp.a.minimums} ft")
            elif w[0] == "auto" and len(w) == 2:
                cp.a.auto = w[1] == "on"
                log("Действия (шасси/закрылки/фары): " + ("ВКЛ" if cp.a.auto else "ВЫКЛ, только колбэки"))
            elif w[0] == "voice" and len(w) == 2:
                cp.voice.enabled = w[1] == "on"
                log("Голос " + ("вкл" if cp.voice.enabled else "выкл"))
            elif w[0] == "status":
                d = cp.prev or {}
                log("  ".join(f"{k}={v:.0f}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()))
            else:
                log("Команды: v 104 108 117 | min 250 | auto on/off | voice on/off | status | q")
        except ValueError:
            log("Не понял числа")


def main():
    ap = argparse.ArgumentParser(description="CJ4 virtual first officer")
    ap.add_argument("--v1", type=int, default=104)
    ap.add_argument("--vr", type=int, default=108)
    ap.add_argument("--v2", type=int, default=117)
    ap.add_argument("--vle", type=int, default=200, help="max speed with gear down")
    ap.add_argument("--vfe", default="200,161", help="max speed per flap index, comma separated")
    ap.add_argument("--minimums", type=int, default=200)
    ap.add_argument("--flaps-up-agl", type=int, default=400)
    ap.add_argument("--gear-down-agl", type=int, default=1500)
    ap.add_argument("--ta", type=int, default=5000, help="transition altitude, 0 = off")
    ap.add_argument("--tl", type=int, default=7000, help="transition level (descending), 0 = off")
    ap.add_argument("--no-auto", dest="auto", action="store_false", help="callouts only, no actions")
    ap.add_argument("--no-auto-gear-down", dest="auto_gear_down", action="store_false")
    ap.add_argument("--no-lights", dest="lights", action="store_false")
    ap.add_argument("--voice", default="Microsoft David Desktop")
    ap.add_argument("--rate", type=int, default=2)
    a = ap.parse_args()
    a.vfe = [int(x) for x in a.vfe.split(",")]

    log(f"CJ4 Copilot. V1 {a.v1} VR {a.vr} V2 {a.v2}, минимумы {a.minimums} ft, "
        f"действия {'ВКЛ' if a.auto else 'ВЫКЛ'}. Команды: v / min / auto / voice / status / q")
    voice = Voice(a.voice, a.rate)
    stop = threading.Event()
    sim = None
    try:
        while sim is None and not stop.is_set():
            try:
                sim = Sim()
            except Exception:
                log("Жду симулятор...")
                time.sleep(5)
        log("Подключено к MSFS")
        voice.say("first officer ready")
        cp = Copilot(a, sim, voice)
        threading.Thread(target=console, args=(cp, stop), daemon=True).start()
        misses = 0
        while not stop.is_set():
            t0 = time.time()
            d = sim.read()
            if d is None:
                misses += 1
                if misses == 50:
                    log("Нет данных от симулятора (меню / загрузка / сим закрыт?)")
            else:
                if misses >= 50:
                    log("Данные снова идут")
                misses = 0
                cp.step(d)
            time.sleep(max(0.0, 0.1 - (time.time() - t0)))
    except KeyboardInterrupt:
        pass
    finally:
        log("Выход")
        voice.close()
        if sim:
            sim.close()
        # os._exit avoids hanging on the library's dispatch thread
        import os
        os._exit(0)


if __name__ == "__main__":
    main()

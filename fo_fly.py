"""Takeoff by the first officer (the captain handed over the aircraft: Draco X, 2026-12-12).

A closed loop with its own SimConnect connection, ~30 Hz: chat commands lag by seconds, so stick and rudder can
only be flown from here. What it does:
  1. Brake off, a slow roll; learns which way the rudder axis yaws the aircraft (a short pulse at 3-10 kt GS).
  2. Takeoff power by torque, heading held on the runway line with the rudder, pitch from 40 kt IAS.
  3. Airborne above LIFT_AP_AGL: stick neutral, AP on, HDG on the runway heading, VS up, YD; flaps up in steps.
It stops after flap retraction (or on the stop file) and leaves the AP flying.
Abort on the ground (stop file, heading off > 20 deg, no liftoff by 75 kt): idle, brakes, parking brake.

    python fo_fly.py takeoff [--torque 90] [--pitch 8] [--vs 700]
    stop: create the file .fo_fly_stop in the project folder.
Axis signs (Draco X, ground test 12.12): AXIS_*_SET -8000 -> *_POSITION +0.49; elevator: negative = nose up.
PLANE PITCH DEGREES: negative = nose up. The rudder sign is learned, not assumed.
"""
import argparse
import math
import os
import sys
import time

from fo_core import SimClient

HERE = os.path.dirname(os.path.abspath(__file__))
STOP = os.path.join(HERE, ".fo_fly_stop")
FULL = 16383
LIFT_AP_AGL = 25

VARS = [
    ("ground", "SIM ON GROUND", "Bool", "f"),
    ("ias", "AIRSPEED INDICATED", "Knots", "f"),
    ("gs", "GROUND VELOCITY", "Knots", "f"),
    ("hdg", "PLANE HEADING DEGREES MAGNETIC", "Degrees", "f"),
    ("hdg_t", "PLANE HEADING DEGREES TRUE", "Degrees", "f"),
    ("pitch", "PLANE PITCH DEGREES", "Degrees", "f"),
    ("bank", "PLANE BANK DEGREES", "Degrees", "f"),
    ("agl", "PLANE ALT ABOVE GROUND", "Feet", "f"),
    ("vs", "VERTICAL SPEED", "Feet per minute", "f"),
    ("lat", "PLANE LATITUDE", "Degrees", "f"),
    ("lon", "PLANE LONGITUDE", "Degrees", "f"),
    ("trq", "TURB ENG MAX TORQUE PERCENT:1", "Percent", "f"),
    ("thr", "GENERAL ENG THROTTLE LEVER POSITION:1", "Percent", "f"),
    ("ap", "AUTOPILOT MASTER", "Bool", "f"),
    ("pbrake", "BRAKE PARKING POSITION", "Bool", "f"),
    ("flaps", "FLAPS HANDLE INDEX", "Number", "f"),
]


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


class Fly:
    def __init__(self, args):
        self.a = args
        self.c = SimClient(VARS)
        if not self.c.open(b"FO Fly"):
            sys.exit("нет связи с симулятором")
        self.s = {}
        self.t_last = time.time()
        self.hdg_prev = None
        self.hdg_rate = 0.0
        self.pitch_prev = None
        self.pitch_rate = 0.0
        self.rud_sign = None
        self.thr = 0.0
        self.log_t = 0.0

    # ---------------------------------------------------------------- io
    def ev(self, name, value=0):
        self.c.event(name, int(value))

    def tick(self):
        """Wait for a fresh frame (max 0.1 s), update rates. Returns dt."""
        t_end = time.time() + 0.1
        while time.time() < t_end:
            if self.c.poll():
                break
            time.sleep(0.005)
        if not self.c.connected:
            sys.exit("связь с симулятором потеряна")
        self.s = self.c.state
        now = time.time()
        dt = max(1e-3, now - self.t_last)
        self.t_last = now
        h, p = self.s["hdg"], -self.s["pitch"]
        if self.hdg_prev is not None:
            self.hdg_rate += (wrap(h - self.hdg_prev) / dt - self.hdg_rate) * min(1.0, dt / 0.25)
            self.pitch_rate += ((p - self.pitch_prev) / dt - self.pitch_rate) * min(1.0, dt / 0.2)
        self.hdg_prev, self.pitch_prev = h, p
        return dt

    def log(self, msg, force=False):
        now = time.time()
        if force or now - self.log_t >= 1.0:
            self.log_t = now
            s = self.s
            print(f"{time.strftime('%H:%M:%S')} {msg} | IAS {s.get('ias', 0):.0f} GS {s.get('gs', 0):.0f} "
                  f"HDG {s.get('hdg', 0):.0f} pitch {-s.get('pitch', 0):+.1f} bank {s.get('bank', 0):+.1f} "
                  f"AGL {s.get('agl', 0):.0f} VS {s.get('vs', 0):+.0f} TRQ {s.get('trq', 0):.0f} thr {s.get('thr', 0):.0f} "
                  f"flaps {s.get('flaps', 0):.0f} AP {s.get('ap', 0):.0f}", flush=True)

    def elevator(self, up):          # up: +1 = full nose up
        self.ev("AXIS_ELEVATOR_SET", -clamp(up, -1, 1) * FULL)

    def rudder_raw(self, r):
        self.ev("AXIS_RUDDER_SET", -clamp(r, -1, 1) * FULL)

    def rudder(self, right):         # right: +1 = full yaw right (needs the learned sign)
        self.rudder_raw(right * self.rud_sign)

    def throttle(self, pct):
        self.thr = clamp(pct, 0, 100)
        self.ev("THROTTLE_SET", self.thr / 100 * FULL)

    def stopped(self):
        return os.path.exists(STOP)

    # ---------------------------------------------------------------- helpers
    def xtrack_m(self):
        """Metres right (+) of the runway line through the start point."""
        s = self.s
        dn = (s["lat"] - self.lat0) * 111195.0
        de = (s["lon"] - self.lon0) * 111195.0 * math.cos(math.radians(self.lat0))
        b = math.radians(self.rwy_t)
        return -dn * math.sin(b) + de * math.cos(b)

    def steer(self, dt, extra_kp=1.0):
        """Rudder for the runway heading + line. Gain falls with speed (rudder bites harder)."""
        xt = self.xtrack_m()
        target = self.rwy - clamp(xt * 0.8, -8, 8)
        err = wrap(target - self.s["hdg"])
        k = clamp(35.0 / max(self.s["ias"], self.s["gs"], 10), 0.35, 1.5)
        r = k * (0.09 * extra_kp * err - 0.06 * self.hdg_rate)
        self.rudder(clamp(r, -1, 1))
        return err, xt

    def power_to(self, trq_target, dt):
        trq = self.s["trq"]
        if trq > trq_target + 6:
            self.throttle(self.thr - 25 * dt)
        elif trq < trq_target - 2:
            self.throttle(self.thr + 12 * dt)
        elif trq > trq_target + 1:
            self.throttle(self.thr - 6 * dt)

    def abort(self, why):
        self.log(f"ОТМЕНА ВЗЛЁТА: {why}", force=True)
        self.throttle(0)
        self.elevator(0.3)
        t0 = time.time()
        while time.time() - t0 < 30:
            dt = self.tick()
            if self.rud_sign is not None:
                self.steer(dt)
            self.ev("BRAKES")
            if self.s["gs"] < 2:
                break
        self.rudder_raw(0)
        self.elevator(0)
        if self.s["pbrake"] < 0.5:
            self.ev("PARKING_BRAKES")
        self.log("стоим", force=True)
        sys.exit(1)

    # ---------------------------------------------------------------- phases
    def takeoff(self):
        a = self.a
        if os.path.exists(STOP):
            os.remove(STOP)
        self.tick()
        s = self.s
        if s["ground"] < 0.5:
            sys.exit("уже в воздухе")
        self.rwy, self.rwy_t = s["hdg"], s["hdg_t"]
        self.lat0, self.lon0 = s["lat"], s["lon"]
        self.thr = s["thr"]
        self.log(f"СТАРТ: курс ВПП {self.rwy:.0f}, закрылки {s['flaps']:.0f}", force=True)

        # 1. brake off, slow roll, learn the rudder sign
        self.elevator(0.25)
        self.rudder_raw(0)
        if s["pbrake"] > 0.5:
            self.ev("PARKING_BRAKE_SET", 0)
            time.sleep(0.3)
            self.tick()
            if self.s["pbrake"] > 0.5:
                self.ev("PARKING_BRAKES")
        self.throttle(20)       # Draco: 20 % of the lever is still ~idle torque; creep up until we roll
        t0 = time.time()
        while self.s["gs"] < 3:
            dt = self.tick()
            if self.stopped():
                self.abort("стоп-файл")
            if time.time() - t0 > 25 or self.thr >= 60:
                self.abort("не трогаемся (тормоз?)")
            if self.s["gs"] < 1:
                self.throttle(self.thr + 4 * dt)
            self.log("трогаемся")
        self.throttle(self.thr - 8)
        base = []
        t0 = time.time()
        while time.time() - t0 < 0.6:
            self.tick()
            base.append(self.hdg_rate)
        r0 = sum(base) / len(base)
        self.rudder_raw(0.7)
        resp = []
        t0 = time.time()
        while time.time() - t0 < 1.0:
            self.tick()
            if time.time() - t0 > 0.5:
                resp.append(self.hdg_rate)
        r1 = sum(resp) / len(resp)
        d = r1 - r0
        self.rudder_raw(0)
        if abs(d) < 0.4:
            self.abort(f"руль направления не отвечает (Δ {d:+.2f}°/с)")
        self.rud_sign = 1 if d > 0 else -1
        self.log(f"руль: +ось = рысканье {'вправо' if d > 0 else 'влево'} (Δ {d:+.1f}°/с), знак {self.rud_sign:+d}", force=True)
        # straighten before power
        t0 = time.time()
        while time.time() - t0 < 2.0:
            dt = self.tick()
            self.steer(dt, 1.3)
            self.log("выравниваю на ось")

        # 2. takeoff roll
        self.throttle(max(self.thr, 45))
        while True:
            dt = self.tick()
            s = self.s
            if self.stopped():
                self.abort("стоп-файл")
            err, xt = self.steer(dt)
            self.power_to(a.torque, dt)
            if s["ias"] < 40:
                self.elevator(0.2)                            # tail down, tailwheel bites
            else:
                up = -s["pitch"]
                self.elevator(clamp(0.05 + 0.06 * (a.pitch - up) - 0.03 * self.pitch_rate, -0.5, 0.7))
            if s["ground"] > 0.5 and abs(err) > 20:
                self.abort(f"уводит с курса ({err:+.0f}°)")
            if s["ground"] > 0.5 and s["ias"] > 75:
                self.abort("нет отрыва к 75 kt")
            self.log(f"разбег, ось {xt:+.1f} м, курс {err:+.1f}")
            if s["ground"] < 0.5 and s["agl"] > LIFT_AP_AGL:
                break

        # 3. airborne: hold pitch a moment, then AP
        self.log("ОТРЫВ, включаю AP", force=True)
        self.rudder(0)
        self.elevator(0)
        self.ev("HEADING_BUG_SET", round(self.rwy) % 360)
        self.ev("AP_MASTER")
        t0 = time.time()
        while time.time() - t0 < 1.5:
            self.tick()
            self.power_to(a.torque, 0.05)
        if self.s["ap"] < 0.5:
            self.ev("AUTOPILOT_ON")
            time.sleep(0.5)
            self.tick()
        if self.s["ap"] < 0.5:
            self.log("AP НЕ ВКЛЮЧИЛСЯ — держу тангаж сам, крен — нужен КВС", force=True)
        self.ev("AP_HDG_HOLD_ON")
        self.ev("AP_VS_ON")
        self.ev("AP_VS_VAR_SET_ENGLISH", a.vs)
        self.ev("YAW_DAMPER_ON")
        self.log("AP: HDG ВПП, VS, YD", force=True)

        # climb, flaps up in steps; hand-hold pitch only if the AP is off
        t0 = time.time()
        while time.time() - t0 < 120:
            dt = self.tick()
            s = self.s
            if self.stopped():
                self.log("стоп-файл: AP оставлен как есть", force=True)
                return
            self.power_to(a.climb_torque if s["agl"] > 400 else a.torque, dt)
            if s["ap"] < 0.5:
                up = -s["pitch"]
                self.elevator(clamp(0.05 + 0.06 * (a.pitch - up) - 0.03 * self.pitch_rate, -0.5, 0.7))
            if s["flaps"] >= 2 and s["agl"] > 300 and s["ias"] > 65:
                self.ev("FLAPS_SET", FULL // 4)
                self.log("закрылки 11", force=True)
            if 0.5 < s["flaps"] < 1.5 and s["agl"] > 600 and s["ias"] > 75:
                self.ev("FLAPS_SET", 0)
                self.log("закрылки 0", force=True)
            if s["flaps"] < 0.5 and s["agl"] > 800:
                self.log("НАБОР, закрылки убраны — передаю: AP ведёт", force=True)
                return
            self.log("набор")
        self.log("время вышло, AP ведёт", force=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["takeoff"])
    p.add_argument("--torque", type=float, default=90)
    p.add_argument("--climb-torque", type=float, default=80)
    p.add_argument("--pitch", type=float, default=8)
    p.add_argument("--vs", type=int, default=700)
    Fly(p.parse_args()).takeoff()


if __name__ == "__main__":
    main()

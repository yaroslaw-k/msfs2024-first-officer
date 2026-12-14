"""
First Officer - window + command server (MSFS, any aircraft; type specifics in aircraft/<id>/, see fo_aircraft.py).

Shows live flight / autopilot state and the first officer's log in this console window,
accepts commands from the chat via fo.cmd (HTTP on 127.0.0.1:47800), and keeps the
automatic duties from copilot.py (callouts as text, optional gear / flaps / lights).
"""
import argparse
import collections
import ctypes
import json
import os
import shutil
import sys
import threading
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import copilot
import fo_aircraft
from fo_core import SimClient

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 47800
LOG_FILE = os.path.join(HERE, "fo_log.txt")
SETTINGS_FILE = os.path.join(HERE, "fo_settings.json")

VARS = [
    ("title", "TITLE", None, "s128"),
    ("atc_model", "ATC MODEL", None, "s32"),
    ("category", "CATEGORY", None, "s32"),       # "Airplane" / "Helicopter"
    # aircraft type: engines and design speeds (for an aircraft without a profile yet)
    ("eng_type", "ENGINE TYPE", "Enum", "f"),
    ("n_eng", "NUMBER OF ENGINES", "Number", "f"),
    ("d_vs0", "DESIGN SPEED VS0", "Knots", "f"),
    ("d_vs1", "DESIGN SPEED VS1", "Knots", "f"),
    ("d_vc", "DESIGN SPEED VC", "Knots", "f"),
    ("d_vr", "DESIGN SPEED MIN ROTATION", "Knots", "f"),
    ("on_ground", "SIM ON GROUND", "Bool", "f"),
    ("ias", "AIRSPEED INDICATED", "Knots", "f"),
    ("tas", "AIRSPEED TRUE", "Knots", "f"),
    ("mach", "AIRSPEED MACH", "Mach", "f"),
    ("gs", "GROUND VELOCITY", "Knots", "f"),
    ("alt", "INDICATED ALTITUDE", "Feet", "f"),
    ("ra", "PLANE ALT ABOVE GROUND MINUS CG", "Feet", "f"),
    ("vs", "VERTICAL SPEED", "Feet per minute", "f"),
    ("hdg", "PLANE HEADING DEGREES MAGNETIC", "Degrees", "f"),
    ("trk", "GPS GROUND MAGNETIC TRACK", "Degrees", "f"),
    ("lat", "PLANE LATITUDE", "Degrees", "f"),
    ("lon", "PLANE LONGITUDE", "Degrees", "f"),
    ("g", "G FORCE", "GForce", "f"),
    ("td_vs", "PLANE TOUCHDOWN NORMAL VELOCITY", "Feet per second", "f"),
    ("wind_dir", "AMBIENT WIND DIRECTION", "Degrees", "f"),
    ("wind_spd", "AMBIENT WIND VELOCITY", "Knots", "f"),
    ("oat", "AMBIENT TEMPERATURE", "Celsius", "f"),
    ("qnh", "SEA LEVEL PRESSURE", "Millibars", "f"),
    ("ap", "AUTOPILOT MASTER", "Bool", "f"),
    ("fd", "AUTOPILOT FLIGHT DIRECTOR ACTIVE", "Bool", "f"),
    ("yd", "AUTOPILOT YAW DAMPER", "Bool", "f"),
    ("ap_hdg", "AUTOPILOT HEADING LOCK", "Bool", "f"),
    ("hdg_bug", "AUTOPILOT HEADING LOCK DIR", "Degrees", "f"),
    ("ap_alt_hold", "AUTOPILOT ALTITUDE LOCK", "Bool", "f"),
    ("ap_alt", "AUTOPILOT ALTITUDE LOCK VAR", "Feet", "f"),
    ("ap_alt3", "AUTOPILOT ALTITUDE LOCK VAR:3", "Feet", "f"),     # the MCP window on a type with alt_slot 3 (747)
    ("ap_vs", "AUTOPILOT VERTICAL HOLD", "Bool", "f"),
    ("ap_vs_var", "AUTOPILOT VERTICAL HOLD VAR", "Feet per minute", "f"),
    ("ap_flc", "AUTOPILOT FLIGHT LEVEL CHANGE", "Bool", "f"),
    ("ap_spd", "AUTOPILOT AIRSPEED HOLD VAR", "Knots", "f"),
    ("ap_mach", "AUTOPILOT MACH HOLD VAR", "Number", "f"),
    ("ap_in_mach", "AUTOPILOT MANAGED SPEED IN MACH", "Bool", "f"),
    ("ap_nav", "AUTOPILOT NAV1 LOCK", "Bool", "f"),
    ("ap_apr", "AUTOPILOT APPROACH HOLD", "Bool", "f"),
    ("ap_gs", "AUTOPILOT GLIDESLOPE HOLD", "Bool", "f"),
    ("gps_nav", "GPS DRIVES NAV1", "Bool", "f"),
    ("com1", "COM ACTIVE FREQUENCY:1", "MHz", "f"),
    ("com1s", "COM STANDBY FREQUENCY:1", "MHz", "f"),
    ("com2", "COM ACTIVE FREQUENCY:2", "MHz", "f"),
    ("com2s", "COM STANDBY FREQUENCY:2", "MHz", "f"),
    ("nav1", "NAV ACTIVE FREQUENCY:1", "MHz", "f"),
    ("nav1s", "NAV STANDBY FREQUENCY:1", "MHz", "f"),
    ("nav2", "NAV ACTIVE FREQUENCY:2", "MHz", "f"),
    ("nav2s", "NAV STANDBY FREQUENCY:2", "MHz", "f"),
    ("crs1", "NAV OBS:1", "Degrees", "f"),
    ("crs2", "NAV OBS:2", "Degrees", "f"),
    ("nav1_loc", "NAV HAS LOCALIZER:1", "Bool", "f"),
    ("nav1_gsok", "NAV HAS GLIDE SLOPE:1", "Bool", "f"),
    ("nav1_dme", "NAV DME:1", "Nautical miles", "f"),
    ("nav1_id", "NAV IDENT:1", None, "s8"),
    ("xpdr", "TRANSPONDER CODE:1", "Number", "f"),
    ("baro", "KOHLSMAN SETTING MB:1", "Millibars", "f"),
    ("baro_std", "KOHLSMAN SETTING STD:1", "Bool", "f"),
    ("gear", "GEAR HANDLE POSITION", "Bool", "f"),
    ("retractable", "IS GEAR RETRACTABLE", "Bool", "f"),
    ("tow", "TOW CONNECTION", "Bool", "f"),      # glider on the tow rope (aerotow / winch)
    ("vario_te", "VARIOMETER TOTAL ENERGY", "Feet per second", "f"),   # glider: climb of the energy, not the altitude
    ("vario_netto", "VARIOMETER NETTO", "Feet per second", "f"),       # the air mass itself (TE minus own sink)
    ("vario_mc", "VARIOMETER MAC CREADY SETTING", "Meters per second", "f"),
    ("stf", "VARIOMETER SPEED TO FLY", "Knots", "f"),
    ("stf_ld", "VARIOMETER SPEED TO FLY GLIDE RATIO", "Number", "f"),
    ("flaps", "FLAPS HANDLE INDEX", "Number", "f"),
    ("flaps_n", "FLAPS NUM HANDLE POSITIONS", "Number", "f"),
    ("spoilers", "SPOILERS HANDLE POSITION", "Percent", "f"),
    ("spoilers_arm", "SPOILERS ARMED", "Bool", "f"),
    ("pbrake", "BRAKE PARKING POSITION", "Bool", "f"),
    ("l_landing", "LIGHT LANDING", "Bool", "f"),
    ("l_taxi", "LIGHT TAXI", "Bool", "f"),
    ("l_strobe", "LIGHT STROBE", "Bool", "f"),
    ("l_nav", "LIGHT NAV", "Bool", "f"),
    ("l_beacon", "LIGHT BEACON", "Bool", "f"),
    ("l_logo", "LIGHT LOGO", "Bool", "f"),
    ("l_wing", "LIGHT WING", "Bool", "f"),
    ("l_cabin", "LIGHT CABIN", "Bool", "f"),
    ("seatbelt", "CABIN SEATBELTS ALERT SWITCH", "Bool", "f"),
    ("fuel", "FUEL TOTAL QUANTITY WEIGHT", "Pounds", "f"),
    ("n1_1", "TURB ENG N1:1", "Percent", "f"),
    ("n1_2", "TURB ENG N1:2", "Percent", "f"),
    ("rpm1", "GENERAL ENG RPM:1", "RPM", "f"),
    ("prop_rpm", "PROP RPM:1", "RPM", "f"),     # turboprop: GENERAL ENG RPM is the gas generator (Draco 30 000+)
    ("mp1", "RECIP ENG MANIFOLD PRESSURE:1", "inHg", "f"),
    ("nr", "ROTOR RPM:1", "RPM", "f"),           # helicopter: main rotor
    ("nr_pct", "ROTOR RPM PCT:1", "Percent", "f"),
    ("gov", "ROTOR GOV ACTIVE:1", "Bool", "f"),
    ("ap_avail", "AUTOPILOT AVAILABLE", "Bool", "f"),
    ("trq1", "TURB ENG MAX TORQUE PERCENT:1", "Percent", "f"),
    ("fp_active", "GPS IS ACTIVE FLIGHT PLAN", "Bool", "f"),
    ("wp_id", "GPS WP NEXT ID", None, "s8"),
    ("wp_dist", "GPS WP DISTANCE", "Nautical miles", "f"),
    ("wp_ete", "GPS WP ETE", "Seconds", "f"),
    ("ete", "GPS ETE", "Seconds", "f"),
    ("xtk", "GPS WP CROSS TRK", "Nautical miles", "f"),
    ("dtk", "GPS WP DESIRED TRACK", "Degrees", "f"),
    ("ff1", "ENG FUEL FLOW PPH:1", "Pounds per hour", "f"),
    ("ff2", "ENG FUEL FLOW PPH:2", "Pounds per hour", "f"),
    # anti-ice / icing conditions
    ("ai_eng1", "ENG ANTI ICE:1", "Bool", "f"),
    ("ai_eng2", "ENG ANTI ICE:2", "Bool", "f"),
    ("ai_wing", "STRUCTURAL DEICE SWITCH", "Bool", "f"),
    ("ai_ws", "WINDSHIELD DEICE SWITCH", "Bool", "f"),
    ("ai_pitot", "PITOT HEAT", "Bool", "f"),
    ("tat", "TOTAL AIR TEMPERATURE", "Celsius", "f"),
    ("in_cloud", "AMBIENT IN CLOUD", "Bool", "f"),
    ("precip", "AMBIENT PRECIP STATE", "Mask", "f"),
    ("ice_pct", "STRUCTURAL ICE PCT", "Percent", "f"),
    # hand-flying vs autopilot, trim
    ("yoke_x", "YOKE X POSITION", "Position", "f"),
    ("yoke_y", "YOKE Y POSITION", "Position", "f"),
    ("trim_pct", "ELEVATOR TRIM PCT", "Percent", "f"),
    ("stall", "STALL WARNING", "Bool", "f"),
]

# Window settings for any aircraft. Type numbers (limits, V-speeds, thrust hints, FMC) come from the aircraft
# profile (fo_aircraft.py, aircraft/<id>/profile.json) and are merged into the same cfg; see make_cfg().
DEFAULTS = dict(minimums=200, flaps_up_agl=400,
                gear_down_agl=1500, ta=5000, tl=7000, auto=True, auto_gear_down=True,
                fl100_lights=True,      # landing lights off / on at 10 000 ft (was "lights": the profile's
                                        # light switches of the same name overwrote it, 09.12)
                ap_guard=True, routine=True, spd_limit=250, spd_limit_alt=10000,
                aircraft_pin=None,
                voice=True, voice_lang="en", voice_en="Microsoft David Desktop", voice_ru="Microsoft Irina Desktop",
                voice_rate=1, ptt_key="left ctrl", mic=None,
                language="en",          # the first officer's chat language: en | ru (the window itself is Russian)
                listen="ptt",           # voice input: ptt (hold a key) | always (always listening) | off
                vad_level=600,          # always: speech loudness threshold (RMS int16); higher = speak louder
                headphones="off")       # always: on = the mic cannot hear the window, no echo filtering

# the settings a player is expected to touch (fo settings / fo set) — the rest have sane defaults
USER_SETTINGS = {
    "language": ("ru", "en"),
    "voice": ("on", "off"),
    "voice_lang": ("en", "ru"),
    "voice_en": None, "voice_ru": None,
    "listen": ("ptt", "always", "off"),
    "ptt_key": None, "mic": None, "vad_level": None,
    "headphones": ("on", "off"),
}
MIC_STATE = os.path.join(HERE, ".fo_mic_state")   # fo_voice.py: ready | rec | muted (window header)
TTS_FLAG = os.path.join(HERE, ".fo_tts_until")   # until when the window speaks + what it said (always-listen echo filter)


def make_cfg(aircraft_id=fo_aircraft.GENERIC, settings=None, profiles=None):
    """cfg for one aircraft: DEFAULTS + saved window settings + the profile + this aircraft's saved V-speeds."""
    profiles = profiles or fo_aircraft.load_all()
    settings = settings or {}
    c = dict(DEFAULTS)
    c.update({k: v for k, v in settings.items() if k in DEFAULTS})
    if settings.get("ptt") is False and "listen" not in settings:
        c["listen"] = "off"                     # before 2026-12-09: "ptt": false = voice input off
    c.update(fo_aircraft.values(profiles[aircraft_id]))
    saved = (settings.get("aircraft") or {}).get(aircraft_id) or {}
    c.update({k: saved[k] for k in fo_aircraft.FLIGHT_KEYS if k in saved})
    return argparse.Namespace(**c)


# ------------------------------------------------------------------ log
LOG = collections.deque(maxlen=2000)
_log_lock = threading.Lock()
COLORS = {"call": "\x1b[93m", "warn": "\x1b[91;1m", "cmd": "\x1b[96m", "auto": "\x1b[36m", "ok": "\x1b[32m",
          "err": "\x1b[91m", "say": "\x1b[97;1m", "info": "\x1b[90m", "voice": "\x1b[95;1m"}
PREFIX = {"call": "» ", "warn": "‼ ", "cmd": "Чат › ", "auto": "Сам › ", "ok": "   ", "err": "   ", "say": "ВП: ",
          "info": "", "voice": "КВС (голос) › "}
# window only (never in fo_log.txt): a 2-cell badge before the text, so the kinds differ at a glance
BADGE = {"voice": "🎤", "say": "🔊", "warn": "❗", "call": "📢"}
WRAP = {"voice": 3, "say": 4, "warn": 3, "call": 2}     # rows a long line of this kind may take in the window

# ------------------------------------------------------------------ console rendering (window only)
# Styles are SGR parameters ("" = default). The status block is built as rows of (text, style) segments:
# draw() paints them, status_lines() / state_text() join the text only — no escape codes in the chat or the log.
ST_DIM, ST_KEY, ST_ON, ST_MODE = "90", "97;1", "92;1", "96"
ST_WARN, ST_ALARM = "93;1", "91;1"
SEP = (" │ ", ST_DIM)


def cell_width(ch):
    """Console cells of one char: Windows Terminal draws East Asian Wide/Fullwidth chars (that includes the emoji
    with emoji presentation used here) in 2 cells. A line wider than the window wraps and breaks the redraw."""
    if unicodedata.combining(ch) or ch in "​‍︎️":
        return 0
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def text_width(s):
    return sum(cell_width(c) for c in s)


def clip_cells(s, w):
    """(longest prefix of s that fits in w cells, its width)."""
    out, n = [], 0
    for c in s:
        cw = cell_width(c)
        if n + cw > w:
            break
        out.append(c)
        n += cw
    return "".join(out), n


def wrap_cells(s, w, rows):
    """s cut into at most `rows` pieces of <= w cells, at spaces where possible; the last piece is clipped."""
    out = []
    while s and len(out) < rows:
        if text_width(s) <= w or len(out) == rows - 1:
            out.append(clip_cells(s, w)[0])
            break
        part = clip_cells(s, w)[0]
        cut = part.rfind(" ")
        if cut > w // 3:
            part = part[:cut]
        out.append(part)
        s = s[len(part):].lstrip(" ")
    return out or [""]


def paint(segs, w):
    """[(text, style)] -> one console line with SGR colours, cut to w cells."""
    out, n = [], 0
    for text, style in segs:
        part, pw = clip_cells(text, w - n)
        if part:
            out.append(f"\x1b[{style}m{part}\x1b[0m" if style else part)
        n += pw
        if part != text:
            break
    return "".join(out)


def plain(segs):
    return "".join(t for t, _ in segs)


def row(*groups, widths=(27, 34)):
    """Groups of segments joined by « │ »; group i is padded to the column stop of `widths`, so the bars line up
    row to row (a group that ran past its stop just pushes the rest right)."""
    out, n, stop = [], 0, 0
    for i, grp in enumerate(groups):
        if i:
            out.append(SEP)
            n += text_width(SEP[0])
        out += grp
        n += text_width(plain(grp))
        if i < len(widths):
            stop += widths[i] + (text_width(SEP[0]) if i else 0)
            if i < len(groups) - 1 and n < stop:
                out.append((" " * (stop - n), ""))
                n = stop
    return out


def log_rows(t, kind, txt, w):
    """One log entry as painted window rows: dim time, a badge, the text in the kind's colour; long voice / say /
    warn lines wrap (indented) instead of being cut off."""
    style = COLORS.get(kind, "")
    if kind == "err" and txt.lstrip().startswith("?"):
        style = "\x1b[93m"                  # sent, not confirmed — not a failure
    badge = BADGE.get(kind, "  ")
    if kind in ("warn", "call") and txt.startswith(PREFIX[kind]):
        txt = txt[len(PREFIX[kind]):]       # the badge stands in for «‼ » / «» »
    lead = 8 + 1 + 2 + 1                    # "HH:MM:SS" + " " + badge + " "
    pieces = wrap_cells(txt, max(10, w - lead), WRAP.get(kind, 1))
    rows = []
    for i, p in enumerate(pieces):
        head = f"\x1b[90m{t}\x1b[0m {badge} " if i == 0 else " " * lead
        rows.append(f"{head}{style}{p}\x1b[0m")
    return rows


def fo_log(kind, text, speak=True, en=None):
    line = (time.strftime("%H:%M:%S"), kind, PREFIX.get(kind, "") + text)
    with _log_lock:
        LOG.append(line)
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"{line[0]} [{kind}] {line[2]}\n")
        except OSError:
            pass
    if speak and kind in ("warn", "say"):
        VOICE.advise(text, en, urgent=kind == "warn")


# ------------------------------------------------------------------ voice (Windows TTS)
RU_SPOKEN = [("‼", ""), ("→", ""), ("—", ","), ("«", ""), ("»", ""), ("!!!", "!"), (" kt", " узлов"),
             (" ft/min", " футов в минуту"), (" fpm", " футов в минуту"), (" ft", " футов"), (" lb", " фунтов"),
             (" nm", " миль"), ("N1", "эн один"), ("IAS", "скорость"), ("ALT SEL", "заданная высота"),
             ("BARO", "барометр"), ("QNH", "кью эн аш"), ("STD", "стандарт"), ("AP ", "автопилот "),
             ("AP,", "автопилот,"), ("FLC", "эф эл си"), ("CLB", "клаймб"), ("CRU", "круиз"), ("ATC", "УВД"),
             ("COM1", "ком один"), ("LDG", "посадочные фары"), ("%", " процентов"),
             ("ОТКЛ", "отключён"), ("ВЫКЛ", "выключен"), ("ВКЛ", "включён")]


class Voices:
    """English callouts (David) + Russian advisories (Irina). Off until start(); every call is safe without it."""

    def __init__(self):
        self.en_v = self.ru_v = None
        self.enabled = False
        self.lang = "en"

    def start(self, cfg):
        self.enabled = bool(getattr(cfg, "voice", True))
        self.lang = getattr(cfg, "voice_lang", "en")
        try:
            self.en_v = copilot.Voice(cfg.voice_en, cfg.voice_rate)
            self.ru_v = copilot.Voice(cfg.voice_ru, cfg.voice_rate)
        except OSError as e:
            fo_log("err", f"голос не запустился: {e}", speak=False)

    busy_until = 0.0
    said = ()

    def _busy(self, text, urgent):
        """Rough end of speech (SAPI speaks async, ~13 chars/s) + what was said in the last 20 s ->
        .fo_tts_until. Always-listen keeps recording while the window speaks (09.12: with a stream of warnings the
        mic was muted for minutes and «speedbrakes» was lost) and drops a phrase only if it is the window's own echo."""
        now = time.time()
        start = now if urgent else max(now, self.busy_until)
        self.busy_until = start + len(text) / 12.0 + 0.8
        self.said = tuple((t, x) for t, x in self.said if now - t < 20) + ((now, text),)
        try:
            with open(TTS_FLAG, "w", encoding="utf-8") as f:
                f.write(f"{self.busy_until:.2f}\n" + "".join(f"{t:.1f}\t{x}\n" for t, x in self.said))
        except OSError:
            pass

    def en(self, text, urgent=False):
        if self.enabled and self.en_v:
            self._busy(text, urgent)
            self.en_v.say(text, urgent)

    def advise(self, text, en=None, urgent=False):
        """Advisory / 'say' line: English phrase in English mode; Russian text otherwise (or if no English
        phrase and the text is Russian - David cannot read Cyrillic)."""
        cyr = any("а" <= c.lower() <= "я" or c in "ёЁ" for c in text)
        if self.lang == "en" and (en or not cyr):
            self.en(en or text, urgent)
        else:
            self.ru(text, urgent)

    def ru(self, text, urgent=False):
        if not (self.enabled and self.ru_v):
            return
        for a, b_ in RU_SPOKEN:
            text = text.replace(a, b_)
        text = " ".join(text.split())
        self._busy(text, urgent)
        self.ru_v.say(text, urgent)

    def close(self):
        for v in (self.en_v, self.ru_v):
            if v:
                v.close()


VOICE = Voices()


# ------------------------------------------------------------------ push-to-talk (child process fo_voice.py)
class PushToTalkProcess:
    """fo_voice.py runs as a child: hold Left Ctrl, speak -> it posts «heard <text>» back here.
    A separate process, so it can be restarted («ptt restart») without breaking the sim link."""

    SCRIPT = os.path.join(HERE, "fo_voice.py")
    ERR_FILE = os.path.join(HERE, "fo_voice_err.txt")
    KEY_FILE = os.path.join(HERE, "vosco-key.txt")

    def __init__(self):
        self.proc = None
        self.stopping = False

    def start(self):
        import subprocess
        if self.proc and self.proc.poll() is None:
            return "✓ Голосовой ввод уже работает"
        try:
            has_key = os.path.getsize(self.KEY_FILE) > 0
        except OSError:
            has_key = False
        if not has_key:
            fo_log("info", "Голос: нет ключа Vosco (vosco-key.txt) — голосовой ввод выключен", speak=False)
            return "✗ нет ключа Vosco в vosco-key.txt"
        self.stopping = False
        try:
            os.remove(MIC_STATE)        # a "muted" left by the previous process must not show in the header
        except OSError:
            pass
        with open(self.ERR_FILE, "w", encoding="utf-8") as err:
            self.proc = subprocess.Popen([sys.executable, "-u", self.SCRIPT, "--parent", str(os.getpid())], cwd=HERE, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=err,
                                         env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self._watch, args=(self.proc,), daemon=True).start()
        return "✓ Голосовой ввод запускается (" + listen_hint() + ")"

    def _watch(self, proc):
        rc = proc.wait()
        if self.stopping or proc is not self.proc:
            return
        tail = ""
        try:
            with open(self.ERR_FILE, encoding="utf-8", errors="replace") as f:
                tail = " | ".join(l.strip() for l in f.read().strip().splitlines()[-2:])
        except OSError:
            pass
        fo_log("err", f"Голосовой ввод остановился (код {rc}){': ' + tail if tail else ''} — «ptt restart»",
               speak=False)

    def stop(self):
        self.stopping = True
        p, self.proc = self.proc, None
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(3)
            except Exception:  # noqa
                p.kill()
            return "✓ Голосовой ввод выключен"
        return "✓ Голосовой ввод не был запущен"

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def wanted(self):
        """Started and not stopped on purpose («ptt off»): a dead process is then a failure, not "off"."""
        return self.proc is not None and not self.stopping

    def status(self):
        on = self.proc is not None and self.proc.poll() is None
        return f"Голосовой ввод: {'работает — ' + listen_hint() if on else 'выключен («ptt on» / «set listen ptt|always»)'}"


def listen_hint():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError):
        s = {}
    if s.get("listen") == "always":
        return "слушаю всегда, просто говори"
    return f"держи {str(s.get('ptt_key', DEFAULTS['ptt_key'])).upper()} и говори"


PTT = PushToTalkProcess()


# ------------------------------------------------------------------ helpers
def b(v):
    return bool(round(v or 0))


def angdiff(a, c):
    return abs((a - c + 180) % 360 - 180)


HDG_LEAD = 45     # bug kept at most this far ahead of the heading in a big turn


def hdg_turn(cur, target, side=None):
    """Signed turn in degrees (+ = right) from cur to target: the short way, or the forced side 'L' / 'R'."""
    d = (target - cur + 180) % 360 - 180
    if side == "R" and d < 0:
        d += 360
    elif side == "L" and d > 0:
        d -= 360
    return d


def hdg_lead_bug(cur, target, sign):
    """(bug, last) for a turn to `target` in direction `sign` (+1 right): the bug at most HDG_LEAD ahead.
    LIMW 07.12: bug moved 153 -> 085 in one go and the CJ4 AP turned the long way (right, through the south slope)."""
    rem = ((target - cur) * sign) % 360
    if rem <= HDG_LEAD or rem >= 359:
        return target % 360, True
    return (cur + sign * HDG_LEAD) % 360, False


def fnum(v, fmt="{:,.0f}"):
    try:
        return fmt.format(v).replace(",", " ")
    except (TypeError, ValueError):
        return "—"


def ete_str(sec):
    if not sec or sec <= 0 or sec > 86400:
        return "—"
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


# ------------------------------------------------------------------ monitor (automatic duties)
class MonitorSim:
    def __init__(self, fo):
        self.fo = fo

    def send(self, name):
        # a type whose lights are switches (profile "lights", 737): the K-event does nothing there - use the switch
        if name in ("LANDING_LIGHTS_ON", "LANDING_LIGHTS_OFF") and "landing" in (getattr(self.fo.cfg, "lights", None) or {}):
            threading.Thread(target=self.fo.execute, args=("lights landing " + name.rsplit("_", 1)[1].lower(), True),
                             daemon=True).start()
            return
        self.fo.client.event(name)

    def touchdown_fpm(self):
        v = self.fo.client.state.get("td_vs")
        return None if v is None else abs(v) * 60.0


class Monitor(copilot.Copilot):
    def glider(self):
        fo = getattr(self.sim, "fo", None)
        return fo.glider() if fo else super().glider()

    def heli(self):
        fo = getattr(self.sim, "fo", None)
        return fo.heli() if fo else super().heli()

    def transition(self):
        fo = getattr(self.sim, "fo", None)
        return fo.transition() if fo else super().transition()

    def landing_lights(self, d):
        # a type whose lights are switches (737): LIGHT LANDING does not follow them - the state is unknown
        fo = getattr(self.sim, "fo", None)
        if fo and "landing" in (getattr(fo.cfg, "lights", None) or {}):
            return None
        return super().landing_lights(d)

    def say(self, text, ru=None, urgent=False):
        fo_log("call", text.upper() + (f"  — {ru}" if ru else ""))
        VOICE.en(text, urgent)

    def warn(self, key, text, ru, every=5.0):
        now = time.time()
        if now - self.last_warn.get(key, 0) >= every:
            self.last_warn[key] = now
            fo_log("warn", text.upper() + f"  — {ru}", speak=False)
            VOICE.en(text, urgent=True)


copilot.log = lambda m: fo_log("info", m)


def region_transition(lat, lon):
    """(TA, TL) for regions with one fixed value, else None (the window setting ta/tl, Europe-style 5 000).
    KSFO 09.12: the window set STD at 5 000 ft over California, where the transition is 18 000."""
    if 14 <= lat <= 72 and -170 <= lon <= -50:      # USA, Canada (Mexico 18 500 - close enough)
        return 18000, 18000
    if -45 <= lat <= -10 and 112 <= lon <= 155:     # Australia: TA 10 000, TL FL110
        return 10000, 11000
    return None


def dist_nm(lat1, lon1, lat2, lon2):
    import math
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 3440.065 * 2 * math.asin(min(1.0, math.sqrt(a)))


def sim_data_problem(s, hover_ok=False):
    """Why the sim state is garbage (loading screen, menu, flight reload), or None if it looks real.
    Seen 2026-12-06 while a mission loaded: position 0/90, ALT -497 574, 'airborne' with IAS/GS 0,
    GS 205 on the ground, IAS 338 at 868 ft with N1 29%."""
    if not all(k in s for k in ("on_ground", "lat", "lon", "alt")):
        return None
    g = lambda k: s.get(k) or 0.0
    lat, lon, alt = g("lat"), g("lon"), g("alt")
    ground = b(g("on_ground"))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return f"позиция {lat:.1f}/{lon:.1f}"
    if abs(lat) < 0.01 and (abs(lon) < 0.01 or abs(abs(lon) - 90) < 0.01):
        return f"позиция {lat:.2f}/{lon:.2f}"
    if not -2000 <= alt <= 60000:
        return f"высота {alt:,.0f} ft"
    hover = hover_ok or (str(s.get("category") or "").lower().startswith("heli") and g("nr_pct") > 50)  # Cabri 11.12
    # (and the Midnight eVTOL 12.12: a hover has no speed; it was taken for a loading and then for a reposition)
    if not ground and not hover and g("ias") < 1 and g("gs") < 1 and g("tas") < 1:
        return "в воздухе без скорости"
    if ground and g("gs") > 180:
        return f"на земле GS {g('gs'):.0f}"
    if ground and g("ias") > 180:
        return f"на земле IAS {g('ias'):.0f}"
    n1 = max(g("n1_1"), g("n1_2"))
    if not ground and "n1_1" in s and g("ias") > 310 and n1 < 40 and g("ra") < 3000:
        return f"IAS {g('ias'):.0f} у земли при N1 {n1:.0f}%"
    return None


FROZEN_KEYS = ("lat", "lon", "alt", "ias", "vs", "hdg", "gs", "n1_1", "n1_2")


class Trend:
    """Rate of change (units per second) of a value over the last `span` seconds."""

    def __init__(self, span):
        self.span = span
        self.pts = collections.deque()

    def add(self, t, v):
        self.pts.append((t, v))
        while len(self.pts) > 2 and t - self.pts[1][0] >= self.span:
            self.pts.popleft()

    def rate(self, min_span=None):
        if len(self.pts) < 2:
            return None
        (t0, v0), (t1, v1) = self.pts[0], self.pts[-1]
        if t1 - t0 < (self.span * 0.6 if min_span is None else min_span):
            return None
        return (v1 - v0) / (t1 - t0)

    def clear(self):
        self.pts.clear()


def fuel_flow(s):
    """Total fuel flow, pph, or None if the sim gives nothing sane (via 'get' it once returned garbage)."""
    if "ff1" not in s:
        return None
    ff = [s.get(k) or 0.0 for k in ("ff1", "ff2")]
    if any(not 0 <= f < 5000 for f in ff) or sum(ff) < 50:
        return None
    return sum(ff)


# ------------------------------------------------------------------ advisor (first officer's own watch)
class Advisor:
    """Watches the live state and writes advisories to the window ('warn' lines; fo_log.txt has '[warn]').
    The only action it takes itself is AP OFF when the captain fights the autopilot (cfg.ap_guard)."""

    FIGHT = 0.35            # yoke deflection (-1..1) that counts as hand-flying
    FIGHT_WARN, FIGHT_OFF = 1.0, 2.5   # seconds
    SETTLE = 3.0            # s without jumps before a reposition is reported (loading jumps several times)

    def __init__(self, fo):
        self.fo = fo
        self.prev = None
        self.last = {}
        self.fight_since = None
        self.fight_warned = False
        self.ap_prev = None
        self.climb_mach_done = False
        self.desc_ias_done = False
        self.settle_from = None     # state before the first jump of a reposition in progress
        self.settle_last = 0.0
        self.ias_tr = Trend(3.0)    # kt/s: speed decay in a climb
        self.xtk_tr = Trend(30.0)   # nm/s: drifting off the FMS route with NAV on
        self.mach_tr = Trend(20.0)  # Mach/s: cruise thrust hint
        self.cruise_since = None
        self.takeoff_pending = False
        self.climbout = False       # liftoff .. 1 500 ft RA: any altitude loss is called at once
        self.landed_at = None
        self.busy = set()          # routine actions running in their own threads
        self.te_hist = collections.deque()  # glider: (t, TE m/s) for the averages and the lift calls
        self.in_lift, self.lift_since = False, 0.0
        self.done_at = {}           # routine action -> last start time (no repeats within 60 s)

    FPS_MS = 0.3048

    def vario_avg(self, span):
        """Mean TE climb, m/s, over the last `span` s (None until most of the span is there)."""
        if not self.te_hist:
            return None
        t1 = self.te_hist[-1][0]
        pts = [v for t, v in self.te_hist if t >= t1 - span]
        if t1 - self.te_hist[0][0] < span * 0.8 or not pts:
            return None
        return sum(pts) / len(pts)

    def glider_watch(self, s, now, air):
        """Lift found / lost, by the averaged TE vario (an instant vario jumps with every gust)."""
        g = lambda k: s.get(k) or 0.0
        if not air or b(g("tow")) or "vario_te" not in s:
            self.te_hist.clear()
            self.in_lift = False
            return
        self.te_hist.append((now, g("vario_te") * self.FPS_MS))
        while self.te_hist and now - self.te_hist[0][0] > 60:
            self.te_hist.popleft()
        a10, a20 = self.vario_avg(10), self.vario_avg(20)
        netto = g("vario_netto") * self.FPS_MS
        if not self.in_lift and a10 is not None and a10 >= 0.5:
            self.in_lift, self.lift_since = True, now
            fo_log("call", f"ПОДЪЁМ: TE ср. 10 с {a10:+.1f} м/с, нетто {netto:+.1f} — крути, центрируй")
            VOICE.en(f"lift, plus {a10:.1f}")
        elif self.in_lift and now - self.lift_since >= 20 and a20 is not None and a20 < 0:
            # not sooner: right after the entry the 20 s mean still holds the sink before it
            self.in_lift = False
            stf = g("stf")
            fo_log("call", f"ПОТОК КОНЧИЛСЯ: TE ср. 20 с {round(a20, 1) + 0.0:+.1f} м/с — на перелёт"
                           + (f", скорость перелёта {stf:.0f} kt (MC {g('vario_mc'):.1f})" if stf > 20 else ""))
            VOICE.en("lift gone")

    def note(self, key, text, every=60.0, kind="warn", en=None):
        now = time.time()
        if now - self.last.get(key, 0) >= every:
            self.last[key] = now
            fo_log(kind, text, en=en)

    def step(self, s, now):
        if not all(k in s for k in ("on_ground", "lat", "lon", "alt", "ap")):
            return
        g = lambda k, d=0.0: d if s.get(k) is None else s[k]
        p, self.prev = self.prev, dict(s, _t=now)
        if p is None:
            self.ap_prev = b(g("ap"))
            return
        cfg = self.fo.cfg
        air = not b(g("on_ground"))
        ap = b(g("ap"))
        glider, heli = self.fo.glider(), self.fo.heli()

        # --- reposition / skip (slew, "skip to approach", flight reload): report once, after the values settle
        dt = now - p["_t"]
        if dt < 3 and (dist_nm(p["lat"], p["lon"], s["lat"], s["lon"]) > 5 or abs(s["alt"] - p["alt"]) > 3000
                       or abs(g("ias") - p.get("ias", g("ias"))) > 40):
            if self.settle_from is None:
                self.settle_from = p
            self.settle_last = now
        if self.settle_from is not None:
            self.ap_prev = ap
            self.fight_since = None
            if now - self.settle_last < self.SETTLE:
                return
            self.repositioned(self.settle_from, s)
            self.settle_from = None

        # --- captain fights the autopilot
        yoke = max(abs(g("yoke_x")), abs(g("yoke_y")))
        if ap and air and yoke > self.FIGHT:
            if self.fight_since is None:
                self.fight_since, self.fight_warned = now, False
            held = now - self.fight_since
            if held > self.FIGHT_WARN and not self.fight_warned:
                self.fight_warned = True
                fo_log("warn", "AP ВКЛ, а штурвал отклонён — борешься с автопилотом?", en="autopilot engaged, you are fighting it")
            if held > self.FIGHT_OFF and cfg.ap_guard:
                self.fight_since = None
                threading.Thread(target=self.ap_off, daemon=True).start()
        else:
            self.fight_since = None

        # --- AP disconnect: report trim. KSFO-KLAX 09.12: CMD A dropped 6 s after engaging on the final (hand-flown,
        # yoke deflected) with only a grey info line - the chat kept saying "the AP is flying" for 30 s.
        # A disconnect nobody asked for (not «ap off», not ap_guard) is a warning with a voice call, like the real one.
        if self.ap_prev and not ap and air:
            t = g("trim_pct")
            asked = now - getattr(self.fo, "ap_off_at", 0) < 5
            since_on = now - getattr(self.fo, "ap_on_at", 0)
            trim = f"Триммер РВ {t:+.0f}%" + (" — проверь триммер!" if abs(t) > 40 else "")
            if getattr(self.fo, "vtol", lambda: False)():      # fly-by-wire: the trim simvar means nothing to the captain (Midnight: -100 %)
                t, trim = 0.0, ""
            if asked:
                fo_log("warn" if abs(t) > 40 else "info", f"AP ОТКЛ. {trim}", en="autopilot off, check trim")
            else:
                why = (f" через {since_on:.0f} с после включения — штурвал отклонён? (усилие на штурвале снимает AP)"
                       if since_on < 20 else "")
                fo_log("warn", f"AUTOPILOT DISCONNECT — AP отключился сам{why}. Ведёшь руками. {trim}",
                       en="autopilot disconnect" + (", check trim" if abs(t) > 40 else ""))
        self.ap_prev = ap

        # --- ATC: a new frequency or squawk usually means a handoff / clearance the captain must answer
        if p.get("com1", 0) >= 108 and g("com1") >= 108 and abs(g("com1") - p["com1"]) > 0.001:
            self.note("com1", f"COM1 → {g('com1'):.3f}: доложись диспетчеру (меню ATC)", 5,
                      en="new frequency, check in with A T C")
        if p.get("xpdr", 0) > 0.5 and g("xpdr") > 0.5 and abs(g("xpdr") - p["xpdr"]) > 0.5:
            self.note("xpdr", f"Ответчик {g('xpdr'):04.0f}: подтверди УВД (меню ATC)", 5,
                      en="new squawk " + " ".join("%04.0f" % g("xpdr")) + ", confirm with A T C")

        # --- tow: release in the air (a glider: from here on it only goes down unless it finds lift)
        if b(p.get("tow")) and not b(g("tow")):
            if air:
                fo_log("call", f"ОТЦЕПКА — ALT {fnum(g('alt'))}, RA {fnum(g('ra'))}, IAS {g('ias'):.0f}, "
                               f"VS {g('vs'):+.0f}")
                VOICE.en(f"released, {g('ra'):.0f} feet")
            else:
                fo_log("info", "Трос отцеплен на земле")
        elif b(g("tow")) and not b(p.get("tow")) and "tow" in p:
            fo_log("info", "На буксире: трос прицеплен")

        # --- phases for the routine: liftoff / touchdown
        was_air = not b(p.get("on_ground", 1))
        if air and not was_air and g("ias") > 40:
            self.takeoff_pending, self.climbout, self.landed_at = True, True, None
        if was_air and not air:
            self.takeoff_pending, self.climbout, self.landed_at = False, False, now
            self.touchdown_at = now
            self.landed_hdg = g("hdg")     # runway heading: LDG stays on until we turn off the runway
        if getattr(cfg, "routine", False):
            self.routine(s, p, now, air, glider or heli)
        if glider:
            self.glider_watch(s, now, air)
        if heli:
            self.heli_watch(s, now, air)

        if not air:
            self.takeoff_config(s, p, now)
            return
        ias, ra, flaps, gear = g("ias"), g("ra"), int(round(g("flaps"))), b(g("gear"))
        # --- GPWS-like calls the window makes itself: the chat first officer is ~20-30 s behind (OJ40 08.12: after
        # flaps up the aircraft sank to RA 270 at VS -600; the chat's "PULL UP" came 30 s later, already climbing).
        # VS is barometric, so rising terrain under a climb (RA falling) does not trigger them.
        vs_now = g("vs")
        if self.climbout and ra > 1500:
            self.climbout = False
        # a glider sinks all the time between thermals: no DON'T SINK
        if self.climbout and ra > 50 and vs_now < -100 and not glider and not heli:
            self.note("dont_sink", f"DON'T SINK: VS {vs_now:+.0f}, RA {ra:.0f} — тангаж вверх!", 5,
                      en="don't sink, don't sink")
        # sink rate: roughly GPWS mode 1 (DABB 08.12: VS -4 000 at 1 300 ft on the final)
        if 50 < ra < 2500 and vs_now < -(1500 + 1.4 * ra):
            self.note("sink_rate", f"SINK RATE: VS {vs_now:+.0f} на RA {ra:.0f}", 5, en="sink rate, sink rate")
        # --- 250 kt below FL100: warn before the limit
        # EDRZ 07.12: the same line every 15 s at 240-256 kt in FLC 240 - noise. Now: AP holding a speed at/below
        # the limit and IAS within +5 of it -> quiet; otherwise once, then again every 60 s (30 s if over by > 5 kt).
        # An autothrottle type (737) holds the MCP speed in any mode: KSFO 09.12 "IAS 246 - throttles back" with the
        # MCP at 245 was noise. There the advice is the MCP speed, not the throttles.
        at = getattr(cfg, "autothrottle", False)
        spd_tgt = g("ap_spd") if (ap and (b(g("ap_flc")) or at) and not b(g("ap_in_mach"))) else 0
        held = 0 < spd_tgt <= cfg.spd_limit and ias <= cfg.spd_limit + 5
        if cfg.spd_limit and g("alt") < cfg.spd_limit_alt and ra > 100 and ias > cfg.spd_limit - 10 and not held:
            fix = (f"скорость на MCP {spd_tgt:.0f} — поставь ≤ {cfg.spd_limit}" if at and spd_tgt > cfg.spd_limit
                   else "РУД назад")
            self.note("fl100", f"Ниже FL{cfg.spd_limit_alt // 100:.0f}: IAS {ias:.0f}, лимит {cfg.spd_limit} kt — {fix}",
                      30 if ias > cfg.spd_limit + 5 else 60,
                      en=f"speed {ias:.0f}, limit {cfg.spd_limit} below ten thousand")
        # --- stall warning of the sim itself: works on any type, even without Vref / clean_min in the profile
        # (737 08.12: 110 kt with flaps 40 and the window silent)
        if b(g("stall")) and ra > 50 and not b(g("on_ground")) and not heli:
            self.note("stall", f"STALL — сваливание, IAS {ias:.0f}: нос вниз" + ("" if glider else ", РУД вперёд (TOGA)"),
                      3, en="stall, stall")
        # --- low speed
        if ra > 50 and ias > 30:
            low = (cfg.vref - 10 if cfg.vref else 0) if (flaps >= 1 or gear) else cfg.clean_min
            if low > 0 and ias < low:
                self.note("lowspd", f"МАЛАЯ СКОРОСТЬ: IAS {ias:.0f} (мин. {low}) — РУД ВПЕРЁД", 6,
                          en=f"airspeed, airspeed, {ias:.0f} knots")
        # --- speed decaying in a climb on the clean wing (ULLP-LIMA: 155 kt and falling at +4 600 fpm, no warning
        # until the 140 kt floor)
        self.ias_tr.add(now, ias)
        r = self.ias_tr.rate()
        if (r is not None and r < -1.5 and flaps == 0 and not gear and ias < 180 and g("vs") > 300 and ra > 400
                and not glider and not heli):    # a glider pulling up into a thermal does exactly this
            self.note("decay", f"Скорость падает: IAS {ias:.0f}, {r:+.1f} kt/с в наборе — опусти нос / РУД вперёд", 10,
                      en="speed decaying, lower the nose")
        # --- NAV on, but the aircraft is not on the FMS route (LNAV only armed, or flying parallel)
        xtk = s.get("xtk")
        if (xtk is not None and ap and b(g("ap_nav")) and not b(g("ap_hdg")) and not b(g("ap_apr"))
                and b(g("fp_active"))):
            self.xtk_tr.add(now, abs(xtk))
            r = self.xtk_tr.rate(min_span=20)
            if abs(xtk) > 1.0 and r is not None and r > -0.1 / 60:
                self.note("xtk", f"NAV ВКЛ, а до линии маршрута {abs(xtk):.1f} nm и не сближаемся — "
                                 f"LNAV только взведён? HDG на перехват", 60,
                          en="not capturing the route, check L NAV")
        else:
            self.xtk_tr.clear()
        # --- throttle hints for a type without autothrottle (CJ4: FLC holds speed with pitch only); from the profile
        n1 = max(g("n1_1"), g("n1_2"))
        if (cfg.climb_n1_min and ap and b(g("ap_flc")) and g("ap_alt") > g("alt") + 500 and n1 < cfg.climb_n1_min
                and ra > 400):
            self.note("thr_clb", f"Набор в FLC, а N1 {n1:.0f}% — {cfg.climb_hint}", 60, en="set climb thrust")
        if (cfg.level_off_hint and ap and b(g("ap_alt_hold")) and not b(p.get("ap_alt_hold")) and p.get("vs", 0) > 300
                and g("alt") > 15000):
            self.note("thr_cru", f"Выравнивание на {fnum(g('alt'))} ft — {cfg.level_off_hint}", 30, en="level off, set cruise thrust")
        # --- ALT SEL 0 with the AP on
        if ap and g("ap_alt") < 100 and g("ra") > 500:
            self.note("altsel0", "ALT SEL 0 при включённом AP — задай высоту!", 30, en="altitude preselect zero, set altitude")
        # --- fuel
        if 0 < g("fuel") < cfg.fuel_low:
            self.note("fuel", f"МАЛО ТОПЛИВА: {g('fuel'):.0f} lb", 120,
                      en=f"low fuel, {g('fuel'):.0f} pounds")
        # --- icing conditions with engine anti-ice off
        prc = int(round(g("precip")))
        wet = b(g("in_cloud")) or prc & 4 or prc & 8
        if "ai_eng1" in s and wet and g("tat") <= 10 and not (b(g("ai_eng1")) and b(g("ai_eng2"))) and not glider and not heli:
            self.note("icing", f"Условия обледенения (TAT {g('tat'):+.0f}°C, видимая влага) — обогрев двигателей ВЫКЛ. "
                               f"«ice eng on»?", 90, en="icing conditions, engine anti ice off")
        if g("ice_pct") > 5:
            self.note("ice", f"ЛЁД на конструкции {g('ice_pct'):.0f}% — обогрев крыла?", 90, en="ice on the airframe, wing anti ice")
        # --- IAS <-> Mach changeover (FLC)
        flc, in_mach, vs, alt, mach = b(g("ap_flc")), b(g("ap_in_mach")), g("vs"), g("alt"), g("mach")
        if cfg.mach_changeover and flc and not in_mach and vs > 500 and mach >= cfg.mach_changeover and not self.climb_mach_done:
            self.climb_mach_done = True
            fo_log("warn", f"M{mach:.2f} в наборе — переход на Мах: «mach {cfg.mach_changeover:.2f}»?",
                   en="change over to mach")
        if cfg.changeover_alt and flc and in_mach and vs < -500 and alt < cfg.changeover_alt and not self.desc_ias_done:
            self.desc_ias_done = True
            fo_log("warn", f"Снижение ниже FL{cfg.changeover_alt // 100:.0f} в Махе — переход на IAS: «spd 250»?", en="change over to indicated airspeed")
        if vs < -500 or alt < 20000:
            self.climb_mach_done = False
        if vs > 500 or alt > cfg.changeover_alt + 2000:
            self.desc_ias_done = False
        # --- cruise: no autothrottle, so suggest N1 steps until the Mach settles on the AP target
        tgt = g("ap_mach")
        if cfg.cruise_n1_hints and ap and b(g("ap_alt_hold")) and in_mach and alt > 20000 and abs(vs) < 300 and tgt > 0.3:
            if self.cruise_since is None:
                self.cruise_since = now
            self.mach_tr.add(now, mach)
            r = self.mach_tr.rate()
            if r is not None and now - self.cruise_since > 60:
                dev = mach - tgt
                if dev > 0.01 and r > -0.0001:
                    self.note("mach_thr", f"Крейсер: M{mach:.2f} при цели M{tgt:.2f} и не падает — N1 −1%", 45,
                              en="mach high, reduce thrust one percent")
                elif dev < -0.01 and r < 0.0001:
                    self.note("mach_thr", f"Крейсер: M{mach:.2f} при цели M{tgt:.2f} и не растёт — N1 +1%", 45,
                              en="mach low, add one percent")
        else:
            self.cruise_since = None
            self.mach_tr.clear()

    VRS_IAS, VRS_VS = 30, -300      # below this speed a descent faster than this risks the vortex ring state

    def heli_watch(self, s, now, air):
        """Rotor RPM, governor, vortex ring state."""
        g = lambda k: s.get(k) or 0.0
        nr, pct = g("nr"), g("nr_pct")
        if pct > 85 and "gov" in s and not b(g("gov")):
            self.note("gov", "GOVERNOR ВЫКЛ — обороты держишь сам коррекцией", 60, en="governor off")
        if not air:
            return
        green = getattr(self.fo.cfg, "nr_green", None) or []
        x, (lo, hi) = (nr, green) if len(green) == 2 else (pct, (97, 104))
        unit = "" if len(green) == 2 else "%"
        if x > 0:
            if x < lo:
                self.note("nr_low", f"МАЛЫ ОБОРОТЫ ВИНТА: NR {x:.0f}{unit} (зелёная {lo}–{hi}) — шаг ВНИЗ, газ полностью", 3,
                          en="low rotor R P M, lower collective")
            elif x > hi:
                self.note("nr_high", f"Велики обороты винта: NR {x:.0f}{unit} (зелёная {lo}–{hi}) — шаг чуть вверх", 6,
                          en="high rotor R P M")
        if g("ra") > 20 and g("ias") < self.VRS_IAS and g("vs") < self.VRS_VS:
            self.note("vrs", f"ВИХРЕВОЕ КОЛЬЦО близко: VS {g('vs'):+.0f} при IAS {g('ias'):.0f} — ручку вперёд, набери скорость", 4,
                      en="settling with power, forward cyclic")

    def takeoff_config(self, s, p, now):
        """TAKEOFF CONFIG: takeoff thrust / the roll begins with the flaps outside the type's takeoff detents.
        EDRZ 09.12: the 737 rolled with flaps UP after ground checks; the chat noticed at 101 kt."""
        cfg = self.fo.cfg
        allowed = [str(x).upper() for x in (getattr(cfg, "takeoff_flaps", None) or [])]
        if not allowed:
            return
        g = lambda k: s.get(k) or 0.0
        if now - getattr(self, "touchdown_at", -1e9) < 120:     # rollout: reverse thrust, flaps still out
            return
        ias = g("ias")
        n1 = max(g("n1_1"), g("n1_2")) if "n1_1" in s else 0.0
        rolling = ias > 40 and ias >= (p.get("ias") or 0)
        if not (rolling or n1 > 70) or (cfg.v1 and ias > cfg.v1):
            return
        idx = int(round(g("flaps")))
        label = fo_aircraft.flap_label(cfg, idx).upper()
        if label not in allowed:
            self.note("to_config", f"TAKEOFF CONFIG: закрылки {label}, для взлёта {'/'.join(allowed)}", 5,
                      en="takeoff config, flaps")

    # --- routine by phase (cfg.routine, entrusted by the captain 2026-12-06): never changes the flight path
    def routine(self, s, p, now, air, glider=False):
        g = lambda k: s.get(k) or 0.0
        cfg = self.fo.cfg
        if glider:      # no lights, no yaw damper: only BARO at TA / TL below
            self.landed_at = None
            self.takeoff_pending = False
        if not air:
            # after landing, off the runway (turned > 35° from the landing heading at taxi speed): LDG off, TAXI on
            # (flaps: copilot's auto, or here if auto is off). Not on the rollout: LIMF→EHAM 09.12 the mission
            # penalized "landing lights off" when this fired at GS < 30 still on the runway.
            hdg0 = getattr(self, "landed_hdg", None)
            off_rwy = hdg0 is None or abs((g("hdg") - hdg0 + 180) % 360 - 180) > 35
            if self.landed_at is not None and now - self.landed_at > 5 and g("gs") < 30 and off_rwy:
                self.landed_at = None
                cmds = []
                sw = getattr(cfg, "lights", None) or {}     # switch lights: their simvars lie (737) - just set them
                # LDG stays ON here: OPSR 14.12 the mission penalized LDG off before the hold-short line;
                # it goes off with the parking brake (below)
                self.ldg_off_pending = "landing" in sw or b(g("l_landing"))
                if "taxi" in sw or ("l_taxi" in s and not b(g("l_taxi"))):
                    cmds.append("lights taxi on")
                if not getattr(cfg, "auto", True) and int(round(g("flaps"))) > 0:
                    cmds.append("flaps up")
                self.act("after_landing", cmds, "После посадки", "after landing items done")
            elif getattr(self, "ldg_off_pending", False) and b(g("pbrake")) and g("gs") < 1:
                self.ldg_off_pending = False
                self.act("after_landing_ldg", ["lights landing off"], "Стоянка после посадки",
                         "landing lights off")
            return
        if self.takeoff_pending and g("ra") > 400 and g("vs") > 0:
            self.takeoff_pending = False
            cmds = []
            if "yd" in s and not b(g("yd")):
                cmds.append("yd on")
            off = [n for n, k in (("strobe", "l_strobe"), ("nav", "l_nav")) if k in s and not b(g(k))]
            if off:
                cmds.append("lights " + " ".join(off) + " on")
            sw = getattr(cfg, "lights", None) or {}
            if "taxi" in sw or ("l_taxi" in s and b(g("l_taxi"))):  # OJ40 08.12: TAXI on to FL180 until asked
                cmds.append("lights taxi off" if "turnoff" not in sw else "lights taxi turnoff off")
            self.act("after_takeoff", cmds, "После взлёта", "after takeoff items done")
        alt, palt = g("alt"), p.get("alt") or g("alt")
        ta, tl = self.fo.transition()
        if ta and alt < ta:
            self.ta_armed = True       # below TA: the next climb through it sets STD once
        elif ta and alt >= ta and b(g("baro_std")):
            self.ta_armed = False      # already STD above TA: nothing to do until we are below TA again
        # only when cleared above TA: EYPP 07.12 the AP levelled at 5 000 = TA, overshot it and the window set STD.
        # Armed instead of "at the crossing": EHAM 09.12 ALT SEL was 5 000 = TA at the crossing, was raised to FL330
        # a minute later, and STD never came (FL320 on QNH).
        if (ta and getattr(self, "ta_armed", False) and alt >= ta and g("vs") > 0 and g("ap_alt") > ta + 500
                and not b(g("baro_std"))):
            self.ta_armed = False
            self.act("ta", ["baro std"], f"Высота перехода {ta}: BARO STD", "transition altitude, standard set")
        if abs(alt - palt) < 1000:     # a real crossing, not a jump
            if tl and palt > tl >= alt and g("vs") < 0 and (b(g("baro_std")) or abs(g("baro") - g("qnh")) > 1.5):
                self.act("tl", ["baro qnh"], f"Эшелон перехода: BARO QNH {g('qnh'):.0f}", "transition level, Q N H set")

    def act(self, key, cmds, text, en):
        """Run routine commands in a thread (each one verifies itself), then tell the captain."""
        now = time.time()
        if not cmds or key in self.busy or now - self.done_at.get(key, 0) < 60:
            return      # EDRZ 07.12: BARO STD at TA made the altitude jump back below TA -> done twice
        self.busy.add(key)
        self.done_at[key] = now

        def run():
            try:
                res = [self.fo.execute(c, auto=True) for c in cmds]
            except Exception as e:  # noqa
                res = [f"✗ {e!r}"]
            finally:
                self.busy.discard(key)
            bad = [l for r in res for l in r.splitlines() if l[:1] in "✗?"]
            if bad:
                fo_log("warn", f"{text}: не вышло — {'; '.join(bad)}", en="routine item failed, check")
            else:
                fo_log("say", f"{text}: {', '.join(cmds)} — сделано", en=en)

        threading.Thread(target=run, daemon=True).start()

    def repositioned(self, p, s):
        fo = self.fo
        g = fo.g
        lat, ver = fo.modes()
        ap = "AP ВКЛ " + f"{lat}/{ver}" if b(g("ap")) else "AP выкл"
        fuel = f"топливо {fnum(g('fuel'))} lb"
        if p.get("fuel") and g("fuel") < 0.6 * p["fuel"]:
            fuel += f" (было {fnum(p['fuel'])}!)"
        baro = "STD" if b(g("baro_std")) else f"{g('baro'):.0f}"
        glider = fo.glider()
        where = f"ПЕРЕНОС: {'на земле' if b(g('on_ground')) else 'в воздухе'}, ALT {fnum(g('alt'))}, "
        heli = fo.heli()
        if glider or heli:      # no AP; a glider has no fuel either
            fo_log("warn", where + f"RA {fnum(g('ra'))}, IAS {g('ias'):.0f}, " + (f"{fuel}, " if heli else "")
                   + f"BARO {baro} (QNH {g('qnh'):.0f})", en=f"reposition. altitude {g('alt'):.0f}")
        else:
            fo_log("warn", where + f"{ap}, ALT SEL {fnum(g('ap_alt'))}, {fuel}, BARO {baro} (QNH {g('qnh'):.0f})",
                   en=f"reposition. fuel {g('fuel'):.0f} pounds. autopilot {'on' if b(g('ap')) else 'off'}. "
                      f"altitude preselect {g('ap_alt'):.0f}")
        self.last.pop("altsel0", None)
        for t in (self.ias_tr, self.xtk_tr, self.mach_tr):
            t.clear()
        self.cruise_since = None
        self.takeoff_pending, self.landed_at = False, None
        # "skip to takeoff" / reload resets FD, ALT SEL (0), BARO (1013) and maybe the FMC perf: remind the checks
        cfg = fo.cfg
        ground = b(g("on_ground"))
        chk, chk_en = [], []
        if "fd" in s and not b(g("fd")) and not glider and not heli:
            chk.append("FD выкл"); chk_en.append("flight director")
        if g("ap_alt") < 100 and not glider and not heli:
            chk.append("ALT SEL 0"); chk_en.append("altitude preselect")
        if not ground and b(g("ap")) and b(g("ap_nav")) and not b(g("ap_hdg")) and not b(g("ap_apr")):
            # LIMW 07.12: after the skip NAV flew the sim's stale plan - into each slope of the valley in turn
            chk.append(f"AP в NAV — ведёт по плану сима (курс {g('hdg'):03.0f}°), нужен HDG")
            chk_en.append("autopilot in nav, set a heading")
        std, qnh = b(g("baro_std")), g("qnh")
        baro = "STD" if std else f"{g('baro'):.0f}"
        ta, tl = fo.transition()
        if (ground or g("alt") < ta) and qnh > 900 and (std or abs(g("baro") - qnh) > 1.5):
            chk.append(f"BARO {baro} ≠ QNH {qnh:.0f}"); chk_en.append("baro")
        elif not ground and g("alt") > tl + 1000 and not std:
            chk.append("BARO не STD"); chk_en.append("baro standard")
        if ground and not glider and not heli:
            chk.append(f"V-скорости{' в FMC' if cfg.fmc_event else ''} и «fo v» (сейчас {cfg.v1}/{cfg.vr}/{cfg.v2})")
            chk_en.append("V speeds")
        if chk:
            fo_log("warn", "ЧЕК после переноса: " + "; ".join(chk),
                   en="after reposition, check " + ", ".join(chk_en))
        # a skip onto the approach jumps over the 10 000 ft crossing that switches the landing lights on:
        # ULLS→USPB and USPP→UTTT 12.12 both approaches were flown with LDG off (procedures 50 % on the first)
        sw = getattr(cfg, "lights", None) or {}
        if (not ground and not glider and not heli and getattr(cfg, "auto", True) and getattr(cfg, "fl100_lights", True)
                and g("alt") < 10000 and ("landing" in sw or ("l_landing" in s and not b(g("l_landing"))))):
            self.act("repos_ldg", ["lights landing on"], "После переноса ниже 10 000: LDG ВКЛ",
                     "landing lights on")

    def ap_off(self):
        try:
            with self.fo.cmd_lock:
                res = self.fo.mode("ap", False)
        except Exception as e:  # noqa
            res = f"✗ {e}"
        fo_log("warn", "Борьба с автопилотом — AP ОТКЛЮЧЁН вторым пилотом" if res.startswith("✓") else f"AP OFF не вышло: {res}",
               en="autopilot disconnected" if res.startswith("✓") else "autopilot disconnect failed")


# ------------------------------------------------------------------ first officer
class FirstOfficer:
    def __init__(self):
        self.client = SimClient(VARS)
        self.profiles = fo_aircraft.load_all()
        self.settings = self.load_settings()
        pin = self.settings.get("aircraft_pin")
        self.aircraft = pin if pin in self.profiles else fo_aircraft.GENERIC
        self.seen_type = None       # (TITLE, ATC MODEL) the profile was last chosen for
        self.cfg = make_cfg(self.aircraft, self.settings, self.profiles)
        self.apply_alt_slot()
        self.monitor = Monitor(self.cfg, MonitorSim(self), None)
        self.advisor = Advisor(self)
        self.data_bad = None        # reason the sim data is garbage (loading), or None
        self.data_ok_since = None   # first good sample after garbage: watch resumes after DATA_SETTLE s
        self.bad_snapshot = None    # last real state before the data froze (None: garbage / loading)
        self.frozen_sig = self.frozen_since = None
        self.cmd_lock = threading.Lock()
        self.input_lock = threading.Lock()  # one SimConnect connection for input events, shared by threads
        self.inputs = None
        self.stop = False
        self.chase_id = 0           # heading-bug lead in a big turn (hdg_chase); +1 cancels it
        self.ta_pin = None          # (TA, TL) set by «fo ta» for this session; None = region / setting
        self.ap_on_at = 0.0         # when the first officer last engaged / disengaged the AP (the advisor tells a
        self.ap_off_at = 0.0        # commanded disconnect from one nobody asked for)

    def transition(self):
        """(TA, TL): «fo ta» for this session, else a region with a fixed one (North America 18 000), else the
        window setting (ta / tl, 5 000 / 7 000)."""
        if getattr(self, "ta_pin", None):
            return self.ta_pin
        s = self.client.state
        if s.get("lat") is not None and s.get("lon") is not None:
            r = region_transition(s["lat"], s["lon"])
            if r:
                return r
        return getattr(self.cfg, "ta", 0), getattr(self.cfg, "tl", 0)

    # -- settings: window settings at the top level, V-speeds per aircraft in "aircraft": {id: {...}}.
    # Type limits are never saved: they live in aircraft/<id>/profile.json.
    def load_settings(self):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                s = json.load(f)
        except (OSError, ValueError):
            s = {}
        if "aircraft" not in s:
            # before 2026-12-08 the file was flat and every flight was on the CJ4
            old = {k: s[k] for k in fo_aircraft.FLIGHT_KEYS if k in s}
            s["aircraft"] = {"cj4": old} if old else {}
        for k in fo_aircraft.BASE:
            s.pop(k, None)
        return s

    def save_settings(self):
        c = vars(self.cfg)
        self.settings.update({k: c[k] for k in DEFAULTS if k in c})
        self.settings.setdefault("aircraft", {})[self.aircraft] = {k: c[k] for k in fo_aircraft.FLIGHT_KEYS}
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=1, ensure_ascii=False)
        except OSError:
            pass

    # -- player settings (fo settings / fo set <key> <value>)
    def settings_text(self):
        c = self.cfg
        rows = [
            ("language", c.language, "язык второго пилота в чате и окне (ru | en)"),
            ("voice", "on" if c.voice else "off", "говорить вслух (on | off)"),
            ("voice_lang", c.voice_lang, "язык голосовых советов (en | ru); колбэки всегда по-английски"),
            ("voice_en", c.voice_en, "голос для английского (fo set voice_en Microsoft Zira Desktop)"),
            ("voice_ru", c.voice_ru, "голос для русского"),
            ("listen", c.listen, "голосовой ввод: ptt — держать клавишу | always — слушает всегда | off"),
            ("ptt_key", c.ptt_key, "клавиша push-to-talk (имя из библиотеки keyboard: left ctrl, f13, …)"),
            ("mic", c.mic if c.mic is not None else "по умолчанию", "микрофон (номер из fo_voice.py --devices)"),
            ("vad_level", c.vad_level, "always: порог речи; ловит шум — больше, не слышит — меньше"),
            ("headphones", c.headphones, "always: on — в наушниках, слушаю всё; off — динамики, отсеиваю своё эхо"),
        ]
        out = ["Настройки (fo set <ключ> <значение>):"]
        out += [f"  {k:<10} {v!s:<26} {d}" for k, v, d in rows]
        out.append(f"  ключ голоса: {'есть' if os.path.exists(PushToTalkProcess.KEY_FILE) else 'нет (vosco-key.txt) — голосовой ввод не работает'}")
        return "\n".join(out)

    def set_setting(self, line):
        parts = line.split(None, 2)
        if len(parts) < 3:
            return self.settings_text()
        k, v = parts[1].lower(), parts[2].strip().strip('"')
        if k not in USER_SETTINGS:
            return f"✗ нет такой настройки «{k}». Есть: {', '.join(USER_SETTINGS)}"
        allowed = USER_SETTINGS[k]
        if allowed and v.lower() not in allowed:
            return f"✗ {k}: {' | '.join(allowed)}"
        if k == "voice":
            self.cfg.voice = VOICE.enabled = v.lower() == "on"
        elif k in ("vad_level",):
            self.cfg.vad_level = int(v)
        elif k == "mic":
            self.cfg.mic = None if v.lower() in ("default", "none", "-") else (int(v) if v.isdigit() else v)
        else:
            setattr(self.cfg, k, v.lower() if allowed else v)
        self.save_settings()
        note = ""
        if k == "voice_lang":
            VOICE.lang = self.cfg.voice_lang
        elif k in ("voice_en", "voice_ru"):
            old = VOICE.en_v if k == "voice_en" else VOICE.ru_v
            if old:
                old.close()
            nv = copilot.Voice(v, self.cfg.voice_rate)
            if k == "voice_en":
                VOICE.en_v = nv
                VOICE.en("first officer ready")
            else:
                VOICE.ru_v = nv
                VOICE.ru("Второй пилот на связи")
        elif k in ("listen", "ptt_key", "mic", "vad_level", "headphones"):
            PTT.stop()
            note = " — " + (PTT.start() if self.cfg.listen != "off" else "голосовой ввод выключен")
        elif k == "language":
            note = " — второй пилот в чате перейдёт на " + ("английский" if v.lower() == "en" else "русский")
        return f"✓ {k} = {getattr(self.cfg, k)}{note}"

    # -- aircraft type
    def engine_kind(self):
        """jet | turboprop | piston | none: the profile's, else the sim's ENGINE TYPE (2 = none: a glider)."""
        return self.cfg.engine or {0: "piston", 1: "jet", 2: "none", 5: "turboprop"}.get(int(self.g("eng_type", 1)), "jet")

    def glider(self):
        return self.engine_kind() == "none"

    def heli(self):
        return str(self.client.state.get("category") or "").strip().lower().startswith("heli")

    def vtol(self):
        """An airplane that hovers (profile vtol, the Midnight eVTOL): helicopter callouts, a hover is not garbage."""
        return bool(getattr(self.cfg, "vtol", False))

    def set_aircraft(self, pid, why=""):
        """Switch the type profile. cfg is updated in place: the monitor and the advisor keep their references."""
        self.profiles = fo_aircraft.load_all()      # a profile edited during the session is picked up
        if pid not in self.profiles:
            raise ValueError(f"нет профиля «{pid}». Есть: {', '.join(self.profiles)}")
        self.save_settings()                         # the previous type's V-speeds
        self.aircraft = pid
        vars(self.cfg).update(vars(make_cfg(pid, self.settings, self.profiles)))
        self.apply_alt_slot()
        self.monitor.build_ra_calls()
        p = self.profiles[pid]
        title = (self.s.get("title") or "").strip()
        set_console_title(p)
        if pid == fo_aircraft.GENERIC:
            fo_log("warn", f"Самолёт «{title or '?'}» — профиля нет, работаю как с неизвестным типом: без лимитов "
                           f"закрылок/шасси, без подсказок РУД и FMC. Знания о типе: aircraft/<id>/ (fo aircraft)",
                   en="new aircraft type, no profile yet")
        else:
            fo_log("info", f"Самолёт: {p['name']} (профиль aircraft/{pid}{', ' + why if why else ''})"
                           + (f" — «{title}»" if title else ""), speak=False)

    def apply_alt_slot(self):
        """ALT SEL of this type: the plain simvar, or the MCP's own altitude slot (profile alt_slot)."""
        self.client.alias = {"ap_alt": "ap_alt3"} if getattr(self.cfg, "alt_slot", 0) == 3 else {}

    def detect_aircraft(self):
        """Pick the profile by TITLE / ATC MODEL when they change (a new flight / aircraft), unless pinned."""
        if self.settings.get("aircraft_pin"):
            return
        seen = ((self.s.get("title") or "").strip(), (self.s.get("atc_model") or "").strip())
        if not seen[0] or seen == self.seen_type:
            return
        self.seen_type = seen
        pid = fo_aircraft.match(self.profiles, *seen)
        if pid != self.aircraft or pid == fo_aircraft.GENERIC:
            self.set_aircraft(pid, "по названию в симе")

    def aircraft_cmd(self, a):
        if a:
            x = a[0].lower()
            if x == "auto":
                self.settings["aircraft_pin"] = None
                # always re-read: a type folder just made / profile.json just edited must be seen now
                # (detect_aircraft matched against the old list and kept "generic")
                self.profiles = fo_aircraft.load_all()
                self.seen_type = ((self.s.get("title") or "").strip(), (self.s.get("atc_model") or "").strip())
                self.set_aircraft(fo_aircraft.match(self.profiles, *self.seen_type), "по названию в симе")
                self.save_settings()
                return f"✓ Профиль по названию в симе: {self.aircraft}"
            self.set_aircraft(x, "закреплён вручную")
            self.settings["aircraft_pin"] = x
            self.save_settings()
            return f"✓ Профиль {x} закреплён (снять: fo aircraft auto)"
        p, c, g = self.profiles[self.aircraft], self.cfg, self.g
        eng = {0: "поршневой", 1: "реактивный", 2: "нет (планер)", 5: "турбовинтовой"}.get(int(g("eng_type", -1)), "?")
        design = " ".join(f"{n} {g(k):.0f}" for n, k in (("VS0", "d_vs0"), ("VS1", "d_vs1"), ("VR", "d_vr"),
                                                          ("VC", "d_vc")) if g(k) > 0)
        lines = [
            f"Самолёт в симе: «{(self.s.get('title') or '').strip()}»  ATC MODEL {(self.s.get('atc_model') or '').strip() or '—'}",
            f"  двигатели: {int(g('n_eng'))} × {eng}" + (f"   конструктивные скорости: {design}" if design else ""),
            f"Профиль: {self.aircraft} — {p['name']}"
            + (" (закреплён)" if self.settings.get("aircraft_pin") else " (по названию)"),
            f"  закрылки {'/'.join(map(str, c.flap_labels)) or 'по индексу'}  VFE {c.vfe or '—'}  VLE {c.vle or '—'}  VNE {c.vne or '—'}  "
            f"чистое мин. {c.clean_min or '—'}  мало топлива < {c.fuel_low or '—'} lb",
            f"  V1/VR/V2/VT {c.v1}/{c.vr}/{c.v2}/{c.vt}  Vref {c.vref}   Мах {c.mach_changeover or '—'}   "
            f"подсказки РУД {'да' if c.climb_n1_min else 'нет'}   FMC {'да' if c.fmc_event else 'нет'}",
            f"  знания о типе: {os.path.relpath(fo_aircraft.notes_path(p), HERE)}",
            f"Профили: {', '.join(self.profiles)}   (fo aircraft <id> — закрепить, fo aircraft auto — по названию)",
        ]
        return "\n".join(lines)

    # -- state access
    @property
    def s(self):
        return self.client.state

    def g(self, k, default=0.0):
        v = self.client.state.get(k)
        return default if v is None else v

    DATA_SETTLE = 5.0
    FROZEN = 4.0        # s of bit-identical data while moving = the sim is not running the flight

    def reset_watch(self):
        self.monitor = Monitor(self.cfg, MonitorSim(self), None)
        self.advisor = Advisor(self)

    def frozen(self, now):
        """Seconds the data has not changed at all while the aircraft should be moving, else 0. Mission crash to
        the menu (2026-12-07 00:01) / pause: SimConnect keeps sending the last frame, and the window took it for
        a reposition and called a TOUCHDOWN."""
        s = self.s
        sig = tuple(s.get(k) for k in FROZEN_KEYS)
        if sig != getattr(self, "frozen_sig", None):
            self.frozen_sig, self.frozen_since = sig, now
            return 0.0
        moving = not b(s.get("on_ground")) or (s.get("ias") or 0) > 30 or (s.get("gs") or 0) > 3
        return now - self.frozen_since if moving else 0.0

    def check_data(self, now):
        """True when the sim data is real and the watch (callouts + advisor) may run."""
        why = sim_data_problem(self.s, self.vtol())
        froze = 0.0 if why else self.frozen(now)
        if why:
            if not self.data_bad or self.bad_snapshot is not None:
                fo_log("info", f"Мусорные данные сима ({why}) — похоже, загрузка; предупреждения на паузе", speak=False)
                self.reset_watch()
                self.bad_snapshot = None
        elif froze >= self.FROZEN:
            why = f"данные замерли {froze:.0f} с — пауза или сим в меню?"
            if not self.data_bad:
                # keep the watch as it was: after a plain pause it just goes on
                fo_log("info", "Данные сима замерли — пауза или сим вылетел в меню? Предупреждения на паузе", speak=False)
                self.bad_snapshot = dict(self.s)
        if why:
            self.data_bad, self.data_ok_since = why, None
            return False
        if self.data_bad:
            if self.data_ok_since is None:
                self.data_ok_since = now
            if now - self.data_ok_since < self.DATA_SETTLE:
                return False
            snap, self.bad_snapshot = self.bad_snapshot, None
            self.data_bad = self.data_ok_since = None
            s = self.s
            if (snap is not None and dist_nm(snap["lat"], snap["lon"], s["lat"], s["lon"]) < 5
                    and abs(snap["alt"] - s["alt"]) < 3000):
                fo_log("info", "Данные сима снова идут — наблюдение продолжается", speak=False)
                return True
            self.reset_watch()
            fo_log("info", "Данные сима в норме — наблюдение возобновлено", speak=False)
            self.advisor.repositioned(snap or {}, s)
        return True

    def fresh(self):
        return self.client.connected and time.time() - self.client.last_data < 3

    def wait_for(self, pred, timeout=1.2):
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                if pred(self.client.state):
                    return True
            except (KeyError, TypeError):
                pass
            time.sleep(0.05)
        return False

    # -- primitive actions with verification
    def send(self, name, value=0):
        ids = self.client.event(name, value)
        return self.client.event_error(ids)

    def hdg_chase(self, target, sign, last):
        """Move the bug along a big turn, HDG_LEAD ahead, until it is on `target`. Stops if AP/HDG goes off,
        if someone else turns the bug (the captain's knob) or after a new hdg/bug command."""
        cid = self.chase_id

        def run():
            nonlocal last
            t0, sent_at = time.time(), time.time()
            while not self.stop and self.chase_id == cid and time.time() - t0 < 600:
                time.sleep(1.0)
                g = self.g
                if self.chase_id != cid or not (b(g("ap")) and b(g("ap_hdg"))):
                    return
                if time.time() - sent_at > 2.0 and angdiff(g("hdg_bug"), last) > 3:   # (readback lags a send)
                    fo_log("warn", f"Курс (bug) сменили вручную ({g('hdg_bug'):03.0f}°) — разворот на {target:03.0f}° "
                                   f"больше не веду", en="heading bug changed, turn handed over")
                    return
                bug, done = hdg_lead_bug(g("hdg"), target, sign)
                if done or angdiff(bug, last) >= 3:
                    with self.cmd_lock:
                        if self.chase_id != cid:
                            return
                        if getattr(self.cfg, "fcu_steps", False):
                            self.click_to("HEADING_BUG_SET", "hdg_bug", round(bug), 0.5)
                        else:
                            self.send("HEADING_BUG_SET", round(bug))
                    last, sent_at = round(bug), time.time()
                if done:
                    return

        threading.Thread(target=run, daemon=True, name="hdg-chase").start()

    # SET event -> (click up, click down) for a panel that only takes knob clicks (profile fcu_steps)
    KNOB_EVENTS = {"HEADING_BUG_SET": ("HEADING_BUG_INC", "HEADING_BUG_DEC"),
                   "AP_ALT_VAR_SET_ENGLISH": ("AP_ALT_VAR_INC", "AP_ALT_VAR_DEC"),
                   "AP_SPD_VAR_SET": ("AP_SPD_VAR_INC", "AP_SPD_VAR_DEC")}
    KNOB_SLOW = 0.4

    def click_to(self, event, key, target, tol, timeout=25.0):
        """Turn an AP panel knob to `target` click by click, reading the value back (the sim speeds up fast clicks:
        A320 11.12, 5 clicks in a burst moved the bug 9 degrees). None = on target, else why it stopped."""
        up, down = self.KNOB_EVENTS[event]
        hdg = key == "hdg_bug"

        def left():
            d = target - self.g(key)
            return (d + 180) % 360 - 180 if hdg else d
        t0, best, worse = time.time(), None, 0
        while time.time() - t0 < timeout:
            d = left()
            if abs(d) <= tol:
                return None
            if best is not None and abs(d) >= best:
                worse += 1
                if worse >= 3:          # the step is coarser than what is left (ALT knob on 1000)
                    return "шаг ручки крупнее остатка"
            else:
                best, worse = abs(d), 0
            if worse or (key != "ap_alt" and abs(d) <= 12):
                time.sleep(self.KNOB_SLOW)      # near the target: a slow click is one unit, a fast one jumps
            was = self.g(key)
            err = self.send(up if d > 0 else down)
            if err:
                return f"сим не принял ({err})"
            if not self.wait_for(lambda s: s[key] != was, 1.2):
                return "ручка не крутится"
        return "не успел докрутить"

    def set_value(self, label, event, value, key, target, tol, shown):
        if event in self.KNOB_EVENTS and (getattr(self.cfg, "fcu_steps", False) or
                                          (event == "AP_ALT_VAR_SET_ENGLISH" and getattr(self.cfg, "alt_knob", False))):
            # whole units only: half a degree / knot of tolerance, 10 ft for the altitude
            why = self.click_to(event, key, value, 10 if key == "ap_alt" else 0.5)
            if why is None:
                return f"✓ {label} {shown} (ручкой)"
            return f"? {label}: {why}, сейчас {fnum(self.g(key))} (ждал {shown})"
        err = self.send(event, value)
        if err:
            return f"✗ {label}: симулятор не принял {event} ({err})"
        if key is None:
            return f"✓ {label} {shown} (отправлено, без проверки)"
        if self.wait_for(lambda s: abs(s[key] - target) <= tol if key not in ("hdg_bug", "crs1", "crs2")
                         else angdiff(s[key], target) <= tol):
            return f"✓ {label} {shown}"
        return f"? {label}: отправил {event}, но сейчас {key} = {fnum(self.g(key), '{:.2f}')} (ждал {shown})"

    def set_bool(self, label, key, want, idem, toggle=None):
        if key not in self.s:
            return f"✗ {label}: нет данных {key}"
        if b(self.s[key]) == want:
            return f"✓ {label} уже {'ВКЛ' if want else 'ВЫКЛ'}"
        tried = []
        for ev, val in idem:
            err = self.send(ev, val)
            tried.append(ev + (f"({err})" if err else ""))
            if not err and self.wait_for(lambda s: b(s[key]) == want, 1.0):
                return f"✓ {label} {'ВКЛ' if want else 'ВЫКЛ'}"
        if toggle and b(self.s[key]) != want:
            err = self.send(toggle)
            tried.append(toggle + (f"({err})" if err else ""))
            if not err and self.wait_for(lambda s: b(s[key]) == want, 1.5):
                return f"✓ {label} {'ВКЛ' if want else 'ВЫКЛ'}"
            if not err:
                # the simvar did not follow: on a type whose switch is not tied to it (737 lights) the toggle may
                # still have flipped the real switch - flip it back rather than leave it in an unknown state
                self.send(toggle)
                tried.append(toggle + " ещё раз (вернул)")
        return f"✗ {label}: не переключилось (пробовал {', '.join(tried)})"

    MODES = {
        "ap": ("Автопилот", "ap", [("AUTOPILOT_ON", 0)], [("AUTOPILOT_OFF", 0)], "AP_MASTER"),
        "fd": ("Директор (FD)", "fd", [], [], "TOGGLE_FLIGHT_DIRECTOR"),
        "yd": ("Демпфер рыскания (YD)", "yd", [("YAW_DAMPER_ON", 0)], [("YAW_DAMPER_OFF", 0)], "YAW_DAMPER_TOGGLE"),
        "hdg": ("Режим HDG", "ap_hdg", [("AP_HDG_HOLD_ON", 0)], [("AP_HDG_HOLD_OFF", 0)], "AP_PANEL_HEADING_HOLD"),
        "althold": ("Режим ALT", "ap_alt_hold", [("AP_ALT_HOLD_ON", 0)], [("AP_ALT_HOLD_OFF", 0)], "AP_PANEL_ALTITUDE_HOLD"),
        "vs": ("Режим VS", "ap_vs", [("AP_VS_ON", 0)], [("AP_VS_OFF", 0)], "AP_PANEL_VS_HOLD"),
        "flc": ("Режим FLC", "ap_flc", [("FLIGHT_LEVEL_CHANGE_ON", 0)], [("FLIGHT_LEVEL_CHANGE_OFF", 0)], "FLIGHT_LEVEL_CHANGE"),
        "nav": ("Режим NAV", "ap_nav", [("AP_NAV1_HOLD_ON", 0)], [("AP_NAV1_HOLD_OFF", 0)], "AP_NAV1_HOLD"),
        "apr": ("Режим APPR", "ap_apr", [("AP_APR_HOLD_ON", 0)], [("AP_APR_HOLD_OFF", 0)], "AP_APR_HOLD"),
    }

    XPDR_MODES = {"off": 0, "stby": 1, "standby": 1, "sby": 1, "test": 2, "on": 3, "alt": 4, "tara": 4}

    def switch_set(self, label, spec, want, *keys):
        """A cockpit switch from the profile ({"on": [[EVENT, value], ...], "off": [...]}) via input events.
        If the switch has a simvar that follows it (keys), wait for it; else say it is unchecked."""
        sent = []
        for ev, val in spec["on" if want else "off"]:
            self.input_set(ev, val)
            sent.append(f"{ev}={val}")
        state = "ВКЛ" if want else "ВЫКЛ"
        keys = [k for k in keys if k in self.s]
        if keys:
            if self.wait_for(lambda s: all(b(s[k]) == want for k in keys), 2.0):
                return f"✓ {label} {state} — тумблером ({', '.join(sent)})"
            return f"? {label}: тумблер ({', '.join(sent)}) отправлен, а {', '.join(keys)} не {state} — проверь fo look"
        return f"✓ {label} {state} — тумблером ({', '.join(sent)}; simvar нет, проверка — fo look)"

    def mode(self, name, want=True):
        label, key, on, off, toggle = self.MODES[name]
        if name == "ap":
            if want:
                self.ap_on_at = time.time()
            else:
                self.ap_off_at = time.time()
        return self.set_bool(label, key, want, on if want else off, toggle)

    def ap_still_on(self, hold=2.5):
        """After engaging the AP: is it still on `hold` s later? KSFO-KLAX 09.12: CMD A was accepted and dropped
        6 s later (hand-flown final, yoke deflected); "sent" is not "flying"."""
        t0 = time.time()
        if self.wait_for(lambda s: not b(s["ap"]), hold):
            return (f"\n✗ AP отключился через {time.time() - t0:.1f} с после включения — штурвал отклонён / "
                    f"самолёт не стабилизирован? Ведёт КВС руками")
        return f"\n✓ AP держится ({hold:.0f} с после включения)"

    def set_speed(self, arg):
        """'250' -> IAS target in knots (AP speed in IAS); 'm0.72' / '0.72' -> Mach target (AP speed in Mach)."""
        s = arg.lower().lstrip("m")
        v = float(s)
        if arg.lower().startswith("m") or v < 1.5:
            # number first, then the Mach/IAS switch: the switch alone leaves the old Mach target
            r1 = self.set_value("Мах", "AP_MACH_VAR_SET", round(v * 100), "ap_mach", v, 0.006, f"M{v:.2f}")
            r2 = self.set_bool("Скорость AP в Махе", "ap_in_mach", True, [("AP_MANAGED_SPEED_IN_MACH_ON", 0)],
                               "AP_MANAGED_SPEED_IN_MACH_TOGGLE")
            return f"{r1}\n{r2}"
        r1 = self.set_bool("Скорость AP в Махе", "ap_in_mach", False, [("AP_MANAGED_SPEED_IN_MACH_OFF", 0)],
                           "AP_MANAGED_SPEED_IN_MACH_TOGGLE")
        r2 = self.set_value("Скорость", "AP_SPD_VAR_SET", round(v), "ap_spd", v, 1, f"{v:.0f} kt")
        return f"{r1}\n{r2}" if not r1.startswith("✓ Скорость AP в Махе уже") else r2

    # verified in the sim 2026-12-06 (CJ4, on the ground): ANTI_ICE_SET_ENGn, TOGGLE_STRUCTURAL_DEICE,
    # WINDSHIELD_DEICE_SET/ON/OFF. Pitot heat did not react to PITOT_HEAT_* (it stays on with power) - read-only.
    def anti_ice(self, A):
        if not A or A[-1] not in ("on", "off", "вкл", "выкл"):
            raise ValueError("ice eng|wing|ws|all on|off")
        want = A[-1] in ("on", "вкл")
        what = A[:-1] or ["all"]
        if "all" in what:
            what = ["eng", "wing"]
        out = []
        sw = getattr(self.cfg, "ice", None) or {}
        keys = {"eng": ("ai_eng1", "ai_eng2"), "wing": ("ai_wing",), "ws": ("ai_ws",)}
        for w in what:
            kind = ("eng" if w in ("eng", "engine", "engines") else "wing" if w in ("wing", "wings", "крыло", "struct")
                    else "ws" if w in ("ws", "windshield", "стекло") else None)
            if kind in sw:
                # a type whose anti-ice are panel switches (737 08.12: ANTI_ICE_SET_ENGn did nothing, the input
                # event ANTI_ICE_ENG_n is inverted 0 = ON); the simvars follow the switches there
                n_eng = int(self.g("n_eng", 2)) or 2
                ks = keys[kind][:n_eng] if kind == "eng" else keys[kind]
                out.append(self.switch_set({"eng": "Обогрев двигателей", "wing": "Обогрев крыла",
                                            "ws": "Обогрев стекла"}[kind], sw[kind], want, *ks))
                continue
            if w in ("eng", "engine", "engines"):
                for n in range(1, min(int(self.g("n_eng", 2)) or 2, 2) + 1):  # C208 11.12: single engine, no ENG2
                    out.append(self.set_bool(f"Обогрев двигателя {n}", f"ai_eng{n}", want, [(f"ANTI_ICE_SET_ENG{n}", int(want))],
                                             f"ANTI_ICE_TOGGLE_ENG{n}"))
            elif w in ("wing", "wings", "крыло", "struct"):
                out.append(self.set_bool("Обогрев крыла/стабилизатора", "ai_wing", want, [], "TOGGLE_STRUCTURAL_DEICE"))
            elif w in ("ws", "windshield", "стекло"):
                out.append(self.set_bool("Обогрев стекла", "ai_ws", want,
                                         [("WINDSHIELD_DEICE_SET", int(want)), ("WINDSHIELD_DEICE_" + ("ON" if want else "OFF"), 0)],
                                         "TOGGLE_WINDSHIELD_DEICE"))
            else:
                out.append(f"✗ не знаю обогрев «{w}» (eng | wing | ws | all)")
        return "\n".join(out)

    LIGHTS = {"landing": ("l_landing", "LANDING_LIGHTS", "LANDING_LIGHTS_TOGGLE"),
              "taxi": ("l_taxi", "TAXI_LIGHTS", "TOGGLE_TAXI_LIGHTS"),
              "strobe": ("l_strobe", "STROBES", "STROBES_TOGGLE"),
              "nav": ("l_nav", "NAV_LIGHTS", "TOGGLE_NAV_LIGHTS"),
              "beacon": ("l_beacon", "BEACON_LIGHTS", "TOGGLE_BEACON_LIGHTS"),
              "logo": ("l_logo", "LOGO_LIGHTS", "TOGGLE_LOGO_LIGHTS"),
              "wing": ("l_wing", "WING_LIGHTS", "TOGGLE_WING_LIGHTS"),
              "cabin": ("l_cabin", "CABIN_LIGHTS", "TOGGLE_CABIN_LIGHTS")}
    LIGHT_ALIASES = {"ldg": "landing", "land": "landing", "strobes": "strobe", "bcn": "beacon", "navlights": "nav"}

    # -- command execution
    def execute(self, line, auto=False):
        """One command. auto=True: the first officer's own routine action (logged as «Сам ›», not «Чат ›»)."""
        line = line.strip()
        if not line:
            return ""
        parts = line.split()
        cmd, args = parts[0].lower(), parts[1:]
        quiet = cmd in ("state", "s", "log", "help", "get", "say", "?", "heard", "ptt", "settings")
        with self.cmd_lock:
            if not quiet:
                fo_log("auto" if auto else "cmd", line)
            try:
                if cmd not in ("help", "?", "log", "say", "auto", "v", "vspeeds", "vref", "min", "voice", "routine",
                               "shot", "screenshot", "heard", "ptt", "aircraft", "type", "settings", "set",
                               "ta", "transition") \
                        and not self.fresh():
                    res = "✗ нет данных от симулятора (сим не запущен, в меню или загрузка)"
                else:
                    if self.fresh() and not sim_data_problem(self.s, self.vtol()):
                        self.detect_aircraft()      # a command right after a restart must not land on «generic»
                    res = self._exec(cmd, args, line)
            except (ConnectionError, ValueError, TimeoutError) as e:
                res = f"✗ {e}"
            except Exception as e:  # noqa
                res = f"✗ ошибка: {e!r}"
            if not quiet:
                for l in res.splitlines():
                    fo_log("err" if l[:1] in "✗?" else "ok", l)
        return res

    def _exec(self, cmd, a, line):
        A = [x.lower() for x in a]
        on_off = lambda x: {"on": True, "off": False, "вкл": True, "выкл": False}[x]

        if cmd in ("help", "?"):
            return HELP
        if cmd in ("state", "s"):
            return self.state_text()
        if cmd == "log":
            n = int(a[0]) if a else 20
            with _log_lock:
                return "\n".join(f"{t} {txt}" for t, _, txt in list(LOG)[-n:])
        if cmd == "say":
            # say <text for the window> [| <English phrase to speak>]
            text = line.split(None, 1)[1] if len(a) else ""
            shown, _, spoken = text.partition(" | ")
            fo_log("say", shown.strip(), en=spoken.strip() or None)
            return "ок"

        if cmd == "heard":
            # a voice command from the captain (fo_voice.py push-to-talk) -> fo_log.txt "[voice] …" for the chat
            text = line.split(None, 1)[1].strip() if len(a) else ""
            if text:
                fo_log("voice", text, speak=False)
            return "ок"
        if cmd == "ptt":
            if A and A[0] == "status":
                fo_log("info", "Голос: " + (line.split(None, 2)[2] if len(a) > 1 else "?"), speak=False)
                return "ок"
            if A and A[0] in ("off", "stop"):
                self.cfg.listen = "off"
                self.save_settings()
                return PTT.stop()
            if A and A[0] in ("on", "start", "restart"):
                if self.cfg.listen == "off":
                    self.cfg.listen = "ptt"
                self.save_settings()
                PTT.stop()
                return PTT.start()
            return PTT.status()

        if cmd == "ap":
            want = on_off(A[0]) if A else True
            res = self.mode("ap", want)
            return res + (self.ap_still_on() if want and res.startswith("✓") else "")
        if cmd in ("fd", "yd"):
            return self.mode(cmd, on_off(A[0]) if A else True)

        if cmd == "hdg":
            if A and A[0] in ("on", "off"):
                return self.mode("hdg", on_off(A[0]))
            self.chase_id += 1          # a new heading cancels a turn in progress
            out = []
            if A:
                v = float(a[0]) % 360
                side = None
                if len(A) > 1:
                    side = {"l": "L", "left": "L", "л": "L", "лев": "L", "влево": "L",
                            "r": "R", "right": "R", "п": "R", "прав": "R", "вправо": "R"}.get(A[1])
                    if side is None:
                        raise ValueError("hdg 270 [L|R] — сторона разворота: L/лев или R/прав")
                d = hdg_turn(self.g("hdg"), v, side)
                ap_on = b(self.g("ap"))
                if side and not ap_on and not b(self.g("on_ground")) and abs(d) > HDG_LEAD:
                    time.sleep(0.5)     # «btn cmda; hdg 240 R» on one line: AP is on, the state is not updated yet (747 11.12)
                    ap_on = b(self.g("ap"))
                if ap_on and not b(self.g("on_ground")) and abs(d) > HDG_LEAD:
                    # big turn: lead the bug so the AP turns the intended way (see hdg_lead_bug)
                    sign = 1 if d > 0 else -1
                    bug, _ = hdg_lead_bug(self.g("hdg"), v, sign)
                    way = "вправо" if sign > 0 else "влево"
                    out.append(self.set_value("Курс (bug)", "HEADING_BUG_SET", round(bug), "hdg_bug", bug, 1,
                                              f"{bug:03.0f}° (веду к {v:03.0f}° {way}, разворот {abs(d):.0f}°)"))
                    self.hdg_chase(v, sign, round(bug))
                else:
                    out.append(self.set_value("Курс (bug)", "HEADING_BUG_SET", round(v), "hdg_bug", v, 1, f"{v:03.0f}°"))
            out.append(self.mode("hdg"))
            return "\n".join(out)
        if cmd == "bug":
            self.chase_id += 1
            v = float(a[0]) % 360
            return self.set_value("Курс (bug)", "HEADING_BUG_SET", round(v), "hdg_bug", v, 1, f"{v:03.0f}°")
        if cmd == "alt":
            if A and A[0] in ("hold", "on"):
                return self.mode("althold", True)
            if A and A[0] == "off":
                return self.mode("althold", False)
            if not A:
                raise ValueError("alt 12000 | alt FL250 | alt hold | alt off")
            s = A[0]
            if s.startswith("fl"):
                s = s[2:].strip() or (A[1] if len(A) > 1 else "")
                v = float(s) * 100
            else:
                v = float(s)
            alt_ev = getattr(self.cfg, "alt_event", "")
            if alt_ev:
                # 737 09.12: the K-event moved only the simvar, the MCP window kept 10 000 and the AP levelled
                # there. The panel's own input event sets the window; the K-event keeps the simvar in step.
                self.input_set(alt_ev, round(v))
            if getattr(self.cfg, "alt_slot", 0) == 3:
                # 747 11.12: the K-event moves slot 1, the MCP window is slot 3 (seen on look mcp)
                self.client.set_once("AUTOPILOT ALTITUDE LOCK VAR:3", "feet", round(v))
                if self.wait_for(lambda s: abs(s["ap_alt"] - v) <= 10):
                    return f"✓ Заданная высота {fnum(v)} ft (окно MCP)"
                return f"? Заданная высота: отправил {fnum(v)} ft, на MCP сейчас {fnum(self.g('ap_alt'))}"
            res = self.set_value("Заданная высота", "AP_ALT_VAR_SET_ENGLISH", round(v), "ap_alt", v, 10, fnum(v) + " ft")
            if alt_ev:
                res += (f" — окно высоты на MCP: {alt_ev} = {round(v)} (input event не читается; проверка — "
                        f"fo look mcp). Если AP уже захватывал старую высоту — заново LVL CHG / VS")
            return res
        if cmd == "vs":
            if A and A[0] in ("on", "off"):
                return self.mode("vs", on_off(A[0]))
            out = [self.mode("vs")]
            if A:
                v = float(a[0])
                out.append(self.set_value("Вертикальная", "AP_VS_VAR_SET_ENGLISH", round(v), "ap_vs_var", v, 20, f"{v:+.0f} ft/min"))
            return "\n".join(out)
        if cmd == "flc":
            if A and A[0] in ("on", "off"):
                return self.mode("flc", on_off(A[0]))
            # engage first: on engagement FLC syncs its target to the current speed, so set the target after
            out = [self.mode("flc")]
            if A:
                out.append(self.set_speed(A[0]))
            return "\n".join(out)
        if cmd == "spd":
            return self.set_speed(A[0])
        if cmd == "mach":
            return self.set_speed("m" + A[0].lstrip("m"))
        if cmd in ("ice", "antiice", "anti-ice"):
            return self.anti_ice(A)
        if cmd == "nav":
            if A and A[0] in ("fms", "gps", "vor", "loc", "nav1", "ils"):
                # The CJ4 (WT) keeps its own NAV SRC and ignores GPS DRIVES NAV1 (flight 2026-12-06: the AP tracked
                # the FMS route while GPS DRIVES NAV1 = 0, and the toggle did nothing). Try, but say so honestly.
                res = self.set_bool("Источник навигации FMS", "gps_nav", A[0] in ("fms", "gps"), [], "TOGGLE_GPS_DRIVES_NAV1")
                if res.startswith("✗"):
                    res += ("\n✗ На CJ4 источник FMS/VOR переключается кнопкой NAV SRC на панели — из чата пока нельзя. "
                            "Проверка: при FMS самолёт идёт по маршруту (get \"GPS WP CROSS TRK\" meters ≈ 0).")
                return res
            return self.mode("nav", on_off(A[0]) if A else True)
        if cmd in ("apr", "app", "appr"):
            return self.mode("apr", on_off(A[0]) if A else True)
        if cmd == "crs":
            v = float(a[0]) % 360
            idx = int(a[1]) if len(a) > 1 else 1
            return self.set_value(f"CRS{idx}", f"VOR{idx}_SET", round(v), f"crs{idx}", v, 1, f"{v:03.0f}°")

        if cmd in ("com1", "com2", "nav1", "nav2"):
            stby = bool(A) and A[0] in ("stby", "sb", "standby")
            f = float(a[1] if stby else a[0])
            hz = int(round(f * 1_000_000))
            n = cmd[-1]
            if cmd.startswith("com"):
                ev = ("COM_STBY_RADIO_SET_HZ" if n == "1" else "COM2_STBY_RADIO_SET_HZ") if stby else \
                     ("COM_RADIO_SET_HZ" if n == "1" else "COM2_RADIO_SET_HZ")
            else:
                ev = f"NAV{n}_STBY_SET_HZ" if stby else f"NAV{n}_RADIO_SET_HZ"
            key = cmd + ("s" if stby else "")
            return self.set_value(cmd.upper() + (" STBY" if stby else ""), ev, hz, key, f, 0.003, f"{f:.3f}")
        if cmd == "swap":
            which = A[0] if A else "com1"
            ev = {"com1": "COM1_RADIO_SWAP", "com2": "COM2_RADIO_SWAP", "nav1": "NAV1_RADIO_SWAP", "nav2": "NAV2_RADIO_SWAP"}[which]
            old = self.g(which)
            err = self.send(ev)
            if err:
                return f"✗ swap {which}: {err}"
            ok = self.wait_for(lambda s: abs(s[which] - old) > 0.001)
            return f"✓ {which.upper()} теперь {self.g(which):.3f}" if ok else f"? {which.upper()} не поменялась ({old:.3f})"
        if cmd in ("xpdr", "squawk", "sqk"):
            if not A:
                raise ValueError("xpdr 7000 | xpdr stby | on | alt | off")
            if A[0] in self.XPDR_MODES:
                # TRANSPONDER STATE:1 is a settable simvar (0 off, 1 standby, 2 test, 3 on, 4 alt)
                want = self.XPDR_MODES[A[0]]
                self.client.set_once("TRANSPONDER STATE:1", "number", float(want))
                time.sleep(0.3)
                v = self.client.get_once("TRANSPONDER STATE:1", "number")
                now_v = -1 if v is None else int(round(float(v)))
                names = {0: "OFF", 1: "STBY", 2: "TEST", 3: "ON", 4: "ALT"}
                if now_v == want:
                    return f"✓ Ответчик {names[want]}"
                return f"? Ответчик: просил {names[want]}, сейчас {names.get(now_v, now_v)} (проверь на панели)"
            code = a[0]
            if len(code) != 4 or any(c not in "01234567" for c in code):
                raise ValueError("код ответчика — 4 цифры 0-7")
            return self.set_value("Ответчик", "XPNDR_SET", int(code, 16), "xpdr", float(code), 0.5, code)
        if cmd == "baro":
            if not A:
                raise ValueError("baro std | baro qnh | baro 1013 | baro 29.92")
            if A[0] == "std":
                if b(self.g("baro_std")):
                    return "✓ BARO уже STD"
                err = self.send("BAROMETRIC_STD_PRESSURE")
                ok = self.wait_for(lambda s: b(s.get("baro_std")) or abs(s["baro"] - 1013.25) < 0.2)
                return "✓ BARO STD" if ok and not err else f"? BARO STD не подтвердился ({err or fnum(self.g('baro'), '{:.1f}')})"
            if A[0] == "qnh":
                if b(self.g("baro_std")):
                    self.send("BAROMETRIC_STD_PRESSURE")
                    self.wait_for(lambda s: not b(s.get("baro_std")), 1.0)
                q = self.g("qnh")
                err = self.send("BAROMETRIC")
                ok = self.wait_for(lambda s: abs(s["baro"] - q) < 1 and not b(s.get("baro_std")))
                return f"✓ BARO QNH {self.g('baro'):.0f}" if ok and not err else f"? BARO сейчас {self.g('baro'):.1f}, местное {q:.1f}"
            v = float(a[0])
            mb = v * 33.8639 if v < 40 else v
            if b(self.g("baro_std")):
                self.send("BAROMETRIC_STD_PRESSURE")
                self.wait_for(lambda s: not b(s.get("baro_std")), 1.0)
            return self.set_value("BARO", "KOHLSMAN_SET", round(mb * 16), "baro", mb, 0.6, f"{mb:.0f} hPa")

        if cmd == "gear":
            want = A[0] in ("down", "dn", "вниз", "выпустить")
            return self.set_bool("Шасси (выпущены)", "gear", want, [("GEAR_DOWN" if want else "GEAR_UP", 0)])
        if cmd == "flaps":
            n = int(self.g("flaps_n", 0))
            idx = fo_aircraft.flap_index(self.cfg, A[0], n)
            if idx is None:
                names = " | ".join(map(str, self.cfg.flap_labels[1:])) or "1 | 2 …"
                raise ValueError(f"flaps up | {names} | full | индекс 0..{n or '?'}")
            # FLAPS_1..3 exist as events, FLAPS_4+ do not (737 08.12: FLAPS_4 NAME_UNRECOGNIZED) -> FLAPS_SET 0..16383
            ev, val = ("FLAPS_UP", 0) if idx == 0 else (("FLAPS_DOWN", 0) if idx >= self.g("flaps_n", 99) else
                                                        ((f"FLAPS_{idx}", 0) if idx <= 3 else
                                                         ("FLAPS_SET", round(idx * 16383 / max(n, 1)))))
            return self.set_value("Закрылки", ev, val, "flaps", idx, 0.1, f"{fo_aircraft.flap_label(self.cfg, idx)} (позиция {idx})")
        if cmd in ("spoilers", "speedbrake", "sb"):
            x = A[0]
            if x in ("arm", "disarm"):
                return self.set_bool("Спойлеры armed", "spoilers_arm", x == "arm",
                                     [("SPOILERS_ARM_ON" if x == "arm" else "SPOILERS_ARM_OFF", 0)], "SPOILERS_ARM_TOGGLE")
            want = on_off(x)
            ev = "SPOILERS_ON" if want else "SPOILERS_OFF"
            err = self.send(ev)
            ok = self.wait_for(lambda s: (s["spoilers"] > 40) == want, 2.0)
            return (f"✓ Спойлеры {'выпущены' if want else 'убраны'}" if ok and not err
                    else f"? Спойлеры: сейчас {self.g('spoilers'):.0f}% ({err or 'не подтвердилось'})")
        if cmd in ("pbrake", "brake", "parking"):
            want = on_off(A[0])
            return self.set_bool("Стояночный тормоз", "pbrake", want, [("PARKING_BRAKE_SET", int(want))], "PARKING_BRAKES")
        if cmd == "lights":
            if not A or A[-1] not in ("on", "off", "вкл", "выкл"):
                raise ValueError("lights landing taxi strobe nav beacon logo wing cabin on|off")
            want = on_off(A[-1])
            names = [self.LIGHT_ALIASES.get(x, x) for x in A[:-1]] or ["landing"]
            out = []
            switches = getattr(self.cfg, "lights", None) or {}
            for n in names:
                if n in switches:
                    # cockpit switches of this type (input events), values checked by screenshots; the sim's
                    # LIGHT * simvars do not follow them (737 08.12) - so no simvar check here
                    sent = []
                    for ev, val in switches[n]["on" if want else "off"]:
                        self.input_set(ev, val)
                        sent.append(f"{ev}={val}")
                    out.append(f"✓ Свет {n} {'ВКЛ' if want else 'ВЫКЛ'} — тумблером ({', '.join(sent)}; "
                               f"simvar у типа не отражает, проверка — fo look)")
                    continue
                if n not in self.LIGHTS:
                    out.append(f"✗ нет такого света: {n}")
                    continue
                key, pre, tog = self.LIGHTS[n]
                idem = [(f"{pre}_SET", int(want))] + ([(f"{pre}_{'ON' if want else 'OFF'}", 0)] if n in ("landing", "strobe", "cabin") else [])
                out.append(self.set_bool(f"Свет {n}", key, want, idem, tog))
            return "\n".join(out)
        if cmd in ("seatbelt", "seatbelts", "belts"):
            want = on_off(A[0])
            sw = getattr(self.cfg, "seatbelts", None) or {}
            if sw:
                # 737 08.12: the K-event toggle did nothing; the panel switch (input event) works, and the simvar
                # CABIN SEATBELTS ALERT SWITCH follows it
                return self.switch_set("Табло «пристегнуть ремни»", sw, want, "seatbelt")
            return self.set_bool("Табло «пристегнуть ремни»", "seatbelt", want, [], "CABIN_SEATBELTS_ALERT_SWITCH_TOGGLE")

        if cmd == "fmc":
            return self.fmc(a)

        if cmd == "event":
            name = a[0].upper()
            val = int(float(a[1])) if len(a) > 1 else 0
            err = self.send(name, val)
            return f"✗ {name}: {err}" if err else f"✓ {name} {val} отправлено (сим принял)"
        if cmd == "get":
            # get NAME [unit]   e.g. get "L:WT_CJ4_V1_SPEED"  /  get "NAV IDENT:1" string
            name, unit = self._name_unit(line)
            kind = "s64" if unit.lower() == "string" else "f"
            v = self.client.get_once(name, unit, kind)
            return f"{name} = {v}"
        if cmd == "setvar":
            name, rest = self._name_unit(line, need_value=True)
            unit, value = rest
            self.client.set_once(name, unit, float(value))
            time.sleep(0.2)
            return f"✓ {name} := {value} ({unit}); сейчас {self.client.get_once(name, unit)}"

        if cmd == "auto":
            self.cfg.auto = on_off(A[0])
            self.save_settings()
            return f"✓ Автодействия (шасси/закрылки/фары): {'ВКЛ' if self.cfg.auto else 'ВЫКЛ'}"
        if cmd == "routine":
            if A:
                self.cfg.routine = on_off(A[0])
                self.save_settings()
            ta, tl = self.transition()
            return (f"✓ Рутина по фазам: {'ВКЛ' if self.cfg.routine else 'ВЫКЛ'} (BARO STD/QNH на {ta}/"
                    f"{tl} ft, YD+STROBE+NAV после взлёта, LDG выкл/TAXI вкл после посадки)")
        if cmd in ("ta", "transition"):
            # fo ta 18000 [tl] - this session only; fo ta auto - by region / setting
            if A and A[0] == "auto":
                self.ta_pin = None
            elif A:
                ta = int(float(a[0].lower().lstrip("fl")) * (100 if a[0].lower().startswith("fl") else 1))
                tl = (int(float(a[1].lower().lstrip("fl")) * (100 if a[1].lower().startswith("fl") else 1))
                      if len(a) > 1 else ta)
                if not (1000 <= ta <= 25000 and 1000 <= tl <= 25000):
                    raise ValueError("fo ta 18000 [FL180] | fo ta auto")
                self.ta_pin = (ta, tl)
            ta, tl = self.transition()
            src = ("задано на этот полёт" if self.ta_pin else
                   "по региону" if self.s.get("lat") is not None and region_transition(self.g("lat"), self.g("lon"))
                   else "из настроек")
            return f"✓ Высота перехода {ta}, эшелон перехода {tl} ({src}; fo ta <высота> [эшелон] | fo ta auto)"
        if cmd in ("shot", "screenshot"):
            import fo_shot
            what = fo_shot.parse(a)
            if what == "fmc":           # the fixed FMC area missed every time the camera moved: locate it
                return self.fmc(["read"])
            return f"✓ снимок: {fo_shot.shot(what)}"
        if cmd in ("look", "cam"):
            return self.look(a)
        if cmd in ("v", "vspeeds"):
            self.cfg.v1, self.cfg.vr, self.cfg.v2 = (int(x) for x in a[:3])
            if len(a) > 3:
                self.cfg.vt = int(a[3])
            self.save_settings()
            return f"✓ V1 {self.cfg.v1}  VR {self.cfg.vr}  V2 {self.cfg.v2}  VT {getattr(self.cfg, 'vt', 0)}"
        if cmd == "settings":
            return self.settings_text()
        if cmd == "set":
            return self.set_setting(line)
        if cmd == "voice":
            if A and A[0] == "test":
                VOICE.advise("Второй пилот на связи", "first officer ready")
                return "✓ голос: тест отправлен" if VOICE.enabled else "✗ голос выключен (voice on)"
            if A and A[0] in ("female", "male", "zira", "david"):
                self.cfg.voice_en = "Microsoft Zira Desktop" if A[0] in ("female", "zira") else "Microsoft David Desktop"
                self.save_settings()
                if VOICE.en_v:
                    VOICE.en_v.close()
                VOICE.en_v = copilot.Voice(self.cfg.voice_en, self.cfg.voice_rate)
                VOICE.en("first officer ready")
                return f"✓ Английский голос: {self.cfg.voice_en}"
            if A and A[0] in ("en", "ru"):
                self.cfg.voice_lang = VOICE.lang = A[0]
                self.save_settings()
                return f"✓ Голос: {'английский' if A[0] == 'en' else 'русский'}"
            self.cfg.voice = VOICE.enabled = on_off(A[0])
            self.save_settings()
            return f"✓ Голос {'ВКЛ' if VOICE.enabled else 'ВЫКЛ'}"
        if cmd in ("aircraft", "type"):
            return self.aircraft_cmd(a)
        if cmd in ("btn", "button"):
            return self.button(a)
        if cmd == "vref":
            self.cfg.vref = int(a[0])
            self.save_settings()
            return f"✓ Vref {self.cfg.vref} (предупреждение «малая скорость» с механизацией ниже {self.cfg.vref - 10})"
        if cmd in ("min", "minimums"):
            self.cfg.minimums = int(a[0])
            self.monitor.build_ra_calls()
            self.save_settings()
            return f"✓ Минимумы {self.cfg.minimums} ft (по радиовысоте)"
        raise ValueError(f"не знаю команду «{cmd}». Список: fo help")

    # -- FMC (left unit) through MSFS 2024 input events; the key names below are the WT CJ4 ones, the prefix comes
    # from the aircraft profile: fmc_event (event name pattern), fmc_keys / fmc_chars (another key layout, e.g. 737). Verified 2026-12-06 on the ground: IDX + T,E,S,T
    # opened INDEX 1/2 and put TEST in the scratchpad. The screen itself cannot be read from here.
    FMC_KEYS = {**{k: f"BUTTON_{k}" for k in ("MSG", "DIR", "IDX", "TUN", "FPLN", "LEGS", "DEPARR", "PERF",
                                              "EXEC", "CLR", "PREVPAGE", "NEXTPAGE", "DSPL_MENU", "MFD_ADV", "MFD_DATA")},
                "PREV": "BUTTON_PREVPAGE", "NEXT": "BUTTON_NEXTPAGE", "DEP": "BUTTON_DEPARR", "ARR": "BUTTON_DEPARR",
                "DEL": "BUTTON_CLR", **{f"{s}{n}": f"SOFTKEY_{s}_{n}" for s in "LR" for n in range(1, 7)}}
    FMC_CHARS = {**{c: f"KEYBOARD_{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
                 ".": "BUTTON_DOT", "/": "BUTTON_DIV", "-": "BUTTON_PLUSMINUS", "+": "BUTTON_PLUSMINUS", " ": "BUTTON_SP"}

    def fmc_press(self, names, delay=0.15):
        import fo_input
        if not fo_input.InputEvents.available():
            raise ValueError("нет sdk\\SimConnect.dll (MSFS 2024 SDK) — FMC недоступен")
        pattern = getattr(self.cfg, "fmc_event", "")
        if not pattern:
            raise ValueError(f"у профиля «{self.aircraft}» нет FMC (fmc_event в aircraft/{self.aircraft}/profile.json)")
        prev = None
        for n in names:
            if n == prev:               # 737 09.12: 9 x CLR at 0.15 s -> 2 lost; the same key twice needs a pause
                time.sleep(0.2)
            self.input_set(pattern.format(n), 1)
            prev = n
            time.sleep(delay)

    def fmc_maps(self):
        cfg = getattr(self, "cfg", None)
        return (getattr(cfg, "fmc_keys", None) or self.FMC_KEYS), (getattr(cfg, "fmc_chars", None) or self.FMC_CHARS)

    def fmc_key(self, word):
        keys = self.fmc_maps()[0]
        if word not in keys:
            raise ValueError(f"у этого FMC нет кнопки {word}. Есть: {', '.join(sorted(keys))}")
        return keys[word]

    def button(self, a):
        """«btn <word> [value|on|off]»: a cockpit input event from the profile's "buttons" (MCP, TOGA, switches).
        Input events cannot be read back: check the result with «state» / «get» / a screenshot."""
        btns = getattr(self.cfg, "buttons", None) or {}
        if not a:
            return ("Кнопки типа «" + self.aircraft + "»: " + (", ".join(sorted(btns)) or "нет (buttons в profile.json)")
                    + "\nfo btn <имя> [значение|on|off]; любое событие — fo btn EVENT_NAME 1")
        word = a[0].lower()
        spec = btns.get(word, a[0].upper() if a[0].isupper() or "_" in a[0] else None)
        if spec is None:
            raise ValueError(f"нет кнопки «{word}» у типа {self.aircraft}. Список: fo btn")
        ev, val = (spec, 1) if isinstance(spec, str) else (spec[0], spec[1])
        if len(a) > 1:
            # on = the profile's value (inverted 737 switches: 0 = ON), off = the other one (belts 2 -> 0)
            on_val = val if isinstance(spec, list) else 1
            val = {"on": on_val, "off": 1 if float(on_val) == 0 else 0}.get(a[1].lower(), a[1])
        engage = word.startswith("cmd") or ev.startswith("FCC_CMD")
        if engage:
            self.ap_on_at = time.time()
        if word in ("apdisc", "apoff") or "DISENGAGE" in ev:
            self.ap_off_at = time.time()
        self.input_set(ev, val)
        res = f"? {ev} = {val} отправлено (input event не читается — проверь по state/экрану)"
        if engage and float(val) != 0:
            # MCP CMD A/B: the AP simvar does follow it on the 737 (08.12) - check it took and stays on
            if self.wait_for(lambda s: b(s["ap"]), 1.5):
                res = f"✓ {ev}: AP ВКЛ" + self.ap_still_on()
            else:
                res = f"✗ {ev} отправлено, а AP не включился (AUTOPILOT MASTER = 0)"
        return res

    def input_set(self, ev, val):
        import fo_input
        if not fo_input.InputEvents.available():
            raise ValueError("нет sdk\\SimConnect.dll (MSFS 2024 SDK) — input events недоступны")
        with self.input_lock:
            if getattr(self, "inputs", None) is None:
                self.inputs = fo_input.InputEvents()
            try:
                self.inputs.set(ev, float(val))
            except (ValueError, ConnectionError):
                self.inputs.close()
                self.inputs.refresh()
                self.inputs.set(ev, float(val))

    # -- looking around the cockpit myself: sim camera views (08.12, 737)
    CAM_TYPE, CAM_INDEX, CAM_SETTLE = "CAMERA VIEW TYPE AND INDEX:0", "CAMERA VIEW TYPE AND INDEX:1", 2.5

    def camera(self):
        return int(self.client.get_once(self.CAM_TYPE, "number")), int(self.client.get_once(self.CAM_INDEX, "number"))

    def set_camera(self, typ, idx):
        """True if the sim took it (type 0 - the pilot's free view - is not settable through the simvar).
        Draco X 12.12: a write of the TYPE is often ignored (2:1 -> 1:1 never took, whatever the order or pause),
        but going through another index first does: 2:N -> index 3 -> type 1 -> index 1 took 6 times of 6. Which
        detour index works is not understood, so try the direct way, then a few detours."""
        want = (int(typ), int(idx))
        cur = self.camera()
        if cur == want:
            return True
        steps = [idx] + [s for s in (3, 0, 4, 2, 5) if s != idx]
        for step in steps:
            if cur[0] != want[0]:
                self.client.set_once(self.CAM_INDEX, "number", float(step))
                time.sleep(0.3)
                self.client.set_once(self.CAM_TYPE, "number", float(typ))
                time.sleep(0.3)
            self.client.set_once(self.CAM_INDEX, "number", float(idx))
            for _ in range(4):
                time.sleep(0.2)
                cur = self.camera()
                if cur == want:
                    return True
        return False

    def look_allowed(self, force):
        g = self.g
        if force or b(g("on_ground")) or g("ra") >= 2500:
            return None
        return (f"✗ в воздухе, RA {g('ra'):.0f} — камеру КВС не трогаю (его вид на заходе). "
                f"Если он сам попросил: look … force")

    def look(self, a):
        """«look» — list of views; «look <view> [X Y W H] [stay] [force]» — switch the sim camera to a view of this
        cockpit, take a picture (whole frame at half size, or the X Y W H crop at full size) and put the captain's
        camera back. 'stay' leaves the camera there; 'force' — in the air below 2 500 ft RA (only if asked)."""
        views = getattr(self.cfg, "views", None) or {}
        flags = {x.lower() for x in a if x.lower() in ("stay", "force")}
        a = [x for x in a if x.lower() not in ("stay", "force")]
        if not a:
            try:
                cur = "сейчас тип %d вид %d" % self.camera()
            except Exception as e:  # noqa
                cur = f"камера не читается: {e}"
            lst = "\n".join(f"  {k:10} {v[0]}:{v[1]}  {v[2] if len(v) > 2 else ''}" for k, v in views.items())
            return (f"Виды камеры «{self.aircraft}» ({cur}):\n" + (lst or "  нет (views в profile.json)") +
                    "\nfo look <вид> [X Y W H] [stay] [force] | fo look 2:3 (тип:индекс)")
        word = a[0].lower()
        if word in views:
            typ, idx = views[word][0], views[word][1]
        elif ":" in word and all(p.isdigit() for p in word.split(":", 1)):
            typ, idx = (int(p) for p in word.split(":", 1))
        else:
            raise ValueError(f"нет вида «{word}». Список: fo look")
        crop = [int(x) for x in a[1:5]] if len(a) >= 5 else None
        stop = self.look_allowed("force" in flags)
        if stop:
            return stop
        import fo_shot
        before = self.camera()
        if not self.set_camera(typ, idx):
            back = "" if self.set_camera(*before) else " — свой вид КВС не вернул, камеру верни сам"
            return f"✗ камера не встала на {typ}:{idx} (была {before[0]}:{before[1]}){back}"
        time.sleep(self.CAM_SETTLE)           # the camera glides to the view
        try:
            out = os.path.join(fo_shot.SHOT_DIR, f"look_{word.replace(':', '_')}.png")
            path = fo_shot.shot(crop or "full", out, scale=1 if crop else 2)
        finally:
            back = ""
            if "stay" not in flags and before != (typ, idx):
                if not self.set_camera(*before):
                    home = views.get("home")
                    ok = home and self.set_camera(home[0], home[1])
                    back = (f"; свой вид КВС ({before[0]}:{before[1]}) не ставится — " +
                            ("вернул «home»" if ok else "камеру верни сам"))
        return f"✓ {word}: {path}" + (" (камера оставлена)" if "stay" in flags else back)

    def fmc_type(self, text):
        chars = self.fmc_maps()[1]
        bad = [c for c in text.upper() if c not in chars]
        if bad:
            raise ValueError(f"FMC не наберёт символы: {''.join(bad)}")
        self.fmc_press([chars[c] for c in text.upper()])

    def fmc(self, a):
        if not a:
            # the keys of THIS type's FMC (the 737 has its own layout: init, rte, legs, n1 … and no DIR)
            keys = sorted(k.lower() for k in self.fmc_maps()[0])
            return (f"FMC типа «{self.aircraft}»: " + (", ".join(keys) if getattr(self.cfg, "fmc_event", "") else
                                                     "нет (fmc_event в profile.json)")
                    + "\nfmc <кнопки…> | fmc type TEXT | fmc read [r] | fmc direct WPT [exec] (если есть DIR)")
        sub = a[0].lower()
        if sub in ("read", "screen", "show"):
            # picture of the CDU, found in the frame wherever the camera is (fo_fmcread); Claude reads it
            import fo_fmcread
            which = 1 if len(a) > 1 and a[1].lower() in ("r", "right", "2") else 0
            time.sleep(0.4)             # let the CDU redraw after the keys pressed just before
            try:
                path, (x, y, w, h) = fo_fmcread.read_live(which)
                return f"✓ экран FMC: {path} (в кадре {x} {y} {w}x{h})"
            except ValueError as e:
                # CDU not in the frame: look at it through the type's "cdu" camera view and put the camera back
                view = (getattr(self.cfg, "views", None) or {}).get("cdu" if which == 0 else "cdu_r")
                if not view or self.look_allowed(False):
                    raise
                before = self.camera()
                if not self.set_camera(view[0], view[1]):
                    raise ValueError(f"{e}; вид cdu не встал") from None
                time.sleep(self.CAM_SETTLE)
                try:
                    path, (x, y, w, h) = fo_fmcread.read_live(which)
                finally:
                    if not self.set_camera(*before) and "home" in self.cfg.views:
                        self.set_camera(*self.cfg.views["home"][:2])
                return f"✓ экран FMC (через вид cdu, камера возвращена): {path} (в кадре {x} {y} {w}x{h})"
        if sub == "type":
            text = " ".join(a[1:])
            self.fmc_type(text)
            return f"✓ FMC: набрал «{text.upper()}» (отправлено; экран FMC отсюда не читается)"
        if sub in ("direct", "dir", "dct") and len(a) > 1:
            wpt = a[1].upper()
            old = (self.s.get("wp_id") or "").strip()
            self.fmc_press([self.fmc_key("DIR")])
            self.fmc_type(wpt)
            self.fmc_press([self.fmc_key("L1")])
            if len(a) > 2 and a[2].lower() == "exec":
                self.fmc_press([self.fmc_key("EXEC")], delay=0.3)
                ok = self.wait_for(lambda s: (s.get("wp_id") or "").strip().upper() == wpt, 4.0)
                now = (self.s.get("wp_id") or "").strip()
                return (f"✓ FMC: DIRECT {wpt}, EXEC — след. точка {now}" if ok
                        else f"? FMC: DIRECT {wpt} + EXEC отправлены, но след. точка «{now}» (была «{old}»)")
            return f"✓ FMC: DIR, {wpt}, LSK 1L — на FMC должен быть MOD. Проверь и «fmc exec»"
        names = []
        keys = self.fmc_maps()[0]
        for k in a:
            k = k.upper()
            if k not in keys:
                raise ValueError(f"не знаю кнопку FMC «{k}». Есть: {', '.join(sorted(keys))}; текст — fmc type")
            names.append(keys[k])
        self.fmc_press(names)
        return f"✓ FMC: нажал {' '.join(x.upper() for x in a)}"

    @staticmethod
    def _name_unit(line, need_value=False):
        # quotes are optional (Windows often strips them): the unit (and value) are the last tokens
        rest = line.split(None, 1)[1].strip()
        if rest.startswith('"'):
            name, _, tail = rest[1:].partition('"')
            tail = tail.split()
        else:
            toks = rest.split()
            n = 2 if need_value else (1 if len(toks) > 1 else 0)
            name, tail = " ".join(toks[:len(toks) - n]), toks[len(toks) - n:]
        if need_value:
            if len(tail) < 2 or not name:
                raise ValueError("setvar NAME unit value")
            return name, (tail[0], tail[1])
        return name, (tail[0] if tail else "number")

    # -- presentation
    def modes(self):
        g = self.g
        if b(g("ap_apr")):
            lat = "APPR" + ("+GS" if b(g("ap_gs")) else "")
        elif b(g("ap_nav")):
            # GPS DRIVES NAV1 is only trustworthy when set; the CJ4 flies its FMS route with it at 0
            lat = "NAV (FMS)" if b(g("gps_nav")) else "NAV"
            # NAV1 LOCK = 1 already when LNAV is only armed (ULLP-LIMA: PFD ROLL/HDG green, LNV1 white)
            if b(g("ap_hdg")):
                lat = f"HDG {g('hdg_bug'):03.0f}° → {lat} взвед."
            elif b(g("fp_active")) and abs(g("xtk")) > 1.0:
                lat += f" XTK {abs(g('xtk')):.1f}nm?"
        elif b(g("ap_hdg")):
            lat = f"HDG {g('hdg_bug'):03.0f}°"
        else:
            lat = "ROLL"
        if b(g("ap_gs")):
            ver = "GS"
        elif b(g("ap_flc")):
            ver = "FLC " + self.spd_target()
        elif b(g("ap_vs")):
            ver = f"VS {g('ap_vs_var'):+.0f}"
        elif b(g("ap_alt_hold")):
            ver = "ALT HOLD"
        else:
            ver = "PITCH"
        return lat, ver

    def spd_target(self):
        g = self.g
        return f"M{g('ap_mach'):.2f}" if b(g("ap_in_mach")) else f"{g('ap_spd'):.0f} kt"

    def ice_line(self):
        g = self.g
        if "ai_eng1" not in self.s:
            return None
        onoff = lambda k: "ВКЛ" if b(g(k)) else "выкл"
        eng = f"{onoff('ai_eng1')}/{onoff('ai_eng2')}" if b(g("ai_eng1")) != b(g("ai_eng2")) else onoff("ai_eng1")
        p = int(round(g("precip")))
        wx = ", ".join(x for x, on in (("в облаке", b(g("in_cloud"))), ("дождь", p & 4), ("снег", p & 8)) if on) or "без осадков"
        return (f"Обогрев: ДВ {eng}  КРЫЛО {onoff('ai_wing')}  СТЕКЛО {onoff('ai_ws')}  ПВД {onoff('ai_pitot')}"
                f"   TAT {g('tat'):+.0f}°C, {wx}, лёд {g('ice_pct'):.0f}%")

    TAXI_GS = (20, 30)      # kt: GS on the ground above these — yellow, red (the IAS < 60 part of the ground roll)

    def status_rows(self):
        """The status block as rows of (text, style) segments, grouped: speed/altitude/BARO, heading/wind,
        engines/fuel, AP, configuration, radios, route, window settings. Colours only in draw()."""
        g, c = self.g, self.cfg
        if not self.client.connected:
            return [[("Жду симулятор… (MSFS 2024 не найден)", ST_DIM)]]
        if not self.fresh():
            return [[("Связь есть, но данных нет (меню / загрузка / пауза в главном меню)", ST_WARN)]]
        rows = [[(f"⚠ ДАННЫЕ НЕВАЛИДНЫ ({self.data_bad}) — предупреждения на паузе", ST_ALARM)]] if self.data_bad else []
        on = lambda v: ("ВКЛ", ST_ON) if v else ("выкл", ST_DIM)
        ground = b(g("on_ground"))
        ias, gs, alt, vs, ra = g("ias"), g("gs"), g("alt"), g("vs"), g("ra")
        flap_i = int(round(g("flaps")))

        # phase + aircraft
        rows.append([("🛬 НА ЗЕМЛЕ" if ground else "🛫 В ВОЗДУХЕ", ST_WARN if ground else ST_MODE)]
                    + ([("  🪢 НА БУКСИРЕ", ST_KEY)] if b(g("tow")) else [])
                    + [(f"   {(self.s.get('title') or '')[:60]}", ""), (f"  [{self.aircraft}]", ST_DIM)])

        # speed │ altitude │ BARO. On the ground below 60 kt GS is the taxi speed the captain watches — highlighted.
        if ground and ias < 60:
            hi = "97;41;1" if gs > self.TAXI_GS[1] else "30;103" if gs > self.TAXI_GS[0] else "30;107"
            spd = [(f"GS {gs:.0f} kt", hi), (f"   IAS {ias:3.0f}  M{g('mach'):.2f}", ST_DIM)]
        else:
            vfe = c.vfe[min(flap_i, len(c.vfe)) - 1] if flap_i >= 1 and c.vfe else 0
            over = (vfe and ias > vfe) or (c.vle and b(g("gear")) and not ground and ias > c.vle)
            fast = (not ground and c.spd_limit and alt < c.spd_limit_alt and ias > c.spd_limit + 5)
            spd = [(f"IAS {ias:3.0f} kt", ST_ALARM if over else ST_WARN if fast else ST_KEY),
                   (f"  M{g('mach'):.2f}  GS {gs:3.0f}", "")]
        low = not ground and ra < 2500
        vs_st = (ST_ALARM if vs < -2000 else ST_WARN if vs < -1000 else "") if low else ""
        altg = [(f"ALT {fnum(alt)} ft", ST_KEY), ("  VS ", ""), (fnum(vs, "{:+,.0f}"), vs_st)]
        if low:
            altg.append((f"  RA {fnum(ra)}", ST_WARN))
        std = b(g("baro_std"))
        baro_off = (std and ground) or (not std and abs(g("baro") - g("qnh")) >= 1.5)
        rows.append(row(spd, altg, [(f"BARO {'STD' if std else format(g('baro'), '.0f')} (QNH {g('qnh'):.0f})",
                                     ST_WARN if baro_off else "")]))

        # heading │ wind
        rows.append(row([(f"HDG {g('hdg'):03.0f}°  TRK {g('trk'):03.0f}°", "")],
                        [(f"Ветер {g('wind_dir'):03.0f}/{g('wind_spd'):.0f}  OAT {g('oat'):+.0f}°C", "")]))

        if self.glider():
            # vario │ average │ speed to fly — instead of engines / fuel and the AP row (a glider has neither)
            z = lambda v: round(v, 1) + 0.0         # no "-0.0"
            te, netto = z(g("vario_te") * Advisor.FPS_MS), z(g("vario_netto") * Advisor.FPS_MS)
            avg = self.advisor.vario_avg(30)
            avg = None if avg is None else z(avg)
            vst = lambda v: ST_ON if v >= 0.5 else ST_WARN if v <= -2 else ""
            stf, ld = g("stf"), g("stf_ld")
            rows.append(row([("Варио TE ", ""), (f"{te:+.1f} м/с", vst(te)), (f"  нетто {netto:+.1f}", vst(netto))],
                            [("ср. 30 с ", ""), (f"{avg:+.1f} м/с", vst(avg)) if avg is not None else ("—", ST_DIM)],
                            [(f"MC {g('vario_mc'):.1f}", ""),
                             (f"  перелёт {stf:.0f} kt", ST_MODE) if stf > 20 else ("", ""),
                             (f"  L/D {ld:.0f}", "") if 0 < ld < 100 else ("", "")]))
        else:
            # engines │ fuel
            ff = fuel_flow(self.s)
            fuel_st = ST_ALARM if c.fuel_low and 0 < g("fuel") < c.fuel_low else ST_KEY
            rows.append(row([(self.engine_text(), "")],
                            [(f"Топливо {fnum(g('fuel'))} lb", fuel_st)]
                            + ([(f" ({fnum(ff)} pph, хватит на {ete_str(g('fuel') / ff * 3600)})", "")] if ff else [])))

            # AP │ lateral │ vertical │ targets
            lat, ver = self.modes()
            ap = b(g("ap"))
            heli = self.heli()
            apg = [("AP ", ""), ("ВКЛ", ST_ON) if ap else ("выкл", "93" if not ground else ST_DIM),   # hand flying
                   ("  FD ", ""), on(b(g("fd"))), ("  YD ", ""), on(b(g("yd")))]
            alt_sel_st = ST_ALARM if ap and not ground and abs(g("ap_alt")) < 1 else ST_MODE
            if not heli or b(g("ap_avail")):
                rows.append(row(apg, [(lat, ST_WARN if "?" in lat else ST_MODE)], [(ver, ST_MODE)],
                                [(f"ALT SEL {fnum(g('ap_alt'))}", alt_sel_st), (f"  SPD {self.spd_target()}", ST_MODE)],
                                widths=(27,)))

        # configuration
        lights = [n for n, k in (("LDG", "l_landing"), ("TAXI", "l_taxi"), ("STRB", "l_strobe"),
                                 ("NAV", "l_nav"), ("BCN", "l_beacon"), ("LOGO", "l_logo")) if b(g(k))]
        brake = b(g("pbrake"))
        spoil = g("spoilers")
        rows.append(row(
            [("Шасси ", ""), ("неубираемое", "") if not b(g("retractable"))     # C172: GEAR HANDLE = 0
             else ("ВЫПУЩЕНЫ", ST_ON) if b(g("gear")) else ("убраны", ""),
             ("  Закрылки ", ""), (str(fo_aircraft.flap_label(c, flap_i)), ST_KEY if flap_i else "")],
            [("Спойлеры ", ""), (f"{spoil:.0f}%", ST_WARN if spoil >= 1 else ""),
             ("  Тормоз ", ""), ("ВКЛ", ST_ALARM if not ground else ST_WARN) if brake else ("выкл", "")],
            [("Свет: ", ""), (" ".join(lights) or "—", "")]))

        # radios
        nav_id = (self.s.get("nav1_id") or "").strip()
        dme = f" {g('nav1_dme'):.1f}nm" if g("nav1_dme") > 0 else ""
        loc = " LOC" if b(g("nav1_loc")) else ""
        gsok = "/GS" if b(g("nav1_gsok")) else ""
        sq = g("xpdr")
        rows.append(row([(f"NAV1 {g('nav1'):.2f} ({g('nav1s'):.2f}) CRS {g('crs1'):03.0f} {nav_id}{dme}", ""),
                         (f"{loc}{gsok}", ST_ON)],
                        [(f"COM1 {g('com1'):.3f} ({g('com1s'):.3f})", "")],
                        [(f"XPDR {sq:04.0f}", ST_ALARM if round(sq) in (7500, 7600, 7700) else "")]))

        # route (the sim's GPS / ATC plan, not the FMS)
        if b(g("fp_active")) and self.s.get("wp_id"):
            wp = [[(f"След. точка {self.s['wp_id']} {g('wp_dist'):.1f} nm ({ete_str(g('wp_ete'))})", "")],
                  [(f"До назначения {ete_str(g('ete'))}", "")]]
            if "xtk" in self.s:
                wp.append([(f"XTK {abs(g('xtk')):.1f} nm", ST_WARN if abs(g("xtk")) > 1 else ""),
                           (f"  DTK {g('dtk'):03.0f}°", "")])
            rows.append(row(*wp, widths=()))

        # window settings
        rows.append(row([("Автодействия ", ST_DIM), ("ВКЛ", ST_ON) if c.auto else ("ВЫКЛ", ST_WARN)],
                        [(f"V1/VR/V2/VT {c.v1}/{c.vr}/{c.v2}/{getattr(c, 'vt', 0)}", ST_DIM)],
                        [(f"MIN {c.minimums}", ST_DIM)], widths=()))
        return rows

    def status_lines(self):
        """The status block as plain text (state_text → chat): no escape codes."""
        return [plain(r).rstrip() for r in self.status_rows()]

    def engine_text(self):
        g = self.g
        eng = self.engine_kind()
        two = g("n_eng", 2) >= 2
        if eng == "none":
            return "без двигателя (планер)"
        if self.heli():
            rest = {"piston": f"MP {g('mp1'):.1f}", "turboprop": f"TRQ {g('trq1'):.0f}%"}.get(eng, f"NG {g('n1_1'):.0f}%")
            return f"NR {g('nr'):.0f} ({g('nr_pct'):.0f}%)  {rest}" + ("" if b(g("gov")) else "  GOV выкл")
        if eng == "piston":
            return f"RPM {g('rpm1'):.0f}  MP {g('mp1'):.1f}"
        if eng == "turboprop":
            return f"TRQ {g('trq1'):.0f}%  NG {g('n1_1'):.0f}%  ВИНТ {g('prop_rpm'):.0f}"
        return f"N1 {g('n1_1'):.0f}/{g('n1_2'):.0f}%" if two else f"N1 {g('n1_1'):.0f}%"

    def state_text(self):
        lines = self.status_lines()
        g = self.g
        if self.fresh():
            lines.append(f"Позиция {g('lat'):.4f} {g('lon'):.4f}   TAS {g('tas'):.0f}   COM2 {g('com2'):.3f} ({g('com2s'):.3f})"
                         f"   NAV2 {g('nav2'):.2f} ({g('nav2s'):.2f}) CRS2 {g('crs2'):03.0f}")
            ice = self.ice_line()
            if ice:
                lines.append(ice)
            lines.append(f"Триммер РВ {g('trim_pct'):+.0f}%")
            if self.client.bad_vars:
                lines.append("Недоступные переменные: " + ", ".join(sorted(self.client.bad_vars)))
        return "\n".join(lines)

    def mic_segs(self):
        """Header: voice input mode and the mic right now (12.12: the captain could not see whether Ctrl muted it).
        fo_voice.py writes .fo_mic_state: ready | rec | muted."""
        mode = self.cfg.listen
        if mode == "off" or not PTT.wanted():
            return [("мик выкл", ST_DIM)]
        if not PTT.running():
            return [("мик ✗ не работает", ST_ALARM)]
        try:
            with open(MIC_STATE, encoding="utf-8") as f:
                state = f.read().strip()
        except OSError:
            state = ""
        key = str(self.cfg.ptt_key).upper()
        label = "мик всегда" if mode == "always" else f"мик по {key}"
        if state == "muted":
            return [(label + " · ", ST_DIM), (f"ЗАГЛУШЕН ({key})", ST_WARN)]
        if state == "rec":
            return [(label + " · ", ST_DIM), ("● слышу", ST_ON)]
        if state == "ready":
            return [(label + " · ", ST_DIM), ("слушаю" if mode == "always" else "готов", "92")]
        return [(label + " · запускается", ST_DIM)]

    def screen(self, w, h):
        """The window as painted rows: header, status block, then as much of the log tail as fits (newest last).
        Every row is at most w cells wide (wide chars / emoji count 2), so nothing wraps."""
        sep = paint([("─" * w, ST_DIM)], w)
        head = paint([(f" {self.profiles[self.aircraft]['short']} — ВТОРОЙ ПИЛОТ", ST_KEY),
                      (f"   {time.strftime('%H:%M:%S')}   ", ""),
                      ("связь OK", "92") if self.fresh() else ("нет данных", "91"),
                      ("   ", "")] + self.mic_segs(), w)
        body = [head, sep] + [paint([(" ", "")] + r, w) for r in self.status_rows()] + [sep]
        room = max(3, h - len(body) - 1)
        with _log_lock:
            entries = list(LOG)[-room:]
        tail = []
        for t, kind, txt in reversed(entries):
            tail[:0] = log_rows(t, kind, txt, w)
            if len(tail) >= room:
                break
        return body + tail[-room:]

    def draw(self):
        w, h = shutil.get_terminal_size((110, 35))
        body = self.screen(max(40, w - 1), h)
        sys.stdout.write("\x1b[H" + "\n".join(l + "\x1b[K" for l in body) + "\x1b[J")
        sys.stdout.flush()

    # -- main loop
    def monitor_input(self):
        s = self.s
        need = ("on_ground", "ias", "vs", "alt", "ra")
        if any(k not in s for k in need):
            return None
        return dict(on_ground=int(b(s["on_ground"])), ias=s["ias"], gs=s.get("gs", 0), vs=s["vs"], alt=s["alt"],
                    ra=s["ra"], gear=int(b(s.get("gear"))), retractable=int(b(s.get("retractable"))),
                    flaps=int(round(s.get("flaps", 0))), ap_alt=s.get("ap_alt"), g=s.get("g", 1.0),
                    lights=int(b(s.get("l_landing"))))

    def run(self):
        last_mon = last_draw = last_adv = 0.0
        was_connected = False
        next_try = 0.0
        while not self.stop:
            now = time.time()
            if not self.client.connected:
                if was_connected:
                    fo_log("info", "Связь с симулятором потеряна")
                    was_connected = False
                    self.reset_watch()
                    self.data_bad = self.data_ok_since = self.bad_snapshot = None
                if now >= next_try:
                    next_try = now + 5
                    try:
                        if self.client.open():
                            was_connected = True
                            fo_log("info", "Подключено к MSFS")
                            if self.client.bad_vars:
                                fo_log("info", "Сим не знает: " + ", ".join(sorted(self.client.bad_vars)))
                    except OSError as e:
                        fo_log("err", f"SimConnect: {e}")
            else:
                try:
                    self.client.poll()
                except OSError as e:
                    fo_log("err", f"SimConnect: {e}")
                    self.client.close()
                if self.fresh() and not sim_data_problem(self.s, self.vtol()):
                    self.detect_aircraft()      # before check_data: its "after reposition" check uses the type
                ok = self.fresh() and self.check_data(now)
                if now - last_mon >= 0.1 and ok:
                    last_mon = now
                    d = self.monitor_input()
                    if d:
                        try:
                            self.monitor.step(d)
                        except Exception as e:  # noqa
                            fo_log("err", f"монитор: {e!r}")
                if now - last_adv >= 0.25 and ok:
                    last_adv = now
                    try:
                        self.advisor.step(self.s, now)
                    except Exception as e:  # noqa
                        self.advisor.note("err", f"советник: {e!r}", 30, "err")
            if now - last_draw >= 0.5:
                last_draw = now
                self.draw()
            time.sleep(0.02)


HELP = """Команды второго пилота (fo <команда>; несколько через ;):
 state | log [n] | say <текст> [| english phrase to speak] | help
 settings (настройки игрока) | set <ключ> <значение> (language ru|en, voice on|off, voice_lang en|ru,
   voice_en/voice_ru <имя голоса>, listen ptt|always|off, ptt_key, mic, vad_level)
 ptt [on|off|restart] (голосовой ввод -> «[voice] …» в логе) | heard <текст>
 ap on|off (после ВКЛ проверяю 2.5 с, держится ли)   fd on|off   yd on|off
 hdg 270 [L|R] (курс и HDG; разворот > 45° — bug ведётся впереди, сторона: короткая или L/R) | hdg on|off | bug 270
 alt 12000 | alt FL250 (только заданная высота; у типа с alt_event — и окно MCP) | alt hold | alt off
 vs -1500 (включить VS и задать) | vs on|off
 flc 250 | flc M0.72 (включить FLC и задать IAS или Мах) | spd 250 (→IAS) | mach 0.72 (→Мах)
 ice eng|wing|ws|all on|off (обогревы; у типа с ice в профиле — тумблерами)
 nav (включить NAV) | nav fms | nav vor (источник) | apr | crs 270 [1|2]
 com1 118.5 | com1 stby 121.8 | com2 … | nav1 110.3 | nav1 stby … | swap com1|nav1
 xpdr 7000 | xpdr stby|on|alt|off | baro std | baro qnh | baro 1013 | baro 29.92
 ta (высота/эшелон перехода сейчас) | ta 18000 [FL180] (на этот полёт) | ta auto (по региону / из настроек)
 gear up|down | flaps up|<название положения>|full|<индекс> | spoilers on|off|arm|disarm | pbrake on|off
 lights landing taxi strobe nav beacon logo wing cabin on|off | seatbelt on|off (= belts)
 auto on|off (шасси/закрылки/фары сам) | routine on|off (BARO на TA/TL, свет/YD после взлёта и посадки сам)
 look [вид] [X Y W H] [stay] [force] (камера сима на вид кабины из профиля → снимок → камера назад) | look 2:3
 shot [fmc|full|X Y W H] (снимок окна сима в shots\*.png, и в фоне) | v 104 108 117 | vref 110 | min 200 | voice on|off|en|ru|female|male|test
 fmc (кнопки FMC этого типа) | fmc idx|legs|perf|exec|clr|next|prev|l1..l6|r1..r6 … (кнопки левого FMC, можно подряд)
 fmc type KTEB/120 (набрать в строку ввода) | fmc direct WPT [exec] (DIR → WPT → 1L [→ EXEC])
 fmc read [r] (= shot fmc: экран FMC находится в кадре сам, где бы ни была камера → shots\fmc.png)
 btn [имя [значение]] (кнопки кабины типа из профиля: MCP, TOGA… — без проверки, смотри state; cmda/cmdb — проверяю AP)
 aircraft (профиль типа и что сим знает о самолёте) | aircraft <id> (закрепить) | aircraft auto
 event NAME [value] | get "SIMVAR" [unit|string] | setvar "L:VAR" unit value"""


class Handler(BaseHTTPRequestHandler):
    fo = None

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        line = self.rfile.read(n).decode("utf-8", "replace")
        res = self.fo.execute(line)
        data = res.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def set_console_title(profile):
    try:
        short = profile.get("short") or ""
        ctypes.windll.kernel32.SetConsoleTitleW(("" if short in ("", "?") else short + " — ") + "второй пилот")
    except Exception:  # noqa
        pass


def main():
    os.system("")  # enable ANSI escapes in the Windows console
    fo = FirstOfficer()
    set_console_title(fo.profiles[fo.aircraft])
    VOICE.start(fo.cfg)
    if getattr(fo.cfg, "listen", "ptt") != "off":
        PTT.start()
    Handler.fo = fo
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        print("Окно второго пилота уже запущено (порт 47800 занят).")
        time.sleep(5)
        return
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    # a dated marker: fo_log.txt holds many sessions and its lines carry only the time (09.12 the chat quoted
    # "trim +70%" from an older flight). «fo log N» shows only this session.
    fo_log("info", f"===== {time.strftime('%Y-%m-%d')} сессия =====", speak=False)
    fo_log("info", "Второй пилот запущен. Жду симулятор…")
    for e in fo_aircraft.LOAD_ERRORS:
        fo_log("warn", f"Профиль пропущен: {e}", speak=False)
    sys.stdout.write("\x1b[2J")
    try:
        fo.run()
    except KeyboardInterrupt:
        pass
    finally:
        VOICE.close()
        PTT.stop()
        fo.client.close()
        srv.shutdown()


if __name__ == "__main__":
    main()

"""
Aircraft profiles: everything the window knows about one aircraft type.

aircraft/<id>/profile.json   numbers and switches the window uses (limits, flap detents, throttle hints, FMC)
aircraft/<id>/AIRCRAFT.md    what the first officer (Claude) knows about the type: flying it, its buttons, its quirks

The profile is picked by the sim's TITLE / ATC MODEL ("match" substrings, case-insensitive), or pinned by hand
(«fo aircraft cj4»). An unknown aircraft gets aircraft/generic: no type limits, no thrust hints, no FMC —
the window keeps only what is true for every aircraft and says so once.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
AIRCRAFT_DIR = os.path.join(HERE, "aircraft")
GENERIC = "generic"

# Values every profile has (generic = "unknown / off"). A profile.json overrides any of them.
BASE = dict(
    engine="",              # jet | turboprop | piston | none (glider) ("" = take ENGINE TYPE from the sim)
    flap_labels=[],         # names of the flap detents by FLAPS HANDLE INDEX: ["0", "15", "35"]; [] = by index
    vle=0,                  # gear limit, kt (0 = unknown: no gear speed warning)
    vfe=[],                 # flap limit per detent 1..n, kt ([] = unknown: no flap speed warning)
    vne=0,                  # never exceed / Vmo, kt IAS (0 = unknown: no overspeed warning)
    vne_per_1000=0.0,       # helicopter: VNE drops by this many kt per 1 000 ft (placard)
    vtol=False,             # hovers like a helicopter but is not one (eVTOL, Midnight 12.12): a hover without speed is
                            # real data, callouts by the helicopter rules (no go-around / minimums), no "check trim"
                            # after an AP disconnect (fly-by-wire: the elevator trim simvar sits at -100 %)
    nr_green=[],            # helicopter: rotor RPM green arc [low, high] -> LOW / HIGH ROTOR RPM ([] = 97..104 % of normal)
    clean_min=0,            # low speed warning on a clean wing, kt (0 = off)
    fuel_low=0,             # low fuel warning, lb (0 = off)
    mach_changeover=0.0,    # IAS -> Mach in a climb (0 = no Mach advice)
    changeover_alt=0,       # Mach -> IAS in a descent below this altitude
    climb_n1_min=0,         # FLC climb with N1 below this -> climb_hint (0 = off: no autothrottle hints)
    climb_hint="",
    level_off_hint="",      # said when the AP levels off above FL150
    cruise_n1_hints=False,  # ALT HOLD + Mach, no autothrottle: "N1 +-1%" until the Mach settles
    auto_flaps=True,        # the window may retract flaps itself (climb-out at VT / near VFE, go-around one step);
                            # False for a type with a stepwise flap schedule (737: 5-1-UP by speed)
    fmc_event="",           # input event of a left FMC/CDU key, {} = key name: "FMC_CJ4_1_{}" ("" = no FMC from the chat)
    fmc_keys={},            # FMC words for «fmc …» -> key name ({} = the CJ4 set in fo_daemon.FirstOfficer.FMC_KEYS)
    buttons={},             # «fo btn <word> [value]»: cockpit input events of this type, word -> "EVENT" or ["EVENT", value]
    fmc_chars={},           # characters for «fmc type» -> key name ({} = the CJ4 set, FMC_CHARS)
    lights={},              # lights that are cockpit switches (input events) on this type, used by «lights …», the
                            # window's routine and the 10 000 ft landing lights instead of K-events:
                            # {"landing": {"on": [["EVENT", 1], ...], "off": [["EVENT", 0], ...]}, ...}
                            # ({} = K-events LANDING_LIGHTS_SET & co., checked by the LIGHT * simvars)
    views={},               # «fo look <word>»: sim camera views of this cockpit, word -> [type, index] or
                            # [type, index, "what is there"]; type 2 = quickview, 1 = instrument view
                            # (CAMERA VIEW TYPE AND INDEX:0/1). "home" = the view to return to if the captain's
                            # own view cannot be set back (type 0, the pilot's free view, is not settable)
    autothrottle=False,     # the type holds the MCP speed with an autothrottle (737): the below-FL100 warning
                            # stays quiet while the AP speed target is within the limit
    alt_event="",           # input event that sets the MCP altitude window (737: FCC_ALTITUDE_SEL <ft>); "" = the
                            # K-event AP_ALT_VAR_SET_ENGLISH is enough (on the 737 it moves only the simvar)
    alt_slot=0,             # altitude slot of the MCP window: 3 = AUTOPILOT ALTITUDE LOCK VAR:3 (747: the window and the
                            # K-event use slot 1, the panel slot 3) - then ALT SEL is read from and written to it
    fcu_steps=False,        # the AP panel ignores the *_VAR_SET events and only its knobs turn (A320neo V2): HDG / ALT / SPD are
                            # clicked with *_INC / *_DEC, reading the window back after every click
    alt_knob=False,         # only ALT SEL is clicked like that (C208 G1000 11.12: AP_ALT_VAR_SET_ENGLISH adds 1 000 whatever
                            # the value, AP_ALT_VAR_INC/DEC = ±100); HDG / CRS take the SET events
    ice={},                 # anti-ice that are cockpit switches: {"eng": {"on": [["EVENT", v], ...], "off": [...]},
                            # "wing": {...}, "ws": {...}} ({} = K-events, checked by the simvars)
    seatbelts={},           # {"on": [["EVENT", v]], "off": [...]} ({} = the K-event toggle)
    takeoff_flaps=[],       # flap detents (labels) a takeoff is allowed with -> TAKEOFF CONFIG warning ([] = off)
    # per flight (the captain / FMC sets them; saved per aircraft in fo_settings.json)
    v1=0, vr=0, v2=0, vt=0, vref=0,
)
FLIGHT_KEYS = ("v1", "vr", "v2", "vt", "vref")
PROFILE_KEYS = tuple(k for k in BASE if k not in FLIGHT_KEYS)
META_KEYS = ("name", "short", "match")


LOAD_ERRORS = []     # "aircraft/x/profile.json: why" for profiles skipped by the last load_all()


def load_all(root=AIRCRAFT_DIR):
    """{id: profile dict} for every aircraft/<id>/profile.json (folders starting with "_" are templates).
    A broken profile (bad JSON, unknown field) is skipped and listed in LOAD_ERRORS - the other types and the
    window keep working (before 09.12 one bad file stopped the window from starting)."""
    out = {}
    LOAD_ERRORS.clear()
    if os.path.isdir(root):
        for d in sorted(os.listdir(root)):
            path = os.path.join(root, d, "profile.json")
            if d.startswith("_") or not os.path.isfile(path):
                continue
            rel = os.path.relpath(path, os.path.dirname(root))
            try:
                with open(path, encoding="utf-8") as f:
                    p = json.load(f)
                if not isinstance(p, dict):
                    raise ValueError("ожидался объект {…}")
            except (OSError, ValueError) as e:
                LOAD_ERRORS.append(f"{rel}: {e}")
                continue
            unknown = set(p) - set(BASE) - set(META_KEYS)
            if unknown:
                LOAD_ERRORS.append(f"{rel}: неизвестные поля {sorted(unknown)}")
                continue
            p["id"] = d
            p.setdefault("name", d)
            p.setdefault("short", d.upper())
            p.setdefault("match", [])
            p["dir"] = os.path.join(root, d)
            out[d] = p
    if GENERIC not in out:
        out[GENERIC] = dict(id=GENERIC, name="неизвестный тип", short="?", match=[], dir=os.path.join(root, GENERIC))
    return out


def match(profiles, *names):
    """Profile id for the sim's TITLE / ATC MODEL strings; GENERIC if no profile matches."""
    text = " ".join(n for n in names if n).lower()
    if text.strip():
        for pid, p in profiles.items():
            if any(m.lower() in text for m in p.get("match", [])):
                return pid
    return GENERIC


def values(profile):
    """cfg values of a profile: BASE with the profile's numbers on top."""
    v = {k: (type(x)(x) if isinstance(x, (list, dict)) else x) for k, x in BASE.items()}
    v.update({k: profile[k] for k in BASE if k in profile})
    return v


def notes_path(profile):
    return os.path.join(profile["dir"], "AIRCRAFT.md")


def flap_label(cfg, idx):
    labels = getattr(cfg, "flap_labels", None) or []
    return labels[idx] if 0 <= idx < len(labels) else str(idx)


def flap_index(cfg, word, n_positions):
    """'up' / '0' / a detent name ('15') / an index ('2') / 'full' -> FLAPS HANDLE INDEX, or None."""
    labels = [str(x).lower() for x in (getattr(cfg, "flap_labels", None) or [])]
    w = word.lower()
    if w in ("up", "0"):
        return 0
    if w == "full":
        return int(n_positions) if n_positions else (len(labels) - 1 if labels else None)
    if w in labels:
        return labels.index(w)
    if w.isdigit() and int(w) <= max(int(n_positions or 0), len(labels) - 1, 4):
        return int(w)
    return None

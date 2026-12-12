# Draco X (Cargo) (MSFS 2024) — what the first officer knows about the type

Window profile: `aircraft/draco/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
How we learned it — `aircraft/NEW_TYPE.md`. Started: 2026-12-12, SCCI (Punta Arenas) RW27, on the runway with the
engine running. **Everything without a ✓ mark is not verified in the sim.**

## Data sheet

- In the sim: TITLE "Draco X: Cargo", ATC MODEL `$$:Draco X` (→ `match` `draco`). Design speeds from the sim:
  VS0 32, VS1 43, VC 156 (order of magnitude only). Registration on the panel N123X.
- Engine: 1 × turboprop (PT6-class), `state` shows TRQ / NG / RPM (RPM is the gas-generator-ish number 32 000 — **not** prop RPM;
  the G3X shows prop RPM ~710 at idle). Levers: POWER (black), PROPELLER (blue, FEATHER), CONDITION (red, CUT OFF).
  **No autothrottle.** Gear fixed (`IS GEAR RETRACTABLE` 0), tailwheel (bush STOL).
- ✓ Flaps: lever on the overhead left (view `flaps`), scale 0° / 11° / 22° / 33° / 44°; TAKE-OFF mark at 22°, LAND at 44°.
  `FLAPS NUM HANDLE POSITIONS` = 4 → 5 positions (index 0…4). Mapping index → degrees not yet checked with `flaps <n>`.
- Limits: **not known yet** — VFE per position, Vne. Look for placards / PFD speed tape (red line, white arc) in flight.
- Fuel 542 lb at 57 % on the gauge (12.12) → full ≈ 950 lb (estimate, not verified). Fuel flow at idle on the ground 301 pph (?).

## Flying knowledge (numbers from flights)

- ✓ **Takeoff 12.12, SCCI RW27, by the first officer (`fo_fly.py takeoff`), flaps 22, 493 lb fuel, wind 230/6:**
  roll from 3 kt to liftoff ~8 s; IAS 35 at 18 s from brake release, airborne ~45–50 kt, 25 ft AGL at 55 kt.
  Throttle lever 100 % gave only TRQ 56–69 % on the roll (spool-up lag), TRQ 84–94 % in the first climb.
  Three-point attitude on the ground: pitch +9.6° nose up. No swing worth noting: rudder held it within 1 m of the line.
- ✓ After AP ON (at 25 ft, 55 kt) in VS +1200 the aircraft **pitched up to +21°, VS +2 500** with flaps 22 and full power —
  the AP took ~10 s to bring it down; IAS stayed 72–74. Next time: engage at a lower power / VS, or FLC (IAS) mode.
- ✓ Clean climb: TRQ 59 % → 134 kt at VS +1 100 (too fast); TRQ 46 % → 104 kt at VS +1 400 (slowing);
  **TRQ ~67 % (lever 75 %) → 116 kt at VS +1 600** — a good climb setting. Fuel flow 325–400 pph in the climb.
- Lever → torque is not linear: lever 20 % ≈ idle torque (4 %), 60 % ≈ 46 %, 70 % ≈ 59 %, 75 % ≈ 67 % (at 1–2 000 ft, ~110–130 kt).
- ✓ **Prop: lever 100 % = 1 900 RPM = red line** (G3X RPM box turns red). The captain noticed it, I did not: `state`
  showed `GENERAL ENG RPM` (gas generator, 30 000+) — fixed to `PROP RPM` (ВИНТ). Takeoff/climb at 1 900 is the max;
  **cruise: prop lever 85 % (`PROP_PITCH_SET 13926`) → 1 760 RPM**, no red.
- ✓ PFD speed tape: green to ~127 kt, **yellow (caution) from ~127 kt** up to the red at 178 — Vno ≈ 127 (from the tape, approx.).
- ✓ Cruise 5 000 ft, OAT 0 °C, prop 1 760: lever 60 % → TRQ 46 % → 131 kt (yellow); **lever 55 % → TRQ 39 % → 125 kt**, 293 pph.
- ✓ Limits from the sim: `AIRSPEED BARBER POLE` 178 kt (→ `vne`); fuel capacity 141 gal ≈ 945 lb (Jet A 6.7 lb/gal).
  VFE per flap position — still unknown. Flaps 11 at 95 kt: `FLAP SPEED EXCEEDED` stayed 0 (12.12 morning) — **misleading:**
  12.12 KDMN mission, flaps 11 at 92–94 kt → mission penalty 7 s later; the flag read 0 at 70 kt, i.e. after it had cleared.
  Mission result: **4 × "Flaps extended max speed"** in that flight. Flap moves seen: 11 at ≤ 84 kt
  (captain, search), 22 at ~64 kt (captain), 44 at ~30 kt on the road takeoff, 11 at 92–94 kt and 22 at 70 kt (me). The Draco is a PZL-104 Wilga derivative; the Wilga's flap limit is ~73 kt (135 km/h) — not verified.
  **Extend any flap only below 70 kt** until VFE is known; read the flag *while* fast, not after slowing.
  The speed tape seems to show a white bar up to ~75 kt (full flaps?) — not readable at that crop, not verified.
  Method for next time: slow in ALT HOLD, extend one step, read `FLAP SPEED EXCEEDED` (the sim's own flag).
- AP: engages on the ground and in the air in ROL/PIT ✓; `AP_HDG_HOLD_ON`, `AP_VS_ON` + `AP_VS_VAR_SET_ENGLISH`,
  `YAW_DAMPER_ON` (K-events) worked ✓; `fo vs 1500` ✓.
- ✓ `fo hdg 320` (42° right): bank up to 24°, ~3.5 °/s, no overshoot. `PLANE BANK DEGREES` negative = right bank.
- ✓ `fo flc 110` (IAS button = FLC): 110 kt held, VS up to +2 700 at lever 75 %; ALT capture at 6 000 smooth (VS +2 000 → 0 in ~15 s).
  After capture the speed runs away with climb power: lever back to 55 % at once.
- ✓ ALT SEL by knob clicks (`alt_knob`) in flight: 6 000 ✓.
- ✓ Slow flight 5 000–6 000 ft clean: lever 35 % → TRQ 13 %, decelerates ~1 kt/s; lever 45 % → TRQ 26 % → ~90 kt level.

- ✓ **Approach and landing 12.12 by the captain (hand-flown), SCCI, wind 080/6:** descent from 6 000 at −2 900 and 153 kt
  (yellow) → idle, 96 kt clean at 950 ft; **flaps 33, 57 kt, VS −650 at 380 ft RA, TRQ ~6 %, prop lever back (1 330 RPM)**.
  Touchdown −692 ft/min, 1.37 G (VERY HARD by the window), stopped ~5 s after touchdown. Next time: VS −300…−400
  in the last 100 ft, a little power into the flare.

### Flying it from the script (`fo_fly.py`)

- Axes: `AXIS_ELEVATOR_SET` negative = nose up; `AXIS_RUDDER_SET`: the script learned **+ = yaw right** (pulse 0.7 at 4 kt:
  +10.6 °/s); ailerons not touched (AP took roll from 25 ft). `THROTTLE_SET` 0…16383 = lever 0…100 %.
- `PARKING_BRAKE_SET 0` released the parking brake ✓.

## Camera (`views`, `fo look`)

| View | Type:index | What is visible |
|---|---|---|
| `home` | 1:1 | forward, runway + whole panel (pilot's default view) ✓ |
| `low` | 1:2 | forward, a bit lower/right |
| `right` | 1:4 | right seat forward |
| `pfd`, `switches` | 2:0 | left G3X PFD, standby G5, top switch row |
| `mfd`, `mcp`, `breakers` | 2:1 | right G3X MFD, AS650 nav/com, AP panel, breaker panel |
| `pedestal` | 2:2 | power/prop/condition levers, lower switch row, fuel selector |
| `lower` | 2:3 | lower switch row (BATT, fuel pumps, ignition, starter, GEN, avionics), levers |
| `overhead` | 2:4 | overhead left |
| `flaps` | 2:5 | flap lever and degree scale |
| `door` | 2:6 | down through the left window: main wheel |
| `jettison` | 2:7 | door jettison handle |

1:0 and 1:3 are near-copies of `home`. `CAMERA VIEW TYPE AND INDEX MAX:1` = 6.

**Camera trap (12.12, fixed in `fo_daemon.set_camera`):** writing the camera TYPE 2 → 1 was ignored by the sim
(2:1 → 1:1 never took, whatever order/pause); going through another index first works (index 3 → type 1 → index 1).
The window now tries the direct way, then detours via indices 3, 0, 4, 2, 5. After the fix 7/7 looks returned to `home`.

Crops (full frame 2560×1440): AP panel `look mcp 480 1020 560 200` ✓ (from view 2:1); G3X PFD `look pfd 760 560 860 480` ✓;
top switch row `look pfd 1100 220 1450 230` ✓.

## Cockpit, events and simvars

- `aircraft/draco/input_events.txt` — 169 input events (12.12).
- **No FMC.** Avionics: 2 × Garmin G3X Touch (`AS3X_TOUCH_1/2_*`: knobs, MENU, BACK, DIRECTTO, NEAREST), G5 standby
  (`AS5_1_*`), AS650 nav/com (`AS650_*`: HOME, DIRECT_TO, COM knobs). `fmc` commands do not apply.
- AP panel (GFC-style): HDG (knob, SYNC), APR, NAV, AP, FD, LVL, YD, IAS, VNV, VS, ALT, ALT SEL knob, DN/UP wheel.
  Events: `AUTOPILOT_AP_1`, `AUTOPILOT_FD_1_MODE`, `AUTOPILOT_HEADING_MODE`, `AUTOPILOT_NAV_MODE`, `AUTOPILOT_APPROACH_BUTTON`,
  `AUTOPILOT_LEVEL_MODE`, `AUTOPILOT_YD_BUTTON`, `AUTOPILOT_FLC_BUTTON` (IAS), `AUTOPILOT_VNAV_MODE`, `AUTOPILOT_VS_MODE`,
  `AUTOPILOT_ALTITUDE_BUTTON`, `AUTOPILOT_ALTITUDE` (knob), `AUTOPILOT_VERTICALSPEED` (wheel), `AUTOPILOT_HEADING`;
  stick `STICK_L_AP_DISCONNECT`.
- Top switch row (3-position rockers, left to right): PITOT HEAT / OFF; NAV BEACON / OFF / NAV STROBE; DOWN TAXI / OFF /
  LIGHT PULSE; TIP TAXI / OFF / LIGHT PULSE; NOSE LIGHT / OFF / LIGHT PULSE; DOWN LANDING / LIGHTS OFF; 737 POD / LIGHT OFF;
  747 POD / LIGHT OFF; TAIL BACKUP / LIGHTS OFF; DE-ICE / OFF; FLIR CAMERA / OFF / TAIL.
  Events: `DEICE_PITOT_1`, `SWITCH_NAV_LIGHTS`, `SWITCH_DNTAXI_LIGHTS`, `SWITCH_TIPTAXI_LIGHTS`, `SWITCH_NOSE_LIGHT`,
  `SWITCH_DNLANDING_LIGHTSOFF`, `SWITCH_737POD_LIGHTOFF`, `SWITCH_747POD_LIGHTOFF`, `SWITCH_TAILBCKUP_LIGHTSOFF`,
  `SWITCH_FLIRCAMERA_JACK_TAIL`; heated seats `SWITCH_PILOT_HEAT`, `SWITCH_COPILOT_HEAT`.
- Do not touch (captain's): `ELECTRICAL_BATTERY_1`, `ELECTRICAL_ALTERNATOR_1`, `ELECTRICAL_AVIONICS_MASTER`, `SWITCH_START`,
  `ENGINE_IGNITION_1`, `SWITCH_LEFT/RIGHT_FUEL_PUMP`, `SWITCH_FUEL_VALVE_TT`, `FUEL_1_CONDITION_LEVER`, `ENGINE_THROTTLE_1`,
  `ENGINE_PROPELLER_1`, doors, `SWITCH_O2_EMERGENCY`.

### Verified 2026-12-12 on the ground (from `fo look` screenshots)

| What | How | Values | Simvar follows? |
|---|---|---|---|
| HDG bug | `bug 278` | PFD HDG 278 ✓ | yes |
| ALT SEL | `alt 5000` with `alt_knob` | ✓ 5 000 (K-event `AP_ALT_VAR_SET_ENGLISH` alone left 200) | `AUTOPILOT ALTITUDE LOCK VAR` |
| BARO | `baro qnh` | 29.83 in = 1010 ✓ | yes |
| FD | `fd on` | ✓ | yes |
| Lights | — | not tested yet; simvars at the time: LDG, TAXI, STROBE, NAV on, BEACON off | ? |
| Pitot heat | — | rocker up, simvar `PITOT HEAT` 1 | ? |
| Flaps | `event FLAPS_SET n×16383/4` | index 0…4 = 0/11/22/33/44° ✓ | `FLAPS HANDLE INDEX`, `TRAILING EDGE FLAPS LEFT ANGLE` ✓ |

Lights 12.12 (simvar ✓, switches from screenshots): `lights landing` moves the **NOSE LIGHT** rocker (the DOWN LANDING
rocker did not move); NAV/STROBE/BEACON are one 3-position rocker (NAV BEACON / OFF / NAV STROBE); `lights taxi off` —
✗ (DOWN TAXI stayed in LIGHT PULSE). To do: map `lights` in the profile to the `SWITCH_*` input events.

Not verified: `lights`/`ice` mapping in the profile, NAV/APR, LVL button, VFE per position, approach speed, flaps 33/44
in flight, approach torque, landing.

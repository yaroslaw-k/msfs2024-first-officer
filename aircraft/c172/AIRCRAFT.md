# Cessna 172SP Skyhawk G1000 (MSFS 2024) — what the first officer knows about the type

Window profile: `aircraft/c172/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
How we learned it — `aircraft/NEW_TYPE.md`. Started: 2026-12-09, YBCG (Gold Coast), runway 32, lined up.
**Everything without a ✓ mark is not verified in the sim.**

## Data sheet

- ✓ In the sim: TITLE "C172SP G1000 Passengers", ATC MODEL `ATCCOM.AC_MODEL C172.0.text` (→ `match: c172`).
  Design speeds from the sim: VS0 40, VS1 48, VR 55, VC 124 (order of magnitude only; VC here ≠ Vne).
- ✓ Engine: 1 × piston (RPM + MP in `state`). Idle on the ground ~620 RPM. **No autothrottle.**
- ✓ **Fixed landing gear** (`IS GEAR RETRACTABLE` = 0, `GEAR HANDLE POSITION` = 0). `vle` 0. The gear advisor
  checks `retractable`, so there will be no false GEAR NOT DOWN; since 09.12 the `state` line says «Шасси неубираемое» (fixed gear).
- ✓ Flaps: `FLAPS NUM HANDLE POSITIONS` = 3 → UP / 10 / 20 / FULL (30°), index 1 = 10° (`TRAILING EDGE FLAPS
  LEFT ANGLE` 10.0). Electric, no hydraulics needed.
- ✓ Limitations (source — placard at the flap lever and the ASI in the cockpit, screenshots 09.12):
  - VFE: 10° — **110** kt, 20° and FULL — **85** kt (placard "WINGS FLAPS"; ASI white arc 40–85).
  - ASI: green 48–129 (Vno 129), yellow 129–163, red line **163** (Vne → `vne` 163, the window shouts OVERSPEED).
  - Maneuvering: panel label "MANEUVERING SPEED: 105 KIAS".
  - ✓ Max weight in the sim 2 558 lb. Fuel capacity in the sim 57.6 gal (≈ 346 lb).
- Not verified (POH C172S, from memory): Vr 55, Vx 62, Vy 74, glide 68, approach 65–75 (flaps UP), 60–70
  (FULL), short field 61; usable fuel 53 gal (318 lb); demonstrated crosswind 15 kt.
- `fuel_low` is 0 for now (no warning): 45 min reserve ≈ 6–7 gal ≈ 40 lb — set it after talking to the captain.
- The 250 kt below FL100 rule and Mach hints are meaningless for this type: it does not fly that fast.

## Flying knowledge (numbers from flights)

- None yet. To collect: RPM on takeoff/climb/cruise (usually 2 300–2 500), MP, fuel flow (FFLOW GPH on the MFD), climb IAS,
  how the AP holds altitude and speed in VS/FLC.

## C172 by phase (addition to "Flight by phase")

- **No FMC**: G1000 (flight plan — FPL/PROC/DIRECT-TO on the PFD/MFD bezel, via softkeys and FMS knobs). `fmc …` and `fmc read`
  do not work on this type; read the plan with a `look mfd`/`look pfd` screenshot.
- V-speeds: 80/V1/ROTATE callouts are silent until `fo v` is set. For the C172 `fo v 55 55 62 0` is reasonable (VR 55, "V2" = Vx)
  — **not verified** how the window behaves with such numbers (VT = V2 + 10 → automatic flap retraction at 72 kt with
  RA > 400 ft; if it gets in the way — `auto_flaps` false).
- Window automatic flap retraction (`auto_flaps` true): in climb at IAS ≥ VFE − 12 (98 kt for 10°) — on the C172 it will
  hardly ever trigger in climb, but with `fo v` set — at VT.
- Approach: set Vref with `fo vref 65` (not verified).

## Camera (`views`, `fo look`)

On the C172 **type 1 (pilot-seat views) is stable**: 1:2 gave the same frame three times in a row (on the 737 type 1 jumped around).
`CAMERA VIEW TYPE AND INDEX MAX:1` = 6; type 2 — indices 0…5, 2:6 cannot be set.

| View | Type:index | What is visible |
|---|---|---|
| `home` | 1:2 | forward: runway, PFD and MFD (≈ pilot's view) |
| `panel` | 2:5 | whole panel from the left seat, yokes |
| `pfd`, `mcp` | 2:0 | PFD close-up; AP buttons on the bezel; light and switch panel; MASTER/AVIONICS; 105 KIAS placard |
| `mfd`, `radio` | 2:1 | MFD (engine, fuel, map), audio panel, ELT, clock |
| `pedestal` | 2:2 | standby ASI/AI/altimeter, flap lever with placard, throttle, mixture, ALT STATIC AIR |
| `switches` | 2:3 | lights, pitot heat, fuel pump, magnetos, circuit breakers (AUTO PILOT, FLAP …) |
| `trim` | 2:4 | trim wheel, fuel selector (LEFT/BOTH/RIGHT), flap lever |
| — | 1:0 | closer to the panel, PFD + light panel |
| — | 1:1 = 1:3 | wider, whole panel + runway |
| — | 1:4 | right seat, MFD |
| — | 1:6 | almost like 1:2 (1:5 cannot be set) |

Crops (full frame 2560×1440):
- ✓ Flap placard: `look pedestal 1560 640 320 260`. ✓ Standby ASI: `look pedestal 440 180 420 420`.
- ✓ Light panel + pitot heat/fuel pump: `look pfd 400 1020 480 300` (switch up toward the label = ON, down toward OFF = OFF).
- PFD: `look pfd 640 180 960 680` (not verified, from the half-size frame); AP buttons: `look pfd 460 560 160 420`.

## Cockpit, events and simvars

- `aircraft/c172/input_events.txt` — list of input events (`fo_input.py ""`, 09.12), 233 in total.
- ✓ Light simvars follow the switches (09.12, checked against a screenshot): `LIGHT LANDING/NAV/BEACON/STROBE` = 1 when ON,
  `LIGHT TAXI` = 0 when OFF; `PITOT HEAT` 0 = OFF. That is why `lights` in the profile is empty — the window presses K-events
  (whether the K-events actually **toggle** them — not verified).
- Input events by group (names from the list, **not verified**, not tried pressing):
  - AP (buttons on the PFD bezel, the MFD has the same with `_MFD`): `AS1000_AUTOPILOT_AP_PFD`, `…_FD_PFD`, `…_HEADING_PFD`,
    `…_ALTITUDE_PFD`, `…_NAVIGATION_PFD`, `…_VERTICAL_NAVIGATION_PFD` (VNV), `…_APPROACH_PFD`, `…_BACKCOURSE_PFD`,
    `…_VERTICALSPEED_PFD`, `…_FLIGHTLEVELCHANGE_PFD`, `…_VERTICALSPEED_UP_PFD` / `_DOWN_PFD` (NOSE UP/DN).
  - Knobs: `AS1000_HEADING_PFD` (+`HEADING_SYNC`), `AS1000_ALTITUDE_INNER/OUTER_PFD`, `AS1000_COURSE_PFD`,
    `AS1000_BARO_PFD`, `AS1000_COM_LARGE/SMALL_PFD`, `AS1000_NAV_LARGE/SMALL_PFD`, `AS1000_COM_SWITCH_PFD`.
  - Flight plan: `AS1000_DIRECTTO_PFD`, `…_FPL_PUSH_PFD`, `…_PROC_PUSH_PFD`, `…_MENU_PUSH_PFD`, `…_CLR_PFD`, `…_ENT_PUSH_PFD`,
    `…_FMS_UPPER/LOWER_PFD`, `…_SOFTKEY_1…12_PFD`.
  - Lights: `LIGHTING_LANDING_1`, `LIGHTING_TAXI_1`, `LIGHTING_NAV_0`, `LIGHTING_BEACON_1`, `LIGHTING_STROBE_0`,
    `LIGHTING_PANEL_1/2`, `LIGHTING_CABIN_1/2`.
  - Anti-ice: `DEICE_PITOT_1` (pitot heat — the only anti-ice on the type). High-lift: `HANDLING_FLAPS`.
    Trim: `HANDLING_ELEVATORTRIM_WHEEL/YOKE`. Alternate static: `SAFETY_ALTERNATE_STATIC_AIR`.
  - **Do not touch (recorded only):** `ELECTRICAL_BATTERY_1`, `ELECTRICAL_ALTERNATOR_1`, `ELECTRICAL_BATTERY_STBY_2`,
    `ELECTRICAL_LINE_BUS_*_TO_AVIONICS_BUS_*`, `ENGINE_MAGNETO_1`, `ENGINE_THROTTLE_1`, `FUEL_MIXTURE_1`,
    `FUEL_PUMP_1`, `FUEL_SELECTOR_1`, `FUEL_VALVE_SHUTOFFVALVE`, `ELECTRICAL_BREAKER_*`, `PROCEDURE_AUTOSTART`,
    `LANDING_GEAR_PARKINGBRAKE`.

### Verified 2026-12-09 on the ground (from `fo look` screenshots)

| What | How | Values | Simvar follows? |
|---|---|---|---|
| Lights LDG/NAV/BCN/STRB/TAXI | panel screenshot + `get "LIGHT …"` | up = ON | yes (toggling not tried) |
| Pitot heat | screenshot + `PITOT HEAT` | down = OFF | yes |
| Flaps | `get` | index 1 = 10° | `FLAPS HANDLE INDEX` yes |
| Landing gear | `get` | fixed | `IS GEAR RETRACTABLE` = 0 |
| Camera views | `look 2:0…2:7`, `1:0…1:6` | table above | — |

Not verified (nothing was switched): `fo lights …`, `flaps 20/full/up`, `ice pitot`, AP and its modes (K-events
`ap/hdg/alt/vs/flc` or `AS1000_AUTOPILOT_*`), `com1/nav1/baro/bug/alt` → whether it shows on the PFD, NOSE UP/DN in VS.

## FMC / GPS

- No FMC — G1000 (GPS in the PFD/MFD). `fmc_event` is empty. Flight plan control — via `AS1000_*` (DIRECT-TO, FPL, PROC,
  FMS knobs, softkeys) — not tried.

## Lessons from the first flight

- Not flown yet.

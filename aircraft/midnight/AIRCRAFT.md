# Archer Midnight (eVTOL, MSFS 2024) — what the first officer knows about the type

Window profile: `aircraft/midnight/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
How we learned it — `aircraft/NEW_TYPE.md`. Started: 2026-12-12, KHDC (Hammond, LA) ramp, mission (Taxi step),
registration N64125. **Everything without a ✓ mark is not verified in the sim.**

## Data sheet

- ✓ In the sim: TITLE "Midnight", ATC MODEL `$$:Midnight` (→ `match` `midnight`). Design speeds from the sim: VS0 61, VS1 69,
  VR 78, VC 117 (order of magnitude only). ✓ `AIRSPEED BARBER POLE` 147 kt (→ `vne`).
- ✓ `NUMBER OF ENGINES` 4, `ENGINE TYPE` 6 (electric; the window does not know 6 and treats it as `jet` — `state` shows
  `N1 0/0%`). Fuel 6 lb / FUEL 100 % — battery charge, not fuel; `fuel_low` and fuel forecasts are meaningless.
- ✓ No flaps (`FLAPS NUM HANDLE POSITIONS` 0), fixed gear (`IS GEAR RETRACTABLE` 0). Sidestick.
- Real aircraft (not verified in the sim): 12 rotors, 6 tilting; vertical takeoff → transition → wing-borne cruise.

## Camera (`views`, `fo look`)

| View | Type:index | What is visible |
|---|---|---|
| `home` | 1:1 | forward, pilot's default view ✓ |
| `pfd` | 2:0 | left Garmin PFD (G3000 family): FMA, speed/alt tapes, CAS box ✓ |
| `mfd` | 2:1 | right Garmin MFD ✓ |
| `mcp` | 2:2 | AP panel, touch controller (GTC), BARO/PFD knobs, pedals ✓ |
| `left` | 2:3 | left window, sidestick, left console ✓ |
| `right` | 2:4 | right side, right console ✓ |

2:5 and 2:6 do not exist (`CAMERA VIEW TYPE AND INDEX MAX:1` = 6). Crops (2560×1440): AP panel `look mcp 340 300 600 220` ✓;
left console `look left 740 1000 400 440` ✓; right console `look right 1380 1020 420 420` ✓.

## Cockpit, events and simvars

- `aircraft/midnight/input_events.txt` — 89 input events (12.12).
- AP panel (GFC-style): HDG knob (PUSH SYNC), APR, HDG, NAV, AP, FD, LVL, DN/UP wheel, FLC, VNV, VS, ALT, ALT SEL knob.
  Events: `AUTOPILOT_AP_1`, `AUTOPILOT_FD_1_MODE`, `AUTOPILOT_HEADING_MODE`, `AUTOPILOT_NAV_MODE`, `AUTOPILOT_APPROACH_BUTTON`,
  `AUTOPILOT_LEVEL_MODE`, `AUTOPILOT_FLC_BUTTON`, `AUTOPILOT_VNAV_MODE`, `AUTOPILOT_VS_MODE`, `AUTOPILOT_ALTITUDE_BUTTON`,
  `AUTOPILOT_ALTITUDE_100` (knob), `AUTOPILOT_VERTICALSPEED` (wheel), `AUTOPILOT_HEADING`; BARO `AUTOPILOT_CONTROL_PANEL_2_BARO`.
- Left console (from the screenshot): **A/FT MODE** rotary knob (`FFX_SWITCH_AIRCRAFT_MODE`?), EXT PWR RST (guarded),
  **PWR LIFT** ENABLE/DISABLE toggle (`FFX_SWITCH_PWR_LIFT`), PITOT HEAT rotary ON/AUTO/OFF (`FFX_SWICTH_PILOT_HEAT`, sic).
- Right console: ELT, CP DIM, DISPL REV (REV/AUTO/MFD), STBY INST, COMM (NORM/EMER), USB.
- Sidestick: `FFX_YOKE_0_TOGA`, `FFX_YOKE_0_AUTO_TRANS` / `_2` (auto transition hover ↔ wing-borne?), `FFX_YOKE_1_AP_DISC`.
  Power: `ENGINE_THROTTLE_1`; `FFX_HANDLE_*` are the doors.
- Do not touch (captain's): `FFX_SWITCH_PWR_LIFT`, `FFX_SWITCH_AIRCRAFT_MODE`, `PROCEDURE_AUTOSTART`, `ENGINE_THROTTLE_1`,
  `FFX_LGS_BRAKE_HITB`, doors, chocks.

### Verified 2026-12-12 on the ground (from `fo look` screenshots)

| What | How | Values | Simvar follows? |
|---|---|---|---|
| HDG bug | `bug 226` | PFD HDG 226 ✓ | yes |
| ALT SEL | `alt 1500` (K-event) | PFD 1 500 ✓ | `AUTOPILOT ALTITUDE LOCK VAR` |
| BARO | `baro qnh` | 29.92 ✓ | yes |
| FD | `fd on` | FMA ROL / PIT, ALTS ✓ | yes |

### Flying knowledge (12.12, first flight, KHDC)

- ✓ Vertical takeoff from the ramp by the captain: hover-taxi 4–6 ft at ~7 kt, then a climb at +340…+380 ft/min, 25–30 kt,
  power lever 100 %, pitch −3°. The window took each liftoff/landing for a «ПЕРЕНОС» (reposition) — false.
- ✓ **`FFX_YOKE_0_AUTO_TRANS` (stick button) → FMA `SPD HOLD`** (+ ROL / PIT, ALTS, P/L ENBL): holds the current IAS (34 kt)
  and altitude dead steady (770 ft ±2), hands off. `AUTOPILOT AIRSPEED HOLD VAR` = the held speed.
- ✓ **In SPD HOLD the speed target is set by the sidestick:** forward = accelerate, release = hold the new speed (captain).
  `fo spd 80`, `AP_SPD_VAR_INC`, `FFX_YOKE_0_AUTO_TRANS_2` did **not** change the target. At 58 kt: pitch −9°, VS +740.
- ✓ **Propulsion energy = "fuel":** `FUEL TOTAL CAPACITY` 1.0 gal, `FUEL TOTAL QUANTITY` = charge fraction (6 lb = 100 %).
  12.12: 100 % → 74 % in ~10 min of ground hover-taxi, vertical climb and slow flight (≈ 2.6 %/min in hover).
  ✓ Cruise 3 500 ft, 118 kt IAS (SPD HOLD, AP HDG + ALT HOLD), +8 °C: **1.1 %/min** (67.5 → 65.2 % in 2 min).
  The MFD "Energy" gauge shows kWh (102 kWh at 68 %) and a VL mark; the bottom FUEL readout = the same %.
  ✓ AP: `ap on` → `AUTOPILOT MASTER` 1 held; `hdg`, `vs`, `alt` + ALT capture work (overshoot ~60 ft at +1 460 → VS +500).
  `ELECTRICAL BATTERY …:1` is the 25 V avionics battery (99.96 %, load 46 A) — not the propulsion battery.

- ✓ Cruise KHDC → Columbia (0R0) on the AP: HDG + ALT/VS, SPD HOLD 118 kt. On the descent to 1 300 ft the **AP disconnected
  by itself** at level-off (19:11): IAS 118 → 85 kt, `ELEVATOR TRIM PCT` −100 %. `ap on` again took at once (HDG + ALT HOLD,
  SPD HOLD 85). The trim simvar is not what the captain feels (fly-by-wire) — the window no longer calls it (`vtol`).
- ✓ The captain landed vertically 0.25 nm from the windsock after ~3 min of hover-taxi at 4–8 ft: battery 28 → 22 %
  (≈ 2–2.5 %/min in a hover). Landed with 22 %. Hovering, `SIM ON GROUND` = 0 even at RA 4–7.
- Range readouts on the MFD (`VTOL RNG` / `CTOL RNG`) jumped around (30 → 152 nm) — do not trust them, count by % per minute.

Not verified: AP modes in the air (beyond HDG / ALT / VS), hover ↔ cruise transition, how power/lift is controlled, lights, VNE in hover,
battery reserve, approach speeds.

# DG LS8-18 (MSFS 2024) — glider: what the first officer knows about the type

Window profile: `aircraft/ls8/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
How we learned it — `aircraft/NEW_TYPE.md`. Started: 2026-12-09, YSSY (Sydney), runway 16R, aerotow behind a towplane.
**Everything without a ✓ mark is not verified in the sim.**

## Data sheet

- ✓ In the sim: TITLE "DG LS8", ATC MODEL `LS8_18` (→ `match: ls8`). Design speeds from the sim: VS0 43, VS1 43,
  VR 55, VC 115 (order of magnitude only).
- ✓ **No engine**: `ENGINE TYPE` = 2 (none), although `NUMBER OF ENGINES` = 1. Fuel 0. The profile has `engine: none` —
  the window treats the type as a glider (see "What the window does differently"). `AUTOPILOT AVAILABLE` = 0.
- ✓ Landing gear **is retractable** (`IS GEAR RETRACTABLE` = 1). No flaps (`FLAPS NUM HANDLE POSITIONS` = 0).
  Airbrakes — `SPOILER AVAILABLE` = 1 (command `spoilers on/off` — not verified).
- ✓ Weight: max in the sim 1 157 lb (525 kg — as for the LS8-18), at start 905 lb (no water).
- ✓ Limitations — **panel placard and airspeed indicator (km/h), screenshot 09.12**:
  - VNE by altitude (m → km/h): 0–2 000 — **280**, 3 000 — 266, 4 000 — 253, 6 000 — 227.
    In kt: 151 / 144 / 137 / 123. The profile has `vne` 151 (IAS, near the ground) — **above ~2 000 m (6 500 ft) the limit is lower**,
    the window does not know this: watch it yourself.
  - ASI in km/h: green up to 200, yellow 200–280, red line 280. Triangle at ~90–95 km/h — approach speed? (not verified).
- Not verified (LS8 flight manual, from memory): aerotow no faster than 190 km/h (103 kt), winch 150 km/h (81 kt), maneuvering
  190 km/h; airbrakes may be extended up to VNE; landing gear — no speed limit; minimum sink ~0.6 m/s at ~80 km/h,
  best L/D ~43 at ~100 km/h. Water ballast — dump before an outlanding.

## What the window does differently for a glider (since 09.12, via `engine: none` or `ENGINE TYPE` 2)

- Absent: DON'T SINK after takeoff (it always sinks between thermals), «скорость падает в наборе» ("speed decreasing in climb"; thermal entry),
  «РУД вперёд» ("throttle forward") in STALL, engine anti-ice in cloud, "positive rate" and automatic gear retraction on tow, "GO AROUND"
  (low: descent, then climb in a thermal — not a go-around), light/YD routines after takeoff and landing, FD / ALT SEL / V-speeds
  in «ЧЕК после переноса» ("post-reposition check"), fuel and AP in the reposition summary.
- Present: **OVERSPEED** by `vne` (5 kt before, while accelerating — «тангаж вверх, щитки» ("pitch up, airbrakes")), **«ШАССИ НЕ ВЫПУЩЕНЫ»** ("gear not down"; below 1 000 ft RA,
  VS < −300, gear retracted — for a glider this is the main landing error), STALL, SINK RATE, RA callouts on landing,
  touchdown, BARO at TA/TL, COM/transponder warnings.
- **Tow:** `TOW CONNECTION` — in `state` «🪢 НА БУКСИРЕ» ("on tow"); release in the air — «ОТЦЕПКА — ALT, RA, IAS, VS» ("release") + voice
  "released, N feet" (09.12, not yet heard live).
- **Variometer** (a `state` line instead of engine/fuel/AP): TE and netto in m/s, 30 s TE average, MC, speed to fly
  (`VARIOMETER SPEED TO FLY`) and L/D at it (`… GLIDE RATIO`). Simvars ✓ 09.12 (TE −0.17 ft/s, netto +3.1, STF 53 kt,
  L/D 34 at MC 0). «ПОДЪЁМ» ("lift") — 10 s TE average ≥ +0.5 m/s («крути, центрируй» — "circle, center it"); «ПОТОК КОНЧИЛСЯ» ("thermal ended") — 20 s average
  < 0, no earlier than 20 s after entry, with the speed to fly. Silent on tow. Thresholds are a guess, tune them in flight.
- "one thousand to go" no longer sounds on any type with ALT SEL 0 (it used to — on descent below 1 000 ft MSL).

## Flying knowledge (numbers from flights)

- None yet. To collect: speed on tow, release (`HANDLING_TOW_RELEASE`, yellow knob?), speed in thermals/between them,
  VS in a spiral, approach speed, how the airbrakes work.

## Camera (`views`, `fo look`)

`CAMERA VIEW TYPE AND INDEX MAX:1` = 6, but type 2 is only 0…3. Type 1: 1:1 = 1:3 (captain's default view), stable (2 of 2).

| View | Type:index | What is visible |
|---|---|---|
| `home` | 1:1 | forward: towplane/runway, whole panel |
| `near` | 1:0 | same, closer to the panel |
| `panel` | 2:0 | instruments close-up: ASI (km/h), VNE placard, variometers (LX/Winter), navigator, battery switches |
| `radio` | 2:1 | panel + radio/transponder below (COM 124.700, XPDR 0767, BARO 1007) |
| `left` | 2:2 | left side: blue knob (airbrakes?), green (trim?), canopy lock |
| `right` | 2:3 | right side: black knob (gear?), "Canopy Emergency Release" |
| — | 1:2 | almost like 1:1 |

Crops (full frame 2560×1440): ✓ VNE placard `look panel 750 630 170 140`; ✓ ASI `look panel 910 570 340 320`.

## Cockpit, events and simvars

- `aircraft/ls8/input_events.txt` — 39 input events (09.12). Not verified, nothing pressed:
  - Tow: `HANDLING_TOW_RELEASE`. Airbrakes: `HANDLING_SPOILERS`. Gear: `LANDING_GEAR_GEAR`. Trim: `HANDLING_ELEVATORTRIM_1`.
  - Water ballast: `HANDLING_GLIDER_SWITCH_WATER_BALLAST_1/2`, `AUTO_WATER_BALLAST_BINDING`.
  - Navigator (LX?) `AS8030_KNOB_*`, `AS8030_SOFTKEY_0…5`; variometer `VARIO_V8_SOFTKEY_0…2`;
    transponder `INSTRUMENT_ACD_57_*`; altimeter `INSTRUMENT_ALTIMETER_2`; pitot heat `DEICE_PITOT_1`.
  - Do not touch: `ELECTRICAL_BATTERY_0`, `ELECTRICAL_AVIONICS_MASTER`, `ELECTRICAL_ELECTRICAL_SWITCH_SWAP_BUS_1`, `UNKNOWN_DOOR`.
- In `state` the engine line is «без двигателя (планер)» ("no engine (glider)"). VS in `state` is barometric, not total energy
  (netto/TE — on the variometer, `look panel` screenshot).

## FMC / GPS

- None. Glider navigator (AS8030), mission plan — only via screenshot.

## Lessons from the first flight

- Not flown yet.

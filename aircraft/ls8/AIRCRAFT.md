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

- ✓ 2026-12-15 PHDH: ridge lift on the Waianae range with wind 070–087/15–24 kt — up to +6–7 m/s TE near the crest,
  −10 m/s when drifting downwind (west) of it. Turbulent near the crest.
- ✓ Airbrakes (`SPOILERS HANDLE POSITION` 0–100%): full brakes at 58–60 kt into a 20 kt headwind gave ~1 500–1 900 ft/min
  and GS ~36 kt — about 1 500 ft lost per nm over the ground. A straight-in from 1 300 ft AGL at 0.9 nm worked.
- ✓ Stall warning fired at IAS 57–58 in turns and at 69 kt with a sharp pull (accelerated stall).
- Approach in gusty 20 kt wind: 60–65 kt; touchdown at 63 kt was fine (289 ft/min).
- To collect: tow release, speed on tow (never got airborne on tow), thermals.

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

- **Aerotow at PHDH (Dillingham) rwy 08, 2026-12-15 — the glider would not lift off on tow, 6 attempts.** Wind 087/13,
  fine weather, brakes off, airbrakes in, 905 lb. On the roll IAS goes 20 → 80 kt in a few seconds; the glider stays on
  the wheel (AGL 2.1 ft, `SIM ON GROUND` 1, pitch −4°) even with the stick **fully back for 10+ s at 74–78 kt**. The rope
  then releases by itself at 73–94 kt («Трос отцеплен на земле»), and the activity restarts on the runway (BARO back to
  1013). Off the rope the glider flies at once (the captain: "then I take off easily"). Once it lifted off with the tail
  raised (stick −0.6…−0.8, pitch to −2°/+2°) and then zoomed to 70–80 ft — the rope released there too. Cause unknown
  (sim/activity behaviour, not technique). Next time: try an air start or a winch launch instead; if aerotow, try lifting
  off at 35–40 kt before the rope loads up.
- ✓ Sign conventions checked in this flight: `PLANE PITCH DEGREES` minus = nose up; `YOKE Y POSITION` +1 = stick fully
  back (elevator `ELEVATOR DEFLECTION` +28°), −1 = fully forward (−22°). At rest on the ground pitch is −3.8° (tail down).
  Stick samples lag the motion: during a zoom I read −1.0 (the captain's recovery) and wrongly called the axis inverted —
  check direction with a static test on the ground before drawing conclusions.

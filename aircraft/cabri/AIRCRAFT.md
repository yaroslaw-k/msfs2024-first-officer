# Guimbal Cabri G2 (MSFS 2024, Asobo) — what the first officer knows about the type

Window profile: `aircraft/cabri/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
Started: 2026-12-11, Rhodes (Diagoras), threshold of runway 24, engine running. First flight the same day: one 4-minute circuit.
**No ✓ = not verified in the sim.**

## Data sheet

- ✓ TITLE "Cabri G2 Passengers", ATC MODEL "Cabri G2", `CATEGORY` = "Helicopter" (the window recognises any helicopter by it).
- ✓ 1 piston engine, no autopilot (`AUTOPILOT AVAILABLE` 0), skids. Weight at the start 1 231 lb of 1 543 lb max, fuel 45 gal.
- ✓ Rotor 530 RPM = 100 %, engine 2 650 RPM, governor ON (`ROTOR GOV ACTIVE:1`).
- ✓ EPM rotor scale: green ~515–540, yellow 450–515 and 540–600, red lines 450 and ~610 (read off the dial, ±3 RPM).
- ✓ EPM power scale (PWR / MLI): yellow ~90–98 %, red line ~98–100 %, upper red mark ~110 %. 44 % with the collective down.
- ✓ VNE placard, power on: 130 kt at sea level, −4 kt per 2 000 ft (4 000 ft: 122, 8 000: 114, 13 000: 104). **Power off: 20 kt less.**
- From memory: the rotor turns clockwise seen from above → raising the collective swings the nose left, **right pedal**. Climb about
  50 kt, cruise about 80–90 kt.
- `fuel_low` 0: ask the captain. The panel has its own LOW FUEL lamp.

## Camera (`fo look`)

2:0 `home`/`panel` — instruments and the tablet; 2:1 `switches` — VSI, CDI, switch row, GTN 650, transponder; 2:2 `collective`;
2:3 `fuel` — breakers, fuel valve; 2:4 `placard` — VNE, rotor brake. No 2:5. 1:1 = the captain's own view: it does not always set on the
way back from 2:1, `look 1:1 stay` right after it works.
Crops: switch row + GTN + transponder `look switches 1000 300 620 900`, VNE `look placard 1850 0 750 560`.

## Cockpit — verified 2026-12-11 on the ground (screenshots)

| What | How | Panel follows? |
|---|---|---|
| ✓ LDG.LT, STROBE, NAV.LT | `lights landing|strobe|nav on/off` | yes, the switches move |
| ✓ COM1 STBY | `com1 stby` | yes, GTN 650 |
| ✓ Transponder STBY / ALT | `xpdr stby|alt` | yes, box and GTN |

Not tried: carburettor heat (`DEICE_CARB_HEAT`), trims (`HANDLING_TRIM_PILOT`), GTN pages, NAV1.
Do not touch, names only: `ENGINE_*`, `ROTOR_BRAKE`, `ROTOR_CLUTCH`, `ROTOR_COLLECTIVE`, `FUEL_*`, `ELECTRICAL_ALTERNATOR`, `BREAKER_*`,
`PROCEDURE_AUTO_START_SHUTDOWN`.

## What the window does on a helicopter

Silent: V1/ROTATE, positive rate, gear, flaps, GO AROUND, MINIMUMS, DON'T SINK, STALL, ALT SEL. Calls: liftoff, 500/100/50/…/10 ft in a
descent, touchdown report, VNE by altitude, LOW/HIGH ROTOR RPM, governor off, vortex ring (VS below −300 with IAS under 30 above 20 ft).
✓ In flight 2026-12-11: liftoff (log only), 500/100/50/…/10, touchdown report, SINK RATE, vortex ring. Not seen in flight: VNE, rotor RPM, governor.

## Verified in flight 2026-12-11 (Rhodes, one circuit, 126-129 lb of fuel, OAT +15)

| Regime | Numbers |
|---|---|
| ✓ Climbing out of the hover | MP 23-26, +200…+900 ft/min, 56-67 pph |
| ✓ About level at 53-61 kt | MP 22-23, 53-56 pph |
| ✓ Fast descent at 65-75 kt | MP 15-17, −1 200…−2 000 ft/min |
| ✓ Flare and run-on landing | 74 kt at RA 57 → 46 kt at RA 3, touchdown 37 ft/min, 1.22 G, stopped on runway 24 |

- ✓ The governor held the rotor at 528-531 RPM throughout.
- `COLLECTIVE POSITION` stayed at 59-61 % while MP went from 22 to 26: do not judge the collective by it alone.
- `PLANE PITCH DEGREES`: plus = nose DOWN.
- Lost speed in the first turn: 66 → 2 kt at 860 ft, then −300…−1 160 ft/min; the captain recovered with the nose 24° down, −2 060 ft/min.
  In a turn call the speed first: "nose down a little, hold 60".

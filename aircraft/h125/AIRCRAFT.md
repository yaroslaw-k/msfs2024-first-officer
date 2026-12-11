# Airbus H125 / AS350 B3e (MSFS 2024) — what the first officer knows about the type

Window profile: `aircraft/h125/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
Started: 2026-12-11, Hurghada, runway 34L, engine running. First flight the same day. **No ✓ = not verified in the sim.**

## Data sheet

- ✓ TITLE "H125 Rescue", ATC MODEL "H125", `CATEGORY` "Helicopter". 1 turbine (`ENGINE TYPE` 3), no autopilot, skids.
- ✓ Weight at the start 3 240 lb of 5 225 lb max, fuel capacity 160 gal (6 lb/gal), start with 472 lb.
- ✓ Rotor 390 RPM = 100 %, governor ON; on the ground it wandered 390-405 in a 15 kt wind.
- ✓ NR gauge: green ~375-405, yellow ~320-375 and 405-430, red marks ~320 and ~430 (read off the dial, ±5). The profile warns above 410,
  not 405, because of the wandering.
- ✓ ASI: green 35-155, red line 155 (VNE power on), red-white mark ~127 (power off).
- ✓ FLI (VEMD): yellow ~9.5-10, red line 10, red triangle ~10.6.
- `vne_per_1000` 3.0 is **from memory**, there is no readable VNE table in the cockpit.
- From memory: rotor clockwise seen from above → **right pedal** with the collective; climb ~65 kt, cruise ~120 kt.
- `fuel_low` 0: ask the captain. The warning panel has a FUEL lamp.
- ✓ Fuel: 469 → 456 lb in the 6.5-minute flight (~120 lb/h), the simvar (90-124 pph) agrees. The VEMD showed 16-20 kg/h on the ground: too low.

## Camera (`fo look`)

2:0 `home` — whole panel; 2:1 `instruments`; 2:2 `clock`; 2:3 `switches`; 2:4 `overhead` — ENG START, rotor brake, fuel shutoff;
2:5 `collective` — HYD, TAXI LT, LDG LT; 2:6 `breakers`. The captain's own view 1:1 **does not set back**: leave `look home stay`.
Crops: NR + ASI + altimeter `look instruments 850 250 1150 1150`, VEMD `look instruments 150 250 650 850`,
switch row `look switches 700 550 800 450`, light switches `look collective 1150 360 260 120`.

## Cockpit — verified 2026-12-11 on the ground (screenshots)

| What | How | Panel follows? |
|---|---|---|
| ✓ A/COL (anti-collision) | `lights strobe on/off` — **not** beacon | yes |
| ✓ LDG LT | `lights landing on/off` | yes, the switch on the collective moves |
| TAXI LT | `lights taxi on/off` | the simvar follows, the switch was not seen clearly |
| BCN | `lights beacon on/off` | the simvar follows, no switch moves |
| ✗ NAV | does not switch off: always on | no switch |
| ✓ COM1 / COM2 STBY | `com1 stby`, `com2 stby` | yes, GTN 650 / GTR 225 |
| ✓ Transponder STBY / ALT | `xpdr stby|alt` | yes, GTN |
| ✓ Cyclic trim | `event ROTOR_LONGITUDINAL_TRIM_INC|DEC`, `event ROTOR_LATERAL_TRIM_INC|DEC` | 0.5 % per event, reads back as `ROTOR LONGITUDINAL TRIM PCT` / `ROTOR LATERAL TRIM PCT` |

✓ Trim in flight 2026-12-11, 60-70 kt, TRQ 31-33 %: longitudinal **DEC = nose down** (stick forward), INC = nose up. Untrimmed the captain held
the stick ~20 % forward; at −18 % about 5 % was left. It suits that speed only: in the hover / on the approach −18 % pulls the nose down, take
it back. Lateral direction unknown, the stick sat ~1 % right: no need.
**Trim does not fly the helicopter**: the captain let go of the stick, ~10 s later bank 40°, VS −1 600. Say "keep your hand on the stick" BEFORE
trimming, and say how far the trim has gone.

## Verified in flight 2026-12-11 (Hurghada, one circuit, 6.5 min, OAT +19)

| Regime | Numbers |
|---|---|
| ✓ Climb at 62-67 kt | TRQ 32-35 %, +300…+800 ft/min, 113-124 pph |
| ✓ Slight climb at 69 kt, 1 000 ft | TRQ 31-32 %, 111-114 pph |
| ✓ Top speed seen | 124 kt in a shallow descent, no VNE warning (right) |
| ✓ Approach and landing | 90 kt at RA 82, flare nose up 14° at RA 8, touchdown 42 ft/min, 1.49 G |

✓ The governor held the rotor at 390 RPM in every reading. `COLLECTIVE POSITION` stayed at 55 % in the climb.
✓ Trim back to zero in 2 % steps took ~27 s: start it above 60 kt and 300 ft, not at 90 ft as in this flight.

Do not touch: BATT, GENE, AVIONICS, ENG START, HYD, rotor brake, fuel shutoff, CRANK, floats, hoist, breakers.

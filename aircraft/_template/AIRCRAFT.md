# <Type name> (MSFS 2024) — what the first officer knows about the type

Window profile: `aircraft/<id>/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
How we learned it — `aircraft/NEW_TYPE.md`. Started: <date, where>. **Everything without a ✓ mark is not verified in the sim.**

## Data sheet

- In the sim: TITLE "…", ATC MODEL `…` (→ `match`). Design speeds from the sim: VS0 …, VS1 …, VR …, VC … (order of magnitude only).
- Engines: number, type. **Autothrottle:** yes/no (if yes — throttle hints in the profile aren't needed). Gear retractable or not.
- Flaps: positions (`flap_labels`, `FLAPS NUM HANDLE POSITIONS` = …), angles. Retracted in stages by speed — `auto_flaps` false.
- Limits (source: placard / captain's documentation / EFB): VFE per position, gear extension/retraction/extended,
  Vmo/Mmo, flaps not above … ft. Below FL100 — 250 kt.
- Takeoff: flaps, how V1/VR/V2 are computed (FMC / table). Landing: flaps, Vref (FMC / by weight).
- Low fuel (`fuel_low`): … lb — source.

## Flying knowledge (numbers from flights)

- Thrust by phase: takeoff, climb, cruise (flight level, Mach), approach (N1 / TRQ / RPM+MP — whatever the type has). Fuel flow.
- AP: which modes, what holds speed, NAV/LOC/GS capture, whether it changes over to Mach by itself.

## <Type> by phase (supplement to "Flight by phase")

- Only what differs from the general sequence: preparation (FMC), takeoff, climb, cruise, descent, approach.

## Camera (`views`, `fo look`)

| View | Type:index | What is visible |
|---|---|---|
| `home` | 2:… | forward, ≈ pilot's view |
| `cdu` | 2:… | left FMC/CDU |
| … | | |

Crops (full frame 2560×1440): CDU screen `look cdu X Y W H`, scratchpad line …, MCP …, FMA …, lights …, anti-ice …,
autobrake …, speed placards ….

## Cockpit, events and simvars

- `aircraft/<id>/input_events.txt` — list of input events (`fo_input.py ""`, <date>), total ….
- Standard `fo` commands (K-events), what works: …
- Input events by group (AP/MCP, A/T, TOGA, lights, anti-ice, APU, autobrake, seat belts; "do not touch" — electrics,
  engine start, fuel, fire handles): …

### Verified <date> on the ground (from `fo look` screenshots)

| What | How | Values | Simvar follows? |
|---|---|---|---|
| Landing lights | `…` (`btn …`, `lights landing`) | 0 = …, 1 = … | yes/no (`LIGHT LANDING`) |
| TAXI | | | |
| Strobe / nav lights | | | |
| Seat belts | | | |
| Anti-ice (pitot, engines, wing, windows) | | | |
| Autobrake | | | |
| APU | | | |
| Flaps | `flaps <n>` | index → angle | `FLAPS HANDLE INDEX` |
| Spoilers | `spoilers arm/on/off` | | |
| COM / NAV / BARO / bug / ALT | | panel = simvar? | |
| FMC | `fmc …`, `fmc type`, `fmc clr`, `fmc read` | | — |

Not verified (needs a flight): AP modes, autothrottle (does N1 move?), LNAV/VNAV/APP, TOGA, …

## FMC / GPS

- Is there one, input event pattern (`fmc_event`), custom layout (`fmc_keys`, `fmc_chars`) or same as the CJ4.
- Does `fmc read` find the screen? Verified paths by page (POS INIT, plan, PERF, TAKEOFF REF, DIR).

## First flight lessons (<date>, <from → to>)

- …

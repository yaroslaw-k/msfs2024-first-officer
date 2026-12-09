# Boeing 737 MAX 8 BBJ (MSFS 2024) — what the first officer knows about the type

Copilot window profile: `aircraft/b737max/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
Started learning 2026-12-08 (EDDF, parking). **Everything below without a ✓ mark is not verified in the sim.**

## Passport

- In the sim: TITLE «737 Max 8 BBJ», ATC MODEL `N738B`, ATC TYPE «Boeing». ✓ 08.12
- 2 × turbofan (LEAP-1B). Design speeds from the sim: VS0 121, VS1 179, VR 145, VC 455. ✓ 08.12
- **Has autothrottle** (A/T) — the window's N1 hints are off, speed is held by A/T + MCP (N1 / SPEED / LVL CHG / VNAV).
- Flaps: 9 positions — UP, 1, 2, 5, 10, 15, 25, 30, 40 (`FLAPS NUM HANDLE POSITIONS` = 8, index 3 = 5°). ✓ 08.12
- Limitations — **placards in the sim cockpit ✓ 08.12** (below the gear lever): gear EXTEND 270K/.82M, RETRACT 235K,
  EXTENDED 320K/.82M; FLAP LIMIT 1/2/5 — 250K, 10 — 210K, 15 — 200K, 25 — 190K, 30 — 175K, 40 — 162K (small print read
  as 166 — profile has 162, stricter), FLAP EXTEND not above 20 000 ft. For reference:
  - VFE: 1 / 2 / 5 — 250, 10 — 210, 15 — 200, 25 — 190, 30 — 175, 40 — 162 kt.
  - Landing gear: extend 270 kt, retract 235 kt, extended 320 kt / M0.82. In the profile VLE = 270 (warning and auto-extension).
  - Vmo/Mmo 340 kt / M0.82. Below FL100 — 250 kt.
- Takeoff usually flaps 5 (sometimes 1 / 10 / 15 / 25); landing 30 or 40. V-speeds and Vref — from the FMC (TAKEOFF REF /
  APPROACH REF), then into the window `fo v V1 VR V2` and `fo vref`.
- Low fuel: 3 000 lb in the profile (estimate ≈ final reserve; LOW in each main tank — about 1 000 lb).

## How the 737 is flown (differences from the CJ4)

- **Flaps are retracted in stages by speed** — per the marks on the PFD speed tape (5 → 1 → UP while accelerating,
  on approach extension down the marks: 1 → 5 → 15 → 30/40). Hence `auto_flaps` = false: the window does not retract flaps by itself,
  only warns about VFE. I retract/extend on the captain's command ("flaps 1", "flaps up") or when delegated — checking the mark.
- Takeoff: A/T ARM before takeoff, on the roll TO/GA (N1), after liftoff at acceleration altitude — N1 → LVL CHG / VNAV, LNAV after
  ~400 ft. AP CMD A — not below ~400–1 000 ft.
- Climb/descent: LVL CHG (speed by pitch, A/T holds N1 / idle) or VNAV per the FMC. VS — with A/T in SPEED.
- IAS ↔ Mach changeover on the MCP — manual (C/O button = `btn changeover` manually).
- Approach: APP (LOC + G/S), minimums on the EFIS, autobrake. Spoilers — ARM before landing.

## Cockpit, events and simvars on the 737

- Standard `fo` events (K:): `bug 180` ✓, `alt 10000` ✓ (08.12, on the ground). `flaps 1..4` — `FLAPS_n`; `flaps 10/15/…`
  (index ≥ 4) — `FLAPS_SET` by index ✓. The rest (`ap`, `hdg`, `vs`, `flc`, `spd`, `nav`, `apr`) — to be verified.
- **MCP input events** (`fo btn …`, word → event in `profile.json` → `buttons`): `at` FCC_AUTOTHROTTLE, `n1`, `speed`,
  `lvlchg`, `vnav`, `lnav`, `hdgsel`, `vorloc`, `app`, `althld`, `vs`, `cmda`/`cmdb`, `cwsa`/`cwsb`, `apdisc`, `fd1`/`fd2`,
  `changeover`, `spdintv`, `altintv`, `toga` (ENGINE_TOGA_1), `autobrake`, anti-ice/heat (`probeheat_a/b`, `wai`, `eai1/2`),
  lights (`turnoff_l/r`, `taxi`), `apu`, `speedbrake`. The aircraft has ~830 events in total: `fo_input.py ""`.
- **`fo btn at 1` arms the A/T ✓ 08.12** (per screenshot: A/T ARM switch up, green ARM light), yet simvar
  `AUTOPILOT THROTTLE ARM` stays 0 — **do not trust the standard MCP simvars on this 737, verify by screenshot**:
  `fo shot 1440 60 1100 200` (MCP in the default cockpit view, 2560×1440; the captain moves the camera — then `shot full`).
  `FCC_FD_1` 0/1 at parking — FD simvar did not change, not checked by screenshot (F/D switches were down, yet the PFD showed «FD»).
- **Engine anti-ice ✓ 08.12 (in climb):** `ice eng on` (K: ANTI_ICE_SET/TOGGLE_ENGn) — ✗ does not toggle.
  Input event `ANTI_ICE_ENG_1/2` is **inverted: 0 = ON, 1 = OFF** (per overhead screenshot; simvar `ENG ANTI ICE:n` after
  that = 1). In the profile: `fo btn eai1` / `eai2` (default 0 = ON), to switch off — `fo btn eai1 1`.
  `wai` (wing) set the same way, 0 = ON — **not verified**.
- **Seat belts ✓ 08.12:** `seatbelt on` (K: CABIN_SEATBELTS_ALERT_SWITCH_TOGGLE) — ✗; `fo btn belts` = `PASSENGER_FASTEN_BELTS` 2
  → simvar `CABIN SEATBELTS ALERT SWITCH` = 1 (positions OFF/AUTO/ON, apparently 0/1/2).
- Overhead 08.12 in climb: PACK L/R AUTO, ISOLATION AUTO, BLEED 1/2 ON, APU BLEED OFF, RECIRC AUTO; FLT ALT was 10 000,
  LAND ALT 0 — **on the ground set FLT ALT = cruise altitude, LAND ALT = destination elevation**. The center tank was used
  first (CTR pumps running). CROSSFEED: simvar `FUEL CROSS FEED` = 0, while the VALVE OPEN annunciator was lit — not figured out
  (`btn crossfeed` = `FUEL_VALVE_CROSSFEED` 0 — value not verified).
- **Lights — via switches (profile field `lights`), K-events do not work on the 737.** `fo lights landing|taxi|turnoff|strobe on|off`,
  the window routine (TAXI after takeoff/landing, LDG after landing) and landing lights at FL100 go through input events. Simvars `LIGHT *`
  do not reflect the switches (LDG and TAXI stuck at 1) — **verify with `fo look overhead`** (row of lights at the bottom of the frame). See "Verified 09.12".
- Pedestal view (08.12): throttles, flap lever (scale UP…40), spoilers, both CDUs, AUTO BRAKE — `shot full`. FMC CLB page
  showed CRZ ALT FL350, TGT SPD 250/MCP.
- **AP ✓ 08.12 (in climb, 12 400 ft):** `bug <current heading>` → `fo btn cmda; btn lvlchg; btn hdgsel` — simvars
  `AUTOPILOT MASTER` / `FLIGHT LEVEL CHANGE` / `HEADING LOCK` = 1, target 250 from the MCP. **MCP buttons work with value 1,
  and the standard AP simvars reflect them** (A/T ARM does not). `state` shows modes as on the CJ4: «HDG 235° │ FLC 250 kt».
  Before HDG SEL — bug to the current heading, otherwise the AP will turn to the old bug.
- BARO STD at transition altitude (window routine, K-event) ✓ 08.12. Gear up via `auto` ✓, TAXI off after takeoff ✓.
- Overhead when looking up: ANTI-ICE (WING, ENG 1/2) — top row to the right of LAVATORY; `fo shot 1700 20 460 160`.

## FMC (CDU)

- `fmc read` finds the 737 CDU in the frame ✓ 08.12 (1272 936 224×176 in the default view).
- EDDF 08.12, TAKEOFF REF 1/2: flaps 5, V1 119 / VR 121 / V2 136 (small font — FMC calculation), TO N1 89.2 %,
  CG 23.0 %, TRIM 5.00, GW 122.4 (thousand lb). Into the window `fo v 119 121 136`.

- Input events `FMC_EV_<button>_1` (left), `_2` (right). In the profile `fmc_event` = `FMC_EV_{}_1` and a custom key map:
  words `init` (= `idx`, `perf`), `rte`, `legs`, `dep`/`arr`, `hold`, `prog`, `exec`, `menu`, `n1` (N1 LIMIT), `fix`,
  `prev`/`next`, `clr`, `del`, `vnav` (= `clb`), `atc`, `fmccom`, `l1`..`l6`, `r1`..`r6`; `fmc type` — letters, digits, `.`, `/`, `-`, space.
  INIT, LEGS, typing, CLR verified 09.12 ✓ (`fmc read` switches the camera to the `cdu` view by itself if the CDU is not in frame). The 737 has no DIR button — `fmc direct` does not work (DIR INTC — via LEGS: enter the waypoint
  in 1L, EXEC).
- Preflight order (Boeing): INIT REF → IDENT → POS INIT (REF AIRPORT / GPS POS → SET IRS POS) → RTE (ORIGIN, DEST,
  FLT NO, route → ACTIVATE → EXEC) → DEP/ARR (SID, runway) → LEGS → PERF INIT (ZFW, reserve, CRZ ALT, CI) → N1 LIMIT →
  TAKEOFF REF (flaps, CG → V-speeds, accept each R1..R3). Verify on this 737 against the `fmc read` screen.

## Lessons from the first flight (2026-12-08, EDDF → EDRZ, free flight)

- **A/T ARM ≠ A/T working.** After `btn at` and in ALT HOLD the flap test ran "at the MCP speed", but speed dropped only
  from the drag of the high-lift devices — N1 did not change (67 %). With flaps 40, IAS 110 (stall ~105–110). Thrust appeared
  after `btn speed` / `btn n1` (N1 23 → 84 %). **Before any "A/T holds the speed" — check that N1 responds to a change of
  SPD on the MCP** (or a screenshot of the FMA: «MCP SPD» / «N1» in the left box, not «ARM»). Do not trust the A/T simvars on this 737.
- **The window has no low-speed warning for the 737** (no Vref and clean_min in the profile) — at 110 kt with flaps 40 it stayed silent.
  Fixed 09.12: the window shouts «STALL» from simvar `STALL WARNING` (any type); Vref from the FMC — `fo vref` (then "low speed" works too).
- A background script controlling the aircraft: `pkill` in Git Bash did not kill it — stop it via TaskStop by task id.
  Better not to run such scripts at all: one step at a time, with verification.
- Flaps from chat ✓: 1, 2, 5 (`FLAPS_1..3`), 15, 25, 30 (`FLAPS_SET`), 40 (`FLAPS_DOWN`), UP. `FLAPS_4` does not exist in MSFS —
  since 08.12 index ≥ 4 via `FLAPS_SET` (10 not yet verified after this change). Angles: 1→1°, 2→2°, 5→5°, 15→15°, 25→25°, 30→30°, 40→40°.
- Gear down (`gear down`) ✓, spoilers in flight and on the rollout (`spoilers on/off`) ✓, `vs`, `alt`, `spd` ✓.
- Landing lights in flight 08.12: by simvar it looked like "1 = OFF", but on the 737 the simvar does not reflect the switch — the 09.12 values (below) are correct.
- Gliding without engines: clean wing ~210 kt; spoilers while gliding — only in the last few hundred feet.

## Verified 09.12 on the ground (EDRZ, via `fo look` screenshots)

| What | How | Values |
|---|---|---|
| Landing lights | `LIGHTING_LANDING_LIGHT_FIXED_L/R` (`btn ldg_l/ldg_r`, `lights landing`) | **0 = OFF, 1 = ON** (2 = same as 1) |
| TAXI | `LIGHTING_TAXI_LIGHT_GEAR` (`btn taxi`, `lights taxi`) | **0 = ON, 1 = OFF** (inverted) |
| RUNWAY TURNOFF | `LIGHTING_RUNWAY_TURNOFF_LIGHT_L/R` (`btn turnoff_l/r`, `lights turnoff`) | **0 = ON, 1 = OFF** |
| POSITION | `LIGHTING_POSITION_LIGHT` (`btn steady/strobe`, `lights strobe`) | 0 = STEADY, 1 = OFF, 2 = STROBE & STEADY; `LIGHT STROBE` is correct |
| APU | `ENGINE_APU` (`btn apu` → then `btn apu_on`) | **0 = START, 1 = ON**, 2 = OFF (not verified). Hold START ~5 s, then ON. `APU PCT RPM` is correct: 22 % → 80 % in 50 s |
| Autobrake | `FWD_PDSTL_AUTOBRAKE` (`btn ab_rto/ab_off/ab_1/ab_2/ab_3/ab_max`) | 0 = RTO, 1 = OFF, 2..4 = 1..3, 5 = MAX; simvar `AUTO BRAKE SWITCH CB` is correct |
| Flaps 10 | `flaps 10` → `FLAPS_SET` | ✓ index 4, angle 10° in ~15 s |
| COM1 | `com1 stby …` | ✓, same on the panel |
| NAV1 | `nav1 stby …` | simvar is set, **but the NAV MAX panel shows its own** («VOR 115.00 / ILS 110.70») — check ILS frequencies via `look radio`, not verified |
| FMC | `fmc init`, `fmc legs`, `fmc type EDDF/12.5`, `fmc clr` | ✓ all. CLR clears **one** character; identical buttons in a row faster than 0.35 s were lost (2 of 9) — the window now waits between repeats |

Not verified (needs a flight): VNAV/APP/VOR LOC, CMD B, AP disengage, `wai`, `crossfeed`.

## Verified 09.12 in flight (KSFO → KLAX)

- **MCP altitude: `alt` (K-event) does NOT move the MCP ALTITUDE window** — only the simvar; the AP captures the old MCP
  value (stayed in ALT HOLD at 10 000 with "ALT SEL 29 000" in `state`). Works: `fo btn FCC_ALTITUDE_SEL 29000` ✓ (seen on
  `look mcp`). Changing the altitude during capture — press LVL CHG again.
  **Since 09.12 evening `fo alt 29000` / `alt FL290` does this itself** (profile `alt_event`) — ✓ `alt 12000` in Free Flight, MCP 12000 on a snapshot.
- `spd` ✓ moves the MCP IAS window; `btn changeover` + `mach 0.78` ✓ → MCP «.780».
- TO/GA: `btn toga 1` on the roll at 80 kt ✓ (N1 → 96 %). CMD A + LVL CHG + LNAV at 1 000 ft after takeoff ✓.
- `btn lnav` does not engage across a ROUTE DISCONTINUITY (LNAV dropped to ROLL at level-off before BURGL). DIRECT-TO:
  LEGS → `fmc l2` (copy the waypoint) → `fmc l1` → `fmc exec` ✓, then `btn lnav`.
- `btn belts 0/2` (OFF/ON) ✓ by simvar; since 09.12 evening also `fo belts on|off` (profile `seatbelts`) ✓. `fo ice eng on|off` —
  through the profile `ice` (inverted `ANTI_ICE_ENG_1/2`) ✓ by simvar. `fo xpdr stby|alt` ✓ (simvar `TRANSPONDER STATE:1`). Autobrake `ab_rto` ✓; `ab_2`/`ab_off` sent, not checked.
- **CMD A on approach (10:56, hand-flown, flaps 15, gear down) disengaged after 6 s** — cause unknown (yoke deflected?
  the captain was flying). Always check `AUTOPILOT MASTER` 5–10 s after engaging.
- With AP off and A/T in SPEED on approach, A/T adds thrust (lever ~72 % at 3 nm) — underwing engines pitch the nose up,
  plus flaps 30: the captain had to push. Tell him to trim; or A/T off for a hand-flown final.
- MCP crop on the `mcp`/`home` view (2560×1440): IAS/HDG/ALT/CMD row — `look mcp 860 430 1100 100`.
- Overhead pressurisation: FLT ALT/LAND ALT stayed 10 000 / 0 from the mission — set on the ground (event `PNEUMATICS_FLT_ALT`,
  not verified).
- KLAX RW07L approach in the FMC: VECTORS → FEKIL 2 600A → TURKA 1 800A → RW07L 170 (GP 3.00°, course 071). ILS frequency
  not found — set it before the descent.

**Camera — `fo look <view>`** (field `views`, cockpit quick views, type 2): `home`/`mcp` 2:3 (forward, MCP, all displays),
`pfd` 2:0 (PFD/ND, FMA), `cdu` 2:1 (left CDU close-up + AUTO BRAKE), `fo` 2:2 (right pilot's side), `pedestal` 2:4,
`radio` 2:5 (aft pedestal: COM/NAV, transponder, fire handles), `overhead` 2:6 (whole overhead, lights at the bottom), `aft` 2:7 (IRS).
A half-size frame is enough to read the CDU and switches. Crops (2560×1440): CDU screen `look cdu 880 260 580 480`, scratchpad
`look cdu 880 560 580 180`, autobrake `look cdu 1780 360 260 260`, lights `look overhead 740 1230 260 130` (LANDING),
`… 940 1230 200 130` (TURNOFF/TAXI), `… 1060 1240 160 160` (APU). Type 1 (instrument views) is **unstable** — the same number gave
sometimes the overhead, sometimes the forward view; do not use. Type 0 (pilot's free view) cannot be set: if the captain's camera was in it, `look`
will return to `home`. Zoom (`COCKPIT CAMERA ZOOM`) and `VIEW_RESET` do not affect the view.

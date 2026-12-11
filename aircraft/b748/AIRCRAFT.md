# Boeing 747-8 Intercontinental (MSFS 2024, Working Title) — what the first officer knows about the type

Window profile: `aircraft/b748/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
How we learned it — `aircraft/NEW_TYPE.md`. Started: 2026-12-11, Sochi (URSS), on the runway, engines running, parking brake set.
**Everything without a ✓ mark is not verified in the sim.** First flight 2026-12-11 (URSS–URSS, about 15 min): AP, HDG SEL, FLCH, altitude
capture ✓. **A/T has never been tried with the switch in ARM**; LNAV, VNAV, V/S, LOC/APP and TOGA were not tried.

## Data sheet

- ✓ In the sim: TITLE "747-8i", ATC MODEL `ATCCOM.AC_MODEL_B748.0.text` (→ `match`: `747-8`, `b748`).
  Design speeds from the sim: VS0 130, VS1 205, VR 140, VC 493 (order of magnitude only).
- ✓ 4 × turbofan (GEnx-2B67), idle N1 21 %, ~1 730 pph shown for engines 1+2 at idle. The window reads only engines 1 and 2:
  **its fuel flow and N1 are half of the aircraft** (endurance would be twice too long).
- ✓ Max gross weight in the sim 978 000 lb, fuel capacity 62 868 gal.
- ✓ Flaps: UP / 1 / 5 / 10 / 20 / 25 / 30 (index 0–6), trailing edge 0 / 0 / 5 / 10 / 20 / 25 / 30°, position 1 = leading edge only.
  Retracted in stages by speed — `auto_flaps` false.
- ✓ Limits — **placard above the gear lever**: FLAP LIMIT 1 — 285, 5 — 265, 10 — 245, 20 — 235, 25 — 210, 30 — 180 kt;
  gear RETRACT / EXTEND / EXTENDED 270K / .82M.
- From memory, not in the profile: Vmo/Mmo 365 kt / M0.90.
- Takeoff flaps 10 ✓ (FMC) or 20 (from memory; both are in `takeoff_flaps`). Landing 25 or 30 ✓ (APPROACH REF).
- `fuel_low` is 0 for now (no warning) — ask the captain.

## Speeds seen in the FMC (✓ 2026-12-11)

- TAKEOFF REF: GW 726.3 (thousand lb), flaps 10, CG 26 %, trim 3.1 → V1 138 / VR 151 / V2 170. Into the window: `fo v 138 151 170`.
  Page 2/2: EO ACCEL HT, ACCEL HT, THR REDUCTION 1 500 ft.
- APPROACH REF: GW 726.3 → Vref 25° 160, 30° 157; wind correction +05.

## Camera (`views`, `fo look`)

| View | Type:index | What is visible |
|---|---|---|
| `home` / `mcp` | 2:2 | forward from the centre: runway, whole MCP, all upper displays |
| `pfd` | 2:0 | left PFD (FMA) and ND, EFIS panel, EICAS |
| `panel` | 2:1 | EICAS, placards, gear lever, autobrake, lower EICAS, both CDUs |
| `cdu` / `cdu_r` | 2:3 | both CDUs close-up, autobrake |
| `radio` | 2:5 | COM panels, centre CDU, transponder, seat belts |
| `overhead` | 2:6 | electrics … lights (bottom row) |
| `aft` | 2:7 | IRS, APU, fire handles, yaw dampers |
| `pedestal` | 2:8 | throttles and flap lever from the front, upside down |

2:4 — wide view of the cockpit; there is no 2:9. 1:1 = the left seat (the captain's default), but it did not always set (2:1 → 1:1
failed, 2:2 → 1:1 worked) — hence `home` is 2:2.

Crops (full frame 2560×1440): MCP `look mcp 580 590 1260 230`, left CDU screen `look cdu 300 420 520 420`, its scratchpad
`look cdu 300 740 520 110`, placards `look panel 1690 270 320 560`, autobrake `look panel 1690 780 320 200`, lights
`look overhead 880 1150 1480 160`, anti-ice `look overhead 900 920 820 230`, seat belts `look radio 760 840 360 200`, COM/XPDR
`look radio 760 240 1100 560`.

## Cockpit, events and simvars

`aircraft/b748/input_events.txt` — list of input events (`fo_input.py ""`, 2026-12-11), 770 total.

### Verified 2026-12-11 on the ground (from `fo look` screenshots)

| What | How | Values | Simvar follows? |
|---|---|---|---|
| **MCP altitude** | `alt 12000` (profile `alt_slot` 3) | writes `AUTOPILOT ALTITUDE LOCK VAR:3` | the window is **slot 3**; the K-event moves slot 1, the MCP does not change |
| MCP altitude knob | `AUTOPILOT_ALTITUDE` ±n | relative steps, not feet (1 = 100 ft; larger n is cut) | slot 3 |
| MCP IAS / HDG | `spd`, `bug` | — | yes, the panel shows the same |
| A/T ARM | `btn at_toggle` (`AUTOPILOT_AUTOTHROTTLE_ARM`) | **a toggle: every send flips it, whatever the value** (1,1,1,0,0,0,1 each flipped it) | **no**, and no L: var found — `look mcp` after every press |
| Landing (all 4), strobe, nav, beacon, logo | `lights …` (K-events) | — | yes |
| TAXI | `lights taxi` → `LIGHTING_TAXI_3` | 1 = ON | the plain K-event moves TAXI **and** both turnoffs |
| RWY TURNOFF L/R | `lights turnoff` → `LIGHTING_TAXI_1/2` | 1 = ON | `LIGHT TAXI:1/2` |
| Engine anti-ice (4) | `ice eng on/off` → `DEICE_SWITCH_ENGINE_1..4` | 0 = OFF, 1 = AUTO, 2 = ON | `ENG ANTI ICE:n` = 1 only in ON |
| Wing anti-ice | `ice wing on/off` → `DEICE_SWITCH_WING` | 0 = OFF, 1 = AUTO, 2 = ON | switch moves, simvar stays 0 on the ground (`?`) |
| Seat belts | `belts on/off` → `AIRLINER_KNOB_SEATBELTS` | 0 = OFF, 1 = AUTO, 2 = ON | 1 in AUTO (on the ground) and ON |
| Autobrake | `btn ab_rto … ab_max` (`HANDLING_AUTOBRAKE_1`) | 0 RTO, 1 OFF, 2 DISARM, 3–6 = 1–4, 7 MAX AUTO | `AUTO BRAKE SWITCH CB`: 0, 1, 1, 2 … 6 |
| Flaps | `flaps 1 … 30`, `up` | index 0–6 | `FLAPS HANDLE INDEX` |
| Spoilers | `spoilers arm/disarm/on/off` | — | yes |
| COM1 STBY, XPDR STBY/ALT, BARO, CRS | standard commands | COM panels show the same | yes |
| NAV1 STBY | `nav1 stby` | simvar set; the NAV RAD page was not compared | ? |

- **The normal position of anti-ice and seat belts is AUTO.** `ice … off` sets OFF, so afterwards return to AUTO:
  `btn eai1_auto` … `eai4_auto`, `btn wai_auto`, `btn belts_auto`.

### Verified in flight 2026-12-11 (GW ~724 000 lb)

| What | How | Result |
|---|---|---|
| ✓ AP CMD L | `btn cmd` (`AUTOPILOT_AUTOPILOT_ENGAGE_1`) | engaged at 500 ft RA, PFD shows CMD, `AUTOPILOT MASTER` follows |
| ✓ HDG SEL | `hdg 240` | FMA HDG SEL, bank up to 26° |
| ✓ FLCH | `btn flch` (`AUTOPILOT_FLC_BUTTON`) | FMA FLCH SPD, holds the MCP speed with pitch, the captain's thrust stays as set |
| ✓ Altitude capture | MCP slot 3 | captured 10 000 (`AUTOPILOT ALTITUDE LOCK` = 1 from ~9 400 at +3 200 ft/min), peak 10 033 |
| ✓ Flaps 10 → 5 → 1 → UP | 200 / 220 / 238 kt | matches the green marks on the PFD tape: V2 ~170, 10 ~184, 5 ~197, UP ~238 |
| ✓ Wing anti-ice | `ice wing on` | simvar follows in the air |
| ✗ THR, SPD buttons | `AUTOPILOT_THR_BUTTON`, `AUTOPILOT_SPD_BUTTON` | N1 did not move. **Not a valid test**: the A/T switch was OFF on the snapshot at 10 000 |

- **Levelling off with climb thrust and no A/T: 240 → 399 kt in about a minute** (N1 95 % → 100 %). Before the capture the thrust must come
  back by hand; never say «don't touch the throttles» until N1 has been seen to follow the A/T.
- Moving the yoke with the AP on disconnects it.
- N1 25 % (idle) with flaps 10 and gear: sink rates of 4 000–12 000 ft/min appeared quickly when the nose was lowered.

Not verified: CMD C/R, LNAV, VNAV, V/S, HDG HOLD, LOC, APP, THR/SPD with the switch in ARM (does N1 move?), `ENGINE_TOGA_1`.
Do not touch, names only: `ELECTRICAL_*`, `ENGINE_STARTER_IGNITION_*`, `FUEL_*`, `AIRLINER_HYDRAULIC_*`, `PROCEDURE_AUTOSTART`.

## FMC (CDU)

- `fmc_event` `FMC_B747_1_{}` (left; `_2_` right, `_3_` centre). Words: init (= idx, perf), rte, legs, dep/arr, hold, prog, exec, menu,
  fix, navrad, vnav (= clb), atc, fmccomm, prev/next, l1…r6. No DIR button — direct-to via LEGS.
- ✓ INIT, MENU, NEXT, L5, L6 and typing (`fmc type AB12`).
- **✗ CLR and DEL do nothing** (`fmc clr`, raw 1, raw 1 → 2 s → 0): the scratchpad keeps the text. Same as on the CJ4 (also Working
  Title). Type only what is needed; a typo is cleared by the captain's mouse click on CLR.
- **✗ `fmc read` takes the ND for the CDU** when the camera is on the forward view. Read with `look cdu 300 420 520 420`.

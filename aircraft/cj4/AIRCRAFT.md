# Cessna Citation CJ4 (MSFS 2024, WT CJ4) — what the first officer knows about the type

Copilot window profile: `aircraft/cj4/profile.json` (limits, flaps 0/15/35, throttle hints, FMC `FMC_CJ4_1_*`).
This file: how to fly it and which buttons work. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
Mastered: 6 flights 06–08.12.2026 (lessons — in `FIRST_OFFICER.md`, "Crew lessons").

## Flying knowledge

- Flaps 0/15/35. VLE/VLO 200 kt, VFE 15° — 200 kt, VFE 35° — 161 kt. Below FL100 — 250 kt.
- **No autothrottle.** In FLC the AP holds speed with pitch at constant thrust; in ALT HOLD and VS speed is throttle only.
  Detents: TO (~95% N1) — takeoff roll and the first few hundred feet; CLB — climb; CRU — maximum cruise (at low altitude
  that is a lot — throttle below CRU by N1).
- Numbers from flights (clean wing):
  - 5 000 ft, 240 kt — N1 ≈ 66–68% (74% → accelerates to 258; 61% → drops to 225);
  - FL320, M0.64–0.66 — N1 ≈ 80–82%, fuel flow ≈ 1 300 pph; M0.72 ≈ 86–89%, ≈ 1 500 pph;
  - climb 5 000 → FL320 in CLB ≈ 9 min, fuel flow in climb 2 000–2 900 pph.
- Takeoff ULLP RW21, weight ~15 100 lb, +2 °C: flaps 15, V1/VR 103, V2 116, VT 140 (FMC calculation).
- Vref (flaps 35) — order of magnitude: ~98 kt at ~11 300 lb (estimate, not from FMC — confirm on APPROACH REF).
- ILS: `NAV GSI:1` > 0 — aircraft is ABOVE the glideslope. Near the glideslope from above at low speed the AP in GS pulled the nose up — do not trust it.
- Pitot heat: CAS «PITOT/STATIC COLD» — PITOT/STATIC HEAT buttons on the ICE PROTECTION panel.

## CJ4 by phase (supplement to "Flight by phase")

- **Preparation (FMC).** POS INIT if «INITIALIZE POSITION» → SET POS TO GNSS. FPLN all pages. PERF INIT: cruise level,
  weight, passengers, fuel. TAKEOFF REF: wind, OAT, QNH (inHg) → flaps and V-speeds → SEND; the same into the window (`fo v`).
  Icing on takeoff — A/I ON on TAKEOFF REF 2/3 (recalculates V-speeds). Buttons — "FMC" section below.
- **Climb.** Throttle in CLB (~95 % N1). At FL100 — `spd 250`. At M0.64 — `mach 0.64` (the AP often switches by itself at ~M0.62).
  Engine anti-ice: TAT ≤ +10 °C and visible moisture; at SAT < −40 °C without moisture it may be switched off.
- **Level-off and cruise.** No autothrottle: at level-off throttle back/to CRU, then set N1 for the Mach (FL320 M0.64 — N1 80–82 %).
- **NAV after liftoff.** If the track line diverges from the runway heading, LNAV will only be armed — a HDG intercept is needed.
- **Approach.** Vref — APPROACH REF in the FMC (`vref` into the window). VFE 35 = 161 kt — flaps 35 no earlier.

## Cockpit, events and simvars on the CJ4

- CJ4 2024 electrics: `ELECTRICAL MASTER BATTERY` = 1 even cold, `ELECTRICAL MAIN BUS VOLTAGE` = 0 — power state cannot be
  determined from them. `GENERAL ENG COMBUSTION:n`, `TURB ENG N2:n` — engines.
- Verified 2026-12-06: HEADING_BUG_SET, AP_ALT_VAR_SET_ENGLISH, COM2 STBY, FLC + speed (in flight),
  `AP_MANAGED_SPEED_IN_MACH_ON/OFF`, `ANTI_ICE_SET_ENGn`, `TOGGLE_STRUCTURAL_DEICE`, `WINDSHIELD_DEICE_SET`.
  `PITOT_HEAT_*` did not toggle on 06.12, but **on 07.12 (EDRZ, engines running) `event PITOT_HEAT_ON` turned both on**
  (`PITOT HEAT SWITCH:1/2` = 1). Input events `DEICE_PITOT_1/2` = 1 — no effect.
- Confirmed in flight 2026-12-07: HDG, NAV (arming while in HDG), VS, ALT SEL, FLC, `spd`, `mach`, BARO, LDG/TAXI, `ice eng`, FD.
- Found on the CJ4 (07.12): `ELECTRICAL_SWITCH_BATTERY_MASTER`, `ELECTRICAL_BATTERY_DISCONNECT`, `ELECTRICAL_SWITCH_AVIONICS_BUS`,
  `ELECTRICAL_ALTERNATOR_1/2`, `ENGINE_STARTER_1/2`, `ENGINE_IGNITION_1/2`, `FUEL_RUNSTOP_1/2`, `FUEL_PUMP_1/2`,
  `PROCEDURE_AUTOSTART`, `DEICE_PITOT_1/2`, `DEICE_ENGINE_1/2`, `DEICE_AIRFRAME_1/2`, `CJ4_AVIONICS_DEICE_PUSH_TAIL_1/2`.
- TOGA (for strict mode): `fo_input.py press ENGINE_TOGA_PUSH 1` — **not verified**. Verify on the ground/in flight:
  on the PFD the FD should go to TO/GA; by simvar — `AUTOPILOT TAKEOFF POWER ACTIVE` or the FD mode. It does not give TOGA thrust —
  the captain moves the throttles. If it does not work — look for `event AUTO_THROTTLE_TO_GA` / other input events with GA/TOGA.
- Panel lighting ✓ 09.12 (LIMF, night, captain confirmed): `event PANEL_LIGHTS_ON` alone turns it on (simvar
  `LIGHT PANEL` = 1). Input events `LIGHTING_PANEL_1` 1 and `LIGHTING_POTENTIOMETER_15..18` 100 were sent after — not needed,
  and soon after the panel went dim: `LIGHT POTENTIOMETER:3` = 5 % (probably `LIGHTING_PANEL_1` 1 = the panel dimmer at
  its low end). Fix ✓: `event LIGHT_POTENTIOMETER_3_SET 100` — bright again. So: `PANEL_LIGHTS_ON` + pot 3 = 100.
  The sim flashlight is not a K-event (`FLASHLIGHT` — NAME_UNRECOGNIZED): the captain's key.
- **Engine start ✓ 2026-12-12 (USPP, cold & dark, captain asked):** `fo_input.py press PROCEDURE_AUTOSTART 1` —
  both engines at N2 52 % within ~5 s, battery/avionics on. **After it re-check anti-ice and BARO:** the procedure
  finished after my settings and left engine anti-ice OFF and BARO 1013 (I had set them ✓ right after the start;
  noticed only on the takeoff roll by the window's icing warning).
- Did not work (simvar unchanged): `ELECTRICAL_SWITCH_BATTERY_MASTER` 0/1/2, `ELECTRICAL_BATTERY_DISCONNECT` 0/1,
  `DEICE_PITOT_1/2` = 1 (later pitot heat turned out to be ON — unclear whether from this or from the captain). The rest not verified.


## FMC: screen and pages

- Screen: `fmc read` (finds the FMC in the frame by itself). If not found — `shot full`, locate the FMC by eye and capture by region.
- No home-made screen capture scripts (CopyFromScreen etc.) — they capture whatever is on top, including the captain's personal windows.
- Verified paths (07.12):
  - POS INIT: `fmc idx` → `fmc l3` → `fmc r4` (SET POS TO GNSS) → «COMPLETE».
  - FPLN: `fmc fpln`, `fmc next` through pages; from FPLN `fmc r6` → PERF INIT.
  - PERF INIT: `fmc r5` → TAKEOFF REF 1/3: `fmc type 260/10` + `r1` (wind), `type 2` + `r2` (OAT), `type 30.12` + `r3` (QNH, inHg).
  - TAKEOFF REF 2/3 (`fmc next`): A/I OFF/ON = `fmc l1` (recalculates V-speeds), flaps and V1/VR/V2/VT; `fmc r6` = SEND.
  - DIR TO a waypoint from the plan (07.12, in flight): `fmc dir` → waypoint list on the left (L2 = (VECT), L3 = next…) →
    `fmc lN` → MOD LEGS → `fmc exec`, then `nav`. Verified on GOXLI.
- **07.12 (EYPP) `fmc clr` stopped clearing**: after «INVALID ENTRY» the scratchpad accumulated every typed character
  (`270272/8330.392270/8322`), 40 CLR presses — no change. Wind/OAT entry in TAKEOFF REF failed, QNH went through.
  Cause not found (sim was closed before checking). Suspicion: the input event fires only on a **change** of value, while
  `fo_input.set` always sends 1 — a repeated press of the same button (CLR, R6, L3) is lost; letters were still typed.
  **Ground test:** `fmc type AB` → `fmc read` → `fmc clr` → `fmc read` → `fmc clr` → `fmc read`. If the second CLR
  did not clear — try `fo_input.py press FMC_CJ4_1_BUTTON_CLR 0`, then 1 (and see whether 0 clears by itself).
  Until resolved: after `fmc type` and an LSK — `fmc read`; if there is garbage in the scratchpad, do not type further.
- **07.12 (LIMC) CLR again cleared nothing**: neither `fmc clr` nor `fo_input.py press FMC_CJ4_1_BUTTON_CLR` 0 → 1.
  The «KEY NOT ACTIVE» message is cleared by **the first typed character**. Once "4" came out as "44" (probably a press lost
  earlier). Workaround: enter the garbage into a field you will overwrite later (44 into OAT → then 4 into OAT). After every
  `fmc type` — `fmc read`. A/I L1, SEND R6, CRZ ALT (type 330 → R1 → EXEC) — worked.
- FMC presses are sometimes applied with a delay (R6 "fired" on the next page) — after every page change `fmc read`.
- The captain moves the camera: FMC coordinates change from shot to shot (07.12: 1100 590 400 280, then 1240 680 400 300,
  1672 1224 208 168) — that is why `fmc read` searches for the screen every time.
- 08.12 (DABB, after the skip) the FMC was out of frame, and `fmc read` took the lower half of the PFD (map) for the FMC. Fixed:
  a candidate is rejected if there is a coloured attitude indicator above it (saturation of the strip above it > 0.3; above PFD/MFD ~0.6,
  above the FMC — grey bezel, 0), and the minimum screen width is 6 % of the frame. Now in this situation — an honest "not found" →
  `shot full`. If the screenshot shows a display instead of the FMC — do not trust it, look at `shot full`.
- `fmc dep` on the CJ4 after an approach is loaded shows **ACT <ICAO> ARRIVAL** (STAR, APPROACHES, TRANS). A loaded
  ILS sets the frequency in NAV1 by itself (DABB 08.12: ILS 18 = 109.70, CRS 184 — I found out via `get "NAV ACTIVE FREQUENCY:1" mhz`).
  `nav vor` (TOGGLE_GPS_DRIVES_NAV1) on the CJ4 does not switch the source; `apr` with LOC/GS captured was tracking anyway.
## Camera views seen 2026-12-11 (`fo look`, not in `views` yet)

2:0 — whole panel, forward; 2:1 — PFD/MFD + both FMCs + ice panel; 2:2 — both FMCs close up, exterior light buttons, engine RUN/STOP.
FMC screen crop: `look 2:2 960 140 440 310`. The captain's own view 1:1 cannot be restored: the camera stays at the last view.
DEP/ARR for the destination: `fmc dep` → `fmc l6` (index) → `fmc r2`.
- Visual approach to the destination runway ✓ 12.12 (USPB): on ARRIVAL `fmc r1` (RWxx) → MOD with «VIS RWY EXT 5.0 NM» →
  `fmc exec`. LEGS gets RXxx (5 nm, 3°, ~1 600 ft above the threshold) + RWxx after a DISCONTINUITY: close it —
  `fmc l2` (RXxx to the scratchpad) → `fmc l1` (the box) → `fmc exec`. Negative OAT in TAKEOFF REF: `fmc type -11` ✓.

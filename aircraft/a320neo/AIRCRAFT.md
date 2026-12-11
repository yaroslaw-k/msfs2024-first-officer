# Airbus A320neo V2 (MSFS 2024) - what the first officer knows about the type

Window profile: `aircraft/a320neo/profile.json`. General crew rules - `FIRST_OFFICER.md`, general tools - `TOOLS.md`.
How we learn it - `aircraft/NEW_TYPE.md`. Started: 2026-12-11, KDFW runway 18L, engines running, parking brake set.
**Everything without a ✓ mark is not verified in the sim.**

## Data sheet

- ✓ TITLE "A320neo V2", ATC MODEL `ATCCOM.AC_MODEL_A20N.0.text`. 2 jets (EFB: LEAP-1A). Design speeds VS0 121, VS1 179, VR 145,
  VC 455 (order of magnitude only). Cockpit weights and fuel are in **kg** (9 520 kg = 20 990 lb), `state` is in lb.
- ✓ Flaps UP / 1 / 2 / 3 / FULL = index 0..4; trailing edge at 1 / 2 / 3 / FULL: 10 / 15 / 20 / 40 deg (on the ground, 1 = 1+F).
- ✓ Limits from the placard (`look fcu_l 1430 1100 190 190`): VLE 280 / M.67; VLO extension 250, **retraction 220**;
  VFE 1 - 230, 1+F - 215, 2 - 200, 3 - 185, FULL - 177.
  In the profile: `vle` 250 (the extension limit, the window extends the gear by it), `vfe` for 1 = 215 (the stricter of 1 / 1+F).
  The window does not know the 220 kt retraction limit - watch it myself.
- Not known: Vmo/Mmo (no placard found), low fuel, clean speed, V-speeds (MCDU PERF), takeoff flaps list. V-speeds - from the captain, `fo v`.

## Camera

`views` in the profile. Useful crops (full frame 2560x1440): FCU windows `look fcu_l 1740 640 820 120`; lights and anti-ice
`look overhead 860 1170 900 260`; ECAM memo / T.O checklist `look home 2090 1000 330 120`; left MCDU `look cdu`.
The FCU windows look unlit from `mcp` (viewing angle) - use `fcu_l` / `fcu_r`. 2:8, 2:9 are the cockpit floor, 2:14 the breakers.
The captain's own view was 1:1 and cannot be restored by the window (it returns to `home`). Once `look pedestal` showed the
overhead instead - check what is in the picture.

## Verified 2026-12-11 on the ground

| What | How | Result |
|---|---|---|
| HDG / ALT / SPD windows | `bug`, `alt`, `spd` | ✓ only with `fcu_steps` (below); windows checked on the snapshot (HDG 177, SPD 100) |
| BARO, COM1 standby | `baro qnh`, `com1 stby` | ✓ simvar and panel |
| NAV1 standby | `nav1 stby` | ✗ ignored (the Airbus tunes ILS from the MCDU / RMP) |
| Landing lights | `AIRLINER_LT_LDG_L/R` | 0 = ON, 1 = OFF, 2 = RETRACT |
| NOSE | `AIRLINER_LT_TAXI` | 0 = T.O, 1 = TAXI, 2 = OFF (`btn nose_to` = T.O) |
| STROBE | `AIRLINER_LT_STROBE` | 0 = ON, 1 = AUTO, 2 = OFF |
| NAV & LOGO | `AIRLINER_LT_NAVLOGO` | 0 = 2, 1 = 1, 2 = OFF |
| SEAT BELTS | `AIRLINER_LT_SIGN_SEATBELTS` | 0 = ON, 1 = AUTO (`btn belts_auto`), 2 = OFF |
| BEACON, RWY TURN OFF | `INSTRUMENT_LT_BEACON_IE_ID`, `INSTRUMENT_LT_RWYTURN_IE_ID` | **the other way round: 1 = ON, 0 = OFF** |
| Engine anti-ice | `ice eng on/off` (K-event) | ✓ ENG 1/2 "ON" lights up on the panel |
| Wing anti-ice | `ice wing`, `AIRLINER_ICE_WING 1` | ✗ no reaction on the ground; try in flight |
| Flaps | `flaps 1/2/3/full/up` | ✓ all positions |
| Speedbrake | `spoilers on/off` | ✓ |
| Ground spoilers ARM | `event SPOILERS_ARM_TOGGLE` | ✓ by the ECAM memo. **`SPOILERS ARMED` is stuck at 1**, `spoilers arm` answers "already on" and does nothing |

- K-events of the lights change only the simvar, the levers do not move - hence `lights` in the profile.
- `spoilers disarm` / `on` / `off` left the spoilers disarmed: afterwards check the ECAM memo ("SPLRS ARM" / "GND SPLRS ARMED").

## FCU: only knob clicks work

`HEADING_BUG_SET`, `AP_ALT_VAR_SET_ENGLISH`, `AP_SPD_VAR_SET` are ignored. `*_INC` / `*_DEC` and `INSTRUMENT_FCU_*_KNOB` +1/-1 give
one click; fast clicks accelerate (5 in a burst = 9 deg). Profile `fcu_steps`: the window clicks and reads back, slowly near the
target: up to ~10 s for 17 deg or 30 kt - **give headings and speeds early**.
ALT moves in 1 000 ft: the 100/1000 selector (`AIRLINER_FCU_ALT_UNITS`) does not react to values 0, 1, 2, -1, 100, 1000. Hundreds - the captain
turns the selector to 100, then `alt 5500` should work (not verified).

## Not verified - needs a flight or the captain's consent

- AP1/AP2, A/THR, LOC, APPR (`btn ap1|ap2|athr|loc|appr` - names only), managed / selected (`INSTRUMENT_FCU_{SPD,HDG,ALT,VS}_PUSH` /
  `_PULL`), whether `state` reads the modes, whether A/THR holds the speed (until seen - assume the captain handles thrust).
- MCDU: there are no MCDU keys among the 588 input events (`input_events.txt`), so `fmc` is off and the plan is entered by the captain.
- Autobrake (`AIRLINER_AUTO_BRK_LO/MED/MAX`, was MAX), APU, mach, vertical speed.
- Do not touch: `AIRLINER_ELEC_*`, `AIRLINER_ENG_*`, `AIRLINER_FUEL_*`, `AIRLINER_FIRE_*`, `AIRLINER_ADIRS_*`, `AIRLINER_HYD_*`.

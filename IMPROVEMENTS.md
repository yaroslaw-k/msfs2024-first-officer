# First officer (fo) improvement plan

## Done 2026-12-06

1. ✅ `alt FL300` — parsing fixed (`alt FL300`, `alt fl 300`).
2. ✅ Mach/IAS: `mach X` sets the number and switches the AP to Mach (`AP_MANAGED_SPEED_IN_MACH_ON`), `spd X` — back to IAS,
   `flc M0.72` / `flc 250` — engage FLC and set the target. In `state` and the window: `FLC M0.72`, `SPD M0.72`.
   `L:XMLVAR_AirSpeedIsInMach` does not exist on the CJ4 (UNRECOGNIZED_ID) — not needed.
3. ✅ Anti-ice: `ice eng|wing|ws|all on|off` (verified on the ground). Line «Обогрев: …, TAT, облака/осадки, лёд» ("anti-ice: …, TAT, clouds/precipitation, ice") in `state`.
4. ✅ Advisor in the window (`Advisor` in `fo_daemon.py`, `[warn]` warnings in `fo_log.txt`):
   IAS↔Mach changeover in FLC, icing conditions with engine anti-ice off, ice on the airframe,
   reposition/skip with a summary (AP, ALT SEL, fuel and "before", BARO), ALT SEL 0 with AP on, fuel < 600 lb,
   fighting the AP (warning after 1 s, AP OFF after 2.5 s, `ap_guard`), trim after AP disconnect.
5. ✅ Project moved to a separate folder, git, offline tests `tests/test_advisor.py`.

## Done after flight UBQB→ULOO (2026-12-06, score 40%: VFE ×2, 250 kt below FL100, missed ATC ×2)

6. ✅ Loading/skip: callouts do not fire on an IAS/altitude jump (>25 kt or >1500 ft within 0.1 s) — previously
   "80 / V1 / ROTATE" sounded on the ramp. A reposition is reported ONCE, after 3 s without jumps (previously — 6 lines
   and a false «МАЛО ТОПЛИВА 285 lb» ("low fuel") during loading).
7. ✅ Speed: warning 5 kt before VFE/VLE while accelerating (previously — only after +5); below FL100 — from 240 kt;
   «МАЛАЯ СКОРОСТЬ» ("low speed") with flaps/gear out below Vref−10 (`vref 110`), clean wing below 140. Automatic flap retraction
   on takeoff — also when approaching VFE−12 (on takeoff they retracted at 198 kt).
8. ✅ Throttles: «Набор в FLC, а N1 < 80% — РУД в CLB» ("climbing in FLC but N1 < 80% — throttles to CLB"), «Выравнивание — РУД в CRU» ("level-off — throttles to CRU").
9. ✅ ATC: COM1 / transponder code change → «доложись / подтверди УВД (меню ATC)» ("report / confirm with ATC (ATC menu)").
10. ✅ NAV: the label «NAV (VOR/LOC)» was false — the CJ4 flies the FMS when `GPS DRIVES NAV1` = 0. Now «NAV»
    or «NAV (FMS)». `nav fms|vor`: TOGGLE_GPS_DRIVES_NAV1 works on the ground, in flight (in NAV mode) it did not
    switch — then an honest ✗ with a hint about the NAV SRC button.

## Done 2026-12-07 (offline, tests `tests/test_advisor.py` — 29 of them)

11. ✅ "Frozen" data detector: > 4 s of bit-for-bit identical data while moving (airborne / IAS > 30 / GS > 3) →
    warnings paused. If the aircraft is then in the same place (pause) — monitoring simply continues; if
    it moved > 5 nm / 3000 ft — reset and ПЕРЕНОС (reposition) with a «было» ("before") summary.
12. ✅ «ЧЕК после переноса» ("post-reposition check"): FD off, ALT SEL 0, BARO ≠ QNH (on the ground/below TA) or not STD (above TL+1000),
    on the ground — V-speeds in the FMC and `fo v`.
13. ✅ «Скорость падает» ("speed decreasing"): clean wing, IAS < 180, trend < −1.5 kt/s over 3 s, VS > +300, RA > 400.
14. ✅ NAV armed/active: with AP HDG + NAV1 LOCK the window writes «HDG 250° → NAV взвед.» ("NAV armed"); with NAV without HDG and
    XTK > 1 nm — «NAV XTK 2.4nm?» and a warning if not converging for 20–30 s. XTK/DTK in `state`.
15. ✅ Phase routine in code (`routine`, ON by default): BARO STD passing TA in climb, QNH passing TL in descent,
    YD + STROBE/NAV after takeoff (RA > 400), LDG off / TAXI on after landing (GS < 30). Each action via
    regular commands with verification, logged as `Сам › …` ("self ›"). The "transition altitude, set standard" voice is silent then.
16. ✅ Cruise: ALT HOLD + Mach, > 60 s after level-off, Mach differs from target by > 0.01 and is not moving toward it → «N1 ±1%».
17. ✅ Fuel flow: `ENG FUEL FLOW PPH:1/2` in "Pounds per hour", with a garbage filter; in `state` «1 435 pph,
    хватит на 2:51» ("enough for 2:51").
18. ✅ `shot fmc|full|X Y W H` (`fo_shot.py`): finds the MSFS window by process, captures only if the sim is foreground
    (checked before and after the capture), only its client area. Minimized / not in front — refusal.
19. ✅ The "change to Mach" advice is already silent if `ap_in_mach` = 1 (the CJ4 switches itself at ~M0.62) — nothing to change.

## Verify in the sim (cannot be done offline)

- New variables: `GPS WP CROSS TRK` (nm), `GPS WP DESIRED TRACK`, `ENG FUEL FLOW PPH:1/2` — that they are real
  (if the sim does not know them, they end up in «Недоступные переменные» ("unavailable variables") in `state`). Fuel flow ~700 pph/engine in cruise.
- Routine: what the window actually switched after takeoff/landing/TA/TL (✓ in the log), and no extra triggers.
- `HDG → NAV взвед.`: on the CJ4 with LNAV armed and HDG active, is `AUTOPILOT HEADING LOCK` = 1? (the label relies on it).
- Freeze detector: pause (ESC) in flight — after unpausing «снова идут» ("data flowing again"), no ПЕРЕНОС.
- `shot fmc`: does the region hit the FMC in your cockpit view; if not — tune `REGIONS["fmc"]` in `fo_shot.py`.
- `fmc clr` and `fmc type 1` → «11» — needs the sim and an FMC screenshot after each press.
- SEND of V-speeds (TAKEOFF REF 2/3, R5) and `fmc direct` with a flight plan.

## Verify in the next flight

- No false «МАЛАЯ СКОРОСТЬ» (clean_min 140) and «лимит 250» ("250 limit") during taxi/takeoff roll (condition RA > 100).
- `nav fms|vor` in flight: does it switch if NAV is not active.

## Verify in the first flight

- Fighting the AP: does the AP itself move the `YOKE X/Y POSITION` variables (false disconnects). If so — switch to
  the difference "yoke input vs ELEVATOR POSITION" or turn off `ap_guard`.
- IAS↔Mach changeover hint: does it fire around M0.64 in climb and below FL290 in descent.
- `state` in flight: anti-ice line and TAT.

## Next (ideas)

- ✅ (2026-12-07, items 15–17) Phase routine in code, N1 hint for Mach, fuel flow.
- ✅ (partially) Bridge to the CJ4 FMC: buttons and typing work via input events (`fo_input.py`). Remaining: `fmc direct` (verify
  with a screenshot, there may be a page to choose between same-named waypoints), V-speeds/perf, reading the FMC screen.
- (was) Bridge to the CJ4 FMC (route, perf, V-speeds, DIRECT). In MSFS 2024 — via SimConnect Input Events
  (`SimConnect_EnumerateInputEvents` / `SetInputEvent`), but the `SimConnect.dll` from the `SimConnect` package (pip) is from MSFS 2020,
  it lacks these functions. Needs the DLL from the MSFS 2024 SDK (`C:\MSFS 2024 SDK\SimConnect SDK\lib\SimConnect.dll`;
  the captain installs the SDK from Developer Mode → Help → SDK Installer). Check the FMC screen with a screenshot.
- Spoilers in flight: `spoilers on` via chat was blocked by the Claude Code auto mode filter — the captain decides himself.

## After flight ULLP–LIMA (2026-12-06) — to do
- Reading the FMC screen via the Coherent GT debugger (Developer Mode, localhost:19999, Chrome DevTools protocol) — instrument
  text from the DOM instead of screenshots. For now a local capture of the sim window works (CopyFromScreen script on the
  FlightSimulator2024 window, left FMC at 2560x1440 ≈ X1460 Y595 290x200).
- `fmc clr` does not work (FMC_CJ4_1_BUTTON_CLR, nor 0→1) — the message and scratchpad are not cleared.
- `fmc type 1` enters «11» (one "1" → two); «84», «30.15», «242/11» are entered correctly.
- SEND on TAKEOFF REF 2/3 (R5) — verify that the V-speeds reach the PFD (after pressing there was KEY NOT ACTIVE).
- Garbage data filter during loading (`sim_data_problem`) — verify on a real mission load.
- ✅ (item 14) `state`/window shows «NAV (FMS)» when LNAV is only ARMED (PFD: ROLL/HDG in green, LNV1 in white) — AUTOPILOT NAV1 LOCK = 1
  also when armed. Distinguish armed/active (on the CJ4 after takeoff NAV did not capture: track parallel to the line, needed HDG to intercept).
  Monitor: warn if NAV is ON and GPS WP CROSS TRK grows > 1 nm.
- ✅ (item 11) The mission crashed to the menu (00:01, 2026-12-07): the SimConnect connection stayed, the data FROZE (IAS 201, GS 0, "on the ground",
  fuel reset to 5 761) — the window took it for a ПЕРЕНОС and gave a false TOUCHDOWN. Partially closed: "on the ground with IAS > 180"
  is now garbage. To do: "frozen" data detector (all values unchanged for N s with IAS > 0 / airborne) → pause +
  message «сим в меню?» ("sim in the menu?").
- ✅ (item 12) "Skip to takeoff" / reload resets FD, ALT SEL (0) and BARO (1013) — and possibly PERF/V-speeds in the FMC.
  After a reposition on the ground the window should itself prompt the check: FD, ALT SEL, BARO QNH, V-speeds (currently only the summary).
- ✅ (item 13) Low speed in climb was not warned: after flap retraction IAS 155 and decreasing at VS +4 600 (clean_min threshold 140).
  Add a trend: IAS decreasing > 1.5 kt/s below 180 kt on a clean wing → «опусти нос» ("lower the nose").
- ✅ (item 19) The CJ4 switched FLC to Mach by itself at M0.62, the window advice «переход на Мах M0.64» ("change to Mach M0.64") is not needed — check `ap_in_mach`
  and stay silent if already in Mach (or lower the threshold).
- ✅ (item 18) The screenshot for the FMC captures whatever window is on top: if the sim is not in the foreground — some other window gets in the shot
  (private chats). Capture only when FlightSimulator2024 is the foreground (GetForegroundWindow), otherwise PrintWindow
  or refusal.
- LIMA flight plan: the PLN lands on runway 10L, Turin has a single runway 18/36 — check the arrival runway when preparing the approach.
- ✅ Garbage data filter (`sim_data_problem`, `check_data`, tests) — done 2026-12-07.

## Done 2026-12-08: different aircraft types

20. ✅ Aircraft profiles `aircraft/<id>/` (`fo_aircraft.py`): `profile.json` — limits, flaps, throttle/Mach hints, FMC;
    `AIRCRAFT.md` — the first officer's knowledge of the type. Selection by `TITLE`/`ATC MODEL`, `fo aircraft [<id>|auto]`.
    Unknown type → `generic`: type-specific features off, general ones work. V-speeds in `fo_settings.json` — per type
    (the old flat file migrates itself into `aircraft.cj4`). CJ4 knowledge moved out of `FIRST_OFFICER.md`/`TOOLS.md`
    into `aircraft/cj4/AIRCRAFT.md`. Engine line in `state`: N1 / TRQ+NG / RPM+MP.

Verified 2026-12-08 on the ramp: the CJ4 was recognized by itself (TITLE "Cessna Citation CJ4", ATC MODEL `ATCCOM.AC_MODEL_C25C.0.text`),
the sim knows all the new simvars (CJ4: VS0 90, VS1 105, VR 115, VC 451), the old `fo_settings.json` migrated into `aircraft.cj4`.

## Done 2026-12-09: 737, camera, new type protocol

21. ✅ `fo look <view>` — the first officer looks at the cockpit himself (quick camera views, `views` in the profile), the camera returns.
22. ✅ Type light switches (`lights` in the profile): `fo lights`, the routine and landing lights at FL100 — via input events. "STALL" by
    `STALL WARNING`. `fo btn <word> on|off` respects inverted switches. `fo aircraft auto` rereads the folders.
23. ✅ New type learning protocol — `aircraft/NEW_TYPE.md`, template `aircraft/_template/` with `lights`/`views`.

Remaining (found by the protocol agent 09.12):
- `fo ice …` and `fo seatbelt …` do not read the profile — on the 737 the K-events do not work, and the window advises «ice eng on?».
  Do it like the lights: a profile field (anti-ice, seatbelts) → input events.
- A broken `profile.json` (JSON or an unknown field) crashes `load_all` → the window does not start. Catch it and write a `[warn]`,
  keeping the other types.
- `fmc_keys` replaces the CJ4 layout entirely; `fo help` and TOOLS on the FMC are written for the CJ4.
- `set_bool` sends TOGGLE on failure — on a type where the simvar does not follow the switch, it may click blindly.
- The CJ4 profile has no `buttons` (TOGA `ENGINE_TOGA_PUSH` — via `fo btn ENGINE_TOGA_PUSH 1`).
- **TAKEOFF CONFIG** in the window: on the ground N1 > 70 % (or IAS > 40) and flaps outside takeoff positions (`flap_labels`/profile: 737 — 1…25,
  CJ4 — 15) → voice immediately. On 09.12 the 737 took off with UP, I noticed at 101 kt.
- RA callouts 1000/500/300… also sound in level flight over terrain (09.12, 1 500 ft above hills) — only with VS < −300.

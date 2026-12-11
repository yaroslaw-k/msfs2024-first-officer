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

Remaining (found by the protocol agent 09.12) — see "Done 2026-12-09 (evening)" below for what was fixed. Still open:
- The CJ4 profile has no `buttons` (TOGA `ENGINE_TOGA_PUSH` — via `fo btn ENGINE_TOGA_PUSH 1`, not verified).
- TOOLS on the FMC is still written around the CJ4 (`fo fmc` without arguments now lists the current type's keys).

## Done 2026-12-09 (evening): bugs from flight KSFO → KLAX and the protocol agent's list

Tests: `tests/test_advisor.py` 55, `tests/test_voice.py` 6. Verified live in Free Flight on the 737: `alt 12000` moves the MCP window
(snapshot), `xpdr stby|alt`, `belts on`, `ice eng on|off` (simvar), voice started with `--parent` and exits 0.2 s after its parent.

24. ✅ Voice "transcription_unavailable": the retry is shown as `Голос: распознаю ещё раз… (…, поток открыт N с назад)` — not as a
    failure; a loss is only `не распознано: …`. The warm stream is renewed every 5 min (was 10); the stream age is in the line to see
    whether old warm streams are the ones that fail.
25. ✅ Orphaned `fo_voice.py`: the window starts it with `--parent <pid>`, it exits ~2 s after the window is gone.
26. ✅ Transition altitude by region: North America 18 000 / FL180, Australia 10 000 / FL110, elsewhere the setting; `fo ta 18000 [FL180]`
    pins it for the session, `fo ta auto` — back. (From the FMC `TRANS ALT` — not done.)
27. ✅ 737 `alt`: profile field `alt_event` (`FCC_ALTITUDE_SEL`) — `alt` sets the MCP window too.
28. ✅ FL100 and TA/TL calls once per crossing (re-armed 300 ft on the other side). Found on the way: the window setting `lights` had the
    same name as the profile's light switches and was overwritten — CJ4/C172 never switched lights at 10 000; renamed `fl100_lights`.
29. ✅ Profile `autothrottle`: below FL100 quiet while the MCP speed target is ≤ 250, otherwise «скорость на MCP X — поставь ≤ 250».
30. ✅ «AUTOPILOT DISCONNECT» `[warn]` + voice on an uncommanded disconnect; `ap on` and `btn cmda|cmdb` re-check `AUTOPILOT MASTER` after
    2.5 s (✗ if it dropped).
31. ✅ `fo_log.txt` session marker `===== YYYY-MM-DD сессия =====`.
32. ✅ `xpdr stby|on|alt|off` (simvar `TRANSPONDER STATE:1`, readback).
33. ✅ `ice` / `belts` from the profile (`ice`, `seatbelts` — panel switches like `lights`).
34. ✅ A broken `profile.json` is skipped with `[warn] Профиль пропущен: …`, the other types load.
35. ✅ `set_bool`: a toggle that did not confirm is toggled back (no blind clicking on types whose simvar does not follow the switch).
36. ✅ «TAKEOFF CONFIG»: on the ground, takeoff thrust (N1 > 70 %) or the roll (IAS > 40 and accelerating) below V1 with flaps outside
    the profile's `takeoff_flaps` → warn + voice (737 1…25, CJ4 0/15, C172 UP/10).
37. ✅ RA callouts only with VS < −300 (not in level flight over hills).
38. ✅ Always-listen no longer mutes the mic while the window speaks (09.12 free flight, 737 off a short strip: during a stream of
    STALL/SINK RATE/callouts «speedbrakes» was never even recorded). It records, and drops a phrase only if its text is the window's
    own speech (`is_echo`); `fo set headphones on` — no echo check at all.

## Found 09.12 (free flight, 737 off a short strip at 7 400 ft)

- After a crash the sim puts the aircraft back in the air, then on the ground — the window logs «ПЕРЕНОС» and a below-FL100 «РУД назад»
  for that frame. Noise; detect the crash reset (a jump right after a ground contact) and stay quiet.
- «STALL» was repeated every 3 s for 20 s in a 50–70° bank — correct, but it drowns everything else; once per 10 s while it holds.

## Done 2026-12-11: 747-8i, helicopters

39. ✅ Profile `aircraft/b748/`. New profile field `alt_slot`: on the 747 the MCP altitude is slot 3 (test `test_alt_slot_profile`).
40. ✅ Snapshots always via `PrintWindow` of the sim window: with the sim focused a chat window lying over it got into the frame.

41. ✅ `get` reuses its SimConnect definition per variable: a new one on every read ran into the sim's limit after several hundred reads and
    then every `get` / `look` failed until the window restarted (test `test_once_definitions_are_reused`; 1 200 reads in a row live).
42. ✅ `hdg X R|L` on the same line as the AP button: the state still said «AP off», the bug went straight to X and the AP turned the
    short way (URSS: left over the hills instead of right). Now it waits 0.5 s and reads again. **Not checked in flight yet.**
43. ✅ 747 A/T ARM is a toggle — profile button `at_toggle` (was `at` with a value, which is wrong).

44. ✅ Helicopters: recognised by `CATEGORY`; own callouts (`copilot.heli_step`, `Advisor.heli_watch`), profile fields `nr_green`,
    `vne_per_1000`, profiles `aircraft/cabri/`, `aircraft/h125/`. Flown 2026-12-11: height calls, touchdown, sink rate, vortex ring ✓; VNE, rotor RPM and
    governor calls have unit tests only.
45. ✅ A hover with zero speed was taken for a loading screen: warnings paused for 9 s, then a false «ПЕРЕНОС»
    (test `test_hover_is_not_garbage_data`). After the fix the speed fell to 2 kt in the air without a false alarm.

46. ✅ Profile `aircraft/a320neo/` and field `fcu_steps`: an AP panel that ignores `*_VAR_SET` is turned click by click with read-back
    (`click_to`, test `test_fcu_steps_clicks_the_knob`; live on the ground: bug, alt, spd). Open: ALT only in 1 000 ft, slow (~10 s for 30 kt),
    `spoilers arm` trusts a simvar that is stuck at 1 on this type.

47. ✅ Profile `aircraft/c208/` (Grand Caravan, ground check 11.12) and field `alt_knob`: on its G1000 `AP_ALT_VAR_SET_ENGLISH`
    adds 1 000 ft whatever the value, so only ALT SEL is clicked with read-back (test `test_alt_knob_clicks_only_the_altitude`,
    live: PFD 3000). Also fixed: flap labels compared case-sensitively (`flaps to`/`flaps land` failed); `ice eng` tried
    engine 2 on a single. Open: the same ALT SEL quirk is probably on the C172 G1000 — not checked.

## Found 2026-12-11 (747 free flight at URSS)

- **«GO AROUND» raises the gear on an approach**: +500 ft/min and 100 ft above the lowest point is enough, so a pitch wobble on final at
  N1 ~63 % retracted the gear twice (09:55:11, 09:55:47) while the captain was trying to land. Ask for go-around thrust as well, or only call it.
- «РУД назад» is wrong advice when the throttles are already at idle (N1 25 %): say «nose up» instead.
- «ПЕРЕНОС» after an ordinary landing: 09:58:29 touchdown at GS 189 was taken for garbage data, 11 s later the window reported a reposition
  (the captain: «это не reposition, это я приземлился»). Two more jumps in the air (09:54:22, 09:56:01) — cause unknown, see 09.12.

Open: `fmc clr` does nothing on the Working Title FMCs (CJ4, 747); `fmc read` takes the 747 ND for the CDU; fuel flow and N1 are read for
engines 1 and 2 only (4 engines: half the flow, twice the endurance).

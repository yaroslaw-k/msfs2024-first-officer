# New aircraft type — familiarization protocol (for the first officer)

When: the captain has loaded an aircraft that has no `aircraft/<id>/`. Goal: in ~30–40 minutes on the ramp, build a map
of the cockpit yourself and verify it with screenshots; in the first flight, add what can only be verified in the air. Result:
`aircraft/<id>/profile.json` (verified only), `aircraft/<id>/AIRCRAFT.md` (everything, with notes), a flight log entry.
Example of the path already walked: `aircraft/b737max/` (the "Verified 09.12" table, "First flight lessons").

Commands below: `fo …` = `.\fo.cmd "…"` from the project folder (Git Bash: `./fo.cmd "…"`); several — separated by `;`. How
`look`, `btn`, `get`, `fmc` work — TOOLS.md. Frame coordinates in the examples are for 2560×1440; recompute on another monitor.

## 0. Rules during familiarization

- **Ground only, stationary.** Parking brake ON (`state`; I don't touch the brake myself — that's the captain's), GS 0. If the captain
  starts moving, begins taxiing or says «хватит» ("enough") — familiarization pauses, the rest in the first flight.
- **One switch at a time:** "before" screenshot → one command → "after" screenshot (+ simvar, if any) → record.
  No background scripts that press buttons (737 08.12: a background flap test ended up at IAS 110 with flaps 40).
- **«стой»** ("stop", in chat or `[voice]`) — stop everything immediately; if anything is running in the background — TaskStop by id.
- **Never touch:** battery, generators, starters, ignition, CUTOFF/RUNSTOP, fuel pumps, fire handles,
  throttles, brakes, doors and ground services — cold start and engine start are done by the captain. Only find and record event names.
- **Not on the ground:** `gear up` (never), TOGA, A/T modes (N1/SPEED/LVL CHG/VNAV) with A/T armed — the throttles will move.
  AP ON on the ground — only with the captain's consent and OFF immediately. APU — only with consent.
- After each test — return the switch to where the captain had it (the "before" screenshot remembers this).
- Camera: every `look` takes the captain's view away for 3 s. Before starting, say: "inspecting the cockpit, the camera will jump".

## 1. Trigger and first words (2 min)

In the log: `[warn] Самолёт «…» — профиля нет, работаю как с неизвестным типом …` ("Aircraft "…" — no profile, working as an unknown type …"); `fo aircraft` → `Профиль: generic` ("Profile: generic").

1. `fo aircraft` — record: TITLE, ATC MODEL, number and type of engines, VS0/VS1/VR/VC.
2. Tell the captain in one phrase (in Russian): "New type (TITLE …). For now I work without limits: no VFE/VLE, no flap auto-retraction,
   no throttle or FMC hints, V1/ROTATE callouts are silent until `fo v`. The general stuff works: RA callouts, SINK RATE, DON'T SINK, STALL,
   fighting the AP, BARO, 250 below FL100. Let's learn the type on the ramp — ~30 min: I need the brake set and engines running or the APU
   (hydraulics for the flaps). If you know the limits (VFE/VLE/Vref) — tell me, otherwise I'll find them on the placards".
3. Operating mode — as always (normal, if not announced).

## 2. Folder and profile (3 min)

1. `id` — a short Latin name (`cj4`, `b737max`). Copy the template:
   `Copy-Item -Recurse aircraft\_template aircraft\<id>` (from the project folder)
2. In `profile.json`: `name`, `short` (in the window title), `engine` (`jet|turboprop|piston|none` — glider), `match` — substrings of TITLE
   and ATC MODEL in lowercase, narrow enough not to catch another type (the first matching profile in alphabetical folder
   order wins). ATC MODEL of the form `ATCCOM.AC_MODEL_C25C.0.text` → `c25c`.
3. Check offline from the project folder (does not touch the sim):
   `.venv\Scripts\python.exe -c "import fo_aircraft as f; print(f.match(f.load_all(), 'TITLE from the sim', 'ATC MODEL'))"`
   → must print `<id>`. A JSON error or a field not in `fo_aircraft.BASE` makes `load_all` fail, and then **switching to
   any type breaks and the window will not start** — fix immediately.
4. In the window: `fo "aircraft <id>; aircraft auto"` → `fo aircraft` = `<id> … (по названию)` ("by name").
   A single `aircraft auto` after creating the folder is not enough: the window matches the name against the old profile list and stays on
   `generic` (the list is re-read only on switching). **Same after every edit of `profile.json`:**
   offline check → `fo "aircraft <id>; aircraft auto"`. No window restart is needed for a profile.

## 3. Camera — cockpit views (5 min)

Everything after this is verified with screenshots, so views come first.

1. `fo look` — where the captain's camera is now (type:index). Type 0 (free view) cannot be restored by the window — until there is a `home`,
   `look` will say «камеру верни сам» ("return the camera yourself"). So find `home` first and write it into the profile.
2. `fo get "CAMERA VIEW TYPE AND INDEX MAX:1" number` — a rough guide to how many views there are (value not verified).
   Iterate: `fo look 2:0`, `fo look 2:1`, … until `✗ камера не встала на 2:N` ("camera did not set to 2:N") → screenshots `shots\look_2_N.png` (half-size
   frame 1280×720) — Read each one and describe in one line what is visible.
3. Type 2 (cockpit quick views) is stable. Type 1 (instrument views) on the 737 gave different results for the same number — only if
   something is missing in type 2, and check twice.
4. Name the views (the words are fixed where the window looks for them):
   `home` — forward, ≈ pilot's view (**mandatory**); `cdu` — left FMC/CDU close up (`fmc read` looks through it),
   `cdu_r` — right; `pfd` — PFD/FMA; `mcp` — AP panel; `overhead`, `pedestal`, `radio` — by meaning.
   In the profile: `"views": {"home": [2, 3, "forward: …"], "cdu": [2, 1, "left CDU, …"], …}` → re-read the profile (step 2.4).
5. Crops: coordinates on the half-size screenshot × 2 = full frame. Find and record in `AIRCRAFT.md` ("Camera"):
   CDU screen, CDU scratchpad line, MCP, FMA, light switch row, anti-ice, APU, autobrake, flap lever, speed placards.
   Check: `fo look cdu X Y W H` → readable.

## 4. Cockpit inventory (5 min)

1. List of input events — to a file next to the profile (Git Bash):
   `.venv/Scripts/python.exe fo_input.py "" > aircraft/<id>/input_events.txt` (from the project folder)
   (line: `NAME (hash, type)`, type 1 — string, the window does not send it). If the aircraft was changed/updated — redo.
2. Go through the file with Grep and copy into `AIRCRAFT.md` ("Cockpit"), not yet verified:

| Looking for | Substrings |
|---|---|
| AP / MCP | `FCC_` `AP_` `AUTOPILOT` `MCP` `FGCP` `AFCS` `FD` `CMD` |
| Autothrottle, go-around | `AUTOTHROTTLE` `ATHR` `A_T` `TOGA` `GA` |
| FMC / CDU | `FMC` `CDU` `MCDU` `FMS` `GTN` `GNS` — one button (`EXEC`) gives the name pattern |
| Lights | `LIGHT` |
| Anti-ice / heat | `ANTI_ICE` `DEICE` `PROBE` `PITOT` `HEAT` `WINDOW` |
| APU, autobrake, seat belts | `APU` `AUTOBRAKE` `AUTO_BRAKE` `PASSENGER` `SEATBELT` |
| High-lift devices | `FLAP` `SPOILER` `SPEED_BRAKE` |
| Do not touch (record only) | `BATTERY` `GENERATOR` `STARTER` `IGNITION` `CUTOFF` `RUNSTOP` `FUEL_PUMP` `FIRE` |

3. FMC: from a button name — the `fmc_event` pattern with `{}` in place of the button (`FMC_EV_EXEC_1` → `FMC_EV_{}_1`;
   `FMC_CJ4_1_BUTTON_EXEC` → `FMC_CJ4_1_{}`). If the middle parts of the names are like the CJ4's (`BUTTON_EXEC`, `SOFTKEY_L_1`, `KEYBOARD_A`,
   `BUTTON_DOT`) — `fmc_keys`/`fmc_chars` stay empty. Otherwise a custom layout, **complete** (it replaces the CJ4 one, it does not
   extend it): words in UPPERCASE → middle part of the name, mandatory `L1`…`R6`, `EXEC`, `CLR`, `PREV`/`NEXT`, `DIR` (without
   it `fmc direct` does not work); characters `A`…`Z`, `0`…`9`, `.` `/` `-` `+` space. Example — `b737max/profile.json`.
4. Standard `fo` commands (K-events) first: they verify themselves via simvar (`✓`/`?`/`✗`). Input events
   (`fo btn EVENT value` — without writing to the profile) — where the standard one did not work or the simvar does not follow.

## 5. Ground check — one switch at a time (15–20 min)

**Cycle for each item:** `look <view> X Y W H` (before) → command → `look` (after) → if there is a simvar — `get` and record
**whether it follows the switch** → for multi-position switches iterate 0, 1, 2… → return as it was → a row in the
"Verified" table in `AIRCRAFT.md` → a word in the profile's `buttons`/`lights`.

Traps (all from the 737):
- **Inversion 0 = ON** (TAXI, RUNWAY TURNOFF, engine anti-ice). `fo btn <word> on|off` sends 1/0 — on such a
  switch it does the opposite. In `buttons` the default value = ON; OFF — a separate word or value, not `on/off`.
- **Simvar lies:** `LIGHT LANDING/TAXI` stuck, `AUTOPILOT THROTTLE ARM` = 0 with A/T armed. Trust the screenshot.
  Lights whose simvar lies or whose K-event doesn't work — into the `lights` field (then the window presses the switch and doesn't wait for the simvar).
- **K-event does nothing** (`ANTI_ICE_SET_ENG*`, `CABIN_SEATBELTS_ALERT_SWITCH_TOGGLE`, `LANDING_LIGHTS_*`).
  `✗ не переключилось (пробовал … TOGGLE)` ("did not switch (tried … TOGGLE)") — the switch may still have clicked (TOGGLE without simvar): check the screenshot.
  `fo ice …` and `fo seatbelt …` don't read the profile — on such a type only `fo btn`.
- **Multi-position:** OFF/AUTO/ON = 0/1/2 (seat belts), POSITION 0 = STEADY / 1 = OFF / 2 = STROBE.
- **Sequences:** APU — START (~5 s) → ON; check via `APU PCT RPM` (737: 22 → 80 % in 50 s).
- **FMC:** identical buttons in a row got lost (the window now waits 0.2 s) — `fmc read` after each entry; CLR erases
  one character. `fmc read` may not find a new type's CDU — then it looks through the `cdu` view itself; if that fails too — `look cdu X Y W H`.
- `fo btn` always answers `?` — an input event can't be read; verification only by screenshot/simvar.

Order (safest first):

| # | What | Commands | Check |
|---|---|---|---|
| A | Data sheet | `get "FLAPS NUM HANDLE POSITIONS" number`, `get "IS GEAR RETRACTABLE" bool` | — |
| B | Selectors | `bug <runway heading>`, `alt 5000`, `crs …`, `com1 stby …`, `nav1 stby …`, `baro qnh` | `✓` + `look mcp`/`radio`: does the panel show the same? (737: the NAV1 simvar gets set, but the panel shows its own) |
| C | FMC | `fmc <page>`, `fmc type AB`, `fmc clr` ×2, `fmc read` | page changed, entry/erase per character. EXEC/ACTIVATE — don't press without need (the captain's plan) |
| D | Lights | `lights landing on/off`, `taxi`, `strobe`, `nav`, `beacon`, `logo`; where `?`/`✗` — `btn LIGHTING_… 0/1/2` | `look overhead …`; values → `lights` field with keys `landing`, `taxi`, `turnoff`, `strobe` (the window's routine calls them) → `lights … on/off` again, now via the profile |
| E | Seat belts | `seatbelt on`; `btn PASSENGER_… 0/1/2` | `get "CABIN SEATBELTS ALERT SWITCH" bool` + screenshot |
| F | Anti-ice | `ice eng on/off`, `ice wing`, `ice ws`; pitot/windows — `btn …` | screenshot, `ENG ANTI ICE:n`; engines — only when running; at the end as it was |
| G | Autobrake | `btn …AUTOBRAKE… 0…5` | screenshot, `AUTO BRAKE SWITCH CB`; at the end — as the captain says (RTO/OFF) |
| H | MCP without engaging AP | `fd on`, A/T ARM (`btn …`), mode buttons — only note the names | MCP/FMA screenshot. A/T — only the ARM switch, modes — in the air |
| I | Flaps (needs hydraulics; warn the captain) | `flaps 1` … `flaps full`, `flaps up` — one position at a time | `get "FLAPS HANDLE INDEX" number`, `get "TRAILING EDGE FLAPS LEFT ANGLE" degrees`, `look pedestal` → `flap_labels`. At the end — takeoff setting per the captain, or UP |
| J | Spoilers | `spoilers arm` / `disarm`, `spoilers on` / `off` | `✓` + lever screenshot |
| K | APU (with consent) | `btn …APU… <START>` → after 5 s `<ON>` | `get "APU PCT RPM" percent` |
| L | AP (with consent) | `ap on` → `state` → `ap off` (or `btn` for the CMD/disengage buttons) | does the `AUTOPILOT MASTER` simvar follow? FMA screenshot |

## 6. Limits and numbers

Sources by reliability: documentation the captain provides → **placards in the cockpit** (`look`, 737: under the gear lever) →
the sim's EFB/checklists → PFD speed tape in flight (red zone, flap marks) → `DESIGN SPEED` from `fo aircraft`
(**order of magnitude only**: VS0/VS1 — stall, VC — not Vmo; on the 737 VC is 455).

| Field | What | When into the profile |
|---|---|---|
| `flap_labels` | names of all positions from UP (length = `FLAPS NUM HANDLE POSITIONS` + 1) | after test I |
| `vfe` | limit for each position 1..n (without UP) | from placard/documentation; if in doubt — the stricter one |
| `vle` | gear extension (the window's auto-extension uses it too; 0 = the window won't extend the gear itself) | from placard |
| `vne` | VNE / Vmo by IAS, kt — "OVERSPEED" (on a glider VNE decreases with altitude — put the lowest value in the profile, the table in `AIRCRAFT.md`) | from placard / ASI (red line) |
| `auto_flaps` | `false` if flaps are retracted in stages by speed marks (737) | immediately |
| `fuel_low` | final reserve, lb | from the captain/documentation |
| `clean_min` | min. clean-wing speed | from FMC/tape in flight |
| `mach_changeover`, `changeover_alt` | IAS↔Mach changeover — for a type whose AP doesn't change over by itself | after a flight |
| `climb_n1_min`, `climb_hint`, `level_off_hint`, `cruise_n1_hints` | throttle hints — **only for a type without autothrottle** | N1 numbers from 1–2 flights |
| `buttons`, `lights`, `views`, `fmc_*` | what was verified in steps 3–5 | right after verification |
| `v1 vr v2 vt vref` | don't touch — per flight via `fo v` / `fo vref` (saved per type in `fo_settings.json`) | — |

"Verified" = seen in the sim (screenshot, placard, simvar) or from the captain's documentation. A guess, an estimate, "like Boeings
in general" — only in `AIRCRAFT.md` with "not verified".

## 7. First flight — training

Before taxi — a list of what I want to check in the air, and the captain's "yes" for each item that changes the flight path or thrust
(in normal mode I don't change vertical, heading or AP modes without a command). I check only with AP ON (the captain isn't hand-flying),
above ~3 000 ft AGL (`look` works with RA > 2 500), in a calm climb or level flight, not on approach.

1. **AP:** engage/disengage (`ap on` or the CMD button), `state` — are the modes read? Before HDG — `bug` to the current
   heading, otherwise the AP will turn to the old bug. ALT HOLD, VS, FLC/LVL CHG — each separately, `state` + `look pfd` (FMA).
2. **Autothrottle:** ARM ≠ working. Change the speed by ±10 kt → N1 should move; the FMA shows a thrust mode, not "ARM".
   Until I've seen N1 move — I assume the captain is handling thrust.
3. **LNAV/VNAV, APP/LOC/GS** — on the captain's command, when the plan/approach is loaded; record what armed and what captured.
4. **Flaps by position** — on approach, each below VFE (the VFE/VLE rule from "Operating modes" applies).
5. **TOGA** — only in a real go-around on the captain's command (or «можешь тогу» ("you may TOGA") in strict mode); record what it did.
6. **Numbers:** N1 and fuel flow in climb/cruise/approach, cruise Mach, where the AP changes over to Mach by itself, Vref from the FMC.
7. Background waiting — only for one condition for one captain's command (extension at IAS < VFE). No background test scenarios.

## 8. Recording and checks

- After every profile edit: offline check (step 2.3) + `.venv\Scripts\python.exe tests\test_advisor.py`
  (the tests load all profiles — a broken profile will fail them) → `fo "aircraft <id>; aircraft auto"`.
- Restart the window only after a code edit (`fo_daemon.py`, `copilot.py`) and only on the ground (TOOLS.md).
- `profile.json` — verified. `AIRCRAFT.md` — everything: data sheet, camera, "Verified <date>" table, "Not verified",
  FMC, lessons. General technical pitfalls (not type-specific) — in `TOOLS.md`.
- `FIRST_OFFICER.md`: in "Aircraft types" — "Learning: <type>"; after the flight — an entry in the flight log `CAPTAIN.md` "**date, type, FROM → TO**"
  and what was learned; once the type has been flown (AP/A/T/flaps/FMC verified in flight) — move it to "Mastered".
- Commit — only when the captain asks.

## 9. Checklist (go top to bottom)

| # | Item | Command | How to check | Where to record |
|---|---|---|---|---|
| 1 | Type and data sheet | `fo aircraft` | TITLE, ATC MODEL, engines, VS0/VS1/VR/VC | `AIRCRAFT.md` "Data sheet" |
| 2 | Tell the captain, agree on 30 min | `say` | his "yes", brake ON, engines/APU | — |
| 3 | Folder from template, `match` | `Copy-Item …_template …\<id>` | offline `fo_aircraft.match(...)` = `<id>` | `profile.json` |
| 4 | Profile in the window | `fo "aircraft <id>; aircraft auto"` | `fo aircraft` = `<id> (по названию)` | — |
| 5 | Camera views | `fo look 2:0` … `2:N` | Read the screenshots, until «камера не встала» | `views` (+`home`, `cdu`) |
| 6 | Crops | `fo look <view> X Y W H` | panel is readable | `AIRCRAFT.md` "Camera" |
| 7 | Event list | `fo_input.py "" > aircraft/<id>/input_events.txt` | Grep per the table in step 4 | `AIRCRAFT.md` "Cockpit" |
| 8 | FMC pattern | Grep `EXEC` | `fmc_event` with `{}` | `profile.json` |
| 9 | Selectors | `bug`, `alt`, `crs`, `com1 stby`, `nav1 stby`, `baro qnh` | `✓` + panel on the screenshot | "Verified" |
| 10 | FMC | `fmc <page>`, `fmc type AB`, `fmc clr`, `fmc read` | screen on the screenshot | `fmc_keys`/`fmc_chars`, "FMC" |
| 11 | Lights | `lights … on/off`, `btn LIGHTING_… 0/1/2` | overhead screenshot, does the simvar follow? | `lights`, "Verified" |
| 12 | Seat belts, anti-ice, autobrake | `seatbelt`, `ice …`, `btn …` | screenshot + simvar | `buttons`, "Verified" |
| 13 | MCP without AP | `fd on`, `btn <A/T ARM>` | MCP/FMA screenshot | `buttons` |
| 14 | Flaps | `flaps <n>` one at a time | `FLAPS HANDLE INDEX`, angle, screenshot | `flap_labels` |
| 15 | Spoilers | `spoilers arm/disarm/on/off` | `✓` + screenshot | "Verified" |
| 16 | APU, AP (with consent) | `btn …APU…`, `ap on/off` | `APU PCT RPM`, `AUTOPILOT MASTER` | "Verified" |
| 17 | Limits | `look` at placards / the captain | source named | `vfe`, `vle`, `fuel_low`, `auto_flaps` |
| 18 | Profile intact | offline check + `tests\test_advisor.py` | all OK | — |
| 19 | Return the cockpit as it was | "before" screenshots | switches back in place | — |
| 20 | Plan for the first flight | step 7 list to the captain | "yes" on each item | `AIRCRAFT.md` "Not verified" |
| 21 | After the flight | — | — | flight log `CAPTAIN.md`, "Lessons" in `AIRCRAFT.md` |

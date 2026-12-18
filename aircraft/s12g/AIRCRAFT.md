# S12-G (Passengers)

Profile created 2026-12-18 in flight; nothing verified yet.

## Known (from the sim, not verified on placards)
- Motor glider (captain, 2026-12-18): engine "none" in profile = glider logic (no GEAR NOT DOWN, no go-around/TOGA advice). Single piston engine; sim design speeds VS0 40, VS1 47, VR 45, VC 97 kt.
- Retractable gear (`IS GEAR RETRACTABLE` = 1). The generic "GEAR NOT DOWN" warning fires below 1000 ft AGL with gear up.
- Flaps: at least 3 positions (index 2 seen in flight); labels and VFE unknown.
- Fuel seen: ~93 lb in flight; low-fuel threshold unknown.

## To learn (see aircraft/NEW_TYPE.md)
- VFE per flap position, VLE, VNE, Vref, flap labels.
- Possibly amphibian/seaplane — check (gear up for water landing?).
- AP presence and which events respond; camera views.

## Cockpit inventory (2026-12-18, in flight, read-only — nothing pressed)

Input events: `input_events.txt` (112). No AP panel events (sim says AUTOPILOT AVAILABLE=1, ignore). Relevant:
- Flight config: `HANDLING_FLAPS`, `HANDLING_SPOILERS` (airbrakes), `HANDLING_ELEVATORTRIM_1`, `LANDING_GEAR_GEAR`,
  `LEVER_EMERGENCY_GEAR_FIRST/_SECOND`, `LANDING_GEAR_PARKINGBRAKE`.
- Engine (motor glider — captain's, never touch): `ENGINE_THROTTLE_1`, `ENGINE_MAGNETO_1`, `LEVER_CHOKE`,
  `LEVER_PROP_BRAKE`, `LEVER_PROP_POSITION` (prop fold/deploy), `LEVER_CONE_POSITION` (spinner cone),
  `SWITCH_TAKEOFF_CRUISE` (prop pitch), `LEVER_COWL_FLAPS`, `FUEL_PUMP_1`, `FUEL_SELECTOR_1`, `SWITCH_FUEL_VALVE`,
  `SWITCH_MASTER_ENGINE`, `SWITCH_MASTER_MAIN`, `SWITCH_MAIN_BATT_1_2(_G3X)`, `SWITCH_EXT_ALT`, `PROCEDURE_AUTOSTART`.
- Avionics: two Garmin G3X Touch (`AS3X_TOUCH_1/2_*`), LX nav (`LX_NAV_*`), LX vario (`LX_VARIO_*`), `SWITCH_VARIO`,
  `SWITCH_PFD`, `SWITCH_MFD`, COM1 (`NAVCOM_COM1_*`, no NAV radio), transponder (`NAVCOM_TRANSPONDER_*`).
- Lights: `SWITCH_LANDING_LIGHT`, `SWITCH_NAV_LIGHTS`, `SWITCH_ANTICOLLISION_LIGHT_ONOFFAUTIO`.
- Ground: canopy, chocks, pitot/NACA/exhaust covers (`UNKNOWN_S12G_*`).

## Simvars read (not verified against placards)
- `FLAPS NUM HANDLE POSITIONS` = 5 (indices 0..5?); handle index 2 = flap angle 0° → indices 0–1 likely negative
  (speed/reflex), 3–5 positive (thermal/landing). Labels and VFE — TODO.
- Engine was off while gliding (RPM 0, no combustion). Fuel 15.3 gal (~92 lb).
- Elevator trim ~95% nose-up while slow (~55 kt).
- Window's STALL fired at IAS 48–58 with flaps idx 2 — the sim's own STALL WARNING (it was 0 once at IAS 55).

## TODO on the ground (one switch at a time, screenshots)
- Camera views (`home` first), flap index → labels via placard, airbrakes, gear lever and emergency gear.
- Engine/prop extension sequence — only observe what the captain does, record the events.
- 2026-12-18: AUTOPILOT MASTER was 1 in flight (G3X has an AP?); `ap off` ✓. Investigate on the ground.
- 2026-12-18 in flight, captain "stow prop": `event THROTTLE1_SET 0` ✓, `event MAGNETO1_OFF` ✓ (combustion 0),
  `fo_input.py press LEVER_PROP_BRAKE 1` → RPM 0 within ~2 s ✓. `LEVER_PROP_POSITION 1`, `LEVER_CONE_POSITION 1` sent
  (earlier also PROP_POSITION 0 with engine running — no visible effect). Stowed state NOT verified: prop invisible from
  cockpit; PFD shows an amber "CHECK PROP"-like message. Need an exterior view / L: var to confirm values.

## Prop stow — what we learned (2026-12-18, free flight)
- `fo_input.py get` (SimConnect_GetInputEvent, added 18.12) returns 0.0 for LEVER_PROP_POSITION / LEVER_CONE_POSITION /
  LEVER_PROP_BRAKE whatever is set — state cannot be read this way.
- Pedestal: lever "1" = prop brake, blue lever "2" = **Propeller Position**, tooltip "Hold to lock" (a hold action).
- Engine stop from chat works: `event THROTTLE1_SET 0; event MAGNETO1_OFF` ✓; `press LEVER_PROP_BRAKE 1` → RPM 0 in ~2 s ✓.
- Prop stops at a random angle. `press LEVER_PROP_POSITION 0/1/2` (with/without brake) did NOT set it vertical.
  The captain pulled lever 2 himself — still crooked. Real Stemme: the positioner catches the blade while the prop
  turns slowly (brake off), then brake — not verified in the sim.
- `press LEVER_CONE_POSITION 0/1/2` — the cone did NOT close (captain watched). Prop retracted at some point during
  the cone/prop presses — sequence unclear.
- TODO: find the real stow sequence (mouse, with a screenshot per step), maybe via L: vars or the aircraft's checklist.
- **Correction (captain):** prop position and nose cone are ONE grey floor handle; the captain pulled (held) it and the cone closed.
- Nose cone = the grey floor handle in front of the pedestal (tooltip "Nose Cone — Hold to lock", state "Locked" /
  "Unsafe"). Captain operates it with a mouse hold. Both "Hold to lock" controls (prop position, nose cone) seem to need
  a held interaction; a single SetInputEvent value does nothing visible. Try next: repeated sets over ~2 s, or find
  the B: event's increment/hold variants.
- **Engine start ✓ (2026-12-18, in flight):** prop out (captain, cone handle), `press LEVER_PROP_BRAKE 0`,
  `event THROTTLE1_SET 1600` (~10%), magnetos BOTH, fuel pump on (`event FUEL_PUMP`), then hold the key in START:
  `.venv/Scripts/python.exe fo_hold.py ENGINE_MAGNETO_1 4 5` (sets value 4 every 0.1 s for 5 s), then
  `press ENGINE_MAGNETO_1 3` (BOTH) → RPM 3200, combustion 1. `event MAGNETO1_START` (single or repeated) did NOT crank.
  ENGINE_MAGNETO_1 values: 3 = BOTH, 4 = START.
- `fo_hold.py NAME VALUE [SECONDS]` — emulates holding an input event; did not work for the cone handle.
- Blue knob (left side) = **Engine Choke** (LEVER_CHOKE, "Hold to lock", 0%). Placard next to it: VNE vs altitude
  (m MSL → km/h IAS, read from a captain's screenshot, small print): 3000→~267, 4000→244, 5000→231, 6000→219,
  8000→195, 10000→173, 12000→150. Not verified.
- Prop brake stopped the prop at ~IAS 55–60 the first time; at IAS 67 windmilling 1300–1600 RPM it did not; slowed to ~58 kt + brake 0→1 → RPM 0 ✓ (18.12). Brake: slow to ≤60 kt first.
- Stow order (captain): engine off → slow ≤60 kt → prop brake (lever 1) → **Propeller Position** (lever 2) "Hold to lock"
  until "Locked" (it reads "Unsafe" until then; the nose cone handle is blocked while Unsafe) → Nose Cone handle
  "Hold to lock" → "Locked". Levers 2 and the cone: NOT doable from chat yet — single set, 3 s hold (`fo_hold.py`),
  ramps 0→1 and 0→100 (`fo_ramp.py`) all leave it "Unsafe". Next idea: SimConnect_EnumerateInputEventParams /
  the B: event's hold/inc variants (needs SDK work). Captain does these two by mouse. Re-tested 18.12 with the prop "Locked": cone still does not move (press 1, 4 s hold, ramp 0→1).

## Verified from chat 2026-12-18 (in flight, each restored)
| Control | Command | Result |
|---|---|---|
| Flaps | `event FLAPS_SET i*16383/5` | ✓ idx 0..5 = −10 / −5 / 0 / +5 / +10 / +16° (FLAPS HANDLE INDEX + angle) |
| Airbrakes | `spoilers on/off` | ✓ handle 0/100% |
| Lights | `lights landing/nav/strobe on/off` | ✓ |
| XPDR | `xpdr NNNN` | ✓ (window warns to confirm a squawk change with ATC) |
| COM1 stby | `com1 stby 122.5` | ✓ |
| BARO | `baro qnh/std` | ✓ |
| Gear | `gear down/up` | ✓ handle; slow: ~32% extended after 4 s |
| Engine stop/start, prop brake | see above | ✓ |
| Prop position lever, nose cone | — | ✗ mouse only |
- Elevator trim reads 100% (full nose-up) most of the flight — not tested from chat.
- Flap labels written into profile.json; auto_flaps off (glider: flaps are the pilot's).
| Elevator trim | `event ELEVATOR_TRIM_SET 0..16383` | ✓ 8000 → 49%; restored 16383 = 100% |
| AP | `ap on; hdg 265` / `ap off` | ✓ AP exists (G3X): HDG lock + PITCH hold on engage; off ✓. It also engaged by itself 3× in flight (stick button?) — window warns "ALT SEL 0 при AP"; I switch it off |

## Avionics (first look 2026-12-18, screenshot crop `shot 1100 650 1400 400` at 2560×1440, captain's default view)
- Left: Garmin G3X Touch PFD (AS3X_TOUCH_1): attitude, IAS/ALT tapes, HSI, engine strip (MAN IN, RPM, oil, CHT, EGT, fuel).
- Centre: LX9000 glide computer (LX_NAV_*): Map / N.Up / TT Off / Mc− / Mc+ / Zoom top keys, HOME (LEJCN Reus), task time,
  WP dist, MC, STF, vario scale; bottom Page / Task / Brt− / Brt+ / Grid / WP.
- Right: G3X Touch MFD (AS3X_TOUCH_2): moving map.
- Left of LX: switches ACL (On/Off/Auto), POS, L/L, Vario, Micro, Main/Eng Batt. Top: COM (118.65/124.85), vario dial,
  ASI, altimeter, XPDR, annunciators Manifold / TCU / Ext ALT / Int Gen / Aux Pump / Low Fuel, red TCU-Emergency.
- Tested: `press AS3X_TOUCH_1_MENU 1` and `press LX_NAV_BUTTON_1 1` — no visible change on the crop (screens small at this
  view; needs a close camera view on the ground). Not verified.

## First flight lessons (2026-12-18, free flight near Reus LERS)
- ~~Do NOT touch `SWITCH_TAKEOFF_CRUISE`~~ — corrected by the ground test: this input event does nothing at all. Pressed 0 then 1 to get climb pitch (full throttle gave
  4400 RPM / MP 39 but no climb, PROP BETA stuck at 24°) → engine stopped at the same moment (coincidence, cause unknown); two restarts (hold START 5 s, prop brake
  off, pump on, switch back to 0) failed → glider landing. Meaning of the switch and the no-climb cause are unknown.
- FLAPS_SET: use index × 16383/5 minus a margin (13106 gave idx 5 instead of 4; 12500 → idx 4).
- Gear is slow: ~10–15 s to extend, start early.
- AP engages by itself (stick button?) — switch it off at once; trim sits at 100% nose-up.
- Prop brake works only at ≤ ~60 kt.

## Full control test (2026-12-18, on the ground, LEPS area; engine/prop restored afterwards)

### Two kinds of controls
1. **Sim-native** (input event readable with `fo_input.py get`, and/or a K-event/simvar): work from chat.
   ENGINE_MAGNETO_1 (3 BOTH, 4 START — hold with `fo_hold.py`), FUEL_PUMP_1, FUEL_SELECTOR_1, HANDLING_ELEVATORTRIM_1,
   HANDLING_FLAPS, HANDLING_SPOILERS, LANDING_GEAR_GEAR, LANDING_GEAR_PARKINGBRAKE, NAVCOM_* , plus `fo` commands
   (lights, gear, flaps, spoilers, xpdr, com, baro, ap, trim, THROTTLE1_SET).
2. **Stemme custom** (input event always reads 0.0 and **ignores SetInputEvent** — verified: SWITCH_NAV_LIGHTS with 0/1/2/100/-1
   never changed LIGHT NAV; SWITCH_PFD/MFD/VARIO/EXT_ALT, LEVER_PROP_POSITION, LEVER_CONE_POSITION, SWITCH_TAKEOFF_CRUISE,
   LEVER_PROP_BRAKE (probably) the same). **Only the mouse works** (computer-use, full-screen control; background clicks are
   refused by the sim window). So the SWITCH_TAKEOFF_CRUISE presses in flight did nothing — they did not stop the engine.

### Mouse map (2560×1440 monitor, computer-use frame 1456×819). Tooltips appear on hover (MSFS shows name + state).
"Hold to lock" in a tooltip is just the MSFS hint "hold the button to grab the control", not a special action.
- View `panel` (2:1): ACL Anti-Collision (602,296) 3-pos **mouse wheel**: On/Off/Auto · POS Position Lights (602,338) click ·
  L/L Landing Light (602,372) click · Vario "Digital Variometer power" (602,410) click · Micro "Headphone/Microphone" (602,446)
  click · Main/Eng Batt "G3X Voltage Display" (602,482) click · COM1 volume (300,250) · COM1 standby (372,252) ·
  Variotone volume (516,155) · Altimeter baro (762,240) · Transponder mode (945,233) / code (1022,233) ·
  Fire Warning test (1170,210) · Aux Fuel Pump (702,605) click · Landing gear lever (762,612) · Main System Alternator
  (818,605) click · Main Battery (893,598) click · Fuel Selector (643,612) rotary (L/Both/R) · Main Battery Selector (70,572).
- View `pedestal` (2:2), positions shift a little between `look` calls — hover first:
  Propeller Brake = lever "1" (~660,230): **spring-loaded**, drag down = "Apply Propeller Brake" 0–100%, back to 0 on release.
  Propeller Position = lever "2" (~733,230): **spring-loaded**, drag down = "Reset Propeller" 0–100%.
  Magneto key (~822,290) · Canopy Defrost (~838,222) · Engine Choke = black knobs right of the throttle (~845,715) ·
  **Propeller Mode** toggle on the throttle quadrant (~722,690) click: Take-Off ⇄ Cruise · Throttle = blue knobs (~610,685).
  **Nose Cone** handle = grey grip above the "Power ON/OFF" placard (~725,400 forward / ~725,470 pulled).
  Drag it **slowly** (20 px steps, ~0.12 s apart, ~250–300 px): **up = Push Forward = prop out, "Locked"**;
  **down = Pull = prop stowed, cone closed, "Locked"**; in between "Unsafe". Fast jumps do not move it.
  Verified with the external front view (CAMERA STATE 3, view 4:1 — `setvar "CAMERA STATE" number 3; setvar
  "CAMERA VIEW TYPE AND INDEX:0" number 4; setvar "CAMERA VIEW TYPE AND INDEX:1" number 1`, crop around (1100..1420, 840..1080)).
- Sequence verified on the ground: engine off (`THROTTLE1_SET 0; MAGNETO1_OFF`) → cone handle down → prop stowed/Locked;
  cone handle up → Locked → engine start (`THROTTLE1_SET 1600; MAGNETO1_BOTH; fo_hold.py ENGINE_MAGNETO_1 4 5;
  press ENGINE_MAGNETO_1 3`) → 1750 RPM ✓. Propeller Mode Cruise at idle on the ground did not stop the engine.
- Hypothesis for the in-flight no-climb + engine stop: prop/cone not fully deployed ("Unsafe") after the in-flight
  prop cycling. Not verified.

### Tools
- `fo_ctltest.py` — press an input event, diff simvars + screenshot (noise-masked); found that custom events do nothing.
- `fo_input.py get NAME…` — reads input events (only sim-native ones return real values).
- Camera views of this type are in profile.json `views`.

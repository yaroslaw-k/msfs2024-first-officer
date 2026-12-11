# Cessna 208B Grand Caravan (MSFS 2024) — what the first officer knows about the type

Window profile: `aircraft/c208/profile.json`. General crew rules — `FIRST_OFFICER.md`, general tools — `TOOLS.md`.
How we learned it — `aircraft/NEW_TYPE.md`. Started: 2026-12-11, on the ground at Stage Coach Hills (Texas, grass strip,
689 ft). **Everything without a ✓ mark is not verified in the sim.**

Close relatives already in the repo: `c172` (same Garmin G1000 / GFC 700 avionics, same camera layout idea —
`home` is an instrument view of type 1, panels are type 2), `pc12` (single turboprop).

## Data sheet

- ✓ In the sim: TITLE "C208B Skydive", ATC MODEL `ATCCOM.AC_MODEL C208.0.text` (→ `match: c208, caravan`).
  Design speeds from the sim: VS0 50, VS1 68, VR 70, VC 195 (order of magnitude only).
- ✓ 1 × turboprop (PT6A): `state` shows TRQ + NG + prop RPM. Ground idle seen: TRQ 6 %, NG 63 %. **No autothrottle.**
- ✓ **Fixed gear** (`IS GEAR RETRACTABLE` = 0) → `vle` 0.
- ✓ Max gross weight in the sim 8 807 lb; empty-ish with 1 111 lb fuel — 6 835 lb (11.12).
- ✓ Flaps: `FLAPS NUM HANDLE POSITIONS` = 2 → UP / TO / LAND (`flap_labels`); index 1 = 50 %, index 2 = 100 %
  (`TRAILING EDGE FLAPS LEFT PERCENT`). The `…ANGLE` simvar reads 0 — use PERCENT. The HUD bar called TO "15°".
  Electric flaps: worked with the engine running.
- ✓ Limits from the **flap lever placard** (screenshots 11.12): TO/APR **150 KIAS**, LAND **125 KIAS** → `vfe [150, 125]`.
- ✓ Airspeed indicator: red line ≈ 175 KIAS → `vne 175` (Vmo). Placard: max maneuvering speed 148 KIAS (max weight).
- ✓ G1000 speed references on the PFD: R 70, Y 95 (X, G unset).
- Not verified (POH 208B from memory): takeoff flaps 20° (TO/APR), Vr ~70, climb 95–110 KIAS, cruise TRQ ~1 600–1 800
  ft-lb, approach 85–90 with LAND, Vref ~75–80. Placard: "below icing min speed" sticker — check the number.
- `fuel_low`, `clean_min`, `takeoff_flaps` — not set yet (no source).

## Flying knowledge (numbers from flights)

- None yet. Thrust hints in the window are off (no N1 on a turboprop profile) — give TRQ / prop RPM in chat after the
  first flight's numbers.

## Camera (`views`, `fo look`)

| View | Type:index | What is visible |
|---|---|---|
| `home` | 1:1 | forward, ≈ pilot's view (1:3 is the same) |
| `low` | 1:2 | forward, low over the nose |
| `right` | 1:4 | right seat |
| `pfd`, `switches` | 2:0 | left PFD; LIGHTS / SEAT BELT / PITOT HEAT / ANTI-ICE panel on its left |
| `mfd`, `mcp`, `radio` | 2:1 | MFD (engine page), audio panel, AP panel above |
| `electrical` | 2:2 | battery, generator, starter, ignition, fuel boost — **do not touch** |
| `breakers` | 2:3 | breakers, large ASI, parking brake, dimmers |
| `pedestal` | 2:4 | standby instruments, torque gauge |
| `throttle` | 2:5 | power / prop / condition levers, flap lever, elevator trim |
| `trim` | 2:6 | rudder / aileron trim |

`look 1:0` — the camera does not take it. Crops (full frame 2560×1440):
- ✓ Lights + seat belt + anti-ice switches: `look pfd 360 380 420 880`; wider with anti-ice: `look pfd 0 640 800 760`.
- ✓ AP panel: `look mcp 980 0 1320 240` (HDG APR NAV | FD | XFR | ALT VS FLC | BC BANK AP YD VNV SPD).
- ✓ PFD top (ALT SEL, HDG bug, BARO, NAV/COM): `look pfd 1080 300 1120 560`.
- ✓ Flap lever with placards: `look throttle 1820 520 300 760`. ✓ ASI: `look breakers 2140 110 380 380`.

## Cockpit, events and simvars

- `aircraft/c208/input_events.txt` — 324 input events (11.12). G1000 bezels `AS1000_*_PFD/MFD`, AP panel
  `AUTOPILOT_*` (AP_1, FD_1_MODE, HEADING_MODE, NAV_MODE, APPROACH_BUTTON, ALTITUDE_BUTTON, VS_MODE, FLC_BUTTON,
  VNAV_MODE, YD_BUTTON, BANK_BUTTON, ALTITUDE_100 = ALT knob), anti-ice `DEICE_PITOT_1 / ENGINE_1 / AIRFRAME_1 /
  WINDSHIELD_1`, lights `LIGHTING_LANDING_1/2, TAXI_1, STROBE_1, NAV_1, BEACON_1, WING_1`, skydive door
  `AIRCRAFT_DOOR_SKYDIVE`. Seat belt switch is `INOP_SWITCH_LIGHTS_SEATBELT` (cosmetic).
- Do not touch: `ELECTRICAL_BATTERY_1`, `ELECTRICAL_ALTERNATOR_1`, `ENGINE_STARTER_IGNITION_1`, `ENGINE_IGNITION_1`,
  `FUEL1_CONDITION_LEVER`, `FUEL_PUMP_1`, `FUEL_VALVE_5`, breakers.

### Verified 2026-12-11 on the ground (engine running, parking brake ON, from `fo look` screenshots)

| What | How | Values | Simvar follows? |
|---|---|---|---|
| Landing lights (L + R together) | `lights landing on/off` | switches up = ON | yes (`LIGHT LANDING`) |
| TAXI/RECOG | `lights taxi on/off` | up = ON | yes |
| Strobe, NAV, BCN | `lights strobe on/off` (nav, beacon were on) | up = ON | yes |
| Seat belt sign | `seatbelt on/off` | ✓ simvar, the switch does **not** move (INOP model) | yes |
| Anti-ice | `ice eng`, `ice wing` (PRIMARY fluid → HIGH), `ice ws` | K-events ✓ | yes (`ENG ANTI ICE:1`, `STRUCTURAL/WINDSHIELD DEICE SWITCH`) |
| Pitot heat | AUTO/OFF/MANUAL switch, `PITOT HEAT` = 0 | not tried | — |
| Flaps | `flaps up / to / land` | 0 / 50 / 100 % | yes (`FLAPS HANDLE INDEX`, PERCENT) |
| HDG bug, CRS1, BARO | `bug`, `crs`, `baro qnh` | ✓ PFD shows the same | yes |
| ALT SEL | `alt 3000` — **by knob clicks** (`alt_knob`) | ✓ PFD 3000 | yes (`AUTOPILOT ALTITUDE LOCK VAR:1`) |
| FD | `fd on/off` | ✓ | `AUTOPILOT FLIGHT DIRECTOR ACTIVE` |

- **ALT SEL quirk:** `AP_ALT_VAR_SET_ENGLISH <ft>` adds +1 000 whatever the value; `AP_ALT_VAR_INC/DEC` = ±100.
  So the profile has `alt_knob: true` — `alt` clicks the knob with read-back (≈ 20 clicks for 2 000 ft, a few seconds).
  Probably the same on the C172 G1000 — not checked there.
- Left as found: flaps TO, lights LDG/STROBE/NAV/BCN on, TAXI off, anti-ice off, seat belts off, FD off; ALT SEL 3000
  (was 700), HDG bug 178.

Not verified (needs a flight): AP engage and every mode (HDG, NAV, APR, ALT, VS, FLC, VNV), YD, `vs`/`flc` targets,
stall warning, thrust numbers, `ice` in flight, pitot heat, skydive door.

## FMC / GPS

- G1000 (FMS knob, FPL, PROC, DIRECT-TO on the bezels: `AS1000_*`). No CDU → `fmc` is off. Flight plan — through the
  MFD / EFB by the captain.

## First flight lessons

- …

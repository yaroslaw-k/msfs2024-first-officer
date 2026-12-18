# First officer tools — how it is implemented

Only "how to press and how to read" — common to any aircraft. Who the first officer is and what he does —
in `FIRST_OFFICER.md`. Buttons, events, FMC and pitfalls of a specific type — in `aircraft/<id>/AIRCRAFT.md`.

All commands run from the project folder (its root = the Claude Code working folder). Installation — `README.md`.

## Aircraft types: profiles (`fo_aircraft.py`, `aircraft/`) — since 2026-12-08

```
aircraft/
  cj4/profile.json      numbers for the window: limits, flaps, throttle hints, FMC
  cj4/AIRCRAFT.md       the first officer's knowledge of the type: how to fly it, buttons, verified events
  generic/profile.json  unknown type: everything type-specific is off
  _template/            template for a new type (copy to aircraft/<id>/)
```

- The window picks the profile itself by `TITLE` / `ATC MODEL` from the sim (field `match` — substrings, case-insensitive; for CJ4
  `cj4`, `c25c`). Aircraft change → log line `Самолёт: … (профиль aircraft/…)` (aircraft: … (profile …)); unknown type →
  `[warn] … профиля нет` (no profile).
- `fo aircraft` — what the sim knows about the aircraft (TITLE, ATC MODEL, engine type and count, design speeds
  VS0/VS1/VR/VC) and what is taken from the profile. `fo aircraft <id>` — pin manually (if the name did not match),
  `fo aircraft auto` — back to matching by name. The profile is re-read from disk on every switch.
- `profile.json` fields (all optional; missing field means "unknown / off"):
  `name`, `short` (in the window title), `match`; `engine` (`jet|turboprop|piston|none`, empty — from `ENGINE TYPE`;
  `none` or `ENGINE TYPE` 2 = **glider**: the window stays silent about throttle, DON'T SINK, go-around, automatic gear retraction, lights/YD, FD/ALT SEL/fuel
  after a reposition — details in `aircraft/ls8/AIRCRAFT.md`);
  `flap_labels` (position names by `FLAPS HANDLE INDEX`, `["0","15","35"]` — then `flaps 15` works);
  `vle`, `vfe` (per position 1..n) — speed warnings and automatic flap retraction at VFE; `vne` — VNE/Vmo by IAS,
  kt: «OVERSPEED» 5 kt before it while accelerating (since 09.12; C172 163, LS8 151, 737 and CJ4 not yet — not from a placard);
  `clean_min`, `fuel_low`; `mach_changeover`, `changeover_alt` — IAS↔Mach advice; `climb_n1_min`, `climb_hint`,
  `level_off_hint`, `cruise_n1_hints` — throttle hints for a type without autothrottle; `auto_flaps` — the window retracts flaps itself (false
  for a type with staged retraction, 737); `fmc_event` — input event name of an FMC key, `{}` = the key (`FMC_CJ4_1_{}`,
  `FMC_EV_{}_1`), `fmc_keys`/`fmc_chars` — custom layout (word/character → key; empty — CJ4 layout); `buttons` — cockpit buttons of the type for `fo btn <name> [value|on|off]`
  (word → `"EVENT"` or `["EVENT", value]`, value = the ON position; `on` — that value, `off` — the opposite: 0↔1, 2→0, so
  inverted 737 switches also work correctly; `fo btn` — list; `fo btn EVENT_NAME 1` — any event);
  `lights` — light switches of the type (`{"landing": {"on": [["EVENT", 1], …], "off": [...]}}`): then `fo lights`, the window routine and
  landing lights at FL100 press these instead of K-events, and do not check simvar `LIGHT *` (737: light K-events do not work, the simvars lie);
  `views` — cockpit camera views for `fo look` (word → `[type, index, "what is visible"]`, `home` is mandatory);
  `autothrottle` — the type holds the MCP speed itself (737): the below-FL100 warning is quiet while the AP speed target is within
  the limit, and names the MCP speed instead of "throttles back"; `alt_event` — input event of the MCP altitude window (737
  `FCC_ALTITUDE_SEL`: there the K-event `AP_ALT_VAR_SET_ENGLISH` moves only the simvar, the MCP keeps the old value and the AP
  levels there — KSFO 09.12); `nr_green` / `vne_per_1000` — helicopter rotor green arc and VNE drop; `vtol` — an airplane that hovers (Midnight eVTOL): a hover with no speed is real data, not a loading (it gave «ДАННЫЕ НЕВАЛИДНЫ» and a false «ПЕРЕНОС»), callouts by the helicopter rules (no GO AROUND / minimums, touchdown recorded), no «проверь триммер» after an AP disconnect (fly-by-wire, the trim simvar sits at −100 %); `fcu_steps` — the AP panel takes only knob clicks (A320neo): `hdg`/`bug`, `alt`, `spd` click with read-back, up to ~10 s; `alt_knob` — only ALT SEL is clicked like that (C208 G1000: `AP_ALT_VAR_SET_ENGLISH` adds 1 000 whatever the value); `alt_slot` 3 — the MCP altitude window is `AUTOPILOT ALTITUDE LOCK VAR:3` (747): `alt` writes it and ALT SEL
  is read from it; `ice`, `seatbelts` — anti-ice / seat belt sign as panel switches, same format as `lights`
  (`ice`: `eng`/`wing`/`ws`); `takeoff_flaps` — detents a takeoff is allowed with (labels) → «TAKEOFF CONFIG» in the window;
  `v1 vr v2 vt vref` — default values.
- A broken `profile.json` (bad JSON, unknown field) is skipped with `[warn] Профиль пропущен: …` at the window start — the other
  types and the window keep working.
- `fo_settings.json`: general window settings at the top, V-speeds — per type in `"aircraft": {"cj4": {...}}`.
  Type limits are not written to the settings — only to `profile.json`.
- Only what was verified in flight goes into the profile. Guesses — into `AIRCRAFT.md`, marked "not verified".
- For an unknown type (generic): no VFE/VLE and no automatic flap retraction, no "low speed", no throttle/Mach hints and no FMC;
  80/V1/ROTATE callouts are silent until `fo v` is set. Everything else (RA callouts, SINK RATE, DON'T SINK, fighting the AP, skip,
  BARO, routine, 250 below FL100) works. Engine line in `state`: N1 / TRQ+NG+ВИНТ (prop RPM, since 12.12 — `GENERAL ENG RPM` on a turboprop is the gas
  generator, 30 000+ on the Draco, and hid a prop at its red line) / RPM+MP depending on engine type.

## Link to the aircraft: CLI `fo`

Only via `fo.cmd`. The copilot window (`fo-window.cmd`) must be running — it is the link to the sim.

```powershell
.\fo.cmd state                              # PowerShell
.\fo.cmd "hdg 270; alt FL120; flc 250"
./fo.cmd state                              # Git Bash (export PYTHONIOENCODING=utf-8)
```

- Several commands — one quoted line separated by `;`.
- «Окно второго пилота не запущено» (copilot window not running) → start it:
  `Start-Process .\fo-window.cmd -WorkingDirectory (Get-Location)`
- «нет данных от симулятора» (no data from the simulator) / «ДАННЫЕ НЕВАЛИДНЫ (позиция 0/90)» (data invalid, position 0/90) —
  the sim is in the menu or loading, wait.
- Result of each command: `✓` — confirmed by reading back from the sim, `?` — sent, not confirmed, `✗` — not accepted.
  On `?`/`✗` — try an alternative (another `event`, input event) and tell the captain honestly.
- After editing `fo_daemon.py`/`copilot.py`, restart the window (breaks the link for ~5 s) — only on the ground or with the captain's consent.
  Offline logic check: `.venv\Scripts\python.exe tests\test_advisor.py`.

### Commands (`fo.cmd help` — full list)

- AP: `ap on|off`, `fd on|off`, `yd on`, `hdg 270 [L|R]` (bug + HDG mode; for a turn > 45° with AP on, the window itself keeps
  the bug 45° ahead of the heading in the correct direction until it arrives; `L`/`R` — force the direction; it gives up if the bug
  was turned by hand or a new `hdg`/`bug` arrived), `bug 270` (bug only), `alt 12000`/`alt FL250` (on a type with `alt_event` — also the MCP window),
  `alt hold`, `vs -1500`, `flc 250` / `flc M0.72` (engage FLC and set the target), `spd 250` (AP on IAS),
  `mach 0.72` (AP on Mach), `nav`, `nav fms|vor`, `apr`, `crs 270`.
  `ap on` and `btn cmda|cmdb` check `AUTOPILOT MASTER` 2.5 s later: «✗ AP отключился через N с» = it dropped (09.12 on the 737:
  CMD A on a hand-flown final dropped after 6 s). A disconnect nobody asked for (not `ap off`/`btn apdisc`/`ap_guard`) is a
  `[warn] AUTOPILOT DISCONNECT — AP отключился сам …` with voice — after it the captain is hand-flying: trim, and on the 737 the
  A/T adds thrust and pitches the nose up.
- Radio: `com1 118.5`, `com1 stby 121.8`, `swap com1`, `nav1 110.3`, `xpdr 7000`, `xpdr stby|on|alt|off` (simvar `TRANSPONDER STATE:1`, ✓ 737 09.12), `baro std|qnh|1013`.
- Transition: `ta` — what is in use; `ta 18000 [FL180]` — for this session; `ta auto` — back. By default: North America
  18 000 / FL180, Australia 10 000 / FL110 (by position), elsewhere the window setting (5 000 / 7 000). The routine's BARO STD/QNH
  and the reposition check use it.
- Systems: `ice eng|wing|ws|all on|off` (profile `ice` → panel switches), `belts on|off` (profile `seatbelts`), `gear up|down`, `flaps up|15|35`, `spoilers on|off|arm`, `pbrake on|off`,
  `lights landing taxi strobe nav beacon logo on|off`.
- Window automation: `auto on|off` (gear, flaps, landing lights by phase), `routine on|off` (BARO at TA/TL, YD/STROBE/NAV
  after takeoff, LDG/TAXI after landing; log shows `Сам › …` (done by itself), result `[say] … сделано` (done) or
  `[warn] … не вышло` (failed)).
- Callouts: `v V1 VR V2 [VT]` (VT — flap retraction speed from TAKEOFF REF, `auto` retracts flaps by it), `vref 110`, `min 200`.
- Voice and window: `say <text> | <english phrase>` (to the window + aloud in English, voice David; without `| …` Irina reads the Russian),
  `voice on|off|en|ru|test`, `log 20` (this session only).
- **`fo_log.txt` keeps every session**, and its lines have only the time. A session starts with `===== YYYY-MM-DD сессия =====`;
  search only after the last marker (09.12 I quoted "trim +70%" from another day's flight). Prefer `fo log N`.
- Exploration: `get "SIMVAR" unit` (incl. `L:`), `get "ATC ID" string`, `setvar "L:VAR" unit value`, `event NAME [value]`.
- FMC (left): `fmc <keys>` — idx, fpln, legs, perf, dir, dep, exec, clr, next, prev, msg, tun, l1..l6, r1..r6
  (no PROG key); `fmc type TEXT`; `fmc direct WPT [exec]` (not verified, did not work without a flight plan).
- **Reading the FMC: `fmc read` (= `shot fmc`)** → `shots\fmc.png`, then Read. The window finds the left FMC screen in the frame itself
  (`fo_fmcread.py`: lower dark rectangles of the cockpit view), wherever the camera is; crop ×2, colours preserved.
  `fmc read r` — the right one. Handy right after keys: `fmc "perf; l3"` → `fmc read`. Will not find it if the FMC is covered
  by subtitles/a window or the view is not from the cockpit — then `shot full`. No text: Windows OCR cannot read the CJ4 FMC font
  (verified 07.12: «TAKEOFF REF» → «T AKE OFF», digits garbage), I read the image myself.
- Screenshot: `shot full|X Y W H` → `shots\*.png`, then Read. **Also in the background:** sim in front — from the screen,
  sim behind other windows — `PrintWindow` of the sim window only (`fo_shot.grab_sim`), other windows do not get into the frame. Minimized or
  returned a black frame — refused. Still never take my own full-screen screenshots.
- **I look myself — `fo look <view>`.** The sim camera moves to a cockpit view from the
  profile (`views`), screenshot after 2.5 s, camera returns to where it was. Without a crop — the whole frame at half size
  (`shots\look_<view>.png`, 1280×720 — CDU and switches are readable); `look cdu X Y W H` — crop at full resolution.
  `fo look` — list of views and where the camera is now; `look 2:3` — type:index directly; `stay` — leave the camera there.
  **In the air below 2 500 ft RA — refused** (do not take the captain's view away on approach); `force` — only if he asked himself.
  `fmc read` looks through the `cdu` view itself if the CDU is not in the frame. How it works: simvar `CAMERA VIEW TYPE AND INDEX:0/1`
  (settable): type 2 — cockpit quick views (quickview), stable; type 1 (instrument views) is unstable on the 737; type 0
  (free pilot view) cannot be set — if the captain's camera was in it, it returns to `home`. A write of the type is often ignored
  (Draco X 12.12: 2:1 → 1:1 never took); `set_camera` goes through another index first (index 3 → type → index), which works. Zoom and `VIEW_RESET` have no effect.
  New type: go through `look 2:0` … `look 2:9` (`CAMERA VIEW TYPE AND INDEX MAX:1` — how many views) and record `views`.

### `state` and simvar quirks

- `GPS WP *`, «След. точка» (next waypoint), «До назначения» (to destination), XTK/DTK in `state` — from the **sim's GPS (ATC) flight plan**,
  not from the aircraft FMS. May not match the FMC, especially after a skip (07.12: «LSGK 79.8 nm» while we were over the airfield).
  Trust coordinates, RA and the FMC/MFD screen.
- `state` «HDG 250° → NAV взвед.» — NAV only armed. «NAV (FMS) XTK 1.6nm?» — track not captured, not converging.
- Below FL100 the window warns already from 240 kt — with FLC 240 this is noise.
- When FLC is engaged the autopilot takes the current speed as target — so `flc X` engages the mode first, then the target.
  FLC does not engage on the ground.
- 07.12 (LIMW): bug 153 → 085 in one go — the AP turned **the long way** (right through south, over the slope).
  Fixed: `hdg` keeps the bug ahead of the heading (see commands). **Not yet verified live** — check on the first flight.
- 07.12: the Claude Code permission classifier (auto mode) **blocked `alt hold`** during a terrain threat without a captain's command.
  Changing the vertical mode on my own initiative may not go through — then voice only.
- Fixed 07.12: `routine` set BARO STD when the AP was **levelling off** at the transition altitude (EYPP: ALT SEL 5 000 = TA,
  overshoot by tens of feet → STD, the AP would have gone ~430 ft higher). Now STD only if ALT SEL is above TA + 500.
- «Обледенение, ice eng on?» (icing, ice eng on?) at TAT +9…+10 °C in cloud — **not a glitch**: per SOP engine anti-ice ON at TAT ≤ +10 °C
  and visible moisture (07.12 I wrongly called it false).
- Since 12.12, a skip that leaves the aircraft in the air below 10 000 ft makes the window turn the landing lights on itself
  (with `auto` on). Before this fix both of that day's approaches were flown with LDG off: the skip jumps over the
  10 000 ft crossing that normally switches them on.
- After a skip «ЧЕК после переноса» (post-reposition check) now says «AP в NAV — ведёт по плану сима (курс …), нужен HDG»
  (AP in NAV — following the sim plan (heading …), HDG needed).
- Window glitches 07.12 (LIMC→OJ38), to fix: «NAV ВКЛ, линия > 1 nm и не сближаемся» (NAV on, track > 1 nm and not converging)
  false on SID turns — XTK from the sim plan, not the FMS; «обледенение, ice eng on?» at SAT < −40 °C (per SOP may be off); `ap_guard`
  did not catch a manual descent with AP in ALT HOLD (trim +68%). `flaps 15` with engines not running — ✓, but the flaps did not extend
  (no hydraulics), later they were at 0 — set them after engine start.
- After landing `state` «След. точка» shows the sim plan destination (`OJ38 64.3 nm`) — so before the skip
  `GPS WP NEXT/… ` of the last waypoint can give the destination coordinates. Try it in advance.
- `AP OFF при борьбе` (AP off when fighting the controls; `ap_guard`, by `YOKE X/Y POSITION`): 07.12 triggered as
  «AP ВКЛ, а штурвал отклонён» (AP on, yoke deflected) and disconnect. No false triggers observed.

## Flying it myself: `fo_fly.py` (since 12.12, Draco X)

Only when the captain handed over the aircraft («самолёт твой», «можешь сам взлететь»). A closed loop with its own
SimConnect connection (~30 Hz) — the chat lags by seconds, so stick and rudder can only be flown from a script.
`.venv\Scripts\python.exe -u fo_fly.py takeoff [--torque 90] [--pitch 8] [--vs 700]` in the background, output to a file;
stop — create `.fo_fly_stop` (on the ground: idle, brakes, parking brake; in the air: leaves the AP as it is).
It learns the rudder sign itself (pulse at 3–10 kt), holds the runway line, rotates from 40 kt, engages the AP at 25 ft AGL
(HDG runway, VS, YD), flaps up by steps, ends at 800 ft AGL. Tuned on one type (Draco X): flaps, torque and the takeoff
power numbers are that type's; check before using on another. No landing mode yet. Axes: `AXIS_*_SET` value is inverted
(−8000 → position +0.49), elevator negative = nose up; `PLANE BANK DEGREES` negative = right bank.

## Player settings (`fo settings`, `fo set`)

`fo settings` — minimal settings with hints; `fo set <key> <value>` — change (saved to
`fo_settings.json`, applied immediately, voice input restarts itself). Edit the file by hand only with the window closed
(the window overwrites it with its own values).

| Key | Values | What |
|---|---|---|
| `language` | `ru` \| `en` | FO language in chat and in `say` (the window and its log are Russian-only for now) |
| `voice` | `on` \| `off` | speak aloud |
| `voice_lang` | `en` \| `ru` | language of spoken advice (`say … \| english`); altitude callouts are always in English |
| `voice_en`, `voice_ru` | Windows voice name | which voice to use; list: `Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices().VoiceInfo.Name` |
| `listen` | `ptt` \| `always` \| `off` | voice input: hold a key / always listen / off |
| `ptt_key` | key name | for `ptt`, default `left ctrl` (names from the `keyboard` library) |
| `mic` | number \| `default` | microphone (`.venv\Scripts\python.exe fo_voice.py --devices`) |
| `vad_level` | number | for `always`: speech threshold (600) |
| `headphones` | `on` \| `off` | for `always`: `on` — in headphones, every phrase goes through; `off` — speakers, the window's own echo is dropped |

## Captain's voice input (`fo_voice.py`)

`listen ptt`: the captain **holds the key (left Ctrl), speaks, releases**; `listen always`: just speaks → → text in the window and in `fo_log.txt` as the line
`[voice] КВС (голос) › <текст>` (captain (voice) › <text>) → I receive it via the log monitor (filter with `\[voice\]`, see "Monitoring").
A voice command = a chat command. There is no quick parsing in the window: I decide everything.

**Input mode — `listen`** (`fo settings`, `fo set listen …`): `ptt` — hold a key (default), `always` — listens
all the time, no key, `off` — no voice input. In `always` a phrase is delimited by a loudness threshold (`vad_level`, default
600, plus adaptation to background noise): start — 200 ms loud, end — 800 ms of silence, under 400 ms of speech — noise. While
the window is speaking itself (estimated from phrase length, file `.fo_tts_until` — it also holds what was said in the last 20 s), the
microphone **keeps recording**, and a phrase heard then is dropped only if its text is the window's own speech (`Голос: эхо окна,
пропускаю: …`). Until 09.12 the mic was muted instead — in a stream of warnings on a hand-flown approach «speedbrakes» was lost.
`fo set headphones on` — the captain is in headphones: no echo check at all. Better
with headphones: sim sound from speakers produces garbage phrases and extra recognition requests. Picks up noise — `fo set vad_level 1200`,
does not hear — `400`. Offline detector tests: `tests\test_voice.py`.

- The window itself starts `fo_voice.py` as a child process without a console (if `vosco-key.txt` is not empty and `listen` is not `off`).
  `fo ptt` — status, `fo ptt restart` / `ptt off` / `ptt on`. Restarting voice **does not break** the link to the sim —
  OK in flight. If it crashed — window shows `Голосовой ввод остановился … — «ptt restart»` (voice input stopped), errors in `fo_voice_err.txt`.
- Recognition: Vosco Voice Analysis API, streaming mode (`POST /api/v1/audio/sessions` + WebSocket
  `/api/v1/audio/stream/{id}`, PCM 16 kHz mono, `features: {transcription: true}`). Key — `vosco-key.txt`
  (in .gitignore, do not print; without the key voice input is off, everything else works). Language is detected automatically; numbers arrive as digits
  («Курс 270.» (heading 270), «Высота 5000, скорость 240.» (altitude 5000, speed 240)).
- Latency: opening a session takes ~3 s, so one session is kept open in advance (keepalive 25 s, refresh
  every 5 min). From releasing Ctrl to text — 1.5–3.5 s (verified 08.12 on synthesized speech). The response does not wait for
  the server's final snapshot (that is another +4–5 s) — the text is taken when the `is_final` line has reached the end of speech.
- Signals: high beep — recording started, low — released, long low — error/empty (details in the window `Голос: …` (voice: …)).
- **08.12, first flight with voice:** PTT was silent — `keyboard` names left Ctrl `ctrl` (right — `right ctrl`), while
  the comparison was with `left ctrl`; now `left X` also matches `X`. Also an orphaned `fo_voice.py` from a previous
  window was hanging around (parent died, it lived on) — on "voice isn't working" check `Get-CimInstance Win32_Process` for extra
  `fo_voice.py` (normal — a pair: venv launcher + python). **Fixed 09.12:** the window starts it with `--parent <pid>`, and it exits
  ~2 s after the window is gone (it happened again 09.12 — every phrase came twice).
- Failures 08.12: of ~31 phrases, 5 — `transcription_unavailable` (per Vosco docs: recognizer unavailable/refused/
  dropped the stream, audio was received), 1 — `no close frame` (network), DNS `getaddrinfo failed` on session open
  every few minutes. Now: session open — 3 attempts; on any phrase error the recorded audio is sent again
  to a new stream (+3–5 s). Since 09.12 the window shows it as `Голос: распознаю ещё раз… (transcription_unavailable, поток
  открыт N с назад)` — not a failure, the phrase usually follows (09.12: 7 of ~35 phrases, none lost); only `не распознано: …` is a
  loss. The warm stream is renewed every 5 min (was 10); the stream age in that line is there to see whether old warm streams are
  the ones that fail. Sessions are opened with `on_limit: takeover`
  — a second Vosco client on the same key will kick out our warm stream.
- Recognition confuses words: «нафчуть перве» (= «NAV… чуть правее/левее», "NAV… a bit right/left"), «предки»/«підбрейк» (= спидбрейк, speedbrake),
  «Este» (= «есть», "got it"), «iOS» (= ILS), «Таксі» (taxi) — interpret by meaning and phase, ask again about doubtful numbers.
- **Window header (since 12.12):** after «связь OK» — the mic: `мик выкл`, `мик всегда · слушаю` / `мик по CTRL · готов`,
  `● слышу` (a phrase is being recorded), `ЗАГЛУШЕН (CTRL)` (mute key held in `always`), `мик ✗ не работает` (the voice
  process died — «ptt restart»). `fo_voice.py` writes the state to `.fo_mic_state`.
- **Mute in `always` (fixed 12.12):** Ctrl beeped but phrases still got through — Ctrl only dropped the phrase being
  recorded, and a phrase that had already ended was still being recognized and its text came 1.5–3.5 s later. Now a
  phrase is dropped if the key went down at any moment after it started (log: `микрофон был выключен …, пропускаю`).
- Press < 0.35 s — ignored. Another key pressed while Ctrl is held (Ctrl+C etc.) — recording is cancelled, it is
  a shortcut, not speech. Maximum 30 s.
- Key and microphone — in `fo_settings.json`: `"ptt_key": "left ctrl"` (name from the `keyboard` library),
  `"mic": null` (system default; number from `.venv\Scripts\python.exe fo_voice.py --devices`).
- Test without the window: `fo_voice.py --print` (hold Ctrl, text to console); `fo_voice.py --wav x.wav [--rt]`
  (WAV 16 kHz mono); `FO_VOICE_DEBUG=1` prints stream snapshots. Manually into the log: `fo heard <text>`.
- If the sim runs as administrator and the window does not, Windows will not let it catch keys in the sim window — run both the same way.

## MSFS 2024 input events (`fo_input.py`)

Cockpit buttons (B: events) of any aircraft, own SimConnect connection. Needs `sdk\SimConnect.dll` from the MSFS 2024 SDK (not in git;
how to get it — README).

```powershell
.venv\Scripts\python.exe fo_input.py ""            # all events of the aircraft (~425)
.venv\Scripts\python.exe fo_input.py PITOT         # search by substring
.venv\Scripts\python.exe fo_input.py press NAME 1  # set a value
```

- No reading of values — verify via simvar or a screenshot.
- Found/verified events of a specific type — in its `aircraft/<id>/AIRCRAFT.md`. On a new type, first of all
  `fo_input.py ""` → save the interesting ones (FMC/CDU, AP, lights, anti-ice, TOGA) into its `AIRCRAFT.md`.

- **Custom (third-party/aircraft-specific) input events may ignore SetInputEvent** (S12-G, 18.12: every Stemme switch and
  lever read 0.0 and nothing moved, while sim-native ones — magneto, flaps, spoilers, gear, fuel pump — worked). Test:
  `fo_input.py get NAME` returns a real value → it is bound and settable; always 0.0 → probably mouse-only.
  `fo_ctltest.py NAME VALUE …` diffs simvars + a noise-masked screenshot per press.
- **Mouse-only controls — computer-use** (grant `flightsimulator2024.exe`; the sim window refuses background clicks, so
  `request_full_control`). Hover 1 s → MSFS tooltip with the control's name and state (read it with `zoom`). Toggles: click;
  multi-position: mouse wheel; levers/handles: `left_mouse_down` → many small `mouse_move` steps (≈20 px, ≈0.12 s apart) →
  `left_mouse_up` — big jumps do not move them. "Hold to lock" in the tooltip is only the MSFS grab hint.
  Pin the camera first (`fo look <view> stay`); `release_full_control` when done. Coordinates per type in its AIRCRAFT.md.

## Monitoring (monitors)

Bash in this environment is Git Bash; `fo.cmd` from bash prints Cyrillic only with `export PYTHONIOENCODING=utf-8`
(otherwise `UnicodeEncodeError: cp1251`). A bare `Start-Sleep`/`sleep` for waiting is forbidden — wait via Monitor or
a background command with an until loop.

- Tail of the window log (primary, keep for the whole flight; the captain's voice also comes through it) — Monitor with the command
  `bash <project folder>/fo_watch.sh` (Git Bash style path, e.g. `/c/games/fo/fo_watch.sh`), `timeout_ms` 1800000.
  Monitor does not live longer than 30 min (tool ceiling) — **on the expiry notification re-arm immediately**.
  The script remembers up to which byte it has read (`.fo_watch_pos`), and a new run first outputs what was missed, marked
  `[пропущено]` (missed) — a voice command spoken during re-arming is not lost. A position older than 5 min is not
  replayed (a new session must not execute old commands) — then from the end of the log. While the script is alive,
  it updates the position every 30 s, so a long silence in the log does not "age" it. Verified 08.12 on a copy of the log.
  `[пропущено] [voice] …` — execute only if the command is still relevant (check `state`).
- Polling simvars in a loop (example — height above ground and speed):
  ```bash
  export PYTHONIOENCODING=utf-8                 # from the project folder
  while true; do ./fo.cmd 'get "PLANE ALT ABOVE GROUND" feet; get "AIRSPEED INDICATED" knots' | grep '=' ; sleep 3; done
  ```
  In `get`, multi-word units (`nautical miles`) are not parsed — use single-word ones (`meters`, `feet`, `seconds`).
- Waiting for an event with one command: background bash `until <condition>; do sleep 3; done; ./fo.cmd state`.
- Own PowerShell scripts for monitoring — in UTF-8 **with BOM** (otherwise PS 5.1 breaks Cyrillic); PS variables are
  case-insensitive.
- The window itself writes `[warn]`: reposition/skip with a summary and «ЧЕК после переноса», ALT SEL 0 with AP on, low fuel (<600 lb),
  icing with anti-ice off, IAS↔Mach changeover, fighting the AP, trim after AP disconnect, speeds (VFE/VLE,
  FL100, low), throttle (CLB in climb, CRU at level-off, N1 ±1% in cruise), COM1/transponder change, «скорость падает» (speed decreasing),
  «NAV ВКЛ, а линия > 1 nm и не сближаемся», «AUTOPILOT DISCONNECT» (AP off without a command), «TAKEOFF CONFIG» (takeoff
  thrust / the roll with flaps outside `takeoff_flaps`). Data frozen > 4 s — warnings paused.
- Since 09.12: «TEN THOUSAND» and the TA/TL calls fire once per crossing (re-armed 300 ft on the other side; before, holding
  10 000 gave three calls and three light switchings a second). RA callouts only with VS < −300 (not in level flight over hills).
  The window setting for landing lights at 10 000 ft is `fl100_lights` (it was `lights`, the same name as the profile's light
  switches, which overwrote it: on the CJ4/C172 the lights were never switched at 10 000).
- Window since 09.12: status grouped in columns; **on the ground GS is large** (yellow > 20 kt, red > 30 kt), in the air the main one is IAS;
  icons in the log: 🎤 captain's voice, 🔊 my `say`, ❗ warnings, 📢 callouts (in `fo_log.txt` the line format is unchanged).
- **Glider (since 09.12):** `state` — variometer (TE/netto m/s, 30 s average, MC, speed to fly, L/D) and «НА БУКСИРЕ» (on tow);
  in the log «ОТЦЕПКА» (release), «ПОДЪЁМ» (lift) / «ПОТОК КОНЧИЛСЯ» (lift ended) by average TE. Simvar `VARIOMETER TOTAL ENERGY/NETTO` — ft/s.
- **Since 09.12 the window shouts «STALL»** by simvar `STALL WARNING` (any type, even without Vref/clean_min in the profile).
- **Since 08.12 the window itself shouts «DON'T SINK»** (from liftoff to 1 500 ft RA, VS < −100) and **«SINK RATE»** (RA < 2 500,
  VS steeper than −(1 500 + 1.4·RA): at 1 300 ft — −3 300). VS is barometric — rising terrain under a climb does not trigger it.
  Reason: in chat I lag by 20–30 s (OJ40 08.12: sink to RA 270, my «PULL UP» came 30 s later, already climbing).
  My own spoken "say" is for advice, not for urgent things: urgent must come from the window.
- `routine` after takeoff now also turns TAXI off (08.12 it stayed on until FL180).

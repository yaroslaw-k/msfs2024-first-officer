# First officer for MSFS 2024

A first officer for Microsoft Flight Simulator 2024, built on [Claude Code](https://claude.com/claude-code).
You are the captain: yoke, throttles, decisions. The first officer runs the autopilot, FMC, radios, lights, gear and
flaps, watches speeds and altitudes, gives throttle and approach-profile hints, and calls out by voice. Give
commands in the chat or by voice.

Two parts:
- **The copilot window** (`fo-window.cmd`): talks to the sim over SimConnect, shows the instruments, speaks callouts
  and warnings, runs its own routine by phase (lights, BARO, gear/flaps). Useful on its own too.
- **Claude Code in this folder**: the first officer itself. Reads `CLAUDE.md` → `FIRST_OFFICER.md`, drives the window
  through the `fo.cmd` CLI, sees the cockpit through screenshots, hears you through the window's log.

Well tested on the Cessna Citation CJ4 (many flights). Partly: Boeing 737 MAX 8 BBJ, Boeing 747-8i (one flight), Guimbal Cabri G2 helicopter (one flight), H125 helicopter (one flight), Cessna 172SP G1000, DG LS8-18
glider. Works with any other aircraft too, just without type limits; how to teach the first officer a new type —
`aircraft/NEW_TYPE.md`.

**Language.** The repository is in English. The first officer talks in English or Russian (`fo set language en|ru`).
The copilot window's own messages and log are Russian-only for now.

## First officer profiles

| Profile | What it is | How to switch |
|---|---|---|
| **Strict** | A real first officer by SOP: does the whole routine, reads checklists, demands limits, calls "GO AROUND" and presses TOGA on an unstabilized approach below 1,000 ft | "strict profile" |
| **Assistant** (default) | Helps you do what you intend: executes commands, names a threat once, never changes the flight path on its own | "assistant mode" |
| **Instructor** | Hardly touches the controls (the window stops retracting gear/flaps itself), explains every phase, prompts the next step and why, debriefs after landing | "instructor mode", "teach me" |

Details — `FIRST_OFFICER.md`.

## Requirements

- Windows 10/11, MSFS 2024.
- Python 3.9+ (tested on 3.9).
- [Claude Code](https://claude.com/claude-code) with a Claude subscription or an API key. On Windows also Git for
  Windows (Git Bash).
- **MSFS 2024 SDK** — only `SimConnect.dll` (for FMC and cockpit buttons). In the sim: Options → General → Developers →
  Developer Mode, then the SDK menu → download and install the SDK. Copy
  `<SDK>\SimConnect SDK\lib\SimConnect.dll` into the project's `sdk\` folder. Without it the window works, but
  `fmc`, `btn` and input events do not.
- Voice input (optional): a Vosco Voice Analysis API key in `vosco-key.txt` in the project root. Without a key you
  give commands in the chat; the first officer still speaks (Windows voices).

## Install

```powershell
git clone https://github.com/yaroslaw-k/msfs2024-first-officer.git
cd msfs2024-first-officer
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
mkdir sdk    # and put SimConnect.dll from the MSFS 2024 SDK there
.venv\Scripts\python.exe tests\test_advisor.py     # offline self-test, no sim needed
```

## Flying

1. Start MSFS 2024 and load a flight.
2. Start `fo-window.cmd` (double-click). The window waits for the sim and picks up the aircraft.
3. Open Claude Code in the project folder (`claude` in a terminal, or the VS Code/Cursor extension) and say "go".
   The first officer connects, names the profile and reports where you are.
4. Then fly as with a real first officer: "set up navigation", "AP on, NAV, FLC 240", "gear down", "flaps 15",
   "skip" and so on. Phrasebook — `FIRST_OFFICER.md`.

## Permissions

Every first-officer command is a `fo.cmd` call. `.claude/settings.json` already allows `./fo.cmd` and `.\fo.cmd`
without prompts. Claude Code's auto mode (Shift+Tab) runs everything else without asking, but its safety classifier
sometimes blocks commands that change the flight path (e.g. spoilers on landing) — it does not know this is a game.
Then the first officer says "please press it yourself". To stop that, add the same allow rules with your absolute
path to `.claude/settings.local.json`.

## Settings

`fo settings` to view, `fo set <key> <value>` to change (or just ask the first officer in the chat):

| Key | Values | What |
|---|---|---|
| `language` | `en` \| `ru` | the first officer's language in the chat |
| `voice` | `on` \| `off` | speak aloud |
| `voice_lang` | `en` \| `ru` | language of spoken advisories; altitude callouts are always English |
| `voice_en`, `voice_ru` | Windows voice name | e.g. `Microsoft Zira Desktop` |
| `listen` | `ptt` \| `always` \| `off` | voice input: hold a key / always listening / off |
| `ptt_key` | key name | for `ptt`, `left ctrl` by default |
| `mic` | number \| `default` | microphone (`.venv\Scripts\python.exe fo_voice.py --devices`) |
| `vad_level` | number | for `always`: speech threshold, 600 by default |

`always` works best with headphones: sim sound from speakers produces false phrases.

## Your personal first officer

The first officer remembers you: your habits, phrases, what you allowed, the flight log. All of it lives in
`CAPTAIN.md` (not in git). To enable: copy `CAPTAIN.example.md` → `CAPTAIN.md` and create `CLAUDE.local.md` with the
single line `@CAPTAIN.md`. Or tell the first officer after your first flight: "create my file".

## Files

| File | What |
|---|---|
| `CLAUDE.md` | entry point for Claude Code |
| `FIRST_OFFICER.md` | the default first officer: profiles, flight phases, authority, lessons |
| `TOOLS.md` | how it drives the window and the sim: `fo` commands, voice, screenshots, monitors |
| `aircraft/<id>/` | type knowledge (`AIRCRAFT.md`) and numbers for the window (`profile.json`) |
| `CAPTAIN.example.md` | template of the personal file |
| `fo_daemon.py`, `copilot.py` | the copilot window (SimConnect, advisor, callouts) |
| `fo.py`, `fo.cmd` | CLI to the window |
| `fo_voice.py` | voice input (push-to-talk / always listen) |
| `fo_input.py`, `fo_shot.py`, `fo_fmcread.py` | cockpit buttons, sim window screenshots, finding the FMC in a frame |
| `IMPROVEMENTS.md` | development history |

## License

MIT — see `LICENSE`.

"""Voice input: push-to-talk (hold Left Ctrl, speak, release) or always-listen (just speak) -> the Vosco API
transcribes it -> the first officer window logs "[voice] <text>" (fo_log.txt), where the chat-side first officer
picks it up with its log monitor. Mode: fo_settings.json "listen": "ptt" | "always".

Started by the window (fo_daemon.py) as a child process; can be run alone for testing:
    .venv\\Scripts\\python.exe fo_voice.py            # push-to-talk, sends to the window
    .venv\\Scripts\\python.exe fo_voice.py --print    # push-to-talk, prints only (no window needed)
    .venv\\Scripts\\python.exe fo_voice.py --print --always   # always-listen, prints only (--level 600)
    .venv\\Scripts\\python.exe fo_voice.py --wav x.wav  # transcribe a 16 kHz mono WAV file
    .venv\\Scripts\\python.exe fo_voice.py --devices  # list microphones

API: Vosco Voice Analysis API, live streaming (POST /api/v1/audio/sessions + WebSocket stream).
Key: vosco-key.txt next to this file (never logged). Settings: fo_settings.json "listen", "ptt_key", "mic",
"vad_level".
"""
import argparse
import asyncio
import json
import os
import queue
import re
import struct
import sys
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.path.join(HERE, "vosco-key.txt")
SETTINGS = os.path.join(HERE, "fo_settings.json")
TTS_FLAG = os.path.join(HERE, ".fo_tts_until")     # the window writes until when it is speaking
MIC_STATE = os.path.join(HERE, ".fo_mic_state")    # we write ready | rec | muted; the window shows it in its header
HTTP = "https://vosco.ai/api/v1/audio"
WS = "wss://vosco.ai/api/v1/audio/stream"
FO_URL = "http://127.0.0.1:47800/cmd"
RATE = 16000
FRAME_MS = 100
FRAME_BYTES = RATE * 2 * FRAME_MS // 1000
TAIL_SILENCE_MS = 600          # sent after release so the recognizer closes the utterance
MIN_HOLD_S = 0.35              # shorter press = accidental tap, ignored
MAX_HOLD_S = 30
FINAL_TIMEOUT_S = 12           # longest wait for the text after the release (server lag is 1-4 s)
RELEASE_PAUSE_S = 1.5          # silence allowed between the last word and the key release
AUDIO_DESC = {"format": "raw", "raw": {"sample_format": "s16", "endianness": "le",
                                       "sample_rate_hz": RATE, "channels": 1}}
FEATURES = {"transcription": True}
DEBUG = bool(os.environ.get("FO_VOICE_DEBUG"))
T0 = [time.time()]


def load_key():
    try:
        with open(KEY_FILE, encoding="utf-8") as f:
            k = f.read().strip()
    except OSError:
        k = ""
    if not k:
        raise SystemExit(f"нет ключа Vosco в {KEY_FILE}")
    return k


def load_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


# ------------------------------------------------------------------ output to the window
class Out:
    def __init__(self, to_window=True):
        self.to_window = to_window

    def _post(self, cmd):
        req = urllib.request.Request(FO_URL, data=cmd.encode("utf-8"), method="POST")
        try:
            urllib.request.urlopen(req, timeout=5).read()
            return True
        except (urllib.error.URLError, OSError):
            return False

    def heard(self, text):
        print(f"[voice] {text}", flush=True)
        if self.to_window and not self._post("heard " + text):
            print("  (окно второго пилота не отвечает)", flush=True)

    def status(self, text):
        print(f"[ptt] {text}", flush=True)
        if self.to_window:
            self._post("ptt status " + text)


def mic_state(state):
    """ready | rec (a phrase is being recorded) | muted (mute key held) -> .fo_mic_state for the window header."""
    try:
        with open(MIC_STATE, "w", encoding="utf-8") as f:
            f.write(state)
    except OSError:
        pass


def read_tts(path=TTS_FLAG):
    """.fo_tts_until: first line - until when the window speaks; then "time<TAB>text" of the last 20 s."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return 0.0, []
    try:
        until = float(lines[0].strip() or 0) if lines else 0.0
    except ValueError:
        until = 0.0
    said = []
    for ln in lines[1:]:
        t, _, x = ln.partition(chr(9))
        try:
            said.append((float(t), x))
        except ValueError:
            pass
    return until, said


def _words(text):
    return re.findall(r"[a-zа-яё]+|\d+", text.lower().replace("ё", "е"))


def is_echo(text, said):
    """The recognized phrase is the window's own speech: every word (but at most one in five of a long phrase)
    was in what the window said in the last seconds. Numbers are neutral: the recognizer writes callouts as
    digits («500»), the window says words. A phrase of numbers only, heard while the window speaks - echo."""
    heard = _words(text)
    if not heard:
        return True
    spoken = {w for _, x in said for w in _words(x)}
    own = [w for w in heard if not w.isdigit()]
    unknown = [w for w in own if w not in spoken]
    return not unknown or (len(own) >= 5 and len(unknown) <= len(own) // 5)


# ------------------------------------------------------------------ one utterance -> text
def _http_json(url, key, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8")).get("error", {})
            msg = f"{err.get('code', '')} {err.get('message', '')}".strip()
        except Exception:  # noqa
            msg = ""
        raise RuntimeError(f"Vosco {e.code} {msg}") from None


def transcript_text(snap):
    lines = sorted(snap.get("transcript") or [], key=lambda t: t.get("start_s") or 0)
    return " ".join((t.get("text") or "").strip() for t in lines).strip()


async def open_stream(key):
    """A session + its open WebSocket, ready for audio. ~3 s, so the push-to-talk keeps one warm."""
    import websockets

    loop = asyncio.get_running_loop()
    body = {"audio": AUDIO_DESC, "features": FEATURES, "on_limit": "takeover"}
    for attempt in range(3):
        # 08.12: the home network dropped DNS for a few seconds every few minutes (getaddrinfo failed)
        try:
            session = await loop.run_in_executor(None, _http_json, f"{HTTP}/sessions", key, body)
            break
        except (urllib.error.URLError, OSError):
            if attempt == 2:
                raise
            await asyncio.sleep(1.0 + attempt)
    ws = await websockets.connect(f"{WS}/{session['session_id']}",
                                  additional_headers={"Authorization": f"Bearer {key}"},
                                  max_size=None, open_timeout=10, close_timeout=1)
    return ws


async def stream_utterance(key, frames, ws=None, kept=None):
    """frames: queue.Queue of PCM byte chunks, None = end of speech. ws: a warm stream from open_stream()
    or None to open one now. kept: a list that collects the audio sent, for a retry on a fresh stream.
    Returns the recognized text as soon as the transcript covering the speech is final (the stream's own
    final snapshot comes ~5 s later and is not waited for)."""
    loop = asyncio.get_running_loop()
    if ws is None:
        ws = await open_stream(key)
    last = {}
    state = {"speech_s": None}
    done = asyncio.Event()

    def settled():
        lines = last.get("transcript") or []
        if last.get("final"):
            return True
        if state["speech_s"] is None or not lines or not all(t.get("is_final") for t in lines):
            return False
        # the last settled word reaches the end of the speech (allowing for a pause before the release)
        return max(t.get("end_s") or 0 for t in lines) >= state["speech_s"] - RELEASE_PAUSE_S

    async def reader():
        try:
            async for msg in ws:
                if isinstance(msg, bytes):
                    continue
                snap = json.loads(msg)
                if DEBUG:
                    print(f"  {time.time() - T0[0]:.2f} seq {snap.get('sequence')} final {snap.get('final')} "
                          f"tr {[(t.get('text'), t.get('is_final'), t.get('end_s')) for t in snap.get('transcript') or []]}"
                          f" speech {state['speech_s']}", flush=True)
                last.clear()
                last.update(snap)
                if settled():
                    break
        except Exception as e:  # noqa  (closed under us)
            if DEBUG:
                print("  reader:", repr(e), flush=True)
        done.set()

    rd = asyncio.create_task(reader())
    try:
        hdr = struct.pack(">qI", 0, FRAME_MS)
        sent = 0
        while True:
            chunk = await loop.run_in_executor(None, frames.get)
            if chunk is None:
                break
            if kept is not None:
                kept.append(chunk)
            for i in range(0, len(chunk), FRAME_BYTES):
                part = chunk[i:i + FRAME_BYTES]
                await ws.send(hdr + part)
                sent += len(part)
        if sent == 0:
            return ""
        silence = bytes(FRAME_BYTES)
        for _ in range(TAIL_SILENCE_MS // FRAME_MS):
            await ws.send(hdr + silence)
        state["speech_s"] = sent / (RATE * 2)
        await ws.send(json.dumps({"type": "close"}))
        if settled():
            done.set()
        try:
            await asyncio.wait_for(done.wait(), FINAL_TIMEOUT_S)
        except asyncio.TimeoutError:
            pass
    finally:
        rd.cancel()
        try:
            await ws.close()
        except Exception:  # noqa
            pass
    warns = [w.get("code") for w in last.get("warnings") or []]
    text = transcript_text(last)
    if not text and "transcription_unavailable" in warns:
        raise RuntimeError("transcription_unavailable")
    return text


def transcribe_pcm(key, pcm, realtime=False):
    q = queue.Queue()

    def feed():
        for i in range(0, len(pcm), FRAME_BYTES):
            q.put(pcm[i:i + FRAME_BYTES])
            if realtime:
                time.sleep(FRAME_MS / 1000)
        q.put(None)

    threading.Thread(target=feed, daemon=True).start()
    return asyncio.run(stream_utterance(key, q))


# ------------------------------------------------------------------ push-to-talk
def beep(freq, ms):
    try:
        import winsound
        threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()
    except Exception:  # noqa
        pass


class PushToTalk:
    """Hold the key -> mic frames go to a live Vosco stream; release -> final text. Another key pressed
    while holding (Ctrl+C etc.) cancels: that was a shortcut, not speech.

    Opening a stream takes ~3 s, so one is kept open in advance ("warm") on an asyncio loop thread,
    with a keepalive every 25 s (the server drops a silent stream after 60 s). A press takes the warm
    stream, or opens a new one if there is none (audio is queued meanwhile, nothing is lost)."""

    KEEPALIVE_S = 25
    WARM_MAX_AGE_S = 300           # renew the warm stream now and then (09.12: 600 s; retries seen - see _utterance)

    def __init__(self, key, out, ptt_key="left ctrl", mic=None):
        self.key, self.out, self.ptt_key, self.mic = key, out, ptt_key, mic
        self.lock = threading.Lock()
        self.active = None          # dict(q=queue, t0=time, cancelled=bool) while held
        self.loop = asyncio.new_event_loop()
        self.warm = None            # (ws, opened_at)
        self.warming = False
        self.fail_streak = 0

    # ---- warm stream (all on self.loop)
    async def _warm_up(self):
        if self.warming or self.warm is not None:
            return
        self.warming = True
        try:
            ws = await open_stream(self.key)
            self.warm = (ws, time.time())
            if self.fail_streak:
                self.out.status("связь с Vosco восстановлена")
            self.fail_streak = 0
        except Exception as e:  # noqa
            self.fail_streak += 1
            if self.fail_streak in (1, 5) or self.fail_streak % 20 == 0:
                self.out.status(f"не открыл сессию Vosco: {e}")
        finally:
            self.warming = False

    async def _take_warm(self):
        w, self.warm = self.warm, None
        if w is None:
            return None
        ws, _ = w
        try:
            await ws.send(json.dumps({"type": "keepalive"}))     # also checks it is still open
            return ws
        except Exception:  # noqa
            return None

    async def _housekeeping(self):
        while True:
            w = self.warm
            if w is not None:
                ws, t = w
                try:
                    if time.time() - t > self.WARM_MAX_AGE_S:
                        self.warm = None
                        await ws.close()
                    else:
                        await ws.send(json.dumps({"type": "keepalive"}))
                except Exception:  # noqa
                    if self.warm is w:
                        self.warm = None
            if self.warm is None and self.active is None:
                await self._warm_up()
            await asyncio.sleep(min(self.KEEPALIVE_S, 5 * 2 ** min(self.fail_streak, 4)) if self.fail_streak
                                else self.KEEPALIVE_S if self.warm else 1)

    async def _utterance(self, a):
        opened = self.warm[1] if self.warm else None
        ws = await self._take_warm()
        if ws is None:
            opened = None
        kept = []
        try:
            try:
                text = await stream_utterance(self.key, a["q"], ws, kept)
            except Exception as e:  # noqa
                # 08.12: 5 of ~30 phrases came back "transcription_unavailable", one died with "no close frame".
                # The audio is still here: send it once more on a fresh stream (costs ~3-5 s, beats "say again").
                if a["cancelled"] or not kept:
                    raise
                # not an error for the captain: the phrase usually arrives 3-5 s later (09.12: 7 of ~35 phrases,
                # none lost; "распознавание недоступно" made him think it was gone). Age of the warm stream is shown
                # to find out whether long-idle warm streams are the ones that fail.
                age = f", поток открыт {time.time() - opened:.0f} с назад" if opened else ""
                self.out.status(f"распознаю ещё раз… ({e}{age})")
                q = queue.Queue()
                for c in kept:
                    q.put(c)
                q.put(None)
                text = await stream_utterance(self.key, q)
        except Exception as e:  # noqa
            if not a["cancelled"]:
                self.out.status(f"не распознано: {e}")
                beep(300, 250)
            return
        finally:
            asyncio.ensure_future(self._warm_up())
        if a["cancelled"]:
            return
        if text and self.muted_since(a["t0"]):
            self.out.status(f"микрофон был выключен ({self.mute_key.upper()}), пропускаю: {text}")
            return
        if text and a.get("echo"):
            _, said = read_tts()
            if is_echo(text, [x for x in said if x[0] >= a["t0"] - 10]):
                self.out.status(f"эхо окна, пропускаю: {text}")
                return
        if text:
            self.out.heard(text)
        else:
            self.out.status("пусто — ничего не распознал")
            beep(300, 150)

    def muted_since(self, t0):
        """Was the mute key down at any moment from t0 until now? PTT has no mute key."""
        return False

    # ---- mic callback: always running, frames are kept only while the key is held
    def on_audio(self, indata, frames, t, status):
        a = self.active
        if a is not None and not a["cancelled"]:
            a["q"].put(bytes(indata))
            if time.time() - a["t0"] > MAX_HOLD_S:
                self.release()

    # ---- key
    def press(self):
        with self.lock:
            if self.active is not None:
                return              # key auto-repeat
            self.active = a = {"q": queue.Queue(), "t0": time.time(), "cancelled": False}
        mic_state("rec")
        beep(1200, 50)
        asyncio.run_coroutine_threadsafe(self._utterance(a), self.loop)

    def idle_state(self):
        return "ready"

    def cancel(self):
        with self.lock:
            a, self.active = self.active, None
        if a is not None:
            a["cancelled"] = True
            a["q"].put(None)
            mic_state(self.idle_state())

    def release(self):
        with self.lock:
            a, self.active = self.active, None
        if a is None:
            return
        mic_state(self.idle_state())
        if time.time() - a["t0"] < MIN_HOLD_S:
            a["cancelled"] = True       # a tap, not speech
        else:
            beep(800, 50)
        a["q"].put(None)

    def run(self):
        import keyboard
        import sounddevice as sd

        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        asyncio.run_coroutine_threadsafe(self._housekeeping(), self.loop)

        # On Windows `keyboard` names the LEFT modifier without a side ("ctrl", "shift", "alt") and the
        # right one as "right ctrl" etc. (08.12: "left ctrl" never matched, PTT was dead).
        ptt_names = {self.ptt_key}
        if self.ptt_key.startswith("left "):
            ptt_names.add(self.ptt_key[5:])

        def hook(ev):
            name = (ev.name or "").lower()
            if name in ptt_names:
                if ev.event_type == "down":
                    self.press()
                else:
                    self.release()
            elif ev.event_type == "down" and self.active is not None:
                self.cancel()       # a shortcut (Ctrl+…), not push-to-talk

        with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=FRAME_BYTES // 2,
                               device=self.mic, callback=self.on_audio):
            keyboard.hook(hook)
            dev = sd.query_devices(self.mic if self.mic is not None else sd.default.device[0])
            mic_state("ready")
            self.out.status(f"готов: держи {self.ptt_key.upper()} и говори (микрофон: {dev['name']})")
            while True:
                time.sleep(1)


class AlwaysListen(PushToTalk):
    """No key: an energy detector cuts the mic into phrases. A phrase starts after 2 loud frames (200 ms,
    with 300 ms of audio before it kept), ends after END_SILENCE_MS of quiet; less than MIN_SPEECH_MS of
    loud audio = noise, dropped. The threshold is max(level, 3 x noise floor); the floor follows the quiet
    background (engine noise through speakers raises it). While the window speaks (.fo_tts_until) the mic keeps
    recording (09.12: muting it lost the captain's commands in a stream of warnings), and a phrase heard then is
    dropped only if its text is the window's own speech (is_echo). Headphones are still the better choice.
    Holding the mute key (ptt_key, Left Ctrl by default) mutes the mic: a phrase in progress is dropped, nothing is
    heard until the key is released (09.12: the captain asked for a way to talk past the copilot)."""

    END_SILENCE_MS = 800
    MIN_SPEECH_MS = 400
    PREROLL = 3

    def __init__(self, key, out, level=600, mic=None, headphones=False, mute_key="left ctrl"):
        super().__init__(key, out, ptt_key="", mic=mic)
        self.mute_key = mute_key
        self.muted = False
        self.mute_at = 0.0          # when the mute key last went down
        self.level = level
        self.headphones = headphones   # the mic cannot hear the window: no echo check at all
        self.noise = level / 3.0
        self.loud = 0               # consecutive loud frames before a phrase starts
        self.quiet_ms = 0
        self.speech_ms = 0
        self.pre = []
        self.tts_check = (0.0, 0.0)  # (checked at, speaking until)

    def tts_busy(self):
        if self.headphones:
            return False
        now = time.time()
        at, until = self.tts_check
        if now - at > 0.2:
            until = read_tts()[0]
            self.tts_check = (now, until)
        return now < until + 0.3

    def on_audio(self, indata, frames, t, status):
        data = bytes(indata)
        n = len(data) // 2
        if not n:
            return
        rms = (sum(x * x for x in struct.unpack(f"<{n}h", data)) / n) ** 0.5
        self.step(data, rms)

    def set_muted(self, muted):
        if muted == self.muted:
            return              # key auto-repeat
        self.muted = muted
        if muted:
            self.mute_at = time.time()
            self.loud, self.pre = 0, []
            if self.active is not None:
                self.cancel()   # the phrase being spoken when the key went down is not for the copilot
        mic_state(self.idle_state())
        beep(400 if muted else 1000, 60)

    def idle_state(self):
        return "muted" if self.muted else "ready"

    def muted_since(self, t0):
        # 12.12: Ctrl beeped but phrases still came through. Ctrl only cancelled the phrase being recorded; a phrase
        # that had already ended (800 ms pause) was being recognized, and its text (1.5-3.5 s later) went through.
        # Now any phrase is dropped if the key went down after it started, up to the moment its text arrives.
        return self.muted or self.mute_at >= t0

    def step(self, data, rms):
        if self.muted:
            return              # muted voice is not background noise either: the floor stays where it was
        thr = max(self.level, 3 * self.noise)
        a = self.active
        if a is None:
            self.pre = (self.pre + [data])[-self.PREROLL:]
            busy = self.tts_busy()
            if rms > thr:
                self.loud += 1
                if self.loud >= 2:
                    self.loud, self.quiet_ms, self.speech_ms = 0, 0, 2 * FRAME_MS
                    pre, self.pre = self.pre, []
                    self.press(pre)
                    if self.active is not None and busy:
                        self.active["echo"] = True
            else:
                self.loud = 0
                if not busy:                                     # the window's voice is not background noise
                    self.noise = 0.95 * self.noise + 0.05 * rms  # the floor follows the quiet background
            return
        if a["cancelled"]:
            return
        if not a.get("echo") and self.tts_busy():
            a["echo"] = True          # the window spoke during the phrase: check the text for its own echo
        a["q"].put(data)
        if rms > thr:
            self.quiet_ms = 0
            self.speech_ms += FRAME_MS
        else:
            self.quiet_ms += FRAME_MS
        if self.quiet_ms >= self.END_SILENCE_MS or time.time() - a["t0"] > MAX_HOLD_S:
            if self.speech_ms < self.MIN_SPEECH_MS:
                self.cancel()
            else:
                self.release()

    def press(self, pre=()):
        with self.lock:
            if self.active is not None:
                return
            self.active = a = {"q": queue.Queue(), "t0": time.time(), "cancelled": False}
        mic_state("rec")
        for c in pre:
            a["q"].put(c)
        asyncio.run_coroutine_threadsafe(self._utterance(a), self.loop)

    def release(self):
        with self.lock:
            a, self.active = self.active, None
        if a is not None:
            a["q"].put(None)

    def run(self):
        import sounddevice as sd

        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        asyncio.run_coroutine_threadsafe(self._housekeeping(), self.loop)
        mute_note = ""
        if self.mute_key:
            try:
                import keyboard
                names = {self.mute_key}
                if self.mute_key.startswith("left "):
                    names.add(self.mute_key[5:])     # `keyboard` calls Left Ctrl just "ctrl" (see PushToTalk.run)

                def hook(ev):
                    if (ev.name or "").lower() in names:
                        self.set_muted(ev.event_type == "down")

                keyboard.hook(hook)
                mute_note = f", {self.mute_key.upper()} держишь — микрофон выключен"
            except Exception as e:  # noqa
                mute_note = f", мут по клавише недоступен: {e!r}"
        with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=FRAME_BYTES // 2,
                               device=self.mic, callback=self.on_audio):
            dev = sd.query_devices(self.mic if self.mic is not None else sd.default.device[0])
            mic_state("ready")
            self.out.status(f"готов: слушаю всегда, просто говори (микрофон: {dev['name']}, порог {self.level}"
                            f"{mute_note})")
            while True:
                time.sleep(1)


def process_alive(pid):
    """Windows: is the process still running (OpenProcess + GetExitCodeProcess)."""
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259    # STILL_ACTIVE
    finally:
        k.CloseHandle(h)


def watch_parent(pid, every=2.0):
    """Exit when the window that started us is gone. 08.12 and 09.12: a fo_voice.py from a closed window lived on,
    and every phrase reached the next window twice."""
    def run():
        while True:
            time.sleep(every)
            try:
                alive = process_alive(pid)
            except Exception:  # noqa  (not Windows / no ctypes: keep running)
                return
            if not alive:
                os._exit(0)

    threading.Thread(target=run, daemon=True, name="parent-watch").start()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true", help="только печатать, в окно не отправлять")
    ap.add_argument("--wav", help="распознать WAV 16 кГц моно и выйти")
    ap.add_argument("--rt", action="store_true", help="--wav в реальном темпе, как с микрофона")
    ap.add_argument("--devices", action="store_true", help="список микрофонов")
    ap.add_argument("--always", action="store_true", help="слушать всегда (без клавиши), как listen=always")
    ap.add_argument("--level", type=int, help="порог речи для --always (по умолчанию vad_level или 600)")
    ap.add_argument("--parent", type=int, help="PID окна: выйти, когда оно закрылось")
    args = ap.parse_args()
    if args.parent:
        watch_parent(args.parent)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa
        pass

    if args.devices:
        import sounddevice as sd
        print(sd.query_devices())
        return
    key = load_key()
    if args.wav:
        import wave
        with wave.open(args.wav, "rb") as w:
            if w.getframerate() != RATE or w.getnchannels() != 1 or w.getsampwidth() != 2:
                raise SystemExit("нужен WAV 16 кГц, моно, 16 бит")
            pcm = w.readframes(w.getnframes())
        t0 = time.time()
        print(transcribe_pcm(key, pcm, realtime=args.rt) or "(пусто)", f"  [{time.time() - t0:.1f} s]")
        return
    cfg = load_settings()
    out = Out(to_window=not args.print)
    try:
        if args.always or cfg.get("listen") == "always":
            AlwaysListen(key, out, args.level or int(cfg.get("vad_level", 600)), cfg.get("mic"),
                         headphones=str(cfg.get("headphones", "off")).lower() in ("on", "true", "1"),
                         mute_key=cfg.get("ptt_key", "left ctrl")).run()
        else:
            PushToTalk(key, out, cfg.get("ptt_key", "left ctrl"), cfg.get("mic")).run()
    except KeyboardInterrupt:
        pass
    except Exception as e:  # noqa
        out.status(f"не запустился: {e!r}")
        raise


if __name__ == "__main__":
    main()

"""Offline tests of the always-listen phrase detector (fo_voice.AlwaysListen.step) — no mic, no network.
Run: .venv\\Scripts\\python.exe tests\\test_voice.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fo_voice  # noqa: E402

fo_voice.mic_state = lambda state: None     # do not touch the live window's .fo_mic_state


class Out:
    def __init__(self):
        self.lines = []

    def heard(self, t):
        self.lines.append(("heard", t))

    def status(self, t):
        self.lines.append(("status", t))


def make(tmp_flag=None):
    al = fo_voice.AlwaysListen("key", Out(), level=600)
    al.events = []

    def press(pre=()):
        al.active = {"q": fo_voice.queue.Queue(), "t0": time.time(), "cancelled": False}
        for c in pre:
            al.active["q"].put(c)
        al.events.append(("press", len(pre)))

    def release():
        al.active = None
        al.events.append(("release",))

    def cancel():
        al.active = None
        al.events.append(("cancel",))

    al.press, al.release, al.cancel = press, release, cancel
    al.tts_busy = lambda: bool(tmp_flag and tmp_flag[0])
    return al


def feed(al, rms, n=1):
    for _ in range(n):
        al.step(b"\0\0" * 10, rms)


def test_quiet_room_never_starts():
    al = make()
    feed(al, 80, 50)
    assert al.events == []


def test_phrase_starts_with_preroll_and_ends_after_silence():
    al = make()
    feed(al, 80, 5)
    feed(al, 3000, 2)
    assert al.events == [("press", 3)], al.events          # 300 ms before the start kept
    feed(al, 3000, 8)                                      # ~1 s of speech
    feed(al, 80, 7)
    assert al.events == [("press", 3)]                     # 700 ms of quiet: still the same phrase
    feed(al, 80, 1)
    assert al.events[-1] == ("release",), al.events


def test_short_click_is_dropped():
    al = make()
    feed(al, 3000, 2)                                      # 200 ms bang
    feed(al, 80, 8)
    assert al.events == [("press", 2), ("cancel",)], al.events


def test_single_loud_frame_does_not_start():
    al = make()
    for _ in range(10):
        feed(al, 3000, 1)
        feed(al, 80, 1)
    assert al.events == []


def test_records_while_window_speaks_and_marks_echo():
    # 09.12: muting the mic while the window spoke lost «speedbrakes» in a stream of warnings
    flag = [True]
    al = make(flag)
    feed(al, 3000, 2)
    assert al.events == [("press", 2)], al.events
    assert al.active.get("echo") is True                  # the text will be checked against the window's speech
    flag[0] = False
    al.active = None
    feed(al, 80, 3)
    feed(al, 3000, 2)
    assert not al.active.get("echo")


def test_echo_filter():
    said = [(0, "five hundred"), (0, "sink rate"), (0, "Скорость 145 и падает, нос чуть ниже — держи 160")]
    assert fo_voice.is_echo("Sink rate.", said)
    assert fo_voice.is_echo("500", said)                  # callouts come back as digits
    assert fo_voice.is_echo("скорость 145 и падает нос чуть ниже", said)
    assert not fo_voice.is_echo("Speed brakes.", said)
    assert not fo_voice.is_echo("sink rate speedbrakes", said)
    assert not fo_voice.is_echo("Курс 270", said)


def test_headphones_never_busy():
    al = fo_voice.AlwaysListen("key", Out(), level=600, headphones=True)
    assert al.tts_busy() is False


def test_noise_floor_raises_threshold():
    al = make()
    feed(al, 500, 200)                                     # steady engine noise just under the level
    assert al.events == []
    assert al.noise > 400
    feed(al, 900, 5)                                       # noise got a bit louder: still below 3 x floor
    assert al.events == [], al.events
    feed(al, 4000, 2)                                      # a voice over it
    assert al.events and al.events[0][0] == "press"


def test_mute_key_drops_phrase_and_ignores_speech():
    fo_voice.beep = lambda f, ms: None
    al = make()
    feed(al, 80, 5)
    feed(al, 3000, 4)                                      # a phrase starts
    assert al.events[0][0] == "press"
    al.set_muted(True)                                     # Ctrl down mid-phrase: dropped
    assert al.events[-1] == ("cancel",), al.events
    n = len(al.events)
    feed(al, 3000, 30)                                     # talking while muted: nothing heard
    assert len(al.events) == n, al.events
    al.set_muted(True)                                     # key auto-repeat: no second cancel
    assert len(al.events) == n
    al.set_muted(False)
    feed(al, 80, 3)
    feed(al, 3000, 2)                                      # heard again after release
    assert al.events[-1][0] == "press", al.events


def test_mute_after_phrase_drops_its_text():
    # 12.12: the phrase ended (800 ms pause), then Ctrl went down while it was still being recognized -> its text
    # must be dropped; a phrase started after the key was released goes through.
    fo_voice.beep = lambda f, ms: None
    al = make()
    t0 = time.time()
    assert not al.muted_since(t0)
    time.sleep(0.01)
    al.set_muted(True)
    assert al.muted_since(t0)                               # key is down now
    al.set_muted(False)
    assert al.muted_since(t0)                               # was down after the phrase started
    time.sleep(0.01)
    assert not al.muted_since(time.time())                  # a new phrase after the release
    ptt = fo_voice.PushToTalk("key", Out())
    assert not ptt.muted_since(t0)                          # push-to-talk has no mute key


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
            n += 1
    print(f"{n} tests passed")

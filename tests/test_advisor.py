"""Offline checks of the first officer's logic (no simulator needed): python -m pytest tests  or  python tests/test_advisor.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fo_daemon  # noqa: E402

fo_daemon.fo_log = lambda kind, text, speak=True, en=None: LOG.append((kind, text))
LOG = []

BASE = dict(on_ground=0.0, lat=52.0, lon=10.0, alt=30000.0, ra=29000.0, vs=0.0, mach=0.70, ias=250.0,
            ap=1.0, ap_alt=30000.0, ap_flc=0.0, ap_in_mach=0.0, ap_mach=0.64, ap_spd=250.0, fuel=4000.0,
            ai_eng1=0.0, ai_eng2=0.0, ai_wing=0.0, ai_ws=1.0, ai_pitot=1.0, tat=-20.0, in_cloud=0.0,
            precip=2.0, ice_pct=0.0, yoke_x=0.0, yoke_y=0.0, trim_pct=10.0, baro_std=1.0, baro=1013.0, qnh=1012.0,
            ap_hdg=0.0, ap_nav=1.0, gps_nav=1.0, ap_apr=0.0, ap_gs=0.0, ap_vs=0.0, ap_alt_hold=1.0)


class FakeFO:
    def __init__(self, aircraft="cj4"):
        self.cfg = fo_daemon.make_cfg(aircraft, {"routine": False})
        self.aircraft = aircraft
        self.state = dict(BASE)
        self.calls = []
        self.executed = []
        import threading
        import types
        self.cmd_lock = threading.Lock()
        self.client = types.SimpleNamespace(state=self.state)
        self.ta_pin = None
        self.ap_on_at = self.ap_off_at = 0.0

    transition = fo_daemon.FirstOfficer.transition

    def execute(self, line, auto=False):
        self.executed.append((line, auto))
        return "✓ " + line

    def g(self, k, d=0.0):
        v = self.state.get(k)
        return d if v is None else v

    modes = fo_daemon.FirstOfficer.modes
    spd_target = fo_daemon.FirstOfficer.spd_target
    engine_kind = fo_daemon.FirstOfficer.engine_kind
    glider = fo_daemon.FirstOfficer.glider
    heli = fo_daemon.FirstOfficer.heli

    def mode(self, name, want=True):
        self.calls.append((name, want))
        self.state["ap"] = 0.0
        return "✓ Автопилот ВЫКЛ"


def run(fo, adv, t, **upd):
    fo.state.update(upd)
    adv.step(dict(fo.state), t)


def texts():
    return " | ".join(t for _, t in LOG)


def test_reposition_altsel0_fuel():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0)
    run(fo, adv, 0.25, lat=34.5, lon=36.5, alt=3700.0, ra=2000.0, ap_alt=0.0, fuel=331.0)
    assert "ПЕРЕНОС" not in texts()          # waits for the values to settle
    for i in range(2, 20):
        run(fo, adv, i * 0.25)
    t = texts()
    assert t.count("ПЕРЕНОС") == 1 and "было" in t, t
    assert "ALT SEL 0" in t and "МАЛО ТОПЛИВА" in t, t


def test_loading_jumps_one_report():
    # flight loading: several jumps in a row (22:31:31-34 in the real log) -> one report, no fuel alarm mid-load
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0)
    t = 0.25
    for alt, fuel in ((19529, 285.0), (28159, 286.0), (34113, 286.0), (41971, 285.0)):
        run(fo, adv, t, alt=float(alt), fuel=fuel, lat=fo.state["lat"] + 1)
        t += 0.25
    run(fo, adv, t, alt=434.0, ra=0.0, on_ground=1.0, ias=0.0, fuel=4993.0, lat=40.0, lon=49.0)
    for i in range(1, 16):
        run(fo, adv, t + i * 0.25)
    out = texts()
    assert out.count("ПЕРЕНОС") == 1 and "на земле" in out and "МАЛО ТОПЛИВА" not in out, out


def test_speed_lowspeed_throttle_atc():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0, alt=5000.0, ra=4800.0, ias=230.0, ap_alt=5000.0)
    assert "лимит 250" not in texts()
    run(fo, adv, 0.25, ias=243.0)
    t = 0.25
    for ias in (215.0, 180.0, 145.0, 110.0, 95.0):     # speed changes < 40 kt per sample (bigger = reposition)
        t += 0.25
        run(fo, adv, t, ias=ias, flaps=2.0, gear=1.0)
    for ias in (130.0, 165.0, 200.0):
        t += 0.25
        run(fo, adv, t, ias=ias, flaps=0.0, gear=0.0, ap_flc=1.0, ap_alt_hold=0.0, ap_alt=30000.0, n1_1=47.0, n1_2=47.0)
    run(fo, adv, t + 0.25, com1=127.9, xpdr=7642.0)
    run(fo, adv, t + 0.5, com1=129.3, xpdr=3031.0)
    t = texts()
    assert "лимит 250" in t and "МАЛАЯ СКОРОСТЬ: IAS 95" in t and "РУД в CLB" in t, t
    assert "COM1 → 129.300" in t and "Ответчик 3031" in t, t


def test_level_off_cru_hint():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0, alt=31800.0, vs=1000.0, ap_alt_hold=0.0, ap_flc=1.0, ap_alt=32000.0, n1_1=90.0, n1_2=90.0)
    run(fo, adv, 0.25, alt=32000.0, vs=200.0, ap_alt_hold=1.0, ap_flc=0.0)
    assert "РУД в CRU" in texts(), texts()


def test_copilot_no_callouts_on_loading_jump():
    LOG.clear()
    import argparse
    cfg = fo_daemon.make_cfg("cj4")
    sim = type("S", (), dict(send=lambda self, n: None, touchdown_fpm=lambda self: 100.0))()
    m = fo_daemon.Monitor(cfg, sim, None)
    base = dict(on_ground=1, ias=0.0, gs=0.0, vs=0.0, alt=100.0, ra=0.0, gear=1, retractable=1, flaps=1,
                ap_alt=5000.0, g=1.0, lights=0)
    m.step(dict(base))
    m.step(dict(base, ias=150.0))           # loading: IAS jumps 0 -> 150 in one sample
    m.step(dict(base, ias=151.0))
    assert not any(k == "call" for k, _ in LOG), LOG


def test_copilot_flap_speed_warns_before_vfe():
    LOG.clear()
    import argparse
    cfg = fo_daemon.make_cfg("cj4")
    sim = type("S", (), dict(send=lambda self, n: None, touchdown_fpm=lambda self: 100.0))()
    m = fo_daemon.Monitor(cfg, sim, None)
    base = dict(on_ground=0, ias=190.0, gs=190.0, vs=-1500.0, alt=3000.0, ra=2800.0, gear=1, retractable=1, flaps=1,
                ap_alt=2000.0, g=1.0, lights=1)
    m.step(dict(base))
    m.step(dict(base, ias=193.0))
    assert not any("предел" in t for _, t in LOG), LOG
    m.step(dict(base, ias=197.0))           # accelerating, 3 kt below VFE 200 / VLE 200
    assert any("предел закрылков 200" in t for _, t in LOG) and any("предел шасси 200" in t for _, t in LOG), LOG


def test_voice_ru_text():
    said = []
    v = fo_daemon.Voices()
    v.enabled = True
    v.ru_v = type("V", (), dict(say=lambda self, t, u=False: said.append(t)))()
    v.ru("‼ Ниже FL100: IAS 243, лимит 250 kt — РУД назад")
    v.ru("AP ОТКЛ. Триммер РВ +82%")
    assert said[0] == "Ниже FL100: скорость 243, лимит 250 узлов , РУД назад", said
    assert said[1] == "автопилот отключён. Триммер РВ +82 процентов", said


def test_voice_english_mode():
    en, ru = [], []
    v = fo_daemon.Voices()
    v.enabled, v.lang = True, "en"
    v.en_v = type("V", (), dict(say=lambda self, t, u=False: en.append(t)))()
    v.ru_v = type("V", (), dict(say=lambda self, t, u=False: ru.append(t)))()
    v.advise("МАЛО ТОПЛИВА: 500 lb", "low fuel, 500 pounds")
    v.advise("Gear down, flaps 35")             # Latin text without a phrase: read as is
    v.advise("Только по-русски")                # no English phrase: Russian voice, David cannot read it
    assert en == ["low fuel, 500 pounds", "Gear down, flaps 35"] and ru == ["Только по-русски"], (en, ru)
    v.lang = "ru"
    v.advise("МАЛО ТОПЛИВА: 500 lb", "low fuel, 500 pounds")
    assert ru[-1].startswith("МАЛО ТОПЛИВА: 500 фунтов"), ru


def test_fmc_key_mapping():
    pressed = []
    fo = fo_daemon.FirstOfficer.__new__(fo_daemon.FirstOfficer)
    fo.fmc_press = lambda names, delay=0.15: pressed.extend(names)
    fo.client = type("C", (), dict(state={"wp_id": "ABC"}))()
    assert fo.fmc(["idx", "l1", "exec"]).startswith("✓")
    assert pressed == ["BUTTON_IDX", "SOFTKEY_L_1", "BUTTON_EXEC"], pressed
    pressed.clear()
    fo.fmc(["type", "ULOO/120"])
    assert pressed == ["KEYBOARD_U", "KEYBOARD_L", "KEYBOARD_O", "KEYBOARD_O", "BUTTON_DIV",
                       "KEYBOARD_1", "KEYBOARD_2", "KEYBOARD_0"], pressed
    pressed.clear()
    assert "MOD" in fo.fmc(["direct", "OGN"])
    assert pressed == ["BUTTON_DIR", "KEYBOARD_O", "KEYBOARD_G", "KEYBOARD_N", "SOFTKEY_L_1"], pressed
    try:
        fo.fmc(["bogus"])
        assert False
    except ValueError:
        pass


def test_nav_label():
    fo = FakeFO()
    fo.state.update(ap_nav=1.0, gps_nav=0.0)
    assert fo.modes()[0] == "NAV"
    fo.state.update(gps_nav=1.0)
    assert fo.modes()[0] == "NAV (FMS)"


def test_fight_then_ap_off_and_trim():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0)
    for i in range(1, 14):
        run(fo, adv, i * 0.25, yoke_y=0.6, trim_pct=55.0)
    time.sleep(0.2)
    assert ("ap", False) in fo.calls, fo.calls
    run(fo, adv, 4.0)
    t = texts()
    assert "борешься" in t and "AP ОТКЛЮЧЁН" in t and "Триммер РВ +55%" in t, t


def test_small_yoke_no_action():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    for i in range(20):
        run(fo, adv, i * 0.25, yoke_y=0.1)
    assert fo.calls == [] and "борешься" not in texts()


def test_icing_and_mach_changeover():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0)
    run(fo, adv, 0.25, in_cloud=1.0, tat=2.0)
    run(fo, adv, 0.5, ap_flc=1.0, vs=1500.0, alt=27000.0, mach=0.645)
    run(fo, adv, 0.75, ap_in_mach=1.0, vs=-1500.0, alt=28000.0)
    t = texts()
    assert "обледенения" in t, t
    assert "переход на Мах" in t and "переход на IAS" in t, t


def test_spd_target_and_ice_line():
    fo = FakeFO()
    fo.state.update(ap_in_mach=1.0, ap_mach=0.72)
    assert fo.spd_target() == "M0.72"
    fo.state.update(ap_in_mach=0.0, ap_spd=240.0)
    assert fo.spd_target() == "240 kt"


def test_sim_data_problem():
    bad = fo_daemon.sim_data_problem
    assert bad(dict(BASE, gs=450.0, tas=450.0, n1_1=88.0, n1_2=88.0)) is None
    # real states from the 2026-12-06 mission load
    assert bad(dict(BASE, lat=-0.0, lon=90.0003, alt=-497574.0, ias=0.0, gs=0.0, tas=0.0))
    assert bad(dict(BASE, alt=-229350.0))
    assert bad(dict(BASE, on_ground=1.0, alt=600.0, ias=0.0, gs=205.0))
    assert bad(dict(BASE, alt=868.0, ra=630.0, ias=338.0, gs=346.0, tas=348.0, n1_1=29.0, n1_2=29.0))
    assert bad(dict(BASE, ias=0.0, gs=0.0, tas=0.0))
    # 2026-12-07 mission crash to menu: frozen "on ground" with IAS 201, GS 0, gear down
    assert bad(dict(BASE, on_ground=1.0, alt=2886.0, ias=201.0, gs=0.0, tas=210.0))
    # real: parked, taxi, idle descent at 250
    assert bad(dict(BASE, on_ground=1.0, alt=600.0, ias=0.0, gs=0.0, tas=0.0)) is None
    assert bad(dict(BASE, on_ground=1.0, alt=600.0, ias=20.0, gs=18.0, tas=20.0)) is None
    assert bad(dict(BASE, alt=2500.0, ra=2000.0, ias=250.0, gs=250.0, tas=260.0, n1_1=30.0, n1_2=30.0)) is None


def test_watch_paused_on_garbage_and_resumed():
    LOG.clear()
    fo = fo_daemon.FirstOfficer.__new__(fo_daemon.FirstOfficer)
    import argparse
    fo.cfg = fo_daemon.make_cfg("cj4")
    fo.client = type("C", (), dict(state=dict(BASE, gs=250.0, tas=400.0, xpdr=7642.0, fuel=5760.0, ap_alt=0.0)))()
    fo.modes = lambda: ("ROLL", "PITCH")
    fo.reset_watch(); fo.data_bad = fo.data_ok_since = fo.bad_snapshot = None
    assert fo.check_data(0.0)
    fo.client.state.update(lat=-0.0, lon=90.0, alt=-497574.0, xpdr=0.0)
    assert not fo.check_data(1.0) and fo.data_bad
    fo.client.state.update(BASE, on_ground=1.0, alt=600.0, ra=0.0, ias=0.0, gs=0.0, tas=0.0, xpdr=7000.0)
    assert not fo.check_data(2.0) and not fo.check_data(6.0)   # settling
    assert fo.check_data(7.5) and fo.data_bad is None
    t = texts()
    assert "Мусорные" in t and "возобновлено" in t and t.count("ПЕРЕНОС") == 1, t


def test_no_atc_note_for_squawk_from_or_to_zero():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0, xpdr=7642.0)
    run(fo, adv, 0.25, xpdr=0.0)
    run(fo, adv, 0.5, xpdr=7000.0)
    assert "Ответчик" not in texts(), texts()
    run(fo, adv, 0.75, xpdr=2000.0)
    assert "Ответчик 2000" in texts(), texts()


def make_fo(state):
    import argparse
    fo = fo_daemon.FirstOfficer.__new__(fo_daemon.FirstOfficer)
    fo.cfg = fo_daemon.make_cfg("cj4")
    fo.client = type("C", (), dict(state=dict(state)))()
    fo.modes = lambda: ("ROLL", "PITCH")
    fo.reset_watch()
    fo.data_bad = fo.data_ok_since = fo.bad_snapshot = None
    return fo


def test_alt_slot_profile():
    # 747 11.12: the MCP window is altitude slot 3, the plain simvar (slot 1) is something else
    fo = make_fo(dict(BASE, ap_alt=5000.0, ap_alt3=10300.0))
    fo.cfg = fo_daemon.make_cfg("b748")
    fo.apply_alt_slot()
    assert fo.client.alias == {"ap_alt": "ap_alt3"}, fo.client.alias
    sent = []

    def set_once(name, unit, v):
        sent.append((name, v))
        fo.client.state["ap_alt"] = float(v)
    fo.client.set_once = set_once
    fo.wait_for = lambda pred, t=1.0: pred(fo.client.state)
    import threading
    fo.cmd_lock, fo.fresh, fo.detect_aircraft = threading.Lock(), (lambda: True), (lambda: None)
    res = fo.execute("alt 12000")
    assert sent == [("AUTOPILOT ALTITUDE LOCK VAR:3", 12000)] and res.startswith("✓"), (sent, res)
    fo.cfg = fo_daemon.make_cfg("cj4")
    fo.apply_alt_slot()
    assert fo.client.alias == {}


def test_fcu_steps_clicks_the_knob():
    # A320neo V2 11.12: *_VAR_SET is ignored, only single knob clicks move the FCU windows
    import threading
    fo = make_fo(dict(BASE, ap_alt=11000.0, hdg_bug=352.0, ap_spd=100.0, ap_in_mach=0.0, on_ground=1.0))
    fo.cfg = fo_daemon.make_cfg("a320neo")
    assert fo.cfg.fcu_steps
    sent, st = [], fo.client.state
    step = {"HEADING_BUG": ("hdg_bug", 1), "AP_ALT_VAR": ("ap_alt", 1000), "AP_SPD_VAR": ("ap_spd", 1)}

    def send(name, value=0):
        sent.append(name)
        stem, _, way = name.rpartition("_")
        if stem in step and way in ("INC", "DEC"):
            key, n = step[stem]
            st[key] += n if way == "INC" else -n
            if key == "hdg_bug":
                st[key] %= 360
    fo.send, fo.chase_id, fo.KNOB_SLOW = send, 0, 0
    fo.wait_for = lambda pred, t=1.0: pred(st)
    fo.cmd_lock, fo.fresh, fo.detect_aircraft = threading.Lock(), (lambda: True), (lambda: None)
    res = fo.execute("bug 4")
    assert res.startswith("✓") and st["hdg_bug"] == 4 and sent == ["HEADING_BUG_INC"] * 12, (res, sent)
    assert fo.execute("alt 8000").startswith("✓") and st["ap_alt"] == 8000
    assert fo.execute("spd 95").startswith("✓") and st["ap_spd"] == 95
    sent.clear()
    res = fo.execute("alt 8400")                        # the knob is on 1000: stop, do not hunt, say so
    assert res.startswith("?") and len(sent) < 6 and st["ap_alt"] in (8000, 9000), (res, sent)
    assert "AP_ALT_VAR_SET_ENGLISH" not in sent
    fo.send = lambda name, value=0: sent.append(name)   # dead knob: one click, then give up
    sent.clear()
    assert fo.execute("bug 90").startswith("?") and len(sent) == 1, sent


def test_alt_knob_clicks_only_the_altitude():
    # C208 G1000 11.12: AP_ALT_VAR_SET_ENGLISH adds 1 000 whatever the value; INC/DEC = ±100; HDG takes SET
    import threading
    fo = make_fo(dict(BASE, ap_alt=700.0, hdg_bug=178.0, on_ground=1.0))
    fo.cfg = fo_daemon.make_cfg("c208")
    assert fo.cfg.alt_knob and not fo.cfg.fcu_steps
    sent, st = [], fo.client.state

    def send(name, value=0):
        sent.append(name)
        if name in ("AP_ALT_VAR_INC", "AP_ALT_VAR_DEC"):
            st["ap_alt"] += 100 if name.endswith("INC") else -100
        elif name == "HEADING_BUG_SET":
            st["hdg_bug"] = float(value)
    fo.send, fo.chase_id, fo.KNOB_SLOW = send, 0, 0
    fo.wait_for = lambda pred, t=1.0: pred(st)
    fo.cmd_lock, fo.fresh, fo.detect_aircraft = threading.Lock(), (lambda: True), (lambda: None)
    res = fo.execute("alt 3000")
    assert res.startswith("✓") and st["ap_alt"] == 3000 and sent == ["AP_ALT_VAR_INC"] * 23, (res, sent)
    sent.clear()
    assert fo.execute("bug 230").startswith("✓") and sent == ["HEADING_BUG_SET"], sent


def test_frozen_data_pause_then_quiet_resume():
    # sim paused / crashed to the menu in flight: the last frame keeps coming, bit-identical
    LOG.clear()
    fo = make_fo(dict(BASE, gs=400.0, tas=420.0, hdg=90.0, n1_1=85.0, n1_2=85.0))
    adv = fo.advisor
    for i in range(20):                     # 5 s of identical data
        fo.check_data(i * 0.25)
    assert fo.data_bad and "замерли" in fo.data_bad and fo.bad_snapshot, fo.data_bad
    assert fo.advisor is adv                # watch kept: a plain pause just goes on
    st = fo.client.state
    for i in range(30):                     # data moves again, same place
        st["lat"] += 0.0005
        ok = fo.check_data(5.0 + i * 0.25)
    assert ok and fo.data_bad is None and fo.advisor is adv
    t = texts()
    assert "замерли" in t and "снова идут" in t and "ПЕРЕНОС" not in t, t


def test_frozen_then_moved_is_a_reposition():
    LOG.clear()
    fo = make_fo(dict(BASE, gs=400.0, tas=420.0, fuel=5761.0))
    for i in range(20):
        fo.check_data(i * 0.25)
    assert fo.data_bad
    st = fo.client.state
    st.update(lat=45.2, lon=7.6, alt=2500.0, ra=1900.0, fuel=5159.0, ap_alt=0.0)
    for i in range(30):
        st["lat"] += 0.0005
        fo.check_data(6.0 + i * 0.25)
    t = texts()
    assert fo.data_bad is None and t.count("ПЕРЕНОС") == 1 and "ЧЕК после переноса" in t, t


def test_parked_identical_data_is_not_frozen():
    LOG.clear()
    fo = make_fo(dict(BASE, on_ground=1.0, alt=600.0, ra=0.0, ias=0.0, gs=0.0, tas=0.0))
    for i in range(40):
        assert fo.check_data(i * 0.25)
    assert fo.data_bad is None


def test_reposition_checklist_on_ground():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.state.update(on_ground=1.0, alt=600.0, ra=0.0, fd=0.0, ap=0.0, ap_alt=0.0, baro_std=0.0, baro=1013.0, qnh=1034.0)
    adv.repositioned({}, dict(fo.state))
    t = texts()
    assert "ЧЕК после переноса" in t and "FD выкл" in t and "ALT SEL 0" in t and "BARO 1013 ≠ QNH 1034" in t, t
    assert "V-скорости" in t, t
    LOG.clear()
    fo.state.update(fd=1.0, ap_alt=5000.0, baro=1034.0)
    adv.repositioned({}, dict(fo.state))
    t = texts()
    assert "FD" not in t and "BARO" not in t.split("ЧЕК")[1] and "V-скорости" in t, t


def test_reposition_onto_approach_turns_landing_lights_on():
    """USPP→UTTT 12.12: the skip jumped over the 10 000 ft crossing -> the whole approach with LDG off."""
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.state.update(on_ground=0.0, alt=3300.0, ra=1900.0, ap=1.0, ap_alt=0.0, l_landing=0.0, baro=1020.0, qnh=1020.0)
    adv.repositioned({}, dict(fo.state))
    time.sleep(0.2)
    assert [c for c, _ in fo.executed] == ["lights landing on"], fo.executed
    for st in (dict(alt=25000.0), dict(alt=3300.0, l_landing=1.0), dict(alt=600.0, on_ground=1.0, l_landing=0.0)):
        fo2 = FakeFO(); adv2 = fo_daemon.Advisor(fo2)
        fo2.state.update(dict(fo.state, **st))
        adv2.repositioned({}, dict(fo2.state))
        time.sleep(0.1)
        assert "lights landing on" not in [c for c, _ in fo2.executed], (st, fo2.executed)


def test_speed_decay_in_climb():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    t = 0.0
    run(fo, adv, t, alt=12000.0, ra=11000.0, vs=4600.0, ias=175.0, flaps=0.0, gear=0.0, ap_alt=30000.0)
    for i in range(16):
        t += 0.25
        run(fo, adv, t, ias=175.0 - 0.6 * (i + 1))      # -2.4 kt/s
    assert "Скорость падает" in texts(), texts()
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)          # slowing in level flight before flaps: no nagging
    run(fo, adv, 0.0, alt=4000.0, ra=3500.0, vs=0.0, ias=200.0, flaps=0.0, gear=0.0, ap_alt=4000.0)
    for i in range(16):
        run(fo, adv, (i + 1) * 0.25, ias=200.0 - 0.6 * (i + 1))
    assert "Скорость падает" not in texts(), texts()


def test_nav_on_but_not_capturing():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.state.update(fp_active=1.0, ap_nav=1.0, ap_hdg=0.0)
    for i in range(100):                    # parallel to the route, 2.4 nm off, 25 s
        run(fo, adv, i * 0.25, xtk=2.4)
    assert "до линии маршрута 2.4 nm" in texts(), texts()
    assert "XTK 2.4nm?" in fo.modes()[0], fo.modes()
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)          # intercepting: distance shrinks
    fo.state.update(fp_active=1.0, ap_nav=1.0, ap_hdg=0.0)
    for i in range(100):
        run(fo, adv, i * 0.25, xtk=3.0 - i * 0.01)
    assert "до линии" not in texts(), texts()


def test_nav_armed_label():
    fo = FakeFO()
    fo.state.update(ap_nav=1.0, ap_hdg=1.0, hdg_bug=250.0, gps_nav=0.0)
    assert fo.modes()[0] == "HDG 250° → NAV взвед.", fo.modes()


def _monitor(aircraft="cj4"):
    import argparse
    cfg = fo_daemon.make_cfg(aircraft)
    sent = []
    sim = type("S", (), dict(send=lambda self, n: sent.append(n), touchdown_fpm=lambda self: 100.0))()
    return fo_daemon.Monitor(cfg, sim, None), sent


def test_flaps_up_waits_for_vt():
    """EDRZ 07.12: auto flaps up at 137 kt with VT 140 -> low speed."""
    LOG.clear()
    m, sent = _monitor()
    base = dict(on_ground=0, ias=120.0, gs=120.0, vs=1500.0, alt=1500.0, ra=600.0, gear=0, retractable=1, flaps=1,
                ap_alt=5000.0, g=1.0, lights=1)
    m.step(dict(base, on_ground=1, ra=0.0, ias=110.0))
    m.step(dict(base, ra=5.0, ias=112.0))           # liftoff
    for ias in (125.0, 130.0, 137.0):
        m.step(dict(base, ias=ias))
    assert "FLAPS_UP" not in sent, sent
    m.step(dict(base, ias=141.0))
    assert "FLAPS_UP" in sent, sent


def test_departure_vs_dip_over_terrain_no_gear_or_go_around():
    """EDRZ 07.12: after takeoff VS dipped below -300 at RA ~840 over rising terrain -> 'gear not down' + 'go around'."""
    LOG.clear()
    m, sent = _monitor()
    base = dict(on_ground=0, ias=150.0, gs=150.0, vs=1500.0, alt=1500.0, ra=600.0, gear=0, retractable=1, flaps=0,
                ap_alt=5000.0, g=1.0, lights=1)
    m.step(dict(base, on_ground=1, ra=0.0, ias=110.0, gear=1, flaps=1))
    m.step(dict(base, ra=5.0, ias=112.0, gear=1, flaps=1))
    m.step(dict(base, ra=300.0, ias=135.0, flaps=1))
    for ias in (145.0, 165.0, 185.0, 205.0):
        m.step(dict(base, ra=700.0, ias=ias))
    for ra, vs in ((850.0, -400.0), (840.0, -350.0), (830.0, 100.0), (900.0, 800.0), (1100.0, 1700.0)):
        m.step(dict(base, ra=ra, vs=vs, ias=215.0))
    assert m.departure
    t = texts()
    assert "ШАССИ НЕ ВЫПУЩЕНЫ" not in t and "уход" not in t, t


def test_departure_ends_with_gear_down_for_return():
    LOG.clear()
    m, sent = _monitor()
    base = dict(on_ground=0, ias=150.0, gs=150.0, vs=1500.0, alt=1500.0, ra=600.0, gear=0, retractable=1, flaps=0,
                ap_alt=5000.0, g=1.0, lights=1)
    m.step(dict(base, on_ground=1, ra=0.0, ias=110.0, gear=1, flaps=1))
    m.step(dict(base, ra=5.0, ias=112.0, gear=1, flaps=1))
    for ias in (130.0, 150.0, 170.0, 180.0):
        m.step(dict(base, ra=1500.0, ias=ias))
    assert m.departure
    m.step(dict(base, ra=1500.0, ias=180.0, gear=1, vs=-700.0))     # crew lowers the gear to come back
    assert not m.departure


def test_flap_spike_ignored():
    """EDRZ 07.12: 'flaps up' + 'flap speed' at 248 kt with flaps 0 - one-sample spike of FLAPS HANDLE INDEX."""
    LOG.clear()
    m, sent = _monitor()
    base = dict(on_ground=0, ias=248.0, gs=248.0, vs=1500.0, alt=2300.0, ra=1300.0, gear=0, retractable=1, flaps=0,
                ap_alt=5000.0, g=1.0, lights=1)
    m.step(dict(base))
    m.step(dict(base, flaps=1))
    m.step(dict(base))
    assert not any("предел закрылков" in t for _, t in LOG) and "FLAPS_UP" not in sent, (LOG, sent)


def test_fl100_quiet_while_flc_holds_240():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    t = 0.0
    for i, ias in enumerate((240.0, 246.0, 252.0, 248.0, 244.0)):
        t += 20.0
        run(fo, adv, t, alt=4000.0, ra=3000.0, ias=ias, ap_flc=1.0, ap_spd=240.0, ap_alt_hold=0.0, ap_alt=30000.0,
            n1_1=95.0, n1_2=95.0, vs=2500.0)
    assert "лимит 250" not in texts(), texts()
    t += 20.0
    run(fo, adv, t, ias=258.0, ap_spd=330.0)
    assert "лимит 250" in texts(), texts()


def test_routine_takeoff_transition_landing():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.cfg.routine = True
    st = dict(on_ground=1.0, alt=600.0, ra=0.0, ias=100.0, gs=100.0, vs=0.0, yd=0.0, l_strobe=0.0, l_nav=1.0,
              l_landing=1.0, l_taxi=0.0, baro_std=0.0, baro=1013.0, qnh=1013.0, ap=0.0, flaps=1.0)
    t = 0.0
    run(fo, adv, t, **st)
    t += 0.25; run(fo, adv, t, on_ground=0.0, ias=115.0, ra=5.0, alt=605.0, vs=800.0)
    for a in range(700, 6000, 300):
        t += 0.25; run(fo, adv, t, alt=float(a), ra=float(a - 600), vs=2000.0, ias=150.0)
    t += 0.25; run(fo, adv, t, alt=8000.0, ra=7400.0, baro_std=1.0)
    time.sleep(0.2)
    cmds = [c for c, auto in fo.executed]
    assert all(auto for _, auto in fo.executed), fo.executed
    assert cmds[:3] == ["yd on", "lights strobe on", "baro std"], cmds
    for a in range(8000, 6000, -300):
        t += 0.25; run(fo, adv, t, alt=float(a), ra=float(a - 600), vs=-1500.0)
    time.sleep(0.2)
    assert fo.executed[-1][0] == "baro qnh", fo.executed
    fo.state.update(baro_std=0.0)
    for a in range(6000, 600, -300):
        t += 0.25; run(fo, adv, t, alt=float(a), ra=float(max(a - 600, 0)), vs=-700.0, ias=120.0)
    t += 0.25; run(fo, adv, t, on_ground=1.0, ra=0.0, alt=600.0, vs=0.0, ias=110.0, gs=110.0, hdg=266.0)
    for i in range(30):
        t += 0.25; run(fo, adv, t, ias=max(10.0, 110.0 - 10 * i), gs=max(10.0, 110.0 - 10 * i))
    time.sleep(0.2)
    cmds = [c for c, _ in fo.executed]
    assert "lights landing off" not in cmds, cmds      # still on the runway (LIMF→EHAM 09.12: mission penalty)
    for h in (290.0, 320.0, 356.0):                    # turning off the runway
        t += 0.25; run(fo, adv, t, hdg=h, gs=12.0, ias=10.0)
    time.sleep(0.2)
    cmds = [c for c, _ in fo.executed]
    assert cmds[-1] == "lights taxi on" and "lights landing off" not in cmds, cmds   # OPSR 14.12: LDG until hold short
    t += 0.25; run(fo, adv, t, gs=0.0, ias=0.0, pbrake=1.0)                            # parked: now LDG off
    time.sleep(0.2)
    cmds = [c for c, _ in fo.executed]
    assert cmds[-1] == "lights landing off", cmds
    assert cmds.count("baro std") == 1 and "После посадки" in texts(), texts()


def test_routine_taxi_light_off_after_takeoff():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.cfg.routine = True
    t = 0.0
    run(fo, adv, t, on_ground=1.0, alt=600.0, ra=0.0, ias=100.0, vs=0.0, yd=1.0, l_strobe=1.0, l_nav=1.0,
        l_taxi=1.0, ap=0.0, baro_std=0.0)
    t += 0.25; run(fo, adv, t, on_ground=0.0, ias=115.0, ra=5.0, alt=605.0, vs=800.0)
    t += 0.25; run(fo, adv, t, ra=500.0, alt=1100.0, vs=1500.0, ias=140.0)
    time.sleep(0.2)
    assert [c for c, _ in fo.executed] == ["lights taxi off"], fo.executed


def test_dont_sink_after_takeoff_and_sink_rate():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    t = 0.0
    run(fo, adv, t, on_ground=1.0, alt=1600.0, ra=0.0, ias=120.0, vs=0.0, ap=0.0, gear=1.0, flaps=1.0)
    t += 0.25; run(fo, adv, t, on_ground=0.0, ias=125.0, ra=10.0, alt=1610.0, vs=900.0)
    t += 0.25; run(fo, adv, t, ra=300.0, alt=1900.0, vs=200.0, gear=0.0, flaps=0.0, ias=150.0)
    assert "DON'T SINK" not in texts(), texts()
    # OJ40 08.12: after flaps up the aircraft sank to RA 270
    t += 0.25; run(fo, adv, t, ra=290.0, alt=1890.0, vs=-600.0, ias=160.0)
    assert "DON'T SINK" in texts(), texts()
    # climbing over rising terrain: RA falls, VS positive -> quiet
    LOG.clear()
    t += 10; run(fo, adv, t, ra=800.0, alt=3000.0, vs=1500.0)
    t += 0.25; run(fo, adv, t, ra=600.0, alt=3020.0, vs=1500.0)
    assert "DON'T SINK" not in texts() and "SINK RATE" not in texts(), texts()
    # past 1 500 ft RA the climb-out watch ends: a level-off dip is not a DON'T SINK
    t += 0.25; run(fo, adv, t, ra=2000.0, alt=4000.0, vs=1500.0)
    t += 10; run(fo, adv, t, ra=1400.0, alt=3990.0, vs=-200.0)
    assert "DON'T SINK" not in texts(), texts()
    # DABB 08.12 final: -4 000 at 1 300 ft -> SINK RATE; a normal -800 at 700 ft is quiet
    t += 10; run(fo, adv, t, ra=700.0, alt=710.0, vs=-800.0, gear=1.0, flaps=2.0, ias=130.0)
    assert "SINK RATE" not in texts(), texts()
    t += 10; run(fo, adv, t, ra=1300.0, alt=1300.0, vs=-4000.0)
    assert "SINK RATE" in texts(), texts()


def test_glider_no_engine_advice():
    """LS8 09.12: a glider sinks between thermals, climbs in them, has no AP, lights, fuel or engine anti-ice."""
    LOG.clear()
    fo = FakeFO("ls8"); fo.cfg.routine = True; adv = fo_daemon.Advisor(fo)
    assert fo.glider()
    t = 0.0
    run(fo, adv, t, on_ground=1.0, alt=20.0, ra=0.0, ias=50.0, vs=0.0, ap=0.0, ap_alt=0.0, fuel=0.0, gear=1.0,
        flaps=0.0, fd=0.0, yd=0.0, l_strobe=0.0, l_nav=0.0, l_taxi=0.0, in_cloud=1.0, tat=2.0)
    t += 0.25; run(fo, adv, t, on_ground=0.0, ias=60.0, ra=10.0, alt=30.0, vs=300.0)
    t += 0.25; run(fo, adv, t, ra=500.0, alt=520.0, vs=400.0, gear=0.0)
    for k in range(8):          # off tow at 600 ft, sinking at -250, then a thermal pull-up
        t += 0.5; run(fo, adv, t, ra=600.0 - 10 * k, alt=620.0 - 10 * k, vs=-250.0, ias=60.0 - k)
    for k in range(8):
        t += 0.5; run(fo, adv, t, ra=560.0 + 5 * k, vs=400.0, ias=60.0 - 2 * k)
    tx = texts()
    for bad in ("DON'T SINK", "Скорость падает", "обогрев двигателей", "ALT SEL 0", "РУД"):
        assert bad not in tx, (bad, tx)
    assert not fo.executed, fo.executed         # no YD / strobe / taxi light commands
    run(fo, adv, t + 5, stall=1.0, ra=400.0)
    assert "STALL" in texts() and "TOGA" not in texts(), texts()
    # reposition (mission restart in the air): no AP / fuel / V-speed checks
    LOG.clear()
    t += 10; run(fo, adv, t, stall=0.0)
    t += 0.25; run(fo, adv, t, lat=53.0, alt=4000.0, ra=3500.0)
    t += 5; run(fo, adv, t)
    tx = texts()
    assert "ПЕРЕНОС" in tx and "топливо" not in tx and "ALT SEL" not in tx and "FD" not in tx, tx


def test_glider_tow_release_called():
    LOG.clear()
    fo = FakeFO("ls8"); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0, on_ground=0.0, alt=2000.0, ra=1800.0, ias=70.0, vs=500.0, ap=0.0, tow=1.0)
    run(fo, adv, 0.25)
    assert "ОТЦЕПКА" not in texts()
    run(fo, adv, 0.5, tow=0.0, vs=-150.0)
    assert "ОТЦЕПКА — ALT 2 000, RA 1 800" in texts(), texts()
    fo.state["tow"] = 1.0
    assert "НА БУКСИРЕ" not in texts()


def test_glider_lift_found_and_lost_and_state_row():
    import re, types
    LOG.clear()
    fo = FakeFO("ls8"); adv = fo_daemon.Advisor(fo)
    t = 0.0
    run(fo, adv, t, on_ground=0.0, alt=2000.0, ra=1800.0, ias=55.0, vs=-200.0, ap=0.0, tow=0.0,
        vario_te=-3.0, vario_netto=0.0, vario_mc=0.0, stf=60.0, stf_ld=35.0)
    for k in range(50):                  # 12 s of sink, then a 2 m/s thermal
        t += 0.25; run(fo, adv, t)
    assert "ПОДЪЁМ" not in texts()
    for k in range(60):
        t += 0.25; run(fo, adv, t, vario_te=2.0 / 0.3048, vario_netto=2.6 / 0.3048)
    assert "ПОДЪЁМ: TE ср. 10 с +" in texts(), texts()
    assert texts().count("ПОДЪЁМ") == 1
    for k in range(100):
        t += 0.25; run(fo, adv, t, vario_te=-1.0 / 0.3048, vario_netto=0.0)
    assert "ПОТОК КОНЧИЛСЯ" in texts() and "перелёта 60 kt" in texts(), texts()
    # on the tow: no lift calls however much it climbs
    LOG.clear()
    for k in range(60):
        t += 0.25; run(fo, adv, t, tow=1.0, vario_te=10.0)
    assert "ПОДЪЁМ" not in texts(), texts()
    # the status row: vario instead of engines / fuel / AP
    w = fo_daemon.FirstOfficer.__new__(fo_daemon.FirstOfficer)
    st = dict(fo.state, title="DG LS8", eng_type=2.0, tow=0.0, vario_te=1.5 / 0.3048)
    w.client = types.SimpleNamespace(connected=True, state=st, last_data=time.time() + 60, bad_vars=set())
    w.profiles, w.aircraft, w.cfg, w.data_bad = fo_aircraft_load(), "ls8", fo_daemon.make_cfg("ls8"), None
    w.advisor = adv
    text = w.state_text()
    assert "Варио TE +1.5 м/с" in text and "перелёт 60 kt" in text and "Топливо" not in text         and "ALT SEL" not in text, text


def test_glider_monitor_no_gear_up_no_go_around_vne():
    LOG.clear()
    m, sent = _monitor("ls8")
    vne = m.a.vne
    base = dict(on_ground=0, ias=60.0, gs=60.0, vs=400.0, alt=500.0, ra=400.0, gear=1, retractable=1, flaps=0,
                ap_alt=0.0, g=1.0, lights=0)
    m.step(dict(base, on_ground=1, ra=0.0, ias=50.0))
    m.step(dict(base, ra=5.0, ias=55.0))                    # liftoff on the tow
    m.step(dict(base, ra=100.0, ias=60.0))
    assert "GEAR_UP" not in sent, sent
    # low save: sinks to 700 ft, then climbs in a thermal -> no "go around", no gear up
    for ra, vs in ((3100.0, -300.0), (1200.0, -300.0), (900.0, -350.0), (700.0, -300.0), (750.0, 600.0),
                   (900.0, 700.0), (1100.0, 700.0)):
        m.step(dict(base, ra=ra, alt=ra + 20, vs=vs, gear=0))
    assert "уход" not in texts() and "GEAR_UP" not in sent, (texts(), sent)
    # descending through 1 000 ft MSL with ALT SEL 0: no "one thousand to go"
    m.step(dict(base, ra=1500.0, alt=1500.0, vs=-400.0, gear=1))
    m.step(dict(base, ra=900.0, alt=900.0, vs=-400.0, gear=1))
    assert "1000 до" not in texts(), texts()
    # overspeed
    m.step(dict(base, ra=3000.0, alt=3000.0, vs=-2000.0, ias=vne - 10.0))
    m.step(dict(base, ra=3000.0, alt=3000.0, vs=-2000.0, ias=vne + 1.0))
    assert "OVERSPEED" in texts() and "РУД" not in texts(), texts()


def test_helicopter_monitor_quiet_in_a_hover():
    LOG.clear()
    m, sent = _monitor("generic")
    m.heli = lambda: True
    m.a.vne, m.a.vne_per_1000 = 130, 2.0
    base = dict(on_ground=0, ias=10.0, gs=0.0, vs=0.0, alt=100.0, ra=10.0, gear=1, retractable=0, flaps=0,
                ap_alt=0.0, g=1.0, lights=0)
    m.HELI_OFF = 0.0
    m.step(dict(base, on_ground=1, ra=0.0))
    for ra, vs in ((5.0, 100.0), (8.0, 700.0), (120.0, 800.0), (300.0, 900.0), (290.0, -400.0), (150.0, -400.0),
                   (260.0, 700.0), (320.0, 800.0)):
        m.step(dict(base, ra=ra, vs=vs, ias=45.0 if ra > 100 else 10.0))
    t = texts()
    assert "уход" not in t and "POSITIVE" not in t and "MINIMUMS" not in t and not sent, (t, sent)
    m.step(dict(base, ra=900.0, alt=4000.0, ias=115.0))
    assert "OVERSPEED" not in texts()
    m.step(dict(base, ra=900.0, alt=4000.0, ias=123.0))      # 130 - 2 x 4 = 122
    assert "VNE 122" in texts(), texts()
    m.step(dict(base, ra=30.0, vs=-200.0))
    m.td_time = None
    m.step(dict(base, on_ground=1, ra=0.0))
    m.td_time -= 2
    m.step(dict(base, on_ground=1, ra=0.0))
    assert "TOUCHDOWN" in texts(), texts()


def test_hover_is_not_garbage_data():
    """Cabri 11.12: a hover with IAS/GS/TAS 0 was taken for a loading screen - the callouts went silent, then «ПЕРЕНОС»."""
    s = dict(on_ground=0.0, lat=36.4, lon=28.1, alt=55.0, ra=43.0, ias=0.0, gs=0.2, tas=0.0, category="Helicopter", nr_pct=100.0)
    assert fo_daemon.sim_data_problem(s) is None
    assert fo_daemon.sim_data_problem(dict(s, nr_pct=0.0)) and fo_daemon.sim_data_problem(dict(s, category="Airplane"))



def test_vtol_hover_and_callouts():
    """Midnight eVTOL 12.12: a hover was «данные невалидны», then a false «ПЕРЕНОС»; a level-off and climb at
    1 000 ft was «GO AROUND». With the profile's vtol the window flies it by the helicopter rules."""
    s = dict(on_ground=0.0, lat=31.3, lon=-89.8, alt=260.0, ra=8.0, ias=0.0, gs=0.0, tas=0.0, category="Airplane")
    assert fo_daemon.sim_data_problem(s) and fo_daemon.sim_data_problem(s, hover_ok=True) is None
    LOG.clear()
    m, sent = _monitor("generic")
    m.a.vtol = True
    base = dict(on_ground=0, ias=85.0, gs=85.0, vs=0.0, alt=1300.0, ra=1100.0, gear=1, retractable=0, flaps=0,
                ap_alt=0.0, g=1.0, lights=0)
    m.HELI_OFF = 0.0
    m.step(dict(base, on_ground=1, ra=0.0, ias=0.0))
    for ra, vs in ((5.0, 300.0), (400.0, 900.0), (1100.0, 500.0), (1000.0, -400.0), (950.0, -400.0),
                   (1000.0, 700.0), (1150.0, 700.0)):
        m.step(dict(base, ra=ra, vs=vs))
    t = texts()
    assert "уход" not in t and "POSITIVE" not in t and not sent, (t, sent)
    m.step(dict(base, ra=30.0, vs=-200.0, ias=5.0))
    m.td_time = None
    m.step(dict(base, on_ground=1, ra=0.0, ias=0.0))
    m.td_time -= 2
    m.step(dict(base, on_ground=1, ra=0.0, ias=0.0))
    assert "TOUCHDOWN" in texts(), texts()

def test_helicopter_advisor_rotor_rpm_vrs_governor():
    LOG.clear()
    fo = FakeFO("generic"); adv = fo_daemon.Advisor(fo)
    fo.cfg.nr_green = [515, 540]
    st = dict(category="Helicopter", on_ground=0.0, alt=300.0, ra=280.0, ias=50.0, vs=0.0, nr=530.0, nr_pct=100.0, gov=1.0,
              ap=0.0, ap_alt=0.0, stall=1.0, flaps=0.0, tat=5.0, in_cloud=1.0)
    for i in range(8):
        run(fo, adv, i * 0.25, **st)
    run(fo, adv, 3.0, vs=-400.0)                   # forward speed: an ordinary descent
    assert not [x for k, x in LOG if k == "warn"], texts()
    run(fo, adv, 4.0, ias=15.0)
    assert "ВИХРЕВОЕ" in texts(), texts()
    run(fo, adv, 5.0, vs=0.0, nr=505.0)
    assert "МАЛЫ ОБОРОТЫ" in texts(), texts()
    run(fo, adv, 6.0, nr=530.0, gov=0.0)
    assert "GOVERNOR" in texts(), texts()


def test_cruise_mach_thrust_hint():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.state.update(ap_alt_hold=1.0, ap_in_mach=1.0, ap_mach=0.72, alt=32000.0, vs=0.0)
    for i in range(400):                    # 100 s at M0.74 and creeping up
        run(fo, adv, i * 0.25, mach=0.74 + i * 0.00001)
    assert "N1 −1%" in texts(), texts()
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.state.update(ap_alt_hold=1.0, ap_in_mach=1.0, ap_mach=0.72, alt=32000.0, vs=0.0)
    for i in range(400):                    # on target
        run(fo, adv, i * 0.25, mach=0.722)
    assert "N1" not in texts(), texts()


def test_fuel_flow_sanity():
    ff = fo_daemon.fuel_flow
    assert ff(dict(ff1=700.0, ff2=710.0)) == 1410.0
    assert ff(dict(ff1=1e9, ff2=700.0)) is None and ff(dict(ff1=0.0, ff2=0.0)) is None and ff({}) is None


def test_png_and_regions():
    import struct
    import zlib
    import fo_shot
    data = fo_shot.png_bytes(2, 2, bytes([255, 0, 0, 0, 255, 0, 0, 0, 255, 9, 9, 9]))
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", data[16:24])
    n = struct.unpack(">I", data[33:37])[0]
    raw = zlib.decompress(data[41:41 + n])
    assert (w, h) == (2, 2) and raw == b"\x00\xff\x00\x00\x00\xff\x00\x00\x00\x00\xff\x09\x09\x09", raw
    assert fo_shot.region_rect((0, 0, 2560, 1440), "fmc") == (1460, 595, 290, 200)
    assert fo_shot.region_rect((100, 50, 1280, 720), "full") == (100, 50, 1280, 720)
    assert fo_shot.region_rect((0, 0, 1000, 1000), [900, 900, 500, 500]) == (900, 900, 100, 100)
    assert fo_shot.parse(["10", "20", "30", "40"]) == [10, 20, 30, 40] and fo_shot.parse([]) == "fmc"


def test_hdg_turn_and_lead_bug():
    """LIMW 07.12: bug 153 -> 085 in one go, the AP turned right the long way over the south slope."""
    tr, lead = fo_daemon.hdg_turn, fo_daemon.hdg_lead_bug
    assert tr(153, 85) == -68 and tr(153, 85, "R") == 292 and tr(350, 30) == 40 and tr(30, 350, "R") == 320
    assert lead(153, 85, -1) == (108, False)
    assert lead(100, 85, -1) == (85, True)
    assert lead(350, 30, 1) == (30, True)
    assert lead(300, 120, 1) == (345, False) and lead(345, 120, 1) == (30, False) and lead(80, 120, 1) == (120, True)


def test_once_definitions_are_reused():
    """747 11.12: a new SimConnect definition on every `get` hit the sim's limit, then every read failed."""
    import fo_core
    class Dll:
        added = cleared = 0
        def SimConnect_AddToDataDefinition(self, *a): Dll.added += 1
        def SimConnect_ClearDataDefinition(self, *a): Dll.cleared += 1
    c = fo_core.SimClient.__new__(fo_core.SimClient)
    import threading
    c.lock, c.h, c.once_defs, c.connected, c.dll, c._next_id = threading.RLock(), None, {}, True, Dll(), 100
    c._sent_id = lambda: 7
    first = c._once_def("PLANE ALTITUDE", "feet", "f")
    assert first == (101, 7)
    assert all(c._once_def("Plane Altitude", "feet", "f") == (101, None) for _ in range(2000)) and Dll.added == 1
    assert c._once_def("PLANE ALTITUDE", "meters", "f")[0] == 102
    c._drop_once_def("PLANE ALTITUDE", "feet", "f")
    assert Dll.cleared == 1 and c._once_def("PLANE ALTITUDE", "feet", "f")[0] == 103


def test_ta_std_only_when_cleared_above():
    """EYPP 07.12: AP levelled at 5 000 (= TA), overshot a little and the routine set STD."""
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.cfg.routine = True
    st = dict(on_ground=0.0, alt=4800.0, ra=4600.0, ias=240.0, gs=240.0, vs=900.0, yd=1.0, l_strobe=1.0, l_nav=1.0,
              baro_std=0.0, baro=1029.0, qnh=1029.0, ap=1.0, ap_alt=5000.0, flaps=0.0)
    t = 0.0
    run(fo, adv, t, **st)
    for a in (4900.0, 5010.0, 5040.0, 5000.0):
        t += 0.25; run(fo, adv, t, alt=a, vs=300.0)
    time.sleep(0.1)
    assert "baro std" not in [c for c, _ in fo.executed], fo.executed
    fo.state.update(ap_alt=24000.0)                   # cleared FL240: climbing through TA -> STD
    for a in (5000.0, 4980.0, 5200.0):
        t += 0.25; run(fo, adv, t, alt=a, vs=3000.0)
    time.sleep(0.2)
    assert "baro std" in [c for c, _ in fo.executed], fo.executed


def test_ta_std_when_cleared_after_levelling_above_ta():
    """EHAM 09.12: levelled at 5 000 (= TA) slightly above it, ALT SEL raised to FL330 without dipping below TA,
    climbed to FL320 still on QNH."""
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.cfg.routine = True
    st = dict(on_ground=0.0, alt=4500.0, ra=4400.0, ias=240.0, gs=240.0, vs=1500.0, yd=1.0, l_strobe=1.0, l_nav=1.0,
              baro_std=0.0, baro=1018.0, qnh=1018.0, ap=1.0, ap_alt=5000.0, flaps=0.0)
    t = 0.0
    run(fo, adv, t, **st)
    for a in (4800.0, 5013.0, 5028.0):
        t += 0.25; run(fo, adv, t, alt=a, vs=200.0)
    time.sleep(0.1)
    assert "baro std" not in [c for c, _ in fo.executed], fo.executed
    fo.state.update(ap_alt=33000.0)
    for a in (5100.0, 5800.0, 6500.0):
        t += 0.25; run(fo, adv, t, alt=a, vs=4000.0)
    time.sleep(0.2)
    assert [c for c, _ in fo.executed].count("baro std") == 1, fo.executed


def test_reposition_checklist_nav_after_skip():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.state.update(on_ground=0.0, alt=6500.0, ra=4900.0, fd=1.0, ap=1.0, ap_nav=1.0, ap_hdg=0.0, ap_apr=0.0,
                    ap_alt=2300.0, hdg=173.0, baro_std=0.0, baro=1035.0, qnh=1035.0)
    adv.repositioned({}, dict(fo.state))
    t = texts()
    assert "AP в NAV" in t and "173" in t, t
    LOG.clear()
    fo.state.update(ap_hdg=1.0)
    adv.repositioned({}, dict(fo.state))
    assert "AP в NAV" not in texts(), texts()


def test_find_cdus_synthetic():
    """Two dark CDU screens at the bottom, two dark PFD/MFD halves higher up: the left CDU comes first."""
    import fo_fmcread as fr
    w, h = 1280, 720
    img = bytearray(b"\x80" * (w * h * 3))                 # grey panel

    def rect(x, y, rw, rh, v=10):
        for yy in range(y, y + rh):
            o = (yy * w + x) * 3
            img[o:o + rw * 3] = bytes((v,)) * (rw * 3)

    rect(500, 380, 150, 110); rect(700, 380, 150, 110)    # PFD/MFD lower halves
    rect(830, 610, 104, 84); rect(960, 612, 108, 80)      # the two CDUs
    for yy in range(620, 690, 12):                         # some "text" on the left CDU
        o = (yy * w + 840) * 3
        img[o:o + 60 * 3] = b"\xe0" * (60 * 3)
    cdus = fr.find_cdus(w, h, bytes(img))
    assert len(cdus) == 2 and abs(cdus[0][0] - 830) <= 8 and abs(cdus[1][0] - 960) <= 8, cdus
    cw, ch, out = fr.crop(w, h, bytes(img), cdus[0], scale=2, pad=0)
    assert (cw, ch) == (cdus[0][2] * 2, cdus[0][3] * 2) and len(out) == cw * ch * 3
    try:
        fr.find_cdus(w, h, b"\x80" * (w * h * 3))
        assert False, "no screen must raise"
    except ValueError:
        pass


def test_aircraft_profiles_and_match():
    import fo_aircraft as fa
    pr = fa.load_all()
    assert "cj4" in pr and fa.GENERIC in pr
    assert fa.match(pr, "Cessna Citation CJ4 SE-LQF", "") == "cj4"
    assert fa.match(pr, "Some livery", "TT:ATCCOM.AC_MODEL_C25C.0.text") == "cj4"
    assert fa.match(pr, "C172SP G1000 Passengers", "ATCCOM.AC_MODEL C172.0.text") == "c172"
    assert fa.match(pr, "Piper Cherokee", "PA28") == fa.GENERIC
    sk = fo_daemon.make_cfg("c172")       # fixed gear: no VLE, flaps UP/10/20/FULL
    assert sk.vle == 0 and sk.vfe == [110, 85, 85] and fa.flap_index(sk, "full", 3) == 3 and not sk.fmc_event
    assert fa.match(pr, "", "") == fa.GENERIC
    cj = fo_daemon.make_cfg("cj4")
    assert cj.vfe == [200, 161] and cj.vle == 200 and cj.fmc_event == "FMC_CJ4_1_{}"
    assert fa.flap_index(cj, "35", 2) == 2 and fa.flap_index(cj, "15", 2) == 1 and fa.flap_index(cj, "up", 2) == 0
    assert fa.flap_index(cj, "full", 2) == 2 and fa.flap_index(cj, "77", 2) is None
    assert fa.flap_label(cj, 1) == "15" and fa.flap_label(fo_daemon.make_cfg(), 1) == "1"
    # saved V-speeds are per aircraft; type limits are never taken from the settings file
    st = {"aircraft": {"cj4": {"v1": 93, "vle": 999}}, "minimums": 300}
    c = fo_daemon.make_cfg("cj4", st)
    assert c.v1 == 93 and c.vle == 200 and c.minimums == 300


def test_old_flat_settings_migrate_to_cj4(tmp=None):
    import json, tempfile
    d = tempfile.mkdtemp()
    path = os.path.join(d, "fo_settings.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"v1": 93, "vr": 96, "vle": 200, "vfe": [200, 161], "minimums": 250, "voice_lang": "ru"}, f)
    old = fo_daemon.SETTINGS_FILE
    fo_daemon.SETTINGS_FILE = path
    try:
        fo = fo_daemon.FirstOfficer.__new__(fo_daemon.FirstOfficer)
        s = fo.load_settings()
        assert s["aircraft"] == {"cj4": {"v1": 93, "vr": 96}} and "vle" not in s and s["minimums"] == 250, s
        fo.settings, fo.profiles, fo.aircraft = s, fo_aircraft_load(), "cj4"
        fo.cfg = fo_daemon.make_cfg("cj4", s, fo.profiles)
        fo.cfg.v2 = 111
        fo.save_settings()
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        assert saved["aircraft"]["cj4"]["v2"] == 111 and "vfe" not in saved and saved["voice_lang"] == "ru", saved
    finally:
        fo_daemon.SETTINGS_FILE = old


def fo_aircraft_load():
    import fo_aircraft
    return fo_aircraft.load_all()


def test_generic_aircraft_no_type_advice():
    # unknown type: no flap/gear limit, no CLB/CRU/N1 hints, no low-speed floor, no FMC
    LOG.clear()
    fo = FakeFO("generic"); adv = fo_daemon.Advisor(fo)
    run(fo, adv, 0.0, alt=5000.0, ra=4800.0, ias=120.0, ap_alt=9000.0, ap_flc=1.0, ap_alt_hold=0.0, n1_1=0.0, n1_2=0.0,
        mach=0.2)
    run(fo, adv, 0.25, ias=90.0, flaps=2.0, gear=1.0)
    run(fo, adv, 0.5, alt=8900.0, vs=800.0)
    run(fo, adv, 0.75, alt=9000.0, vs=0.0, ap_alt_hold=1.0, ap_flc=0.0)
    t = texts()
    assert "РУД" not in t and "МАЛАЯ СКОРОСТЬ" not in t and "МАЛО ТОПЛИВА" not in t, t
    cfg = fo_daemon.make_cfg()
    sim = type("S", (), dict(send=lambda self, n: None, touchdown_fpm=lambda self: 100.0))()
    m = fo_daemon.Monitor(cfg, sim, None)
    base = dict(on_ground=0, ias=190.0, gs=190.0, vs=-1500.0, alt=3000.0, ra=2800.0, gear=1, retractable=1, flaps=2,
                ap_alt=2000.0, g=1.0, lights=1)
    LOG.clear()
    for ias in (190.0, 230.0, 260.0):
        m.step(dict(base, ias=ias))
    assert not any("предел" in t for _, t in LOG), LOG
    fo2 = fo_daemon.FirstOfficer.__new__(fo_daemon.FirstOfficer)
    fo2.cfg, fo2.aircraft = cfg, "generic"
    try:
        fo2.fmc_press(["BUTTON_IDX"])
        assert False, "generic has no FMC"
    except ValueError as e:
        assert "нет FMC" in str(e) or "SimConnect.dll" in str(e), e


def test_window_render_widths_and_plain_state():
    # the window counts emoji / wide chars as 2 cells and never paints a row wider than the console;
    # state_text (chat) gets the same block without escape codes; GS is the highlighted speed while taxiing
    import re
    import types
    ansi = re.compile(r"\x1b\[[0-9;]*m")
    fo = fo_daemon.FirstOfficer.__new__(fo_daemon.FirstOfficer)
    st = dict(BASE, title="Cessna Citation CJ4", on_ground=1.0, ias=12.0, gs=34.0, ra=0.0, ap=0.0, gear=1.0,
              fp_active=1.0, wp_id="GOXLI", wp_dist=45.2, xtk=0.2, nav1_loc=1.0, n1_1=40.0, n1_2=40.0)
    fo.client = types.SimpleNamespace(connected=True, state=st, last_data=time.time() + 60, bad_vars=set())
    fo.profiles, fo.aircraft, fo.cfg, fo.data_bad = fo_aircraft_load(), "cj4", fo_daemon.make_cfg("cj4"), None
    assert fo_daemon.text_width("🎤 ВП") == 5 and fo_daemon.clip_cells("🔊🔊", 3) == ("🔊", 2)
    fo_daemon.LOG.extend([("12:00:00", "voice", "КВС (голос) › " + "курс 270 " * 30),
                          ("12:00:01", "warn", "‼ SINK RATE"), ("12:00:02", "ok", "   ✓ " + "x" * 300)])
    for w in (60, 109):
        rows = fo.screen(w, 35)
        assert all(fo_daemon.text_width(ansi.sub("", r)) <= w for r in rows), w
    painted = "\n".join(fo.screen(109, 35))
    assert "97;41;1mGS 34 kt" in painted                    # > 30 kt on the ground: red
    assert "🎤" in painted and "❗ SINK RATE" in ansi.sub("", painted)
    text = fo.state_text()
    assert "\x1b" not in text and "НА ЗЕМЛЕ" in text and "GS 34 kt" in text and "LOC" in text, text
    fo.client.state.update(on_ground=0.0, ias=250.0, gs=300.0, ra=9000.0)
    rows = [ansi.sub("", r) for r in fo.screen(109, 35)]
    assert any(r.startswith(" IAS 250 kt") for r in rows) and "В ВОЗДУХЕ" in fo.state_text()


def test_fl100_callout_once_while_holding_10000():
    """KSFO 09.12: the AP held 10 000 within a few feet -> "TEN THOUSAND, LANDING LIGHTS ON" x3, lights x3."""
    LOG.clear()
    cfg = fo_daemon.make_cfg("cj4")
    sent = []
    sim = type("S", (), dict(send=lambda self, n: sent.append(n), touchdown_fpm=lambda self: 100.0))()
    m = fo_daemon.Monitor(cfg, sim, None)
    base = dict(on_ground=0, ias=250.0, gs=250.0, vs=1500.0, alt=9800.0, ra=9000.0, gear=0, retractable=1, flaps=0,
                ap_alt=10000.0, g=1.0, lights=1)
    m.step(dict(base))
    for a in (9990.0, 10002.0, 9998.0, 10001.0, 9996.0, 10003.0, 9999.0, 10000.0):
        m.step(dict(base, alt=a, vs=0.0))
    calls = [t for k, t in LOG if k == "call" and "TEN THOUSAND" in t]
    assert len(calls) == 1 and sent.count("LANDING_LIGHTS_OFF") == 1, (calls, sent)
    m.step(dict(base, alt=10400.0))                    # well above: the way down re-arms
    m.step(dict(base, alt=9990.0, vs=-1000.0))
    assert len([t for k, t in LOG if k == "call" and "TEN THOUSAND" in t]) == 2


def test_transition_altitude_by_region():
    assert fo_daemon.region_transition(37.6, -122.4) == (18000, 18000)      # KSFO
    assert fo_daemon.region_transition(-33.9, 151.2) == (10000, 11000)     # YSSY
    assert fo_daemon.region_transition(50.0, 8.6) is None                  # EDDF: the setting
    fo = FakeFO()
    fo.state.update(lat=37.6, lon=-122.4)
    assert fo.transition() == (18000, 18000)
    fo.state.update(lat=50.0, lon=8.6)
    assert fo.transition() == (fo.cfg.ta, fo.cfg.tl)
    fo.ta_pin = (6000, 7000)
    assert fo.transition() == (6000, 7000)


def test_no_std_at_5000_over_california():
    LOG.clear()
    fo = FakeFO(); adv = fo_daemon.Advisor(fo)
    fo.cfg.routine = True
    st = dict(lat=37.5, lon=-122.2, on_ground=0.0, alt=4800.0, ra=4600.0, ias=240.0, gs=240.0, vs=2500.0, yd=1.0,
              l_strobe=1.0, l_nav=1.0, baro_std=0.0, baro=1030.0, qnh=1030.0, ap=1.0, ap_alt=29000.0, flaps=0.0)
    t = 0.0
    run(fo, adv, t, **st)
    for a in (4950.0, 5100.0, 5400.0):
        t += 0.25; run(fo, adv, t, alt=a)
    time.sleep(0.1)
    assert "baro std" not in [c for c, _ in fo.executed], fo.executed
    a = 5400.0
    while a < 18100.0:                                  # a real climb, not a jump (a jump is a reposition)
        a = min(a + 800.0, 18100.0)
        t += 0.25; run(fo, adv, t, alt=a)
    time.sleep(0.2)
    assert "baro std" in [c for c, _ in fo.executed], fo.executed


def test_uncommanded_ap_disconnect_is_a_warning():
    """KSFO-KLAX 09.12: CMD A dropped 6 s after engaging; only a grey info line, the chat missed it."""
    LOG.clear()
    fo = FakeFO("b737max"); adv = fo_daemon.Advisor(fo)
    fo.ap_on_at = 100.0
    run(fo, adv, 100.0, alt=3000.0, ra=2900.0, ap=1.0, trim_pct=9.0)
    run(fo, adv, 106.0, ap=0.0)
    w = [t for k, t in LOG if k == "warn" and "DISCONNECT" in t]
    assert w and "через 6 с" in w[0], LOG
    LOG.clear()
    fo.ap_off_at = 200.0                                # «ap off» from the chat: only the trim line
    run(fo, adv, 199.0, ap=1.0)
    run(fo, adv, 201.0, ap=0.0)
    assert not any("DISCONNECT" in t for _, t in LOG) and any("AP ОТКЛ" in t for _, t in LOG), LOG


def test_fl100_quiet_with_autothrottle_holding_mcp_speed():
    """KSFO 09.12: 737, VS mode, A/T on the MCP 245: "IAS 246 - throttles back" was noise."""
    LOG.clear()
    fo = FakeFO("b737max"); adv = fo_daemon.Advisor(fo)
    t = 0.0
    for ias in (244.0, 246.0, 245.0):
        t += 20.0
        run(fo, adv, t, alt=8000.0, ra=7900.0, ias=ias, ap_flc=0.0, ap_vs=1.0, ap_spd=245.0, ap_alt=29000.0, vs=1500.0)
    assert "лимит 250" not in texts(), texts()
    t += 40.0
    run(fo, adv, t, ias=262.0, ap_spd=280.0)
    assert "скорость на MCP 280" in texts(), texts()


def test_takeoff_config_warning():
    LOG.clear()
    fo = FakeFO("b737max"); adv = fo_daemon.Advisor(fo)
    st = dict(on_ground=1.0, alt=10.0, ra=0.0, ias=0.0, gs=0.0, vs=0.0, flaps=0.0, n1_1=20.0, n1_2=20.0, ap=0.0)
    run(fo, adv, 0.0, **st)
    run(fo, adv, 1.0, n1_1=90.0, n1_2=90.0, ias=20.0)      # TO/GA with flaps UP
    assert "TAKEOFF CONFIG" in texts(), texts()
    LOG.clear()
    fo2 = FakeFO("b737max"); adv2 = fo_daemon.Advisor(fo2)
    run(fo2, adv2, 0.0, **dict(st, flaps=3.0))
    run(fo2, adv2, 1.0, n1_1=90.0, n1_2=90.0, ias=60.0)      # flaps 5: fine
    assert "TAKEOFF CONFIG" not in texts(), texts()
    # rollout after landing: reverse thrust with flaps 30 is not a takeoff
    LOG.clear()
    fo3 = FakeFO("b737max"); adv3 = fo_daemon.Advisor(fo3)
    run(fo3, adv3, 0.0, **dict(st, on_ground=0.0, ra=20.0, ias=140.0, flaps=7.0))
    run(fo3, adv3, 1.0, on_ground=1.0, ra=0.0, ias=130.0, n1_1=80.0, n1_2=80.0)
    run(fo3, adv3, 2.0, ias=130.5)
    assert "TAKEOFF CONFIG" not in texts(), texts()


def test_broken_profile_is_skipped(tmp=None):
    import json, tempfile
    import fo_aircraft as fa
    d = tempfile.mkdtemp()
    for name, body in (("good", '{"name": "Good", "match": ["good"]}'), ("bad", '{"name": "Bad",'),
                       ("odd", '{"name": "Odd", "wings": 3}')):
        os.makedirs(os.path.join(d, name))
        with open(os.path.join(d, name, "profile.json"), "w", encoding="utf-8") as f:
            f.write(body)
    pr = fa.load_all(d)
    assert "good" in pr and "bad" not in pr and "odd" not in pr and fa.GENERIC in pr
    assert len(fa.LOAD_ERRORS) == 2 and any("wings" in e for e in fa.LOAD_ERRORS), fa.LOAD_ERRORS
    fa.load_all()                                       # the real folder again (module-level list)
    assert not fa.LOAD_ERRORS, fa.LOAD_ERRORS


def test_ra_callouts_not_in_level_flight():
    LOG.clear()
    cfg = fo_daemon.make_cfg("b737max")
    sim = type("S", (), dict(send=lambda self, n: None, touchdown_fpm=lambda self: 100.0))()
    m = fo_daemon.Monitor(cfg, sim, None)
    base = dict(on_ground=0, ias=200.0, gs=200.0, vs=-250.0, alt=3000.0, ra=1100.0, gear=0, retractable=1, flaps=0,
                ap_alt=3000.0, g=1.0, lights=1)
    m.step(dict(base))
    for ra in (1050.0, 990.0, 950.0):                  # hills rising under level flight, VS wobbling
        m.step(dict(base, ra=ra))
    assert not any(k == "call" and "ONE THOUSAND" in t for k, t in LOG), LOG


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)

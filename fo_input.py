"""MSFS 2024 aircraft input events (B: events) - the cockpit's own buttons, e.g. the CJ4 FMC keys.

Needs SimConnect.dll from the MSFS 2024 SDK (sdk/SimConnect.dll, not in git): the DLL from the pip package
`SimConnect` is from MSFS 2020 and has no SimConnect_EnumerateInputEvents / SimConnect_SetInputEvent.
Uses its own SimConnect connection, independent of fo_core.SimClient.
"""
import ctypes
import os
import struct
import threading
import time
from ctypes import POINTER, byref, c_double, c_void_p, wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
DLL = os.path.join(HERE, "sdk", "SimConnect.dll")
RECV_EXCEPTION, RECV_OPEN, RECV_QUIT, RECV_ENUM_INPUT, RECV_GET_INPUT = 1, 2, 3, 34, 35
DESC = 76                     # SIMCONNECT_INPUT_EVENT_DESCRIPTOR: char[64] + UINT64 hash + DWORD type (pack 1)
TYPE_DOUBLE, TYPE_STRING = 0, 1


class InputEvents:
    def __init__(self):
        self.dll = None
        self.h = wintypes.HANDLE()
        self.events = {}          # NAME -> (hash, type)
        self.lock = threading.Lock()
        self.req = 1000

    @staticmethod
    def available():
        return os.path.exists(DLL)

    def _load(self):
        if self.dll:
            return
        d = ctypes.WinDLL(DLL)
        H, DW = wintypes.HANDLE, wintypes.DWORD
        d.SimConnect_Open.argtypes = [POINTER(H), wintypes.LPCSTR, wintypes.HWND, DW, H, DW]
        d.SimConnect_Close.argtypes = [H]
        d.SimConnect_EnumerateInputEvents.argtypes = [H, DW]
        d.SimConnect_SetInputEvent.argtypes = [H, ctypes.c_uint64, DW, c_void_p]
        d.SimConnect_GetNextDispatch.argtypes = [H, POINTER(c_void_p), POINTER(DW)]
        d.SimConnect_GetInputEvent.argtypes = [H, DW, ctypes.c_uint64]
        for f in ("Open", "Close", "EnumerateInputEvents", "SetInputEvent", "GetInputEvent", "GetNextDispatch"):
            getattr(d, "SimConnect_" + f).restype = ctypes.c_long
        self.dll = d

    def open(self):
        self._load()
        if self.h.value:
            return True
        hr = self.dll.SimConnect_Open(byref(self.h), b"CJ4 FO input events", None, 0, None, 0)
        if hr != 0:
            self.h = wintypes.HANDLE()
            raise ConnectionError(f"SimConnect (2024) не открылся: 0x{hr & 0xFFFFFFFF:08X}")
        return True

    def close(self):
        if self.h.value:
            try:
                self.dll.SimConnect_Close(self.h)
            finally:
                self.h = wintypes.HANDLE()
        self.events = {}

    def _dispatch(self):
        p, cb = c_void_p(), wintypes.DWORD()
        if self.dll.SimConnect_GetNextDispatch(self.h, byref(p), byref(cb)) != 0 or not p.value:
            return None
        return ctypes.string_at(p.value, cb.value)

    def refresh(self, timeout=8.0):
        """List the current aircraft's input events (the list changes with the aircraft)."""
        with self.lock:
            self.open()
            self.req += 1
            req = self.req
            self.dll.SimConnect_EnumerateInputEvents(self.h, req)
            found, t0, done = {}, time.time(), False
            while time.time() - t0 < timeout and not done:
                raw = self._dispatch()
                if raw is None:
                    time.sleep(0.03)
                    continue
                rid = struct.unpack_from("<I", raw, 8)[0]
                if rid == RECV_QUIT:
                    self.close()
                    raise ConnectionError("симулятор закрылся")
                if rid == RECV_EXCEPTION:
                    exc = struct.unpack_from("<I", raw, 12)[0]
                    raise ConnectionError(f"SimConnect exception {exc} при перечислении input events")
                if rid != RECV_ENUM_INPUT:
                    continue
                r, n, entry, outof = struct.unpack_from("<IIII", raw, 12)
                if r != req:
                    continue
                for i in range(n):
                    o = 28 + i * DESC
                    name = raw[o:o + 64].split(b"\0")[0].decode(errors="replace")
                    h, t = struct.unpack_from("<QI", raw, o + 64)
                    found[name] = (h, t)
                done = entry + 1 >= outof
            if not found:
                raise TimeoutError("сим не прислал список input events (самолёт загружен?)")
            self.events = found
            return found

    def find(self, pattern):
        if not self.events:
            self.refresh()
        pattern = pattern.upper()
        return sorted(n for n in self.events if pattern in n.upper())

    def set(self, name, value=1.0):
        if not self.events:
            self.refresh()
        name = name.upper()
        if name not in self.events:
            raise ValueError(f"нет input event {name} у этого самолёта")
        h, t = self.events[name]
        if t != TYPE_DOUBLE:
            raise ValueError(f"{name}: строковый input event, не поддерживается")
        with self.lock:
            v = c_double(float(value))
            hr = self.dll.SimConnect_SetInputEvent(self.h, h, 8, ctypes.cast(byref(v), c_void_p))
            # drain replies so the queue does not grow; an exception here means the set failed
            for _ in range(20):
                raw = self._dispatch()
                if raw is None:
                    break
                if struct.unpack_from("<I", raw, 8)[0] == RECV_EXCEPTION:
                    exc = struct.unpack_from("<I", raw, 12)[0]
                    raise ConnectionError(f"{name}: SimConnect exception {exc}")
        if hr != 0:
            raise ConnectionError(f"{name}: SetInputEvent 0x{hr & 0xFFFFFFFF:08X}")
        return True

    def get(self, name, timeout=3.0):
        """Current value of a numeric input event (SimConnect_GetInputEvent, MSFS 2024)."""
        if not self.events:
            self.refresh()
        name = name.upper()
        if name not in self.events:
            raise ValueError(f"нет input event {name} у этого самолёта")
        h, t = self.events[name]
        with self.lock:
            self.req += 1
            req = self.req
            hr = self.dll.SimConnect_GetInputEvent(self.h, req, h)
            if hr != 0:
                raise ConnectionError(f"{name}: GetInputEvent 0x{hr & 0xFFFFFFFF:08X}")
            t0 = time.time()
            while time.time() - t0 < timeout:
                raw = self._dispatch()
                if raw is None:
                    time.sleep(0.03)
                    continue
                rid = struct.unpack_from("<I", raw, 8)[0]
                if rid == RECV_EXCEPTION:
                    raise ConnectionError(f"{name}: SimConnect exception {struct.unpack_from('<I', raw, 12)[0]}")
                if rid == RECV_GET_INPUT and struct.unpack_from("<I", raw, 12)[0] == req:
                    if struct.unpack_from("<I", raw, 16)[0] == TYPE_DOUBLE:
                        return struct.unpack_from("<d", raw, 20)[0]
                    return raw[20:].split(b"\0")[0].decode(errors="replace")
        raise TimeoutError(f"{name}: сим не ответил")


if __name__ == "__main__":
    import sys
    ie = InputEvents()
    if len(sys.argv) > 2 and sys.argv[1] == "get":
        for n in sys.argv[2:]:
            print(n, ie.get(n))
    elif len(sys.argv) > 2 and sys.argv[1] == "press":
        print(ie.set(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0))
    else:
        for n in ie.find(sys.argv[1] if len(sys.argv) > 1 else ""):
            print(n, ie.events[n])

"""Minimal SimConnect client (ctypes) - one batched data definition, events, one-off reads/writes."""
import ctypes
import importlib.util
import os
import struct
import threading
import time
from ctypes import POINTER, byref, c_float, c_long, c_void_p, wintypes

DWORD = wintypes.DWORD
HANDLE = wintypes.HANDLE

_spec = importlib.util.find_spec("SimConnect")
DLL_PATH = os.path.join(list(_spec.submodule_search_locations)[0], "SimConnect.dll")

UNUSED = 0xFFFFFFFF
DT_FLOAT64 = 4
STR_TYPES = {"s8": (5, 8), "s32": (6, 32), "s64": (7, 64), "s128": (8, 128), "s256": (9, 256)}
RECV_EXCEPTION, RECV_OPEN, RECV_QUIT, RECV_SIMOBJECT_DATA = 1, 2, 3, 8
PERIOD_ONCE, PERIOD_SIM_FRAME = 1, 3
GROUP_PRIORITY_HIGHEST, EVENT_FLAG_GROUPID_IS_PRIORITY = 1, 0x10

EXCEPTIONS = {1: "ERROR", 2: "SIZE_MISMATCH", 3: "UNRECOGNIZED_ID", 4: "UNOPENED", 5: "VERSION_MISMATCH",
              7: "NAME_UNRECOGNIZED", 9: "TOO_MANY_EVENT_NAMES", 12: "INVALID_DATA_TYPE",
              13: "INVALID_DATA_SIZE", 14: "DATA_ERROR", 15: "INVALID_ARRAY", 20: "OUT_OF_BOUNDS",
              24: "UNRECOGNIZED_DATUM_ID"}

MAIN_DEF, MAIN_REQ = 1, 1


def _fmt(kind):
    return "d" if kind == "f" else f"{STR_TYPES[kind][1]}s"


class SimClient:
    def __init__(self, variables):
        """variables: list of (key, simvar, unit, kind) with kind 'f' or 's8'/'s32'/..."""
        self.all_vars = list(variables)
        self.vars = list(variables)
        self.dll = ctypes.WinDLL(DLL_PATH)
        d = self.dll
        d.SimConnect_Open.argtypes = [POINTER(HANDLE), wintypes.LPCSTR, wintypes.HWND, DWORD, HANDLE, DWORD]
        d.SimConnect_Close.argtypes = [HANDLE]
        d.SimConnect_AddToDataDefinition.argtypes = [HANDLE, DWORD, wintypes.LPCSTR, wintypes.LPCSTR, DWORD, c_float, DWORD]
        d.SimConnect_ClearDataDefinition.argtypes = [HANDLE, DWORD]
        d.SimConnect_RequestDataOnSimObject.argtypes = [HANDLE, DWORD, DWORD, DWORD, DWORD, DWORD, DWORD, DWORD, DWORD]
        d.SimConnect_SetDataOnSimObject.argtypes = [HANDLE, DWORD, DWORD, DWORD, DWORD, DWORD, c_void_p]
        d.SimConnect_MapClientEventToSimEvent.argtypes = [HANDLE, DWORD, wintypes.LPCSTR]
        d.SimConnect_TransmitClientEvent.argtypes = [HANDLE, DWORD, DWORD, DWORD, DWORD, DWORD]
        d.SimConnect_GetNextDispatch.argtypes = [HANDLE, POINTER(c_void_p), POINTER(DWORD)]
        d.SimConnect_GetLastSentPacketID.argtypes = [HANDLE, POINTER(DWORD)]
        for f in ("Open", "Close", "AddToDataDefinition", "ClearDataDefinition", "RequestDataOnSimObject",
                  "SetDataOnSimObject", "MapClientEventToSimEvent", "TransmitClientEvent", "GetNextDispatch",
                  "GetLastSentPacketID"):
            getattr(d, "SimConnect_" + f).restype = c_long
        self.h = HANDLE()
        self.lock = threading.RLock()
        self.connected = False
        self.state = {}
        self.last_data = 0.0
        self.alias = {}             # state key -> key it is read from (see poll)
        self.exceptions = {}          # sendID -> (name, index, time)
        self.event_ids = {}
        self.add_ids = {}             # sendID -> var key (main definition)
        self.bad_vars = set()
        self.once = {}                # request id -> result
        self.once_defs = {}           # (name, unit, kind) -> definition id: the sim allows ~1000 definitions per connection
        self._next_id = 100

    # ------------------------------------------------------------ basics
    def _sent_id(self):
        v = DWORD(0)
        self.dll.SimConnect_GetLastSentPacketID(self.h, byref(v))
        return v.value

    def _new_id(self):
        self._next_id += 1
        return self._next_id

    def open(self, name=b"First Officer"):
        with self.lock:
            hr = self.dll.SimConnect_Open(byref(self.h), name, None, 0, None, 0)
            if hr != 0:
                return False
            self.connected = True
            self.event_ids.clear()
            self.once_defs.clear()
            self.state = {}
            self.last_data = 0.0
            self._define()
        # give the sim a moment to reject unknown simvars, then rebuild without them
        t0 = time.time()
        while time.time() - t0 < 1.5:
            self.poll()
            time.sleep(0.02)
        if self.bad_vars:
            with self.lock:
                self.vars = [v for v in self.all_vars if v[0] not in self.bad_vars]
                self.dll.SimConnect_ClearDataDefinition(self.h, MAIN_DEF)
                self._define()
        return True

    def _define(self):
        self.add_ids.clear()
        for key, name, unit, kind in self.vars:
            if kind == "f":
                self.dll.SimConnect_AddToDataDefinition(self.h, MAIN_DEF, name.encode(), unit.encode(), DT_FLOAT64, 0, UNUSED)
            else:
                self.dll.SimConnect_AddToDataDefinition(self.h, MAIN_DEF, name.encode(), None, STR_TYPES[kind][0], 0, UNUSED)
            self.add_ids[self._sent_id()] = key
        self.fmt = "<" + "".join(_fmt(v[3]) for v in self.vars)
        self.size = struct.calcsize(self.fmt)
        self.dll.SimConnect_RequestDataOnSimObject(self.h, MAIN_REQ, MAIN_DEF, 0, PERIOD_SIM_FRAME, 0, 0, 2, 0)

    def close(self):
        with self.lock:
            if self.connected:
                try:
                    self.dll.SimConnect_Close(self.h)
                except OSError:
                    pass
            self.connected = False

    # ------------------------------------------------------------ dispatch
    def poll(self):
        """Process all pending messages. Returns True if new main data arrived."""
        got = False
        p = c_void_p()
        cb = DWORD(0)
        with self.lock:
            if not self.connected:
                return False
            for _ in range(200):
                hr = self.dll.SimConnect_GetNextDispatch(self.h, byref(p), byref(cb))
                if hr != 0 or not p.value:
                    break
                buf = ctypes.string_at(p.value, cb.value)
                rid = struct.unpack_from("<I", buf, 8)[0]
                if rid == RECV_SIMOBJECT_DATA:
                    req = struct.unpack_from("<I", buf, 12)[0]
                    if req == MAIN_REQ:
                        if len(buf) - 40 >= self.size:
                            vals = struct.unpack_from(self.fmt, buf, 40)
                            st = {}
                            for (key, _, _, kind), v in zip(self.vars, vals):
                                st[key] = v if kind == "f" else v.split(b"\0", 1)[0].decode("latin-1")
                            for key, src in self.alias.items():     # a type that keeps a value in another variable
                                if src in st:
                                    st[key] = st[src]
                            self.state = st
                            self.last_data = time.time()
                            got = True
                    elif req in self.once:
                        self.once[req] = buf[40:]
                elif rid == RECV_EXCEPTION:
                    code, send_id, index = struct.unpack_from("<III", buf, 12)
                    self.exceptions[send_id] = (EXCEPTIONS.get(code, str(code)), index, time.time())
                    if send_id in self.add_ids:
                        self.bad_vars.add(self.add_ids[send_id])
                elif rid == RECV_QUIT:
                    self.connected = False
                    break
            # forget old exceptions
            if len(self.exceptions) > 500:
                cut = time.time() - 60
                self.exceptions = {k: v for k, v in self.exceptions.items() if v[2] > cut}
        return got

    # ------------------------------------------------------------ events
    def event(self, name, value=0):
        """Transmit a key event. Returns list of packet ids to check with event_error()."""
        ids = []
        with self.lock:
            if not self.connected:
                raise ConnectionError("нет связи с симулятором")
            eid = self.event_ids.get(name)
            if eid is None:
                eid = self.event_ids[name] = self._new_id()
                self.dll.SimConnect_MapClientEventToSimEvent(self.h, eid, name.encode())
                ids.append(self._sent_id())
            self.dll.SimConnect_TransmitClientEvent(self.h, 0, eid, int(value) & 0xFFFFFFFF,
                                                    GROUP_PRIORITY_HIGHEST, EVENT_FLAG_GROUPID_IS_PRIORITY)
            ids.append(self._sent_id())
        return ids

    def event_error(self, ids, wait=0.25):
        time.sleep(wait)
        for i in ids:
            if i in self.exceptions:
                return self.exceptions[i][0]
        return None

    # ------------------------------------------------------------ one-off simvar get/set
    def _once_def(self, name, unit, kind):
        """(definition id, send id or None if reused). One definition per variable: a new one on every read ran into the
        sim's limit after a few hundred reads (747, 2026-12-11: every `get` failed until the window restarted)."""
        key = (name.upper(), unit, kind)
        if key in self.once_defs:
            return self.once_defs[key], None
        did = self.once_defs[key] = self._new_id()
        if kind == "f":
            self.dll.SimConnect_AddToDataDefinition(self.h, did, name.encode(), unit.encode(), DT_FLOAT64, 0, UNUSED)
        else:
            self.dll.SimConnect_AddToDataDefinition(self.h, did, name.encode(), None, STR_TYPES[kind][0], 0, UNUSED)
        return did, self._sent_id()

    def _drop_once_def(self, name, unit, kind):
        with self.lock:
            did = self.once_defs.pop((name.upper(), unit, kind), None)
            if did is not None and self.connected:
                self.dll.SimConnect_ClearDataDefinition(self.h, did)

    def get_once(self, name, unit, kind="f", timeout=1.5):
        with self.lock:
            if not self.connected:
                raise ConnectionError("нет связи с симулятором")
            did, add_id = self._once_def(name, unit, kind)
            rid = self._new_id()
            self.once[rid] = None
            self.dll.SimConnect_RequestDataOnSimObject(self.h, rid, did, 0, PERIOD_ONCE, 0, 0, 0, 0)
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.once.get(rid) is not None:
                raw = self.once.pop(rid)
                if kind == "f":
                    return struct.unpack_from("<d", raw)[0]
                return raw[:STR_TYPES[kind][1]].split(b"\0", 1)[0].decode("latin-1")
            if add_id in self.exceptions:
                self.once.pop(rid, None)
                self._drop_once_def(name, unit, kind)
                raise ValueError(f"симулятор не знает переменную {name} ({self.exceptions[add_id][0]})")
            time.sleep(0.02)
        self.once.pop(rid, None)
        raise TimeoutError("симулятор не ответил")

    def set_once(self, name, unit, value):
        with self.lock:
            if not self.connected:
                raise ConnectionError("нет связи с симулятором")
            did, add_id = self._once_def(name, unit, "f")
            data = ctypes.c_double(float(value))
            self.dll.SimConnect_SetDataOnSimObject(self.h, did, 0, 0, 0, 8, ctypes.cast(byref(data), c_void_p))
            set_id = self._sent_id()
        time.sleep(0.25)
        for i in (add_id, set_id):
            if i in self.exceptions:
                if i == add_id:
                    self._drop_once_def(name, unit, "f")
                raise ValueError(f"не удалось записать {name} ({self.exceptions[i][0]})")

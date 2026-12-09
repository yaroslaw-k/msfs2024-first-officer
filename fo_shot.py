"""Screenshot of the MSFS window (e.g. to read the CJ4 FMC) - ONLY when the sim is the foreground window.

A plain screen grab of the sim's area catches whatever window is on top: on 2026-12-06 an earlier ad-hoc
script captured the captain's private chats instead of the FMC. So: find the MSFS window by its process,
refuse unless it is the foreground window (checked before and after the grab), grab only its client area.
PrintWindow is no alternative: DirectX windows come out black.

    python fo_shot.py [fmc|full|X Y W H]      (or fo.cmd "shot fmc" while the FO window runs)
"""
import ctypes
import os
import struct
import sys
import zlib
from ctypes import wintypes as W

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT_DIR = os.path.join(HERE, "shots")
SIM_EXE = ("flightsimulator2024.exe", "flightsimulator.exe")

# parts of the client area as fractions (x, y, w, h). FMC: measured on 2560x1440, default cockpit view
# (X1460 Y595 290x200) - depends on the camera, use "shot X Y W H" if the view differs.
REGIONS = {"full": (0.0, 0.0, 1.0, 1.0), "fmc": (1460 / 2560, 595 / 1440, 290 / 2560, 200 / 1440)}

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32")
kernel32 = ctypes.WinDLL("kernel32")
user32.GetForegroundWindow.restype = W.HWND
user32.GetDC.restype = W.HDC
user32.GetDC.argtypes = [W.HWND]
user32.ReleaseDC.argtypes = [W.HWND, W.HDC]
user32.GetClientRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]
user32.ClientToScreen.argtypes = [W.HWND, ctypes.POINTER(W.POINT)]
user32.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
user32.IsWindowVisible.argtypes = [W.HWND]
user32.IsIconic.argtypes = [W.HWND]
user32.PrintWindow.argtypes = [W.HWND, W.HDC, W.UINT]
gdi32.CreateCompatibleDC.restype = W.HDC
gdi32.CreateCompatibleDC.argtypes = [W.HDC]
gdi32.CreateCompatibleBitmap.restype = W.HBITMAP
gdi32.CreateCompatibleBitmap.argtypes = [W.HDC, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype = W.HGDIOBJ
gdi32.SelectObject.argtypes = [W.HDC, W.HGDIOBJ]
gdi32.BitBlt.argtypes = [W.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HDC, ctypes.c_int,
                         ctypes.c_int, W.DWORD]
gdi32.GetDIBits.argtypes = [W.HDC, W.HBITMAP, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
gdi32.DeleteObject.argtypes = [W.HGDIOBJ]
gdi32.DeleteDC.argtypes = [W.HDC]
kernel32.OpenProcess.restype = W.HANDLE
kernel32.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
kernel32.CloseHandle.argtypes = [W.HANDLE]

SRCCOPY = 0x00CC0020
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_dpi_done = False


def _dpi_aware():
    # without it Windows scales coordinates on high-DPI screens and the grab misses the window
    global _dpi_done
    if not _dpi_done:
        _dpi_done = True
        try:
            user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


def _exe_of(hwnd):
    pid = W.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = W.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(h)


def _client_rect(hwnd):
    r = W.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    pt = W.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    return pt.x, pt.y, r.right - r.left, r.bottom - r.top


def find_sim_window():
    """The biggest visible top-level window of the MSFS process, or None."""
    found = []

    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd) and _exe_of(hwnd) in SIM_EXE:
            x, y, w, h = _client_rect(hwnd)
            found.append((w * h, hwnd))
        return True

    user32.EnumWindows(cb, 0)
    return max(found)[1] if found else None


def png_bytes(w, h, rgb):
    """Minimal PNG encoder (8-bit RGB) - no PIL in the venv."""
    stride = w * 3
    raw = b"".join(b"\x00" + bytes(rgb[y * stride:(y + 1) * stride]) for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def grab_screen(x, y, w, h):
    """RGB bytes of a screen rectangle."""
    sdc = user32.GetDC(None)
    mdc = gdi32.CreateCompatibleDC(sdc)
    bmp = gdi32.CreateCompatibleBitmap(sdc, w, h)
    old = gdi32.SelectObject(mdc, bmp)
    try:
        if not gdi32.BitBlt(mdc, 0, 0, w, h, sdc, x, y, SRCCOPY):
            raise OSError("BitBlt не удался")
        # BITMAPINFOHEADER: 32-bit, top-down (negative height)
        bih = struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        info = ctypes.create_string_buffer(bih, 44)
        bgra = ctypes.create_string_buffer(w * h * 4)
        gdi32.SelectObject(mdc, old)
        old = None
        if gdi32.GetDIBits(mdc, bmp, 0, h, bgra, info, 0) != h:
            raise OSError("GetDIBits не удался")
    finally:
        if old:
            gdi32.SelectObject(mdc, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mdc)
        user32.ReleaseDC(None, sdc)
    src = bgra.raw
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = src[2::4], src[1::4], src[0::4]
    return rgb


PW_CLIENTONLY, PW_RENDERFULLCONTENT = 1, 2


def grab_window(hwnd, w, h):
    """RGB bytes of the sim window's client area via PrintWindow: the window draws itself into our bitmap, so
    only the sim is in the picture even when other windows cover it (КВС 08.12: снимать и в фоне)."""
    wdc = user32.GetDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(wdc)
    bmp = gdi32.CreateCompatibleBitmap(wdc, w, h)
    old = gdi32.SelectObject(mdc, bmp)
    try:
        if not user32.PrintWindow(hwnd, mdc, PW_CLIENTONLY | PW_RENDERFULLCONTENT):
            raise OSError("PrintWindow не удался")
        bih = struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        info = ctypes.create_string_buffer(bih, 44)
        bgra = ctypes.create_string_buffer(w * h * 4)
        gdi32.SelectObject(mdc, old)
        old = None
        if gdi32.GetDIBits(mdc, bmp, 0, h, bgra, info, 0) != h:
            raise OSError("GetDIBits не удался")
    finally:
        if old:
            gdi32.SelectObject(mdc, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mdc)
        user32.ReleaseDC(hwnd, wdc)
    src = bgra.raw
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = src[2::4], src[1::4], src[0::4]
    if max(rgb[::997]) < 8:
        raise ValueError("сим в фоне отдал чёрный кадр — переключись в сим и повтори")
    return rgb


def grab_sim(hwnd):
    """(w, h, rgb) of the whole sim client area. In front: from the screen; behind other windows: PrintWindow of
    the sim window only (never the screen - that would catch the captain's own windows)."""
    client = _client_rect(hwnd)
    if client[2] < 50 or client[3] < 50:
        raise ValueError("окно MSFS слишком маленькое")
    cx, cy, cw, ch = client
    if user32.GetForegroundWindow() == hwnd:
        rgb = grab_screen(cx, cy, cw, ch)
        if user32.GetForegroundWindow() == hwnd:
            return cw, ch, rgb
    return cw, ch, grab_window(hwnd, cw, ch)


def crop_rgb(w, rgb, x, y, cw, ch):
    stride = w * 3
    return b"".join(bytes(rgb[(y + r) * stride + x * 3:(y + r) * stride + (x + cw) * 3]) for r in range(ch))


def region_rect(client, what):
    """Screen rectangle for 'fmc' / 'full' / [X, Y, W, H] (pixels inside the sim's client area)."""
    cx, cy, cw, ch = client
    if isinstance(what, str):
        if what not in REGIONS:
            raise ValueError(f"не знаю область «{what}» (есть: {', '.join(REGIONS)} или X Y W H)")
        fx, fy, fw, fh = REGIONS[what]
        x, y, w, h = round(fx * cw), round(fy * ch), round(fw * cw), round(fh * ch)
    else:
        x, y, w, h = (int(v) for v in what)
    x, y = max(0, min(x, cw - 1)), max(0, min(y, ch - 1))
    w, h = max(1, min(w, cw - x)), max(1, min(h, ch - y))
    return cx + x, cy + y, w, h


def shrink(w, h, rgb, n):
    """Every n-th pixel of every n-th row (fast nearest-neighbour downscale, no PIL)."""
    if n <= 1:
        return w, h, rgb
    stride, nw = w * 3, (w + n - 1) // n
    out = bytearray(nw * ((h + n - 1) // n) * 3)
    rows = [rgb[y * stride:(y + 1) * stride] for y in range(0, h, n)]
    line = bytearray(nw * 3)
    for i, r in enumerate(rows):
        line[0::3], line[1::3], line[2::3] = r[0::3 * n], r[1::3 * n], r[2::3 * n]
        out[i * nw * 3:(i + 1) * nw * 3] = line
    return nw, len(rows), out


def shot(what="fmc", out=None, scale=1):
    """Grab a part of the sim window to a PNG. Returns the file path. Only the sim window is ever captured.
    scale=2 saves every 2nd pixel (a whole 2560x1440 frame -> 1280x720, enough to see a panel)."""
    _dpi_aware()
    hwnd = find_sim_window()
    if not hwnd:
        raise ValueError("окно MSFS не найдено")
    if user32.IsIconic(hwnd):
        raise ValueError("окно MSFS свёрнуто — снимок не делаю")
    cw, ch, full = grab_sim(hwnd)
    x, y, w, h = region_rect((0, 0, cw, ch), what)
    rgb = crop_rgb(cw, full, x, y, w, h)
    w, h, rgb = shrink(w, h, rgb, scale)
    os.makedirs(SHOT_DIR, exist_ok=True)
    name = what if isinstance(what, str) else "area"
    out = out or os.path.join(SHOT_DIR, f"{name}.png")
    with open(out, "wb") as f:
        f.write(png_bytes(w, h, rgb))
    return out


def parse(args):
    if len(args) == 4 and all(a.lstrip("-").isdigit() for a in args):
        return [int(a) for a in args]
    return (args[0].lower() if args else "fmc")


if __name__ == "__main__":
    try:
        print(shot(parse(sys.argv[1:])))
    except (ValueError, OSError) as e:
        print(f"✗ {e}")
        sys.exit(1)

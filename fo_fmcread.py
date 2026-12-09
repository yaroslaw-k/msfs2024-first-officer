"""Find the CJ4 FMC (CDU) screen in a grab of the sim window and save a clean enlarged crop of it.

The FMC text is not available as simvars, so the FMC is read from a picture (by Claude). The camera moves all
the time (07.12: the FMC area changed between every two shots), so the screen is located in every grab: the
CDU screens are the lowest dark rectangles of the cockpit view, the left one is the captain's.

Windows OCR (Windows.Media.Ocr) was tried on 2026-12-07 and cannot read the CJ4 FMC font (wide-spaced
monospace: "TAKEOFF REF" -> "T AKE OFF", numbers garbled) - so no text output, only the picture.

    python fo_fmcread.py [shots\\full.png]    (offline: locate in a saved full shot -> shots\\fmc.png)
    fo.cmd "fmc read"                         (live: only when the sim is the foreground window, like "shot")
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT_DIR = os.path.join(HERE, "shots")

DARK = 40            # max(R, G, B) below this = screen background
CELL = 8             # grid cell, px


# ------------------------------------------------------------------ PNG in / out (no PIL in the venv)
def decode_png(path):
    """(w, h, rgb bytes) of an 8-bit RGB / RGBA PNG (what fo_shot writes). Slow (pure Python) - offline only."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, w, h, bpp = 8, b"", 0, 0, 3
    while pos < len(data):
        n, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if tag == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
            if depth != 8 or ctype not in (2, 6):
                raise ValueError("only 8-bit RGB/RGBA PNG")
            bpp = 3 if ctype == 2 else 4
        elif tag == b"IDAT":
            idat += body
        pos += 12 + n
    raw = zlib.decompress(idat)
    stride = w * bpp
    out = bytearray(h * stride)
    prev = bytearray(stride)
    i = 0
    for y in range(h):
        f = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        if f == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b, c = prev[x], (prev[x - bpp] if x >= bpp else 0)
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    if bpp == 4:
        rgb = bytearray(w * h * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = out[0::4], out[1::4], out[2::4]
        out = rgb
    return w, h, bytes(out)


# ------------------------------------------------------------------ locate the CDU screens
_DARK_TR = bytes(1 if v < DARK else 0 for v in range(256))


def dark_grid(w, h, rgb):
    """Fraction of dark pixels per CELL x CELL cell (every 2nd row/column sampled)."""
    gw, gh = w // CELL, h // CELL
    grid = [[0] * gw for _ in range(gh)]
    stride = w * 3
    half = CELL // 2
    for y in range(0, gh * CELL, 2):
        row = rgb[y * stride:(y + 1) * stride]
        r = int.from_bytes(row[0::6].translate(_DARK_TR), "big")
        g = int.from_bytes(row[1::6].translate(_DARK_TR), "big")
        b = int.from_bytes(row[2::6].translate(_DARK_TR), "big")
        d = (r & g & b).to_bytes((w + 1) // 2, "big")
        gr = grid[y // CELL]
        for cx in range(gw):
            gr[cx] += sum(d[cx * half:(cx + 1) * half])
    per_cell = half * half
    return [[v / per_cell for v in r] for r in grid]


def dark_boxes(grid, thr=0.55):
    """Connected dark areas: (x0, y0, x1, y1, fill) in cells."""
    gh, gw = len(grid), len(grid[0]) if grid else 0
    seen = [[False] * gw for _ in range(gh)]
    boxes = []
    for y in range(gh):
        for x in range(gw):
            if seen[y][x] or grid[y][x] < thr:
                continue
            stack, cells = [(y, x)], 0
            seen[y][x] = True
            x0 = x1 = x
            y0 = y1 = y
            while stack:
                cy, cx = stack.pop()
                cells += 1
                x0, x1, y0, y1 = min(x0, cx), max(x1, cx), min(y0, cy), max(y1, cy)
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < gh and 0 <= nx < gw and not seen[ny][nx] and grid[ny][nx] >= thr:
                        seen[ny][nx] = True
                        stack.append((ny, nx))
            boxes.append((x0, y0, x1, y1, cells / ((x1 - x0 + 1) * (y1 - y0 + 1))))
    return boxes


def colour_above(w, h, rgb, x, y, bw, bh):
    """Fraction of saturated pixels in the band of half the box height just above the box. Above a PFD/MFD
    map half sits the blue/brown attitude display (~0.6); above a CDU screen, the grey bezel (~0)."""
    n = s = 0
    for yy in range(max(0, y - bh // 2), y, 2):
        row = yy * w * 3
        for xx in range(x, min(w, x + bw), 2):
            i = row + xx * 3
            r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
            n += 1
            s += max(r, g, b) - min(r, g, b) > 80
    return s / n if n else 0.0


def find_cdus(w, h, rgb):
    """Screen rectangles (x, y, w, h) of the CDU displays, left first. Raises ValueError if none."""
    cand = []
    for x0, y0, x1, y1, fill in dark_boxes(dark_grid(w, h, rgb)):
        bw, bh = (x1 - x0 + 1) * CELL, (y1 - y0 + 1) * CELL
        if fill < 0.6 or bw < w * 0.06 or bh < h * 0.05 or bw > w * 0.3:   # 08.12: 0.04 let 104 px blobs in
            continue
        if not 1.0 <= bw / bh <= 1.8:          # CDU screen ~1.3 wide; the PFD/MFD lower halves too -> position
            continue
        # DABB 08.12: CDUs out of the frame -> the PFD map half was "the lowest screen" and got read as the FMC
        if colour_above(w, h, rgb, x0 * CELL, y0 * CELL, bw, bh) > 0.3:
            continue
        cand.append((y1, x0 * CELL, y0 * CELL, bw, bh))
    if not cand:
        raise ValueError("экран FMC в кадре не найден (вид не из кабины? FMC закрыт окном/субтитрами?)")
    # the CDUs are the lowest screens of the view: keep those whose bottom is near the lowest bottom
    low = max(c[0] for c in cand)
    return [(x, y, bw, bh) for _, x, y, bw, bh in sorted((c for c in cand if low - c[0] <= 6), key=lambda c: c[1])]


# ------------------------------------------------------------------ crop
def crop(w, h, rgb, box, scale=2, pad=6):
    """(w, h, rgb) of the box enlarged `scale` times (bilinear), colours kept (they mean something on the FMC)."""
    x, y, bw, bh = box
    x, y = max(0, x - pad), max(0, y - pad)
    bw, bh = min(w - x, bw + 2 * pad), min(h - y, bh + 2 * pad)
    stride = w * 3
    src = [rgb[(y + yy) * stride + x * 3:(y + yy) * stride + (x + bw) * 3] for yy in range(bh)]
    ow, oh = bw * scale, bh * scale
    out = bytearray(ow * oh * 3)
    xs = []
    for ox in range(ow):
        fx = (ox + 0.5) / scale - 0.5
        x0 = min(bw - 1, max(0, int(fx)))
        xs.append((x0 * 3, min(bw - 1, x0 + 1) * 3, min(1.0, max(0.0, fx - x0))))
    for oy in range(oh):
        fy = (oy + 0.5) / scale - 0.5
        y0 = min(bh - 1, max(0, int(fy)))
        r0, r1 = src[y0], src[min(bh - 1, y0 + 1)]
        ty = min(1.0, max(0.0, fy - y0))
        o = oy * ow * 3
        for a, b, tx in xs:
            for c in range(3):
                top = r0[a + c] + (r0[b + c] - r0[a + c]) * tx
                bot = r1[a + c] + (r1[b + c] - r1[a + c]) * tx
                out[o] = int(top + (bot - top) * ty)
                o += 1
    return ow, oh, bytes(out)


def save_cdu(w, h, rgb, which=0, out=None):
    """Locate the CDU (0 = left, 1 = right), save the enlarged crop. Returns (path, box)."""
    import fo_shot
    cdus = find_cdus(w, h, rgb)
    if which >= len(cdus):
        raise ValueError(f"в кадре {len(cdus)} экран(а) FMC — {'правого' if which else 'левого'} не видно")
    box = cdus[which]
    cw, ch, img = crop(w, h, rgb, box)
    os.makedirs(SHOT_DIR, exist_ok=True)
    out = out or os.path.join(SHOT_DIR, "fmc.png" if which == 0 else "fmc_r.png")
    with open(out, "wb") as f:
        f.write(fo_shot.png_bytes(cw, ch, img))
    return out, box


def read_live(which=0):
    """Grab the sim window (only the sim, also behind other windows - see fo_shot.grab_sim) and save the CDU crop."""
    import fo_shot
    fo_shot._dpi_aware()
    hwnd = fo_shot.find_sim_window()
    if not hwnd:
        raise ValueError("окно MSFS не найдено")
    if fo_shot.user32.IsIconic(hwnd):
        raise ValueError("окно MSFS свёрнуто — FMC не снимаю")
    cw, ch, rgb = fo_shot.grab_sim(hwnd)
    return save_cdu(cw, ch, bytes(rgb), which)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SHOT_DIR, "full.png")
    W, H, RGB = decode_png(src)
    print("CDU:", find_cdus(W, H, RGB))
    print(save_cdu(W, H, RGB))

#!/usr/bin/env python3
"""Turn a portrait photo into ASCII art for the About page (standard library only: a small PNG decoder).

    python3 tools/portrait.py [photo.png]   ->  writes src/pages/portrait.txt

The photo stays outside this public repository (default: ../PhilippHeider93-site-private/portrait.png).
An oval mask around the face fades the background to blank, so the busy surroundings do not become noise.
"""
from __future__ import annotations

import pathlib
import struct
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PHOTO = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / 'PhilippHeider93-site-private' / 'portrait.png'
OUT = ROOT / 'src' / 'pages' / 'portrait.txt'
OUT_DARK = ROOT / 'src' / 'pages' / 'portrait-dark.txt'   # light characters on a dark page
RAMP = ' .:-=+*#%@'                      # light to dark: dark ink on a light page
COLS, ROWS = 56, 50                       # a mono cell is about 0.6 as wide as high: rows follow the crop
CROP = (0.22, 0.72, 0.10, 0.92)           # head and shoulders: x0, x1, y0, y1 as fractions of the photo
FACE_X, FACE_Y, RADIUS_X, RADIUS_Y = 0.50, 0.44, 0.50, 0.58   # the oval, as fractions of the crop
EDGE, GAMMA = 1.4, 1.25


def read_png(path: pathlib.Path) -> tuple[int, int, list[list[float]]]:
    data = path.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    pos, idat, w = 8, b'', 0
    while pos < len(data):
        length, kind = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b'IHDR':
            w, h, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', body)
            assert depth == 8 and ctype in (2, 6) and interlace == 0, f'unsupported PNG (depth {depth}, type {ctype})'
            bpp = 3 if ctype == 2 else 4
        elif kind == b'IDAT':
            idat += body
        pos += 12 + length
    raw, stride, rows, prev = zlib.decompress(idat), w * bpp, [], bytearray(w * bpp)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b, c = prev[i], prev[i - bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append([(0.2126 * line[x * bpp] + 0.7152 * line[x * bpp + 1] + 0.0722 * line[x * bpp + 2]) / 255 for x in range(w)])
        prev = line
    return w, h, rows


def main() -> None:
    w, h, lum = read_png(PHOTO)
    cx0, cx1, cy0, cy1 = int(CROP[0] * w), int(CROP[1] * w), int(CROP[2] * h), int(CROP[3] * h)
    cw, ch = cx1 - cx0, cy1 - cy0
    cells = [[0.0] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLS):
            x0, x1 = cx0 + int(c * cw / COLS), cx0 + int((c + 1) * cw / COLS)
            y0, y1 = cy0 + int(r * ch / ROWS), cy0 + int((r + 1) * ch / ROWS)
            vals = [lum[y][x] for y in range(y0, y1) for x in range(x0, x1)]
            cells[r][c] = sum(vals) / len(vals)
    fade = [[0.0] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLS):
            dx, dy = ((c + 0.5) / COLS - FACE_X) / RADIUS_X, ((r + 0.5) / ROWS - FACE_Y) / RADIUS_Y
            fade[r][c] = max(0.0, min(1.0, (1.0 - (dx * dx + dy * dy)) * 3.0))
    # darkness, equalised over the cells inside the oval, plus the local edge strength
    inside = sorted(cells[r][c] for r in range(ROWS) for c in range(COLS) if fade[r][c] > 0.5)
    def rank(v: float) -> float:
        lo, hi = 0, len(inside)
        while lo < hi:
            mid = (lo + hi) // 2
            if inside[mid] < v: lo = mid + 1
            else: hi = mid
        return lo / len(inside)
    lines, dark_lines = [], []
    for r in range(ROWS):
        out, out_dark = [], []
        for c in range(COLS):
            v = cells[r][c]
            gx = cells[r][min(c + 1, COLS - 1)] - cells[r][max(c - 1, 0)]
            gy = cells[min(r + 1, ROWS - 1)][c] - cells[max(r - 1, 0)][c]
            edge = min(1.0, (gx * gx + gy * gy) ** 0.5 * EDGE)
            darkness = max(1 - rank(v), edge) ** GAMMA * fade[r][c]
            out.append(RAMP[min(len(RAMP) - 1, int(darkness * len(RAMP)))])
            lightness = (1 - darkness) * fade[r][c] if fade[r][c] > 0.02 else 0.0
            out_dark.append(RAMP[min(len(RAMP) - 1, int(lightness * len(RAMP)))])
        lines.append(''.join(out).rstrip())
        dark_lines.append(''.join(out_dark).rstrip())
    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    OUT_DARK.write_text('\n'.join(dark_lines) + '\n', encoding='utf-8')
    print(f'wrote {OUT.relative_to(ROOT)}: {COLS} x {ROWS}')


if __name__ == '__main__':
    main()

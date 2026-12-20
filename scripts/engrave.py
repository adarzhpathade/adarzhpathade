"""Shared font-outlining, concentric-ring engraving, and crow rasterization helpers."""
from __future__ import annotations

import base64
import io
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"

# --------------------------------------------------------------------------- text
_font_cache: dict[tuple[str, int | None], TTFont] = {}


def load_font(file: str, wght: int | None) -> TTFont:
    key = (file, wght)
    if key not in _font_cache:
        f = TTFont(FONTS / file)
        if wght is not None and "fvar" in f:
            f = instancer.instantiateVariableFont(f, {"wght": wght})
        _font_cache[key] = f
    return _font_cache[key]


def text_path(text: str, file: str, wght: int | None, size: float, tracking: float = 0.0):
    """Return (svg path d, width) for text whose baseline starts at (0, 0)."""
    font = load_font(file, wght)
    upm = font["head"].unitsPerEm
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    s = size / upm
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    x = 0.0
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None:
            continue
        gs[gname].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        x += hmtx[gname][0] * s + tracking * size
    return pen.getCommands(), x - (tracking * size if text else 0.0)


def glyph_path(ch: str, file: str, wght: int | None, size: float):
    """Return (svg path d, advance width) for a single glyph at baseline (0, 0)."""
    font = load_font(file, wght)
    upm = font["head"].unitsPerEm
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    s = size / upm
    gname = cmap.get(ord(ch))
    if gname is None:
        return "", 0.0
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    gs[gname].draw(TransformPen(pen, (s, 0, 0, -s, 0, 0)))
    return pen.getCommands(), hmtx[gname][0] * s


# ------------------------------------------------------------------------ helpers
def fmt(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def smoothstep(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sample_bilinear(field: np.ndarray, yy: np.ndarray, xx: np.ndarray) -> np.ndarray:
    h, w = field.shape
    mask_out = (yy < 0) | (yy > h - 1) | (xx < 0) | (xx > w - 1)
    yc = np.clip(yy, 0.0, h - 1.001)
    xc = np.clip(xx, 0.0, w - 1.001)
    y0 = yc.astype(int)
    x0 = xc.astype(int)
    fy = yc - y0
    fx = xc - x0
    a = field[y0, x0]
    b = field[y0, x0 + 1]
    c = field[y0 + 1, x0]
    d = field[y0 + 1, x0 + 1]
    val = (a * (1.0 - fx) + b * fx) * (1.0 - fy) + (c * (1.0 - fx) + d * fx) * fy
    return np.where(mask_out, 0.0, val)


# --------------------------------------------------------------- concentric rings
def _segment_to_path(cx: float, cy: float, r: float, thetas: np.ndarray, hws: np.ndarray) -> str:
    outer_r = r + hws
    inner_r = np.maximum(0.0, r - hws)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    ox = cx + outer_r * cos_t
    oy = cy + outer_r * sin_t
    ix = cx + inner_r * cos_t
    iy = cy + inner_r * sin_t

    pts = [f"{fmt(ox[0])} {fmt(oy[0])}"]
    for k in range(1, len(ox)):
        pts.append(f"L{fmt(ox[k])} {fmt(oy[k])}")
    for k in range(len(ix) - 1, -1, -1):
        pts.append(f"L{fmt(ix[k])} {fmt(iy[k])}")
    return "M" + "".join(pts) + "Z"


def concentric_rings(
    density: np.ndarray,
    cx_px: float,
    cy_px: float,
    px_to_canvas: float,
    cx: float,
    cy: float,
    r_min: float,
    r_max: float,
    dr: float = 4.6,
    arc_step: float = 4.0,
    min_hw: float = 0.22,
    cuts: tuple[float, ...] = (),
) -> list[str]:
    """Generate concentric variable-width ring SVG path strings.

    Returns len(cuts) + 1 path strings bucketed by radial cutoffs.
    """
    buckets: list[list[str]] = [[] for _ in range(len(cuts) + 1)]

    r = r_min
    while r <= r_max:
        n = max(72, int(2.0 * math.pi * r / arc_step))
        thetas = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
        sx = cx_px + (r * np.cos(thetas)) / px_to_canvas
        sy = cy_px + (r * np.sin(thetas)) / px_to_canvas
        dens = sample_bilinear(density, sy, sx)
        hws = 0.5 * dr * 0.96 * dens
        active = hws >= min_hw

        if active.any():
            if active.all():
                cos_t = np.cos(thetas)
                sin_t = np.sin(thetas)
                ox = cx + (r + hws) * cos_t
                oy = cy + (r + hws) * sin_t
                ix = cx + np.maximum(0.0, r - hws) * cos_t
                iy = cy + np.maximum(0.0, r - hws) * sin_t
                p_out = "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in zip(ox, oy)) + "Z"
                p_in = "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in zip(ix[::-1], iy[::-1])) + "Z"
                segs = [p_out + p_in]
            else:
                idx0 = int(np.argmin(active))
                rot_a = np.roll(active, -idx0)
                rot_t = np.roll(thetas, -idx0)
                rot_h = np.roll(hws, -idx0)
                segs = []
                i = 0
                while i < n:
                    if not rot_a[i]:
                        i += 1
                        continue
                    j = i
                    while j < n and rot_a[j]:
                        j += 1
                    if j - i >= 2:
                        segs.append(_segment_to_path(cx, cy, r, rot_t[i:j], rot_h[i:j]))
                    i = j

            b = 0
            for c in cuts:
                if r > c:
                    b += 1
            buckets[b].extend(segs)

        r += dr

    return ["".join(b) for b in buckets]


# ------------------------------------------------------------------ crow shapes
CROWS = {
    "soar": (
        "M-112 -22 C-92 -19 -68 -14 -46 -11 C-28 -8 -16 -9 -5 -7 "
        "C1 -10 8 -13 15 -12 C21 -11 25 -8 30 -6 C25 -4 20 -3 16 -2 "
        "C36 -7 62 -14 88 -17 C98 -18 106 -16 112 -12 C102 -10 92 -7 84 -3 "
        "C64 2 44 5 24 6 C14 7 6 8 -2 10 C-6 15 -11 22 -17 29 "
        "C-20 26 -21 23 -22 19 C-27 23 -32 27 -38 30 C-37 24 -34 18 -30 13 "
        "C-26 9 -20 6 -15 4 C-32 4 -50 2 -68 -2 C-84 -6 -98 -12 -112 -22 Z"
    ),
    "bank": (
        "M-78 14 C-60 4 -42 -4 -24 -9 C-13 -12 -5 -12 3 -9 "
        "C9 -12 15 -13 21 -10 C25 -8 28 -5 32 -3 C27 -2 22 -1 19 1 "
        "C34 -5 54 -14 74 -26 C81 -30 87 -30 92 -27 C84 -20 73 -11 61 -3 "
        "C46 5 30 9 15 11 C7 12 2 14 -3 18 C-7 23 -12 28 -18 33 "
        "C-21 29 -22 24 -20 19 C-24 22 -28 24 -33 25 C-31 19 -28 14 -24 10 "
        "C-38 11 -52 13 -66 15 C-71 16 -75 16 -78 14 Z"
    ),
    "down": (
        "M-72 20 C-56 4 -39 -10 -22 -16 C-12 -19 -3 -17 4 -13 "
        "C10 -15 17 -15 23 -11 C27 -8 30 -4 33 -1 C28 -1 23 0 18 1 "
        "C32 0 48 3 63 11 C70 15 76 21 80 28 C70 23 59 17 47 13 "
        "C34 9 22 7 11 7 C4 8 -2 10 -6 14 C-9 19 -13 25 -18 30 "
        "C-21 26 -22 21 -20 16 C-26 17 -31 15 -34 11 C-29 8 -23 5 -18 2 "
        "C-31 3 -45 8 -58 14 C-64 17 -68 19 -72 20 Z"
    ),
    "high": (
        "M-66 -28 C-48 -18 -31 -7 -16 1 C-9 4 -3 5 3 4 "
        "C8 1 13 -2 19 -2 C24 -2 28 0 32 3 C27 4 23 5 19 6 "
        "C33 -2 48 -12 62 -25 C68 -30 74 -33 78 -33 C70 -23 61 -12 50 -2 "
        "C38 7 25 12 12 13 C6 14 2 16 -2 20 C-5 24 -9 29 -14 33 "
        "C-17 30 -18 26 -17 22 C-21 25 -25 27 -30 28 C-28 22 -24 17 -20 13 "
        "C-32 7 -44 -2 -55 -13 C-60 -18 -64 -23 -66 -28 Z"
    ),
    "far": (
        "M-42 -8 C-30 -7 -19 -5 -9 -2 C-4 -1 1 -1 5 -2 "
        "C9 -4 14 -4 18 -1 C21 0 23 2 26 3 C22 4 19 4 16 4 "
        "C24 0 34 -4 44 -6 C48 -7 51 -6 54 -4 C47 -1 39 3 31 5 "
        "C22 7 13 8 4 8 C0 9 -4 11 -8 14 C-10 12 -11 10 -10 8 "
        "C-19 5 -29 0 -37 -4 C-39 -5 -41 -7 -42 -8 Z"
    ),
}

_TOKEN_RE = re.compile(r"[MCZ]|-?\d+(?:\.\d+)?")
_poly_cache: dict[str, list[tuple[float, float]]] = {}


def _parse_crow_polygon(pose: str, samples: int = 8) -> list[tuple[float, float]]:
    if pose in _poly_cache:
        return _poly_cache[pose]
    tokens = _TOKEN_RE.findall(CROWS[pose])
    pts: list[tuple[float, float]] = []
    i = 0
    cmd = ""
    cx = cy = 0.0
    while i < len(tokens):
        tok = tokens[i]
        if tok in ("M", "C", "Z"):
            cmd = tok
            i += 1
            if cmd == "Z":
                continue
        if cmd == "M":
            cx, cy = float(tokens[i]), float(tokens[i + 1])
            pts.append((cx, cy))
            i += 2
        elif cmd == "C":
            x1, y1 = float(tokens[i]), float(tokens[i + 1])
            x2, y2 = float(tokens[i + 2]), float(tokens[i + 3])
            x3, y3 = float(tokens[i + 4]), float(tokens[i + 5])
            for k in range(1, samples + 1):
                t = k / samples
                mt = 1.0 - t
                px = mt**3 * cx + 3 * mt**2 * t * x1 + 3 * mt * t**2 * x2 + t**3 * x3
                py = mt**3 * cy + 3 * mt**2 * t * y1 + 3 * mt * t**2 * y2 + t**3 * y3
                pts.append((px, py))
            cx, cy = x3, y3
            i += 6
    _poly_cache[pose] = pts
    return pts


def _motion_streak(field: np.ndarray, angle_deg: float, streak_len: float) -> np.ndarray:
    """Shutter-drag directional streak trailing backward along angle_deg."""
    if streak_len <= 0.5:
        return field
    rad = math.radians(angle_deg)
    # Trail backward (-cos, -sin) so the leading edge stays crisp
    dx = -math.cos(rad)
    dy = -math.sin(rad)
    steps = max(4, int(streak_len))
    h, w = field.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    acc = np.zeros_like(field)
    w_sum = 0.0
    for k in range(steps + 1):
        t = k / steps
        wt = math.exp(-2.2 * t * t)
        dist = t * streak_len
        acc += wt * sample_bilinear(field, yy + dy * dist, xx + dx * dist)
        w_sum += wt
    blurred = acc / max(w_sum, 1e-6)
    return np.clip(np.maximum(field * 0.96, blurred * 0.85), 0.0, 1.0)


def rasterize_crows(width: int, height: int, specs: list[tuple]) -> np.ndarray:
    """Rasterize crow specs into a [0, 1] density field with directional motion blur.

    Each spec: (pose, x, y, scale, rot_deg, opacity, streak_len)
    """
    field = np.zeros((height, width), dtype=np.float64)
    for pose, x, y, sc, rot, op, streak in specs:
        base_pts = _parse_crow_polygon(pose)
        rad = math.radians(rot)
        ca, sa = math.cos(rad), math.sin(rad)
        tpts = []
        for px, py in base_pts:
            sx, sy = px * sc, py * sc
            rx = x + sx * ca - sy * sa
            ry = y + sx * sa + sy * ca
            tpts.append((rx, ry))

        img = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(img)
        draw.polygon(tpts, fill=255)
        mask = np.asarray(img, dtype=np.float64) / 255.0
        if streak > 0:
            mask = _motion_streak(mask, rot, streak)
        field = np.maximum(field, mask * op)

    return np.clip(field, 0.0, 1.0)


# ------------------------------------------------------ 35mm frosted-glass veil
def gauss_2d(x, y, cx: float, cy: float, sx: float, sy: float, rot_deg: float = 0.0):
    """Rotated 2D Gaussian lobe in normalized [0, 1] coordinates."""
    rad = np.radians(rot_deg)
    ca, sa = np.cos(rad), np.sin(rad)
    xr = (x - cx) * ca + (y - cy) * sa
    yr = -(x - cx) * sa + (y - cy) * ca
    return np.exp(-((xr / sx) ** 2 + (yr / sy) ** 2))


def build_veil_png_b64(
    width: int,
    height: int,
    rgb: tuple[int, int, int],
    lobes: list[tuple[float, float, float, float, float, float]],
    peak_alpha: float,
    seed: int = 31,
    work_w: int = 320,
    blur1: float = 9.0,
    blur2: float = 22.0,
    edge_pad: tuple[float, float] = (0.14, 0.14),
    grain_std: float = 0.030,
) -> str:
    """Build a seamless transparent RGBA 35mm frosted-glass mist/shadow PNG as base64.

    Each lobe: (weight, cx, cy, sx, sy, rot_deg) in normalized [0, 1] coords.
    """
    work_h = max(8, int(round(work_w * height / width)))
    yy, xx = np.mgrid[0:work_h, 0:work_w]
    x = xx / max(work_w - 1, 1)
    y = yy / max(work_h - 1, 1)

    raw = np.zeros((work_h, work_w), dtype=np.float64)
    for w_lobe, cx, cy, sx, sy, rot_deg in lobes:
        raw += w_lobe * gauss_2d(x, y, cx, cy, sx, sy, rot_deg)
    raw_u8 = np.clip(raw / 1.45 * 255.0, 0, 255).astype(np.uint8)

    img = Image.fromarray(raw_u8, mode="L")
    b1 = np.asarray(img.filter(ImageFilter.GaussianBlur(radius=blur1)), dtype=np.float64) / 255.0
    b2 = np.asarray(img.filter(ImageFilter.GaussianBlur(radius=blur2)), dtype=np.float64) / 255.0
    field = 0.62 * b1 + 0.38 * b2

    ex, ey = edge_pad
    edge = (
        smoothstep(0.0, ex, x)
        * smoothstep(1.0, 1.0 - ex, x)
        * smoothstep(0.0, ey, y)
        * smoothstep(1.0, 1.0 - ey, y)
    )
    field = np.clip(field * edge, 0.0, 1.0) ** 1.15

    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, grain_std, field.shape) * (4.0 * field * (1.0 - field) + 0.05)
    alpha = np.clip((field + grain) * peak_alpha, 0.0, 1.0) * edge

    r, g, b = rgb
    rgba = np.empty((work_h, work_w, 4), dtype=np.uint8)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = np.round(alpha * 255.0).astype(np.uint8)

    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")

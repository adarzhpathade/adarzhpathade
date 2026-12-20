"""GitHub Activity section ('a year in orbit'): live 12-month long-exposure commit clock.

Uses real photographic walking silhouettes + data/contributions.json so it stays
automatically in sync with daily refreshes.
Writes assets/activity-dark.svg and assets/activity-light.svg (transparent backgrounds).
"""
from __future__ import annotations

import base64
import io
import json
import math
from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from engrave import build_veil_png_b64, fmt, sample_bilinear, smoothstep, text_path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "contributions.json"
WALKER_SIDE = ROOT / "scripts" / "walker_side.png"
WALKER_TURN = ROOT / "scripts" / "walker_turn.png"
OUT = ROOT / "assets"

W, H = 1200, 740
CX, CY = 600.0, 392.0
RX, RY = 382.0, 152.0
WORK_W = 640

THEMES = {
    "dark": {"ink": "#ededed", "rgb": (237, 237, 237), "veil_alpha": 0.16},
    "light": {"ink": "#111111", "rgb": (17, 17, 17), "veil_alpha": 0.28},
}

MONTH_NAMES = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
               "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


# ------------------------------------------------------------------ data loading
def load_activity(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    days = data.get("days", [])
    total = int(data.get("total", sum(d["contributionCount"] for d in days)))

    monthly: OrderedDict[str, int] = OrderedDict()
    for d in days:
        ym = d["date"][:7]
        monthly[ym] = monthly.get(ym, 0) + int(d["contributionCount"])

    items = list(monthly.items())[-12:]
    months = []
    for ym, cnt in items:
        m_idx = int(ym[5:7]) - 1
        months.append((MONTH_NAMES[m_idx], cnt))

    peak_month, peak_count = max(months, key=lambda x: x[1]) if months else ("—", 0)

    longest = cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            if cur > longest:
                longest = cur
        else:
            cur = 0

    return months, total, peak_month, peak_count, longest


# -------------------------------------------------------- photographic sprites
def load_walker_sprite(path: Path) -> np.ndarray:
    """Load grayscale walker photo and return alpha mask in [0, 1]."""
    im = Image.open(path).convert("L")
    arr = np.asarray(im, dtype=np.float64) / 255.0
    p2, p93 = np.percentile(arr, [2, 93])
    lum = np.clip((arr - p2) / max(p93 - p2, 1e-6), 0.0, 1.0)
    mask = np.clip((1.0 - lum) ** 1.15, 0.0, 1.0)
    return mask


def _paste_sprite(canvas: np.ndarray, sprite: np.ndarray, cx: float, cy: float, fig_h: float):
    """Bilinearly resize and paste a [0,1] sprite mask centered at (cx, cy)."""
    sh, sw = sprite.shape
    th = max(4, int(round(fig_h)))
    tw = max(4, int(round(sw * th / sh)))
    im = Image.fromarray(np.round(sprite * 255.0).astype(np.uint8), mode="L")
    im = im.resize((tw, th), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0

    ch, cw = canvas.shape
    x0 = int(round(cx - tw / 2.0))
    y0 = int(round(cy - th / 2.0))
    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    copy_w = min(tw - sx0, cw - dx0)
    copy_h = min(th - sy0, ch - dy0)
    if copy_w > 0 and copy_h > 0:
        canvas[dy0:dy0 + copy_h, dx0:dx0 + copy_w] = np.maximum(
            canvas[dy0:dy0 + copy_h, dx0:dx0 + copy_w],
            arr[sy0:sy0 + copy_h, sx0:sx0 + copy_w],
        )


def _pick_sprite(clock_idx: int, sprites: dict[str, np.ndarray]) -> np.ndarray:
    # 0=12 o'clock (JAN)..11=11 o'clock (DEC), clockwise
    if clock_idx in (11, 0, 1):
        return sprites["side"]
    if clock_idx in (2, 3, 4):
        return sprites["turn"]
    if clock_idx in (5, 6, 7):
        return sprites["side_left"]
    return sprites["turn_left"]


# ---------------------------------------------- 35mm curved tangential motion blur
def _curved_tangential_blur(mask: np.ndarray, theta: float, streak: float, rx_w: float, ry_w: float) -> np.ndarray:
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    tx0 = -rx_w * math.sin(theta)
    ty0 = ry_w * math.cos(theta)
    t_len = max(math.hypot(tx0, ty0), 1e-6)

    dt_span = streak / t_len
    steps = max(8, int(streak))
    acc = np.zeros_like(mask)
    w_sum = 0.0
    for k in range(-steps, steps + 1):
        u = k / steps
        ang = theta + u * 0.5 * dt_span
        dx = rx_w * (math.cos(ang) - math.cos(theta))
        dy = ry_w * (math.sin(ang) - math.sin(theta))
        wt = math.exp(-3.2 * u * u)
        acc += wt * sample_bilinear(mask, yy - dy, xx - dx)
        w_sum += wt
    return np.clip(acc / max(w_sum, 1e-6), 0.0, 1.0)


def build_orbit_layers(months: list[tuple[str, int]], sprites: dict[str, np.ndarray], theme: str) -> list[str]:
    """Generate 3 phase-staggered base64 RGBA PNG layers for the 12 orbiting figures."""
    work_h = int(round(WORK_W * H / W))
    scale_w = WORK_W / W
    cx_w, cy_w = CX * scale_w, CY * scale_w
    rx_w, ry_w = RX * scale_w, RY * scale_w

    peak = max((c for _, c in months), default=1)
    log_peak = math.log1p(max(peak, 1))

    layer_fields = [np.zeros((work_h, WORK_W), dtype=np.float64) for _ in range(3)]
    for i, (_, cnt) in enumerate(months):
        theta = -math.pi / 2.0 + i * (2.0 * math.pi / 12.0)
        intensity = (math.log1p(cnt) / log_peak) ** 0.85 if peak > 0 else 0.3

        depth = (math.sin(theta) + 1.0) / 2.0  # 0 back .. 1 front
        fig_h = 58.0 + 16.0 * depth + 8.0 * intensity
        fx = cx_w + rx_w * math.cos(theta)
        fy = cy_w + ry_w * math.sin(theta)

        mask = np.zeros((work_h, WORK_W), dtype=np.float64)
        _paste_sprite(mask, _pick_sprite(i, sprites), fx, fy, fig_h)

        # Curved tangential shutter-drag streak (11..18px in working coords)
        streak = 11.0 + 7.0 * (0.4 + 0.6 * depth)
        streaked = _curved_tangential_blur(mask, theta, streak, rx_w, ry_w)

        # Subtle optical DoF Gaussian blur: quiet/back softer, peak figures crisper
        dof_r = 0.8 + 0.9 * (1.0 - intensity) + 0.7 * (1.0 - depth)
        blurred_img = Image.fromarray(np.clip(streaked * 255.0, 0, 255).astype(np.uint8), mode="L")
        blurred_img = blurred_img.filter(ImageFilter.GaussianBlur(radius=dof_r))
        field = np.asarray(blurred_img, dtype=np.float64) / 255.0

        peak_val = max(field.max(), 1e-6)
        field = (field / peak_val) ** (1.05 - 0.22 * intensity)

        target_op = 0.24 + 0.74 * intensity
        layer = layer_fields[i % 3]
        layer_fields[i % 3] = np.maximum(layer, field * target_op)

    yy, xx = np.mgrid[0:work_h, 0:WORK_W]
    nx = xx / max(WORK_W - 1, 1)
    ny = yy / max(work_h - 1, 1)
    edge = (
        smoothstep(0.0, 0.06, nx)
        * smoothstep(1.0, 0.94, nx)
        * smoothstep(0.0, 0.06, ny)
        * smoothstep(1.0, 0.94, ny)
    )

    r, g, b = THEMES[theme]["rgb"]
    b64_layers: list[str] = []
    for k, f in enumerate(layer_fields):
        rng = np.random.default_rng(70 + k)
        grain = rng.normal(0.0, 0.025, f.shape) * (4.0 * f * (1.0 - f))
        alpha = np.clip((f + grain) * edge, 0.0, 1.0)
        rgba = np.empty((work_h, WORK_W, 4), dtype=np.uint8)
        rgba[..., 0] = r
        rgba[..., 1] = g
        rgba[..., 2] = b
        rgba[..., 3] = np.round(alpha * 255.0).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
        b64_layers.append(base64.b64encode(buf.getvalue()).decode("ascii"))
    return b64_layers


# ----------------------------------------------------------------- dial & labels
def render_labels_and_stats(
    months: list[tuple[str, int]],
    total: int,
    peak_month: str,
    peak_count: int,
    longest_streak: int,
    ink: str,
) -> str:
    elems: list[str] = []

    # Top eyebrow + italic serif title
    eb_d, eb_w = text_path("LAST 12 MONTHS   ·   IN MOTION", "InstrumentSerif-Regular.ttf", None, 14.0, 0.28)
    ti_d, ti_w = text_path("a year in orbit", "InstrumentSerif-Italic.ttf", None, 48.0, 0.0)
    elems.append(f'<path transform="translate({fmt((W - eb_w) / 2.0)} 52)" opacity=".58" d="{eb_d}"/>')
    elems.append(f'<path transform="translate({fmt((W - ti_w) / 2.0)} 108)" opacity=".92" d="{ti_d}"/>')

    # Subtle hairline ellipse ticks + 12 watch-dial month/count labels
    rx_tick_in, ry_tick_in = 436.0, 190.0
    rx_tick_out, ry_tick_out = 448.0, 198.0
    rx_lbl, ry_lbl = 486.0, 228.0
    peak = max((c for _, c in months), default=1)
    log_peak = math.log1p(max(peak, 1))

    for i, (m_abbr, cnt) in enumerate(months):
        theta = -math.pi / 2.0 + i * (2.0 * math.pi / 12.0)
        intensity = (math.log1p(cnt) / log_peak) ** 0.85 if peak > 0 else 0.3
        op = 0.42 + 0.52 * intensity
        c_t, s_t = math.cos(theta), math.sin(theta)

        x1, y1 = CX + rx_tick_in * c_t, CY + ry_tick_in * s_t
        x2, y2 = CX + rx_tick_out * c_t, CY + ry_tick_out * s_t
        elems.append(
            f'<line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}" '
            f'stroke="{ink}" stroke-width="1" opacity="{0.14 + 0.18 * intensity:.2f}"/>'
        )

        lx = CX + rx_lbl * c_t
        ly = CY + ry_lbl * s_t
        m_d, m_w = text_path(m_abbr, "JetBrainsMono.ttf", 350, 11.0, 0.14)
        c_d, c_w = text_path(str(cnt), "Geist.ttf", 350, 15.0, -0.01)

        if abs(c_t) < 0.18:
            mx = lx - m_w / 2.0
            cx_t = lx - c_w / 2.0
            my = ly - 4.0 if s_t < 0 else ly + 6.0
            cy_t = my + 18.0
        elif c_t > 0:
            mx = lx
            cx_t = lx
            my = ly - 4.0
            cy_t = my + 18.0
        else:
            mx = lx - m_w
            cx_t = lx - c_w
            my = ly - 4.0
            cy_t = my + 18.0

        elems.append(f'<path transform="translate({fmt(mx)} {fmt(my)})" opacity="{op * 0.80:.2f}" d="{m_d}"/>')
        elems.append(f'<path transform="translate({fmt(cx_t)} {fmt(cy_t)})" opacity="{op:.2f}" d="{c_d}"/>')

    # Optically centered yearly total inside the open orbit (no center silhouette)
    tot_str = f"{total:,}"
    tot_d, tot_w = text_path(tot_str, "InstrumentSerif-Italic.ttf", None, 66.0, 0.0)
    sub_d, sub_w = text_path("CONTRIBUTIONS", "InstrumentSerif-Regular.ttf", None, 13.0, 0.28)
    elems.append(f'<path transform="translate({fmt(CX - tot_w / 2.0)} 404)" opacity=".94" d="{tot_d}"/>')
    elems.append(f'<path transform="translate({fmt(CX - sub_w / 2.0)} 432)" opacity=".54" d="{sub_d}"/>')

    # Minimal bottom stats bar
    pk_d, _ = text_path(f"PEAK  {peak_month} · {peak_count}", "JetBrainsMono.ttf", 350, 12.0, 0.12)
    st_d, st_w = text_path(f"LONGEST STREAK  {longest_streak} DAYS", "JetBrainsMono.ttf", 350, 12.0, 0.12)
    elems.append(f'<path transform="translate(88 696)" opacity=".54" d="{pk_d}"/>')
    elems.append(f'<path transform="translate({fmt(1112 - st_w)} 696)" opacity=".54" d="{st_d}"/>')

    return "\n".join(elems)


# --------------------------------------------------------------------------- build
def build(theme: str, months, total, peak_month, peak_count, longest_streak, sprites) -> str:
    ink = THEMES[theme]["ink"]
    layers = build_orbit_layers(months, sprites, theme)
    veil_b64 = build_veil_png_b64(
        W, H, THEMES[theme]["rgb"],
        [
            (0.90, 0.50, 0.53, 0.34, 0.22, -3),
            (0.50, 0.30, 0.52, 0.16, 0.18, 10),
            (0.32, 0.70, 0.54, 0.15, 0.16, -8),
        ],
        peak_alpha=THEMES[theme]["veil_alpha"], seed=301, work_w=300,
        blur1=10, blur2=24, edge_pad=(0.12, 0.14), grain_std=0.028,
    )

    style = f"""
    .ink{{fill:{ink}}}
    .veil{{transform-origin:{fmt(CX)}px {fmt(CY)}px;animation:veil-breathe 18s ease-in-out infinite}}
    .ring0{{animation:shimmer0 10.5s ease-in-out infinite}}
    .ring1{{animation:shimmer1 10.5s ease-in-out -3.5s infinite}}
    .ring2{{animation:shimmer2 10.5s ease-in-out -7.0s infinite}}
    @keyframes veil-breathe{{0%,100%{{transform:scale(1);opacity:1}}50%{{transform:scale(1.02);opacity:.88}}}}
    @keyframes shimmer0{{0%,100%{{opacity:1;transform:translate(0,0)}}50%{{opacity:.76;transform:translate(2.5px,-1px)}}}}
    @keyframes shimmer1{{0%,100%{{opacity:1;transform:translate(0,0)}}50%{{opacity:.76;transform:translate(-2px,1.5px)}}}}
    @keyframes shimmer2{{0%,100%{{opacity:1;transform:translate(0,0)}}50%{{opacity:.78;transform:translate(1.5px,2px)}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
    """

    label = f"A year in orbit — {total:,} GitHub contributions across the last 12 months. Peak {peak_month} with {peak_count}."
    ring_svgs = "\n".join(
        f'<g class="ring{k}"><image x="0" y="0" width="{W}" height="{H}" '
        f'href="data:image/png;base64,{b64}"/></g>'
        for k, b64 in enumerate(layers)
    )

    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        '<g class="ink">',
        f'<g class="veil"><image x="0" y="0" width="{W}" height="{H}" href="data:image/png;base64,{veil_b64}"/></g>',
        ring_svgs,
        render_labels_and_stats(months, total, peak_month, peak_count, longest_streak, ink),
        "</g></svg>",
    ])


def main():
    OUT.mkdir(exist_ok=True)
    months, total, peak_month, peak_count, longest_streak = load_activity(DATA_PATH)
    print(f"loaded {len(months)} months, total={total}, peak={peak_month} ({peak_count}), streak={longest_streak}d")
    side = load_walker_sprite(WALKER_SIDE)
    turn = load_walker_sprite(WALKER_TURN)
    sprites = {
        "side": side,
        "side_left": np.fliplr(side),
        "turn": turn,
        "turn_left": np.fliplr(turn),
    }
    for theme in THEMES:
        svg = build(theme, months, total, peak_month, peak_count, longest_streak, sprites)
        p = OUT / f"activity-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()

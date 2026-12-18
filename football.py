#!/usr/bin/env python3
"""
GitHub Football Contribution Animation Generator.

Renders a studio-grade, theme-adaptive (dark + light) animated SVG card of a
GitHub user's real 53-week contribution calendar. An articulated footballer
stands on the left touchline and strikes spinning footballs along luminous
parabolic arcs with glowing comet trails into every active contribution day,
triggering impact flashes and shockwave rings before sweeping the pitch clean.

Pure standard-library Python 3 + SMIL SVG (no JavaScript, no external server).
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_USERNAME = "Shubhamyadav-coder"
DEFAULT_OUTPUT_DIR = "dist"
GRAPHQL_URL = "https://api.github.com/graphql"
MAX_RETRIES = 3

# ---- Card & Pitch Geometry (960 x 276 SVG canvas) ----
# Right rail aligns precisely at x = 932 across header KPIs, week-53 edge, touchline, and footer legend.
WIDTH = 960
HEIGHT = 276
PAD_X = 28
RIGHT_RAIL = WIDTH - PAD_X  # 932

CELL = 11
GAP = 3
STEP = CELL + GAP
GRID_X = 193                # 53 weeks -> 53*14 - 3 = 739px -> right edge = 932px (exact!)
GRID_Y = 102                # 7 rows  -> 7*14 - 3  = 95px  -> bottom edge = 197px
MONTH_Y = 90
GROUND_Y = 208              # Stadium turf baseline beneath footballer and pitch
FOOTER_LINE_Y = 228
FOOTER_TEXT_Y = 252

# Footballer placement on left pitch touchline (facing right toward grid)
HIP = (79.0, 178.0)
TORSO_PIVOT = (77.0, 172.0)
SHOULDER_L = (70.0, 154.0)
SHOULDER_R = (85.0, 154.0)
FOOT = (110.0, 202.0)       # Ball rest spot on turf in front of striker

MAX_ANIMATED_SHOTS = 180    # Keep SVG lightweight & brisk even for 365-day streaks

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg_top": "#0d1117",
        "bg_bottom": "#080b10",
        "card_border": "#262c36",
        "card_inner_highlight": "#3b434f",
        "divider": "#1d232b",
        "kpi_divider": "#21262d",
        "floodlight": "#22c55e",
        "floodlight_opacity": "0.065",
        "pitch_line": "#2ea043",
        "turf_glow": "#22c55e",
        "title": "#f0f6fc",
        "subtitle": "#8b949e",
        "muted": "#6e7681",
        "metric_value": "#f0f6fc",
        "metric_label": "#7d8590",
        "badge_bg": "#0f171f",
        "badge_border": "#213d2e",
        "cell_empty_fill": "#161b22",
        "cell_empty_stroke": "#252b34",
        "levels": {
            "FIRST_QUARTILE": "#0e4429",
            "SECOND_QUARTILE": "#006d32",
            "THIRD_QUARTILE": "#26a641",
            "FOURTH_QUARTILE": "#39d353",
        },
        "level_strokes": {
            "FIRST_QUARTILE": "#196c3d",
            "SECOND_QUARTILE": "#1f883d",
            "THIRD_QUARTILE": "#3fb950",
            "FOURTH_QUARTILE": "#56d364",
        },
        "trail_color": "#39d353",
        "trail_core": "#bbf7d0",
        "ring_flash": "#dcfce7",
        "progress_track": "#161b22",
        "progress_fill": "#2ea043",
        "shadow_opacity": "0.55",
        # Sleek platinum-white away kit with emerald sash & dark obsidian shorts
        "skin": "#e8b48a",
        "skin_shadow": "#cc9164",
        "hair": "#161b22",
        "hair_highlight": "#30363d",
        "jersey_main": "#f0f6fc",
        "jersey_shade": "#cbd5e1",
        "jersey_accent": "#22c55e",
        "shorts": "#1e293b",
        "shorts_trim": "#22c55e",
        "sock": "#22c55e",
        "sock_band": "#f0f6fc",
        "boot": "#0f172a",
        "boot_accent": "#39d353",
        "ball_light": "#ffffff",
        "ball_mid": "#e2e8f0",
        "ball_dark": "#94a3b8",
        "ball_patch": "#0f172a",
    },
    "light": {
        "bg_top": "#ffffff",
        "bg_bottom": "#f8fafc",
        "card_border": "#d0d7de",
        "card_inner_highlight": "#ffffff",
        "divider": "#e5e9ef",
        "kpi_divider": "#d8dee4",
        "floodlight": "#16a34a",
        "floodlight_opacity": "0.05",
        "pitch_line": "#1a7f37",
        "turf_glow": "#16a34a",
        "title": "#1f2328",
        "subtitle": "#57606a",
        "muted": "#6e7781",
        "metric_value": "#1f2328",
        "metric_label": "#656d76",
        "badge_bg": "#f0fdf4",
        "badge_border": "#bbf7d0",
        "cell_empty_fill": "#ebedf0",
        "cell_empty_stroke": "#dfe3e8",
        "levels": {
            "FIRST_QUARTILE": "#9be9a8",
            "SECOND_QUARTILE": "#40c463",
            "THIRD_QUARTILE": "#30a14e",
            "FOURTH_QUARTILE": "#216e39",
        },
        "level_strokes": {
            "FIRST_QUARTILE": "#7dd890",
            "SECOND_QUARTILE": "#2ea84f",
            "THIRD_QUARTILE": "#24873e",
            "FOURTH_QUARTILE": "#18532b",
        },
        "trail_color": "#16a34a",
        "trail_core": "#86efac",
        "ring_flash": "#15803d",
        "progress_track": "#eaeef2",
        "progress_fill": "#1a7f37",
        "shadow_opacity": "0.18",
        # Deep obsidian kit with emerald sash & slate shorts
        "skin": "#e8b48a",
        "skin_shadow": "#cc9164",
        "hair": "#111827",
        "hair_highlight": "#374151",
        "jersey_main": "#111827",
        "jersey_shade": "#1f2937",
        "jersey_accent": "#22c55e",
        "shorts": "#334155",
        "shorts_trim": "#22c55e",
        "sock": "#16a34a",
        "sock_band": "#ffffff",
        "boot": "#0f172a",
        "boot_accent": "#22c55e",
        "ball_light": "#ffffff",
        "ball_mid": "#f1f5f9",
        "ball_dark": "#cbd5e1",
        "ball_patch": "#1e293b",
    },
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""


def fetch_contribution_calendar(username: str, token: str) -> dict[str, Any]:
    """Fetch contribution calendar from GitHub GraphQL API with retry and rate-limit handling."""
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "football-contribution-animation",
    }

    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        req = urllib.request.Request(GRAPHQL_URL, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as res:
                remaining = res.headers.get("X-RateLimit-Remaining")
                if remaining is not None and int(remaining) < 10:
                    print(f"Warning: GitHub API rate limit low ({remaining} remaining).", file=sys.stderr)
                body = json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            if exc.code == 401:
                raise RuntimeError(
                    "GitHub API authentication failed (HTTP 401). "
                    "Check that GITHUB_TOKEN is valid and not expired."
                ) from exc
            if exc.code in (403, 429):
                retry_after = exc.headers.get("Retry-After")
                reset_ts = exc.headers.get("X-RateLimit-Reset")
                wait_s = int(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
                if attempt < MAX_RETRIES and wait_s <= 60:
                    print(
                        f"Rate limited (HTTP {exc.code}). Retrying in {wait_s}s "
                        f"(attempt {attempt}/{MAX_RETRIES})...",
                        file=sys.stderr,
                    )
                    time.sleep(wait_s)
                    last_error = exc
                    continue
                reset_info = f" (resets at epoch {reset_ts})" if reset_ts else ""
                raise RuntimeError(
                    f"GitHub API rate limit or permission error (HTTP {exc.code}){reset_info}: {error_body}"
                ) from exc
            if exc.code >= 500 and attempt < MAX_RETRIES:
                wait_s = 2 ** attempt
                print(
                    f"GitHub API server error (HTTP {exc.code}). Retrying in {wait_s}s "
                    f"(attempt {attempt}/{MAX_RETRIES})...",
                    file=sys.stderr,
                )
                time.sleep(wait_s)
                last_error = exc
                continue
            raise RuntimeError(f"GitHub API HTTP error {exc.code}: {error_body}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt < MAX_RETRIES:
                wait_s = 2 ** attempt
                print(
                    f"Network error contacting GitHub API: {exc}. Retrying in {wait_s}s "
                    f"(attempt {attempt}/{MAX_RETRIES})...",
                    file=sys.stderr,
                )
                time.sleep(wait_s)
                last_error = exc
                continue
            raise RuntimeError(f"Failed to contact GitHub API after {MAX_RETRIES} attempts: {exc}") from exc

        if body.get("errors"):
            messages = "; ".join(err.get("message", str(err)) for err in body["errors"])
            raise RuntimeError(f"GitHub GraphQL API returned errors: {messages}")

        user = (body.get("data") or {}).get("user")
        if not user:
            raise RuntimeError(f"GitHub user '{username}' was not found.")

        return user["contributionsCollection"]["contributionCalendar"]

    raise RuntimeError(f"Failed to fetch contribution calendar: {last_error}")


def level_for(day: dict[str, Any]) -> str:
    """Resolve quartile level string for an active contribution day."""
    level = day.get("contributionLevel")
    if level in ("FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"):
        return level
    count = day.get("contributionCount", 0)
    if count <= 2:
        return "FIRST_QUARTILE"
    if count <= 5:
        return "SECOND_QUARTILE"
    if count <= 9:
        return "THIRD_QUARTILE"
    return "FOURTH_QUARTILE"


def format_short_date(iso_date: str) -> str:
    """Format YYYY-MM-DD as 'Dec 18'."""
    try:
        parsed = dt.date.fromisoformat(iso_date)
        return parsed.strftime("%b %d").replace(" 0", " ")
    except ValueError:
        return iso_date


def quad_bezier_length(
    x0: float, y0: float, cx: float, cy: float, x1: float, y1: float, steps: int = 24
) -> float:
    """Accurately integrate quadratic Bezier arc length so comet dash stays synced with animateMotion."""
    total = 0.0
    px, py = x0, y0
    for i in range(1, steps + 1):
        u = i / steps
        inv = 1.0 - u
        nx = inv * inv * x0 + 2.0 * inv * u * cx + u * u * x1
        ny = inv * inv * y0 + 2.0 * inv * u * cy + u * u * y1
        total += math.hypot(nx - px, ny - py)
        px, py = nx, ny
    return total


def compute_month_labels(weeks: list[dict[str, Any]]) -> list[tuple[int, str]]:
    """Return (x_pixel, month_abbr) for each month transition without overlapping labels."""
    labels: list[tuple[int, str]] = []
    last_month: int | None = None
    last_x = -100
    for idx, week in enumerate(weeks):
        days = week.get("contributionDays") or []
        if not days:
            continue
        try:
            d = dt.date.fromisoformat(days[0]["date"])
        except (KeyError, ValueError):
            continue
        x = GRID_X + idx * STEP
        if d.month != last_month:
            if labels and x - last_x < 28:
                labels[-1] = (x, d.strftime("%b"))
            else:
                labels.append((x, d.strftime("%b")))
            last_month = d.month
            last_x = x
    return labels


def compute_stats(calendar: dict[str, Any]) -> dict[str, Any]:
    """Compute real activity metadata strictly from the user's contribution calendar."""
    weeks = calendar.get("weeks", [])
    total = int(calendar.get("totalContributions", 0))
    active_days = 0
    peak_count = 0
    peak_date = ""
    longest_streak = 0
    current_run = 0

    for week in weeks:
        for day in week.get("contributionDays", []):
            cnt = int(day.get("contributionCount", 0))
            if cnt > 0:
                active_days += 1
                current_run += 1
                if current_run > longest_streak:
                    longest_streak = current_run
                if cnt >= peak_count:
                    peak_count = cnt
                    peak_date = day.get("date", "")
            else:
                current_run = 0

    return {
        "total": total,
        "active_days": active_days,
        "peak_count": peak_count,
        "peak_date": format_short_date(peak_date) if peak_date else "—",
        "longest_streak": longest_streak,
    }


def render_soccer_ball_symbol(t: dict[str, Any], radius: float = 5.4) -> str:
    """Crisp 3D-shaded classic pentagon soccer ball reusable symbol."""
    r = radius
    return (
        f'<g id="ball">'
        f'<circle r="{r:.1f}" fill="url(#ball-grad)" stroke="{t["ball_patch"]}" stroke-width="0.75"/>'
        f'<g clip-path="url(#ball-clip)">'
        f'<polygon points="0,-2.1 2.0,-0.6 1.2,1.7 -1.2,1.7 -2.0,-0.6" fill="{t["ball_patch"]}"/>'
        f'<path d="M0,-2.1 L0,-5.4 M2.0,-0.6 L5.2,-1.7 M1.2,1.7 L3.3,4.5 '
        f'M-1.2,1.7 L-3.3,4.5 M-2.0,-0.6 L-5.2,-1.7" '
        f'stroke="{t["ball_patch"]}" stroke-width="0.55" stroke-opacity="0.75" fill="none"/>'
        f'<polygon points="-1.4,-5.4 1.4,-5.4 0.7,-4.1 -0.7,-4.1" fill="{t["ball_patch"]}"/>'
        f'<polygon points="5.4,-2.5 5.4,0.2 4.1,-0.8 4.4,-2.1" fill="{t["ball_patch"]}"/>'
        f'<polygon points="4.3,3.8 2.2,5.3 2.4,3.8 3.6,3.0" fill="{t["ball_patch"]}"/>'
        f'<polygon points="-4.3,3.8 -2.2,5.3 -2.4,3.8 -3.6,3.0" fill="{t["ball_patch"]}"/>'
        f'<polygon points="-5.4,-2.5 -5.4,0.2 -4.1,-0.8 -4.4,-2.1" fill="{t["ball_patch"]}"/>'
        f"</g>"
        f'<ellipse cx="-1.7" cy="-1.9" rx="1.6" ry="1.0" transform="rotate(-28 -1.7 -1.9)" '
        f'fill="#ffffff" fill-opacity="0.55"/>'
        f"</g>"
    )


def render_header_emblem(t: dict[str, Any]) -> str:
    """Minimal geometric pitch-and-ball badge in top-left header."""
    return (
        f'<g transform="translate({PAD_X}, 22)">'
        f'<rect width="36" height="36" rx="10" fill="{t["badge_bg"]}" '
        f'stroke="{t["badge_border"]}" stroke-width="1"/>'
        f'<path d="M7,28 L29,28" stroke="{t["jersey_accent"]}" stroke-opacity="0.45" '
        f'stroke-width="1.3" stroke-linecap="round"/>'
        f'<g transform="translate(18, 17) scale(1.48)">'
        f'<use href="#ball" xlink:href="#ball"/>'
        f"</g>"
        f"</g>"
    )


def render_header_kpis(t: dict[str, Any], stats: dict[str, Any]) -> str:
    """Editorial right-aligned KPI columns with hairline dividers (real calendar data only)."""
    items = [
        (f"{stats['total']:,}", "CONTRIBS"),
        (f"{stats['active_days']}", "ACTIVE DAYS"),
        (f"{stats['peak_count']}", f"PEAK · {stats['peak_date'].upper()}" if stats["peak_count"] else "PEAK DAY"),
    ]
    # Place 3 evenly spaced columns ending exactly at RIGHT_RAIL (932)
    col_right_xs = [RIGHT_RAIL - 210, RIGHT_RAIL - 110, RIGHT_RAIL]
    div_xs = [RIGHT_RAIL - 192, RIGHT_RAIL - 92]
    out: list[str] = []
    for (val, lbl), x in zip(items, col_right_xs):
        out.append(
            f'<text x="{x}" y="37" text-anchor="end" fill="{t["metric_value"]}" '
            f'font-family="{FONT_MONO}" font-size="16" font-weight="700" letter-spacing="-0.4">'
            f"{html.escape(val)}</text>"
            f'<text x="{x}" y="52" text-anchor="end" fill="{t["metric_label"]}" '
            f'font-family="{FONT_MONO}" font-size="8.5" font-weight="600" letter-spacing="0.7">'
            f"{html.escape(lbl)}</text>"
        )
    for dx in div_xs:
        out.append(
            f'<line x1="{dx}" y1="24" x2="{dx}" y2="54" stroke="{t["kpi_divider"]}" stroke-width="1"/>'
        )
    return "".join(out)


def render_footballer(
    t: dict[str, Any],
    leg_anim: str,
    torso_anim: str,
    front_arm_anim: str,
    back_arm_anim: str,
) -> str:
    """Articulated editorial vector footballer in an athletic striker stance."""
    return (
        f'<g id="footballer">'
        # Soft ground shadow under cleats
        f'<ellipse cx="77" cy="{GROUND_Y + 0.5}" rx="22" ry="3.2" fill="#000000" fill-opacity="{t["shadow_opacity"]}"/>'
        # ---- Back arm (natural bent athletic counterbalance) ----
        f"<g>"
        f'<path d="M70,153 L62,161 L55,166" fill="none" stroke="{t["skin_shadow"]}" '
        f'stroke-width="4.0" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M71,151 L65,157" fill="none" stroke="{t["jersey_shade"]}" '
        f'stroke-width="5.6" stroke-linecap="round"/>'
        f"{back_arm_anim}"
        f"</g>"
        # ---- Planted standing leg (left leg, bent knee driving power into shot) ----
        f'<g id="standing-leg">'
        f'<path d="M68,173 L76,173 L73,186 L65,185 Z" fill="{t["shorts"]}"/>'
        f'<path d="M65.5,184.5 L72.5,185.5 L71.5,191 L65,190 Z" fill="{t["skin_shadow"]}"/>'
        f'<path d="M65,190 L71.5,191 L70.8,202 L65.2,202 Z" fill="{t["sock"]}"/>'
        f'<rect x="65" y="192" width="6.5" height="1.5" fill="{t["sock_band"]}" opacity="0.9"/>'
        f'<rect x="65" y="194.5" width="6.3" height="1.1" fill="{t["sock_band"]}" opacity="0.65"/>'
        # Sculpted football cleat with studs
        f'<path d="M63,201 L76,201 C78.5,201 80,203 80,205.5 L80,207 L62.5,207 Z" fill="{t["boot"]}"/>'
        f'<path d="M64,205.4 L78.8,205.4" stroke="{t["boot_accent"]}" stroke-width="1.2" stroke-linecap="round"/>'
        f"</g>"
        # ---- Articulated kicking leg (right leg, rotates smoothly around HIP) ----
        f'<g id="kicking-leg">'
        f'<path d="M75,174 L84,174 L86,186 L76,187 Z" fill="{t["shorts"]}"/>'
        f'<path d="M83,175 L85,185" stroke="{t["shorts_trim"]}" stroke-width="1.4" stroke-linecap="round"/>'
        f'<path d="M77,186 L85,185.5 L84.8,192 L78,192 Z" fill="{t["skin"]}"/>'
        f'<path d="M78,192 L84.8,192 L84.5,202 L78.5,202 Z" fill="{t["sock"]}"/>'
        f'<rect x="78.1" y="193.5" width="6.6" height="1.5" fill="{t["sock_band"]}" opacity="0.95"/>'
        f'<rect x="78.2" y="196" width="6.5" height="1.1" fill="{t["sock_band"]}" opacity="0.7"/>'
        f'<path d="M77.5,201 L90.8,201.4 C93.2,202 94.6,203.8 94.6,206 L94.6,207 L77,207 Z" fill="{t["boot"]}"/>'
        f'<path d="M79,205.5 L93.2,205.5" stroke="{t["boot_accent"]}" stroke-width="1.3" stroke-linecap="round"/>'
        f"{leg_anim}"
        f"</g>"
        # ---- Upper body (slight athletic striker lean into shot) ----
        f'<g id="upper-body">'
        f'<path d="M67,170 L85,170 L86,178 L66,178 Z" fill="{t["shorts"]}"/>'
        # Athletic tapered jersey
        f'<path d="M68,149 C68,146.5 71,145 77,145 C82.5,145 86.5,147 87.5,150 '
        f'L85.5,171 L67.5,171 Z" fill="{t["jersey_main"]}"/>'
        # Crisp diagonal emerald sash + subtle shadow contour
        f'<path d="M77.5,145.5 L85.5,171 L80,171 L72.2,145.5 Z" fill="{t["jersey_accent"]}" fill-opacity="0.92"/>'
        f'<path d="M68,149 L73,149 L72,171 L67.5,171 Z" fill="{t["jersey_shade"]}" fill-opacity="0.32"/>'
        f'<path d="M73.5,145.5 Q77.5,149 81,145.5" fill="none" stroke="{t["jersey_accent"]}" stroke-width="1.6"/>'
        # Neck & head profile facing right
        f'<rect x="74.8" y="140" width="5" height="5.5" rx="2" fill="{t["skin_shadow"]}"/>'
        f'<ellipse cx="78.5" cy="134.8" rx="6.5" ry="7.1" fill="{t["skin"]}"/>'
        # Swept modern athlete hair
        f'<path d="M71.9,134.2 C71.7,128.2 75.5,126 80.7,126.7 C84.2,127.2 85.9,129.3 85.6,131.4 '
        f'C83.2,130.6 80,130.4 77.2,131.4 C75,132.2 74,134.4 73.6,136.5 '
        f'C72.4,136.2 72,135.2 71.9,134.2 Z" fill="{t["hair"]}"/>'
        f'<path d="M75,128.5 Q79.5,127.2 83.5,129" fill="none" stroke="{t["hair_highlight"]}" '
        f'stroke-width="1" stroke-linecap="round"/>'
        f'<circle cx="82.1" cy="134.3" r="0.9" fill="{t["hair"]}"/>'
        # Front arm (natural bent elbow in striker balance pose)
        f"<g>"
        f'<path d="M85,152 L91,159 L98,156" fill="none" stroke="{t["skin"]}" '
        f'stroke-width="4.0" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M84,150 L88.5,155.5" fill="none" stroke="{t["jersey_main"]}" '
        f'stroke-width="5.8" stroke-linecap="round"/>'
        f"{front_arm_anim}"
        f"</g>"
        f"{torso_anim}"
        f"</g>"
        f"</g>"
    )


def build_svg(
    calendar: dict[str, Any],
    username: str = DEFAULT_USERNAME,
    theme: str = "dark",
) -> str:
    """Build studio-grade deterministic SMIL-animated SVG from GitHub contribution calendar."""
    if theme not in THEMES:
        raise ValueError(f"Unknown theme '{theme}'. Choose from: {', '.join(THEMES)}")
    t = THEMES[theme]
    weeks = calendar.get("weeks", [])
    stats = compute_stats(calendar)
    month_labels = compute_month_labels(weeks)

    # 1. Build 53-week base tile grid and collect active days left-to-right.
    base_cells: list[str] = []
    all_active: list[dict[str, Any]] = []
    for x_idx, week in enumerate(weeks):
        for y_idx, day in enumerate(week.get("contributionDays", [])):
            cx = GRID_X + x_idx * STEP
            cy = GRID_Y + y_idx * STEP
            base_cells.append(
                f'<rect x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="2.5" '
                f'fill="{t["cell_empty_fill"]}" stroke="{t["cell_empty_stroke"]}" stroke-width="0.8"/>'
            )
            cnt = int(day.get("contributionCount", 0))
            if cnt > 0:
                lvl = level_for(day)
                all_active.append(
                    {
                        "cx": cx,
                        "cy": cy,
                        "tx": cx + CELL / 2.0,
                        "ty": cy + CELL / 2.0,
                        "count": cnt,
                        "level": lvl,
                        "fill": t["levels"][lvl],
                        "stroke": t["level_strokes"][lvl],
                    }
                )

    if len(all_active) > MAX_ANIMATED_SHOTS:
        stride = len(all_active) / MAX_ANIMATED_SHOTS
        shot_indices = {min(int(round(i * stride)), len(all_active) - 1) for i in range(MAX_ANIMATED_SHOTS)}
    else:
        shot_indices = set(range(len(all_active)))

    # 2. Compute true high-arching parabolic Bezier trajectories.
    shots: list[dict[str, Any]] = []
    static_active: list[dict[str, Any]] = []
    for idx, cell in enumerate(all_active):
        if idx not in shot_indices:
            static_active.append(cell)
            continue
        tx, ty = cell["tx"], cell["ty"]
        dist = math.hypot(tx - FOOT[0], ty - FOOT[1])
        flight = 0.52 + 0.52 * min(dist, 840.0) / 840.0
        # Genuine lofted football arc: crests cleanly above the grid (y = 66..84) without touching header
        peak_y = max(65.0, min(ty - 32.0, 82.0) - (len(shots) * 7) % 14)
        ctrl_x = FOOT[0] + (tx - FOOT[0]) * 0.44
        ctrl_y = 2.0 * peak_y - 0.5 * (FOOT[1] + ty)
        path = f"M{FOOT[0]:.1f},{FOOT[1]:.1f} Q{ctrl_x:.1f},{ctrl_y:.1f} {tx:.1f},{ty:.1f}"
        arc_len = round(quad_bezier_length(FOOT[0], FOOT[1], ctrl_x, ctrl_y, tx, ty), 1)
        shots.append(
            {
                **cell,
                "flight": flight,
                "path": path,
                "arc_len": arc_len,
            }
        )

    # 3. Unified synchronized timeline T.
    n = len(shots)
    if n == 0:
        interval = 1.6
        lead, tail = 0.8, 1.4
        total_dur = 4.0
    elif n <= 16:
        interval = max(0.88, min(1.08, 10.5 / n))
        lead, tail = 0.9, 2.3
        max_flight = max(s["flight"] for s in shots)
        total_dur = round(lead + n * interval + max_flight + tail, 4)
    else:
        interval = max(0.15, min(0.58, 25.0 / n))
        lead, tail = 0.8, 2.0
        max_flight = max(s["flight"] for s in shots)
        total_dur = round(lead + n * interval + max_flight + tail, 4)

    dur = f'dur="{total_dur}s" repeatCount="indefinite"'

    def frac(sec: float) -> str:
        return f"{min(1.0, max(0.0, sec / total_dur)):.6f}"

    for k, s in enumerate(shots):
        s["windup"] = lead + k * interval + 0.38 * interval
        s["kick"] = lead + k * interval + 0.64 * interval
        s["recover"] = lead + k * interval + 0.96 * interval
        s["hit"] = s["kick"] + s["flight"]

    # 4. Articulated Footballer Animations
    if n > 0:
        leg_frames: list[tuple[float, float]] = [(0.0, 0.0), (lead, 0.0)]
        torso_frames: list[tuple[float, float]] = [(0.0, 0.0), (lead, 0.0)]
        front_arm_frames: list[tuple[float, float]] = [(0.0, 0.0), (lead, 0.0)]
        back_arm_frames: list[tuple[float, float]] = [(0.0, 0.0), (lead, 0.0)]
        for s in shots:
            leg_frames += [(s["windup"], 38.0), (s["kick"], -48.0), (s["recover"], 0.0)]
            torso_frames += [(s["windup"], -5.5), (s["kick"], 7.5), (s["recover"], 0.0)]
            front_arm_frames += [(s["windup"], 14.0), (s["kick"], -18.0), (s["recover"], 0.0)]
            back_arm_frames += [(s["windup"], -16.0), (s["kick"], 20.0), (s["recover"], 0.0)]
        leg_frames.append((total_dur, 0.0))
        torso_frames.append((total_dur, 0.0))
        front_arm_frames.append((total_dur, 0.0))
        back_arm_frames.append((total_dur, 0.0))
    else:
        leg_frames = [(0.0, 0.0), (1.0, 12.0), (1.5, -18.0), (2.2, 0.0), (total_dur, 0.0)]
        torso_frames = [(0.0, 0.0), (1.0, -2.0), (1.5, 3.0), (2.2, 0.0), (total_dur, 0.0)]
        front_arm_frames = [(0.0, 0.0), (1.0, 5.0), (1.5, -6.0), (2.2, 0.0), (total_dur, 0.0)]
        back_arm_frames = [(0.0, 0.0), (1.0, -5.0), (1.5, 6.0), (2.2, 0.0), (total_dur, 0.0)]

    def make_rot(frames: list[tuple[float, float]], px: float, py: float) -> str:
        vals = ";".join(f"{ang:.1f} {px:.1f} {py:.1f}" for _, ang in frames)
        kts = ";".join(frac(sec) for sec, _ in frames)
        return (
            f'<animateTransform attributeName="transform" type="rotate" {dur} '
            f'values="{vals}" keyTimes="{kts}"/>'
        )

    leg_anim = make_rot(leg_frames, HIP[0], HIP[1])
    torso_anim = make_rot(torso_frames, TORSO_PIVOT[0], TORSO_PIVOT[1])
    front_arm_anim = make_rot(front_arm_frames, SHOULDER_R[0], SHOULDER_R[1])
    back_arm_anim = make_rot(back_arm_frames, SHOULDER_L[0], SHOULDER_L[1])

    # 5. Waiting ball on turf spot: disappears on kick and only reappears right as next wind-up begins
    reset_start = total_dur - 1.05
    reset_end = total_dur - 0.25
    if n > 0:
        spot_vals = ["1"]
        spot_kts = ["0.000000"]
        for k, s in enumerate(shots):
            k_t = s["kick"]
            hide_t = min(k_t + 0.015, total_dur - 0.05)
            if k + 1 < n:
                next_w = shots[k + 1]["windup"]
                reappear_start = max(hide_t + 0.04, next_w - 0.14)
                reappear_end = max(reappear_start + 0.06, next_w - 0.04)
            else:
                reappear_start = max(hide_t + 0.04, reset_start)
                reappear_end = max(reappear_start + 0.12, reset_end)
            reappear_start = min(reappear_start, total_dur - 0.03)
            reappear_end = min(reappear_end, total_dur - 0.01)
            spot_vals += ["1", "0", "0", "1"]
            spot_kts += [frac(k_t), frac(hide_t), frac(reappear_start), frac(reappear_end)]
        spot_vals.append("1")
        spot_kts.append("1.000000")
        waiting_ball_anim = (
            f'<animate attributeName="opacity" values="{";".join(spot_vals)}" '
            f'keyTimes="{";".join(spot_kts)}" {dur}/>'
        )
    else:
        waiting_ball_anim = ""

    # 6. Per-shot elements: active cell + sleek sliding comet tail + subtle arc hint + spinning ball + impact flash
    static_active_els: list[str] = []
    for c in static_active:
        glow = ' filter="url(#cell-glow)"' if c["level"] in ("THIRD_QUARTILE", "FOURTH_QUARTILE") else ""
        static_active_els.append(
            f'<rect x="{c["cx"]}" y="{c["cy"]}" width="{CELL}" height="{CELL}" rx="2.5" '
            f'fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="0.8"{glow}/>'
        )

    cell_els: list[str] = []
    trail_els: list[str] = []
    ring_els: list[str] = []
    ball_els: list[str] = []

    for idx, s in enumerate(shots):
        a = s["kick"]
        h = s["hit"]
        col = s["fill"]
        glow = ' filter="url(#cell-glow)"' if s["level"] in ("THIRD_QUARTILE", "FOURTH_QUARTILE") else ""

        wave_offset = (idx / max(1, n)) * 0.45
        cell_reset_start = min(reset_start + wave_offset * 0.6, total_dur - 0.22)
        cell_reset_end = min(reset_end + wave_offset * 0.3, total_dur - 0.02)
        fade_end = min(h + 0.16, cell_reset_start - 0.02)

        # Active cell starts full -> dims to 0.22 footprint on strike -> sweeps back at loop end
        cell_els.append(
            f'<rect x="{s["cx"]}" y="{s["cy"]}" width="{CELL}" height="{CELL}" rx="2.5" '
            f'fill="{col}" stroke="{s["stroke"]}" stroke-width="0.8"{glow}>'
            f'<animate attributeName="opacity" values="1;1;0.22;0.22;1;1" '
            f'keyTimes="0;{frac(h)};{frac(fade_end)};{frac(cell_reset_start)};{frac(cell_reset_end)};1" {dur}/>'
            f"</rect>"
        )

        # Sleek 64px luminous comet tail gliding right behind the spinning ball (NO static tether!)
        arc_len = s["arc_len"]
        tail_len = min(68.0, round(arc_len * 0.24, 1))
        gap_len = round(arc_len + 260.0, 1)
        comet_appear = min(a + 0.025, h - 0.02)
        comet_vanish = min(h + 0.08, total_dur - 0.01)
        # At offset = tail_len -> leading edge at s=0; at offset = -(arc_len - tail_len) -> leading edge at s=arc_len!
        end_offset = round(-(arc_len - tail_len), 1)
        past_offset = round(-arc_len, 1)
        trail_els.append(
            # Soft outer glow comet
            f'<path d="{s["path"]}" fill="none" stroke="{t["trail_color"]}" stroke-width="3.2" '
            f'stroke-linecap="round" stroke-dasharray="{tail_len} {gap_len}" stroke-dashoffset="{tail_len}" opacity="0">'
            f'<animate attributeName="stroke-dashoffset" values="{tail_len};{tail_len};{end_offset};{past_offset};{past_offset}" '
            f'keyTimes="0;{frac(a)};{frac(h)};{frac(comet_vanish)};1" {dur}/>'
            f'<animate attributeName="opacity" values="0;0;0.34;0.30;0;0" '
            f'keyTimes="0;{frac(a)};{frac(comet_appear)};{frac(h)};{frac(comet_vanish)};1" {dur}/>'
            f"</path>"
            # Crisp inner bright comet core
            f'<path d="{s["path"]}" fill="none" stroke="{t["trail_core"]}" stroke-width="1.2" '
            f'stroke-linecap="round" stroke-dasharray="{round(tail_len * 0.65, 1)} {gap_len}" '
            f'stroke-dashoffset="{round(tail_len * 0.65, 1)}" opacity="0">'
            f'<animate attributeName="stroke-dashoffset" '
            f'values="{round(tail_len * 0.65, 1)};{round(tail_len * 0.65, 1)};'
            f'{round(-(arc_len - tail_len * 0.65), 1)};{past_offset};{past_offset}" '
            f'keyTimes="0;{frac(a)};{frac(h)};{frac(comet_vanish)};1" {dur}/>'
            f'<animate attributeName="opacity" values="0;0;0.65;0.55;0;0" '
            f'keyTimes="0;{frac(a)};{frac(comet_appear)};{frac(h)};{frac(comet_vanish)};1" {dur}/>'
            f"</path>"
        )

        # Impact flash + expanding emerald shockwave ring at hit cell + subtle turf kick-burst at boot
        ring_peak = min(h + 0.03, total_dur - 0.03)
        ring_end = min(h + 0.38, total_dur - 0.01)
        flash_end = min(h + 0.18, total_dur - 0.01)
        kick_puff_peak = min(a + 0.03, total_dur - 0.03)
        kick_puff_end = min(a + 0.22, total_dur - 0.01)
        ring_els.append(
            # Subtle boot-strike turf shock ring at FOOT
            f'<circle cx="{FOOT[0]:.1f}" cy="{FOOT[1]:.1f}" r="2" fill="none" stroke="{t["trail_color"]}" '
            f'stroke-width="1.2" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;0.65;0;0" '
            f'keyTimes="0;{frac(a)};{frac(kick_puff_peak)};{frac(kick_puff_end)};1" {dur}/>'
            f'<animate attributeName="r" values="2;2;11;11" '
            f'keyTimes="0;{frac(a)};{frac(kick_puff_end)};1" {dur}/></circle>'
            # Bright tile hit flash
            f'<rect x="{s["cx"]}" y="{s["cy"]}" width="{CELL}" height="{CELL}" rx="2.5" '
            f'fill="{t["ring_flash"]}" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;0.88;0;0" '
            f'keyTimes="0;{frac(h)};{frac(ring_peak)};{frac(flash_end)};1" {dur}/></rect>'
            # Expanding shockwave ring on cell hit
            f'<circle cx="{s["tx"]:.1f}" cy="{s["ty"]:.1f}" r="2" fill="none" stroke="{col}" '
            f'stroke-width="1.6" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;0.95;0;0" '
            f'keyTimes="0;{frac(h)};{frac(ring_peak)};{frac(ring_end)};1" {dur}/>'
            f'<animate attributeName="r" values="2;2;13;13" '
            f'keyTimes="0;{frac(h)};{frac(ring_end)};1" {dur}/></circle>'
        )

        # Spinning 3D soccer ball in flight along parabolic arc
        appear_end = min(a + 0.02, h - 0.01)
        vanish_end = min(h + 0.04, total_dur - 0.01)
        ball_els.append(
            f'<g opacity="0">'
            f'<g><use href="#ball" xlink:href="#ball"/>'
            f'<animateTransform attributeName="transform" type="rotate" '
            f'values="0;0;540;540" keyTimes="0;{frac(a)};{frac(h)};1" {dur}/></g>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{frac(a)};{frac(appear_end)};{frac(h)};{frac(vanish_end)};1" {dur}/>'
            f'<animateMotion path="{s["path"]}" keyPoints="0;0;1;1" '
            f'keyTimes="0;{frac(a)};{frac(h)};1" calcMode="linear" {dur}/>'
            f"</g>"
        )

    # 7. Month & day-of-week labels
    month_svg = "".join(
        f'<text x="{mx}" y="{MONTH_Y}" fill="{t["muted"]}" font-family="{FONT_SANS}" '
        f'font-size="10" font-weight="500">{html.escape(label)}</text>'
        for mx, label in month_labels
    )
    day_svg = "".join(
        f'<text x="{GRID_X - 10}" y="{GRID_Y + row * STEP + 9}" text-anchor="end" '
        f'fill="{t["muted"]}" font-family="{FONT_SANS}" font-size="9.5" font-weight="500">{lbl}</text>'
        for row, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )

    # 8. Legend swatches aligned cleanly to RIGHT_RAIL (932)
    legend_colors = [
        (t["cell_empty_fill"], t["cell_empty_stroke"]),
        (t["levels"]["FIRST_QUARTILE"], t["level_strokes"]["FIRST_QUARTILE"]),
        (t["levels"]["SECOND_QUARTILE"], t["level_strokes"]["SECOND_QUARTILE"]),
        (t["levels"]["THIRD_QUARTILE"], t["level_strokes"]["THIRD_QUARTILE"]),
        (t["levels"]["FOURTH_QUARTILE"], t["level_strokes"]["FOURTH_QUARTILE"]),
    ]
    more_w = 28
    legend_start_x = RIGHT_RAIL - more_w - 5 * 14
    legend_rects = "".join(
        f'<rect x="{legend_start_x + i * 14}" y="{FOOTER_TEXT_Y - 9}" width="10" height="10" rx="2.2" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="0.7"/>'
        for i, (fill, stroke) in enumerate(legend_colors)
    )
    legend_svg = (
        f'<text x="{legend_start_x - 8}" y="{FOOTER_TEXT_Y}" text-anchor="end" '
        f'fill="{t["muted"]}" font-family="{FONT_SANS}" font-size="10">Less</text>'
        f"{legend_rects}"
        f'<text x="{RIGHT_RAIL}" y="{FOOTER_TEXT_Y}" text-anchor="end" '
        f'fill="{t["muted"]}" font-family="{FONT_SANS}" font-size="10">More</text>'
    )

    # 9. Header subtitle & synchronized footer telemetry aligned to GRID_X (193)
    safe_user = html.escape(username)
    contrib_word = "contribution" if stats["total"] == 1 else "contributions"
    subtitle = f"@{safe_user} · {stats['total']:,} {contrib_word} in the last year"

    prog_x = GRID_X
    prog_w = 148
    prog_end_t = shots[-1]["hit"] if n > 0 else total_dur * 0.75
    footer_left = (
        f'<circle cx="{PAD_X + 4}" cy="{FOOTER_TEXT_Y - 3.5}" r="3.2" fill="{t["jersey_accent"]}">'
        f'<animate attributeName="opacity" values="0.45;1;0.45" dur="2.2s" repeatCount="indefinite"/>'
        f"</circle>"
        f'<text x="{PAD_X + 14}" y="{FOOTER_TEXT_Y}" fill="{t["subtitle"]}" '
        f'font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.6">'
        f'MATCHDAY · {n} {"SHOT" if n == 1 else "SHOTS"}</text>'
        f'<rect x="{prog_x}" y="{FOOTER_TEXT_Y - 6}" width="{prog_w}" height="4" rx="2" '
        f'fill="{t["progress_track"]}"/>'
        f'<rect x="{prog_x}" y="{FOOTER_TEXT_Y - 6}" width="0" height="4" rx="2" '
        f'fill="{t["progress_fill"]}">'
        f'<animate attributeName="width" values="0;0;{prog_w};{prog_w};0" '
        f'keyTimes="0;{frac(lead)};{frac(prog_end_t)};{frac(reset_start)};1" {dur}/>'
        f"</rect>"
        f'<text x="{prog_x + prog_w + 10}" y="{FOOTER_TEXT_Y}" fill="{t["muted"]}" '
        f'font-family="{FONT_MONO}" font-size="9.5" letter-spacing="0.4">53 WEEKS</text>'
    )

    # 10. Stadium turf touchline aligned from PAD_X to RIGHT_RAIL
    pitch_ground = (
        f'<rect x="{PAD_X}" y="{GROUND_Y}" width="{RIGHT_RAIL - PAD_X}" height="6" '
        f'fill="url(#turf-grad)"/>'
        f'<line x1="{PAD_X}" y1="{GROUND_Y}" x2="{RIGHT_RAIL}" y2="{GROUND_Y}" '
        f'stroke="url(#touchline-grad)" stroke-width="1.5"/>'
        f'<ellipse cx="{FOOT[0]:.1f}" cy="{GROUND_Y + 0.5}" rx="5" ry="1.4" '
        f'fill="{t["pitch_line"]}" fill-opacity="0.48"/>'
        f'<path d="M{PAD_X + 10},{GROUND_Y} A32,12 0 0,1 {PAD_X + 74},{GROUND_Y}" '
        f'fill="none" stroke="{t["pitch_line"]}" stroke-opacity="0.18" stroke-width="1"/>'
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img">',
        f"<title>{safe_user} — GitHub Football Contribution Animation</title>",
        "<defs>",
        f'<linearGradient id="card-bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{t["bg_top"]}"/>'
        f'<stop offset="100%" stop-color="{t["bg_bottom"]}"/>'
        f"</linearGradient>",
        f'<radialGradient id="floodlight" cx="14%" cy="16%" r="52%">'
        f'<stop offset="0%" stop-color="{t["floodlight"]}" stop-opacity="{t["floodlight_opacity"]}"/>'
        f'<stop offset="100%" stop-color="{t["floodlight"]}" stop-opacity="0"/>'
        f"</radialGradient>",
        f'<linearGradient id="touchline-grad" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{t["pitch_line"]}" stop-opacity="0.06"/>'
        f'<stop offset="10%" stop-color="{t["pitch_line"]}" stop-opacity="0.68"/>'
        f'<stop offset="90%" stop-color="{t["pitch_line"]}" stop-opacity="0.48"/>'
        f'<stop offset="100%" stop-color="{t["pitch_line"]}" stop-opacity="0.06"/>'
        f"</linearGradient>",
        f'<linearGradient id="turf-grad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{t["turf_glow"]}" stop-opacity="0.11"/>'
        f'<stop offset="100%" stop-color="{t["turf_glow"]}" stop-opacity="0"/>'
        f"</linearGradient>",
        f'<radialGradient id="ball-grad" cx="35%" cy="30%" r="70%">'
        f'<stop offset="0%" stop-color="{t["ball_light"]}"/>'
        f'<stop offset="65%" stop-color="{t["ball_mid"]}"/>'
        f'<stop offset="100%" stop-color="{t["ball_dark"]}"/>'
        f"</radialGradient>",
        '<clipPath id="ball-clip"><circle r="5.4"/></clipPath>',
        '<filter id="cell-glow" x="-40%" y="-40%" width="180%" height="180%">'
        '<feGaussianBlur stdDeviation="1.8" result="blur"/>'
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        "</filter>",
        render_soccer_ball_symbol(t),
        "</defs>",
        # Card shell
        f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="14" '
        f'fill="url(#card-bg)" stroke="{t["card_border"]}" stroke-width="1"/>',
        f'<rect x="1.5" y="1.5" width="{WIDTH - 3}" height="{HEIGHT - 3}" rx="13" '
        f'fill="url(#floodlight)" stroke="{t["card_inner_highlight"]}" stroke-opacity="0.16" stroke-width="0.6"/>',
        # Header
        render_header_emblem(t),
        f'<text x="{PAD_X + 48}" y="37" fill="{t["title"]}" font-family="{FONT_SANS}" '
        f'font-size="16" font-weight="600" letter-spacing="-0.25">Contribution Pitch</text>',
        f'<text x="{PAD_X + 48}" y="53" fill="{t["subtitle"]}" font-family="{FONT_SANS}" '
        f'font-size="11.5">{subtitle}</text>',
        render_header_kpis(t, stats),
        # Calendar labels & base grid
        month_svg,
        day_svg,
        *base_cells,
        *static_active_els,
        # Pitch turf & articulated striker
        pitch_ground,
        render_footballer(t, leg_anim, torso_anim, front_arm_anim, back_arm_anim),
        # Waiting match ball on penalty spot
        f'<g transform="translate({FOOT[0]:.1f}, {FOOT[1]:.1f})">'
        f'<ellipse cx="0" cy="5.6" rx="4.2" ry="1.3" fill="#000000" fill-opacity="{t["shadow_opacity"]}"/>'
        f'<use href="#ball" xlink:href="#ball"/>'
        f"{waiting_ball_anim}</g>",
        # Animated cells, sliding comet trails, impact flashes/rings, and spinning balls
        *cell_els,
        *trail_els,
        *ring_els,
        *ball_els,
        # Footer divider & bar
        f'<line x1="{PAD_X}" y1="{FOOTER_LINE_Y}" x2="{RIGHT_RAIL}" y2="{FOOTER_LINE_Y}" '
        f'stroke="{t["divider"]}" stroke-width="1"/>',
        footer_left,
        legend_svg,
        "</svg>\n",
    ]
    return "".join(parts)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate studio-grade dark & light animated football SVGs from a GitHub contribution calendar."
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME),
        help=f"GitHub username (default: {DEFAULT_USERNAME})",
    )
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_OUTPUT_DIR,
        help=f"Directory for generated SVGs (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--theme",
        choices=("both", "dark", "light"),
        default="both",
        help="Theme variant(s) to generate (default: both)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        print(
            "Error: GITHUB_TOKEN environment variable is required to query the GitHub GraphQL API.",
            file=sys.stderr,
        )
        return 1

    try:
        calendar = fetch_contribution_calendar(args.username, token)
    except Exception as exc:
        print(f"Error fetching contributions for '{args.username}': {exc}", file=sys.stderr)
        return 1

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stats = compute_stats(calendar)

    themes = ("dark", "light") if args.theme == "both" else (args.theme,)
    for variant in themes:
        svg = build_svg(calendar, username=args.username, theme=variant)
        target = out_dir / f"football-{variant}.svg"
        target.write_text(svg, encoding="utf-8")
        print(
            f"Generated {target} ({variant}) for '{args.username}': "
            f"{stats['total']} contributions, {stats['active_days']} active days ({len(svg)} bytes)."
        )
        if variant == "dark":
            legacy = out_dir / "football-contribution.svg"
            legacy.write_text(svg, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

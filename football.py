#!/usr/bin/env python3
"""
GitHub Football Contribution Animation Generator.

A footballer stands in the left corner and kicks a football across your GitHub
contribution graph. Every active day is a target: he winds up and kicks, the
ball flies in a parabolic arc to hit that cell, and the cell pops with a ring.

Generates a pure, self-contained animated SVG (SMIL, no JavaScript) designed
for GitHub Actions and GitHub Profile READMEs.
"""

from __future__ import annotations

import argparse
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
DEFAULT_OUTPUT = "dist/football-contribution.svg"
GRAPHQL_URL = "https://api.github.com/graphql"
MAX_RETRIES = 3

# ---- layout (all in SVG pixels) ----
CELL, GAP = 10, 3
STEP = CELL + GAP
GRID_X, GRID_Y = 90, 30        # top-left of the contribution grid
GROUND = 126                   # y of the grass line
HEIGHT = 140
FOOT = (56, 122)               # where the ball sits at the footballer's feet
HIP = (41, 106)                # pivot point of the kicking leg

EMPTY_FILL = ("#9ca3af", 0.25)  # grey that works on light and dark backgrounds
SKIN, JERSEY, BOOT = "#f1c27d", "#2563eb", "#1f2937"

LEVEL_COLORS = {
    "FIRST_QUARTILE": "#9be9a8",
    "SECOND_QUARTILE": "#40c463",
    "THIRD_QUARTILE": "#30a14e",
    "FOURTH_QUARTILE": "#216e39",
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

        calendar = user["contributionsCollection"]["contributionCalendar"]
        return calendar

    raise RuntimeError(f"Failed to fetch contribution calendar: {last_error}")


def color_for(day: dict[str, Any]) -> str:
    """Return GitHub contribution green matching the day's quartile or count."""
    level = day.get("contributionLevel")
    if level in LEVEL_COLORS:
        return LEVEL_COLORS[level]
    count = day.get("contributionCount", 0)
    if count <= 2:
        return "#9be9a8"
    if count <= 5:
        return "#40c463"
    if count <= 9:
        return "#30a14e"
    return "#216e39"


def footballer(leg_anim: str) -> str:
    """A simple footballer facing right. Only the kicking leg is animated."""
    gy = GROUND
    hx, hy = HIP
    return (
        f'\n<g id="player">'
        f'\n  <rect x="33" y="{hy}" width="5" height="17" fill="{SKIN}"/>'
        f'\n  <rect x="33" y="{hy + 11}" width="5" height="6" fill="{JERSEY}"/>'
        f'\n  <rect x="31" y="{gy - 3}" width="9" height="3" rx="1" fill="{BOOT}"/>'
        f"\n  <g>"
        f'\n    <rect x="{hx - 2.5}" y="{hy}" width="5" height="17" fill="{SKIN}"/>'
        f'\n    <rect x="{hx - 2.5}" y="{hy + 11}" width="5" height="6" fill="{JERSEY}"/>'
        f'\n    <rect x="{hx - 2.5}" y="{gy - 3}" width="9" height="3" rx="1" fill="{BOOT}"/>'
        f"\n    {leg_anim}"
        f"\n  </g>"
        f'\n  <rect x="31" y="98" width="14" height="8" rx="2" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.6"/>'
        f'\n  <rect x="31" y="78" width="14" height="20" rx="3" fill="{JERSEY}"/>'
        f'\n  <line x1="32" y1="82" x2="24" y2="92" stroke="{SKIN}" stroke-width="3.5" stroke-linecap="round"/>'
        f'\n  <line x1="44" y1="82" x2="52" y2="88" stroke="{SKIN}" stroke-width="3.5" stroke-linecap="round"/>'
        f'\n  <circle cx="38" cy="72" r="6" fill="{SKIN}"/>'
        f'\n  <path d="M32 72 A6 6 0 0 1 44 72 Z" fill="{BOOT}"/>'
        f"\n</g>"
    )


def build_svg(weeks: list[dict[str, Any]], username: str = DEFAULT_USERNAME) -> str:
    """Build deterministic SMIL-animated SVG from GitHub contribution weeks."""
    grid_w = max(1, len(weeks)) * STEP - GAP
    width = GRID_X + grid_w + 16

    # 1. Static grey cells for every day; collect active days in kick order
    #    (column by column, top to bottom = oldest to newest, left to right).
    base: list[str] = []
    targets: list[tuple[int, int, dict[str, Any]]] = []
    for x, week in enumerate(weeks):
        for y, day in enumerate(week["contributionDays"]):
            cx, cy = GRID_X + x * STEP, GRID_Y + y * STEP
            base.append(
                f'<rect x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="2" '
                f'fill="{EMPTY_FILL[0]}" fill-opacity="{EMPTY_FILL[1]}"/>'
            )
            if day.get("contributionCount", 0) > 0:
                targets.append((cx, cy, day))

    # 2. One shot per target: the ball's arc ends exactly on the cell's centre.
    #    Farther cells take a bit longer to reach.
    shots: list[dict[str, Any]] = []
    for k, (cx, cy, day) in enumerate(targets):
        tx, ty = cx + CELL / 2, cy + CELL / 2
        dist = math.hypot(tx - FOOT[0], ty - FOOT[1])
        flight = 0.4 + 0.5 * min(dist, 800) / 800
        # Quadratic Bezier: choose the control point so the arc peaks above the target.
        peak = max(8, min(FOOT[1], ty) - 18 - (k * 7) % 13)
        ctrl_x = (FOOT[0] + tx) / 2
        ctrl_y = 2 * peak - 0.5 * (FOOT[1] + ty)
        path = f"M{FOOT[0]},{FOOT[1]} Q{ctrl_x:.1f},{ctrl_y:.1f} {tx:.1f},{ty:.1f}"
        shots.append(
            {
                "cx": cx,
                "cy": cy,
                "tx": tx,
                "ty": ty,
                "color": color_for(day),
                "flight": flight,
                "path": path,
            }
        )

    # 3. Timeline. Everything shares one loop length T so the animations stay in sync.
    n = len(shots)
    interval = max(0.12, min(0.6, 25 / n)) if n else 1.0  # seconds between kicks
    lead, tail = 0.8, 1.8
    max_flight = max((s["flight"] for s in shots), default=0.8)
    total_dur = round(lead + n * interval + max_flight + tail, 4)
    dur = f'dur="{total_dur}s" repeatCount="indefinite"'

    def frac(t: float) -> str:
        return f"{min(1.0, max(0.0, t / total_dur)):.6f}"

    for k, s in enumerate(shots):
        s["kick"] = lead + k * interval + 0.7 * interval  # moment boot meets ball
        s["hit"] = s["kick"] + s["flight"]                # moment ball meets cell

    # 4. Kicking leg: rest -> wind back (+30deg) -> strike forward (-40deg) -> rest
    leg: list[tuple[float, int]] = [(0.0, 0), (lead, 0)]
    for k in range(n):
        c = lead + k * interval
        leg += [(c + 0.45 * interval, 30), (c + 0.7 * interval, -40), (c + interval, 0)]
    leg.append((total_dur, 0))
    leg_anim = (
        f'<animateTransform attributeName="transform" type="rotate" {dur} '
        f'values="{";".join(f"{a} {HIP[0]} {HIP[1]}" for _, a in leg)}" '
        f'keyTimes="{";".join(frac(t) for t, _ in leg)}"/>'
    )

    # 5. Per shot: ball flies to the cell, cell fades out with a small ring "pop".
    cells, rings, balls = [], [], []
    reset_t = total_dur - 0.8
    for s in shots:
        col = s["color"]
        h = s["hit"]
        fade_end = min(h + 0.15, reset_t - 0.01)
        ring_mid = min(h + 0.02, total_dur - 0.02)
        ring_end = min(h + 0.3, total_dur - 0.01)
        cells.append(
            f'<rect x="{s["cx"]}" y="{s["cy"]}" width="{CELL}" height="{CELL}" rx="2" fill="{col}">'
            f'<animate attributeName="opacity" values="1;1;0;0;1" '
            f'keyTimes="0;{frac(h)};{frac(fade_end)};{frac(reset_t)};1" {dur}/></rect>'
        )
        rings.append(
            f'<circle cx="{s["tx"]:.1f}" cy="{s["ty"]:.1f}" r="1" fill="none" stroke="{col}" '
            f'stroke-width="1.5" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;0.9;0;0" '
            f'keyTimes="0;{frac(h)};{frac(ring_mid)};{frac(ring_end)};1" {dur}/>'
            f'<animate attributeName="r" values="1;1;9;9" '
            f'keyTimes="0;{frac(h)};{frac(ring_end)};1" {dur}/></circle>'
        )
        a = s["kick"]
        appear_end = min(a + 0.02, h - 0.01)
        vanish_end = min(h + 0.05, total_dur - 0.01)
        balls.append(
            f'<g opacity="0"><use href="#ball" xlink:href="#ball"/>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{frac(a)};{frac(appear_end)};{frac(h)};{frac(vanish_end)};1" {dur}/>'
            f'<animateMotion path="{s["path"]}" keyPoints="0;0;1;1" '
            f'keyTimes="0;{frac(a)};{frac(h)};1" calcMode="linear" {dur}/></g>'
        )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{HEIGHT}" viewBox="0 0 {width} {HEIGHT}" role="img">',
        f"<title>{username} GitHub Football Contribution Animation</title>",
        '<defs><g id="ball"><circle r="4" fill="#fff" stroke="#1f2937" stroke-width="1"/>'
        '<circle r="1.7" fill="#1f2937"/></g></defs>',
        *base,
        f'<line x1="10" y1="{GROUND}" x2="{width - 10}" y2="{GROUND}" '
        f'stroke="#22c55e" stroke-opacity="0.55" stroke-width="2"/>',
        footballer(leg_anim),
        f'<use href="#ball" xlink:href="#ball" x="{FOOT[0]}" y="{FOOT[1]}"/>',
        *cells,
        *rings,
        *balls,
        "</svg>\n",
    ]
    return "".join(parts)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate an animated football SVG from a GitHub user's contribution calendar."
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME),
        help=f"GitHub username (default: {DEFAULT_USERNAME})",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Output SVG file path (default: {DEFAULT_OUTPUT})",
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

    weeks = calendar.get("weeks", [])
    total = calendar.get("totalContributions", 0)
    active_days = sum(
        1 for w in weeks for d in w.get("contributionDays", []) if d.get("contributionCount", 0) > 0
    )

    svg = build_svg(weeks, username=args.username)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")

    print(
        f"Generated {out_path} for '{args.username}': "
        f"{total} contributions across {active_days} active days ({len(weeks)} weeks, {len(svg)} bytes)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

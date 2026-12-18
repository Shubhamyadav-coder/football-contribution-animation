"""
Footballer contribution graph.

A footballer stands in the left corner and shoots at your contribution graph.
Every active day is a target: he kicks, the ball flies in an arc and hits that
cell, and the cell pops. No goal, no net. Pure SVG (SMIL animation), no
JavaScript, so it works inside a GitHub README.

Put this file at api/football.py in a Vercel project.
"""
import json
import math
import os
import time
import urllib.request
from http.server import BaseHTTPRequestHandler

USERNAME = "Shubhamyadav-coder"  # hardcoded on purpose: strangers can't spend your token's quota
CACHE_SECONDS = 300

# ---- layout (all in SVG pixels) ----
CELL, GAP = 10, 3
STEP = CELL + GAP
GRID_X, GRID_Y = 90, 30        # top-left of the contribution grid
GROUND = 126                    # y of the grass line
HEIGHT = 140
FOOT = (56, 122)                # where the ball sits at the footballer's feet
HIP = (41, 106)                 # pivot point of the kicking leg

EMPTY_FILL = ('#9ca3af', 0.25)  # grey that works on light and dark backgrounds
SKIN, JERSEY, BOOT = "#f1c27d", "#2563eb", "#1f2937"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

_cache = {"time": 0, "weeks": None}


def fetch_weeks():
    """Contribution calendar from GitHub GraphQL, cached for a few minutes."""
    if _cache["weeks"] and time.time() - _cache["time"] < CACHE_SECONDS:
        return _cache["weeks"]

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Content-Type": "application/json",
            "User-Agent": "football-contrib",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.load(res)

    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    _cache.update(time=time.time(), weeks=weeks)
    return weeks


def color_for(count):
    if count <= 2:
        return "#9be9a8"
    if count <= 5:
        return "#40c463"
    if count <= 9:
        return "#30a14e"
    return "#216e39"


def footballer(leg_anim):
    """A simple footballer facing right. Only the kicking leg is animated."""
    gy = GROUND
    hx, hy = HIP
    return f"""
<g id="player">
  <rect x="33" y="{hy}" width="5" height="17" fill="{SKIN}"/>
  <rect x="33" y="{hy + 11}" width="5" height="6" fill="{JERSEY}"/>
  <rect x="31" y="{gy - 3}" width="9" height="3" rx="1" fill="{BOOT}"/>
  <g>
    <rect x="{hx - 2.5}" y="{hy}" width="5" height="17" fill="{SKIN}"/>
    <rect x="{hx - 2.5}" y="{hy + 11}" width="5" height="6" fill="{JERSEY}"/>
    <rect x="{hx - 2.5}" y="{gy - 3}" width="9" height="3" rx="1" fill="{BOOT}"/>
    {leg_anim}
  </g>
  <rect x="31" y="98" width="14" height="8" rx="2" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.6"/>
  <rect x="31" y="78" width="14" height="20" rx="3" fill="{JERSEY}"/>
  <line x1="32" y1="82" x2="24" y2="92" stroke="{SKIN}" stroke-width="3.5" stroke-linecap="round"/>
  <line x1="44" y1="82" x2="52" y2="88" stroke="{SKIN}" stroke-width="3.5" stroke-linecap="round"/>
  <circle cx="38" cy="72" r="6" fill="{SKIN}"/>
  <path d="M32 72 A6 6 0 0 1 44 72 Z" fill="{BOOT}"/>
</g>"""


def build_svg(weeks):
    grid_w = len(weeks) * STEP - GAP
    width = GRID_X + grid_w + 16

    # 1. Static grey cells for every day; collect active days in kick order
    #    (column by column, top to bottom = oldest to newest, so he works left to right).
    base, targets = [], []
    for x, week in enumerate(weeks):
        for y, day in enumerate(week["contributionDays"]):
            cx, cy = GRID_X + x * STEP, GRID_Y + y * STEP
            base.append(
                f'<rect x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="2" '
                f'fill="{EMPTY_FILL[0]}" fill-opacity="{EMPTY_FILL[1]}"/>'
            )
            if day["contributionCount"] > 0:
                targets.append((cx, cy, day["contributionCount"]))

    # 2. One shot per target: the ball's arc ends exactly on the cell's centre.
    #    Farther cells take a bit longer to reach.
    shots = []
    for k, (cx, cy, count) in enumerate(targets):
        tx, ty = cx + CELL / 2, cy + CELL / 2
        dist = math.hypot(tx - FOOT[0], ty - FOOT[1])
        flight = 0.4 + 0.5 * min(dist, 800) / 800
        # Quadratic Bezier: choose the control point so the arc peaks a little above the target.
        peak = max(8, min(FOOT[1], ty) - 18 - (k * 7) % 13)
        ctrl_x = (FOOT[0] + tx) / 2
        ctrl_y = 2 * peak - 0.5 * (FOOT[1] + ty)
        path = f"M{FOOT[0]},{FOOT[1]} Q{ctrl_x:.1f},{ctrl_y:.1f} {tx:.1f},{ty:.1f}"
        shots.append({"cx": cx, "cy": cy, "tx": tx, "ty": ty, "count": count, "flight": flight, "path": path})

    # 3. Timeline. Everything shares one loop length T so the animations stay in sync.
    n = len(shots)
    interval = max(0.12, min(0.6, 25 / n)) if n else 1.0   # seconds between kicks
    LEAD, TAIL = 0.8, 1.8
    max_flight = max((s["flight"] for s in shots), default=0.8)
    T = round(LEAD + n * interval + max_flight + TAIL, 4)
    dur = f'dur="{T}s" repeatCount="indefinite"'
    frac = lambda t: f"{t / T:.6f}"
    for k, s in enumerate(shots):
        s["kick"] = LEAD + k * interval + 0.7 * interval   # moment boot meets ball
        s["hit"] = s["kick"] + s["flight"]                 # moment ball meets cell

    # 4. Kicking leg: rest -> wind back (+30deg) -> strike forward (-40deg) -> rest
    leg = [(0, 0), (LEAD, 0)]
    for k in range(n):
        c = LEAD + k * interval
        leg += [(c + 0.45 * interval, 30), (c + 0.7 * interval, -40), (c + interval, 0)]
    leg.append((T, 0))
    leg_anim = (
        f'<animateTransform attributeName="transform" type="rotate" {dur} '
        f'values="{";".join(f"{a} {HIP[0]} {HIP[1]}" for _, a in leg)}" '
        f'keyTimes="{";".join(frac(t) for t, _ in leg)}"/>'
    )

    # 5. Per shot: ball flies to the cell, cell fades out with a small ring "pop".
    cells, rings, balls = [], [], []
    for s in shots:
        col = color_for(s["count"])
        h = s["hit"]
        cells.append(
            f'<rect x="{s["cx"]}" y="{s["cy"]}" width="{CELL}" height="{CELL}" rx="2" fill="{col}">'
            f'<animate attributeName="opacity" values="1;1;0;0;1" '
            f'keyTimes="0;{frac(h)};{frac(h + 0.15)};{frac(T - 0.8)};1" {dur}/></rect>'
        )
        rings.append(
            f'<circle cx="{s["tx"]:.1f}" cy="{s["ty"]:.1f}" r="1" fill="none" stroke="{col}" '
            f'stroke-width="1.5" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;0.9;0;0" '
            f'keyTimes="0;{frac(h)};{frac(h + 0.02)};{frac(h + 0.3)};1" {dur}/>'
            f'<animate attributeName="r" values="1;1;9;9" '
            f'keyTimes="0;{frac(h)};{frac(h + 0.3)};1" {dur}/></circle>'
        )
        a = s["kick"]
        balls.append(
            f'<g opacity="0"><use href="#ball"/>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{frac(a)};{frac(a + 0.02)};{frac(h)};{frac(h + 0.05)};1" {dur}/>'
            f'<animateMotion path="{s["path"]}" keyPoints="0;0;1;1" '
            f'keyTimes="0;{frac(a)};{frac(h)};1" calcMode="linear" {dur}/></g>'
        )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{HEIGHT}" viewBox="0 0 {width} {HEIGHT}">',
        '<defs><g id="ball"><circle r="4" fill="#fff" stroke="#1f2937" stroke-width="1"/>'
        '<circle r="1.7" fill="#1f2937"/></g></defs>',
        *base,
        f'<line x1="10" y1="{GROUND}" x2="{width - 10}" y2="{GROUND}" stroke="#22c55e" stroke-opacity="0.55" stroke-width="2"/>',
        footballer(leg_anim),
        f'<use href="#ball" x="{FOOT[0]}" y="{FOOT[1]}"/>',   # the ball waiting at his feet
        *cells,
        *rings,
        *balls,
        "</svg>",
    ]
    return "".join(parts)


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            svg = build_svg(fetch_weeks())
            self.send_response(200)
        except Exception as e:
            svg = (
                '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="40">'
                f'<text x="5" y="25">error: {type(e).__name__}</text></svg>'
            )
            self.send_response(500)
        self.send_header("Content-Type", "image/svg+xml")
        self.send_header("Cache-Control", "no-cache, max-age=0")
        self.end_headers()
        self.wfile.write(svg.encode())


if __name__ == "__main__":
    # Local test: GITHUB_TOKEN=xxx python football.py   ->  open out.svg in a browser
    with open("out.svg", "w") as fh:
        fh.write(build_svg(fetch_weeks()))

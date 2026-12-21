"""Draws profile/city-3d.svg: an animated isometric 3D city of the last 12 months
of GitHub contributions, paired with live stats and a rotating language donut.

Uses the GitHub GraphQL API when GITHUB_TOKEN is set (as in GitHub Actions),
and falls back to public REST + contribution data when --public is passed or no token exists.

Usage:
    GITHUB_TOKEN=... python scripts/city.py <github-user> <output.svg> [--accent "#00e5ff"]
    python scripts/city.py <github-user> <output.svg> --public [--accent "#00e5ff"]
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

ACCENT = "#00e5ff"

LANG_COLORS = {
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "PLpgSQL": "#336790",
    "PHP": "#4F5D95",
    "Shell": "#89e051",
    "C++": "#f34b7d",
    "C": "#555555",
    "Go": "#00ADD8",
    "Rust": "#dea584",
}

GRAPHQL_QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    name
    login
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $after) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount weekday date } }
      }
    }
  }
}
"""


def _http_json(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "pavankakade7-profile", **(headers or {})})
    return json.load(urllib.request.urlopen(req, timeout=60))


def _compute_stats(name, weeks, total, commits, prs, issues, stars, forks, repos_count, langs):
    days = [d for w in weeks for d in w["contributionDays"]]
    best, run = 0, 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    peak = max(days, key=lambda d: d["contributionCount"]) if days else {"date": dt.date.today().isoformat(), "contributionCount": 0}
    return {
        "name": name,
        "weeks": weeks,
        "total": total,
        "commits": commits,
        "prs": prs,
        "issues": issues,
        "stars": stars,
        "forks": forks,
        "repos": repos_count,
        "streak": best,
        "active": sum(1 for d in days if d["contributionCount"]),
        "peak": peak,
        "langs": sorted(langs.items(), key=lambda kv: -kv[1][0]),
    }


def fetch_graphql(login, token):
    repos, after, user = [], None, None
    while True:
        body = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login, "after": after}}).encode("utf-8")
        data = _http_json(
            "https://api.github.com/graphql",
            data=body,
            headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
        )
        if data.get("errors"):
            raise SystemExit(f"GitHub GraphQL error: {data['errors']}")
        user = data["data"]["user"]
        page = user["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]

    cc = user["contributionsCollection"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            nm = e["node"]["name"]
            size, col = langs.get(nm, (0, e["node"]["color"] or "#8b949e"))
            langs[nm] = (size + e["size"], col)

    return _compute_stats(
        name=user["name"] or user["login"],
        weeks=cc["contributionCalendar"]["weeks"],
        total=cc["contributionCalendar"]["totalContributions"],
        commits=cc["totalCommitContributions"],
        prs=cc["totalPullRequestContributions"],
        issues=cc["totalIssueContributions"],
        stars=sum(r["stargazerCount"] for r in repos),
        forks=sum(r["forkCount"] for r in repos),
        repos_count=user["repositories"]["totalCount"],
        langs=langs,
    )


def fetch_public(login):
    u = _http_json(f"https://api.github.com/users/{login}")
    repos = _http_json(f"https://api.github.com/users/{login}/repos?per_page=100")
    own = [r for r in repos if not r.get("fork")]
    langs = {}
    for r in own:
        try:
            rl = _http_json(r["languages_url"])
            for nm, sz in rl.items():
                prev_sz, prev_col = langs.get(nm, (0, LANG_COLORS.get(nm, "#8b949e")))
                langs[nm] = (prev_sz + sz, prev_col)
        except Exception:
            pass

    contrib = _http_json(f"https://github-contributions-api.jogruber.de/v4/{login}?y=last")
    raw_days = sorted(contrib.get("contributions", []), key=lambda x: x["date"])
    weeks, cur = [], []
    for item in raw_days:
        wd = (dt.date.fromisoformat(item["date"]).weekday() + 1) % 7  # Sunday=0
        if wd == 0 and cur:
            weeks.append({"contributionDays": cur})
            cur = []
        cur.append({"date": item["date"], "weekday": wd, "contributionCount": item["count"]})
    if cur:
        weeks.append({"contributionDays": cur})

    total = contrib.get("total", {}).get("lastYear", sum(d["count"] for d in raw_days))
    return _compute_stats(
        name=u.get("name") or login,
        weeks=weeks,
        total=total,
        commits=total,
        prs=0,
        issues=0,
        stars=sum(r.get("stargazers_count", 0) for r in own),
        forks=sum(r.get("forks_count", 0) for r in own),
        repos_count=len(own),
        langs=langs,
    )


def fetch(login, token=None, force_public=False):
    if token and not force_public:
        return fetch_graphql(login, token)
    return fetch_public(login)


def level(cnt):
    return 0 if cnt == 0 else 1 if cnt < 3 else 2 if cnt < 6 else 3 if cnt < 10 else 4


FONT = 'font-family="Segoe UI,Helvetica,Arial,sans-serif"'
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'


def countup(x, y, value, begin, size, fill, anchor="start", weight=800, suffix=""):
    steps = max(2, min(16, value + 1))
    out = []
    for k in range(steps):
        frac = 1 - (1 - k / (steps - 1)) ** 3
        v = round(value * frac)
        t = begin + k * 0.07
        nxt = f'<set attributeName="opacity" to="0" begin="{t + 0.07:.2f}s"/>' if k < steps - 1 else ""
        out.append(
            f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" opacity="0">'
            f'{v:,}{suffix}<set attributeName="opacity" to="1" begin="{t:.2f}s"/>{nxt}</text>'
        )
    return "".join(out)


def appear(inner, begin, dy=14):
    return (
        f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur=".5s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" from="0 {dy}" to="0 0" '
        f'begin="{begin:.2f}s" dur=".5s" fill="freeze"/>{inner}</g>'
    )


def render(d):
    W, H = 1200, 720
    weeks = d["weeks"]
    n = len(weeks)
    wx, wy, dx, dy = 11.2, 6.5, -11.2, 6.5
    ox, oy, HMAX = 236, 238, 118
    mx = max((c["contributionCount"] for w in weeks for c in w["contributionDays"]), default=0) or 1
    cells = [
        (c, day["weekday"], day["contributionCount"], day["date"])
        for c, w in enumerate(weeks)
        for day in w["contributionDays"]
    ]
    cells.sort(key=lambda e: (e[0] + e[1], e[0]))

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs><radialGradient id="sky" cx="35%" cy="25%" r="95%">'
        '<stop offset="0" stop-color="#141e4a"/><stop offset=".55" stop-color="#090d22"/><stop offset="1" stop-color="#03050c"/></radialGradient>'
        '<linearGradient id="shoot" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
        f'<radialGradient id="halo"><stop offset="0" stop-color="{ACCENT}" stop-opacity=".55"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient></defs>',
        f'<rect width="{W}" height="{H}" rx="18" fill="url(#sky)"/>',
    ]

    for i in range(70):
        sx, sy, r = (i * 211 + 37) % 835, (i * 97 + 11) % 330, 0.7 + (i % 3) * 0.45
        o.append(
            f'<circle cx="{sx}" cy="{sy}" r="{r}" fill="#fff" opacity=".4">'
            f'<animate attributeName="opacity" values=".1;.9;.1" dur="{2.5 + i % 6 * 0.7:.1f}s" '
            f'begin="{i % 7 * 0.4:.1f}s" repeatCount="indefinite"/></circle>'
        )
    for k, (y0, dur, beg) in enumerate([(70, 9, 2.5), (150, 13, 7)]):
        o.append(
            f'<g opacity="0"><rect x="0" y="0" width="120" height="2" rx="1" fill="url(#shoot)" transform="rotate(20)"/>'
            f'<animateTransform attributeName="transform" type="translate" values="{200 + k * 300} {y0 - 60};{620 + k * 300} {y0 + 90}" '
            f'keyTimes="0;1" dur="1.1s" begin="{beg}s;shoot{k}.end+{dur}s" id="shoot{k}" fill="freeze"/>'
            f'<animate attributeName="opacity" values="0;1;0" dur="1.1s" begin="{beg}s;shoot{k}.end+{dur}s"/></g>'
        )

    def P(c, r, h=0.0):
        return (ox + c * wx + r * dx, oy + c * wy + r * dy - h)

    def pts(ps):
        return " ".join(f"{round(a)},{round(b)}" for a, b in ps)

    LOOP, RIPPLE_START = 5.0, 4.2
    peak_xy = None
    for c, r, cnt, date in cells:
        h = 2.0 if cnt == 0 else 7 + (HMAX - 7) * (cnt / mx) ** 0.6
        lift = 9 if cnt == 0 else 26
        hue = (185 + c / max(n - 1, 1) * 140) % 360  # cool cyan -> blue -> violet city palette
        lt = 15 if cnt == 0 else 40 + 6 * level(cnt)

        def faces(hh):
            A, B, C, D = P(c, r, hh), P(c + 1, r, hh), P(c + 1, r + 1, hh), P(c, r + 1, hh)
            b, cc_, dd = P(c + 1, r), P(c + 1, r + 1), P(c, r + 1)
            return [pts([A, B, C, D]), pts([B, C, cc_, b]), pts([D, C, cc_, dd])]

        flat, full, up = faces(0), faces(h), faces(h + lift)
        begin = 0.5 + c * 0.04
        p = 0.03 + c / max(n - 1, 1) * 0.8
        kt = f"0;{p:.3f};{p + 0.06:.3f};{p + 0.13:.3f};1"
        g = []
        for i, (shift, f0, f1, f2) in enumerate(zip((0, -12, -21), flat, full, up)):
            col = f"hsl({hue:.0f},72%,{max(lt + shift, 6)}%)"
            flash = (
                f'<animate attributeName="fill" values="{col};{col};hsl({hue:.0f},100%,{min(lt + 38, 92)}%);{col};{col}" '
                f'keyTimes="{kt}" dur="{LOOP}s" begin="{RIPPLE_START}s" repeatCount="indefinite"/>'
                if i == 0 else ""
            )
            g.append(
                f'<polygon points="{f0}" fill="{col}">'
                f'<animate attributeName="points" from="{f0}" to="{f1}" begin="{begin:.2f}s" dur=".7s" fill="freeze"/>'
                f'<animate attributeName="points" values="{f1};{f1};{f2};{f1};{f1}" keyTimes="{kt}" '
                f'dur="{LOOP}s" begin="{RIPPLE_START}s" repeatCount="indefinite"/>{flash}</polygon>'
            )
        o.append("".join(g))
        if date == d["peak"]["date"]:
            peak_xy = (P(c + 0.5, r + 0.5, h), begin)

    if peak_xy and d["peak"]["contributionCount"]:
        (px, py), b = peak_xy
        day = dt.date.fromisoformat(d["peak"]["date"]).strftime("%d %b %Y").lstrip("0")
        left = px > 600
        lx = px - 196 if left else px + 30
        ly = max(py - 62, 160)
        unit = "contribution" if d["peak"]["contributionCount"] == 1 else "contributions"
        inner = (
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="26" fill="url(#halo)">'
            '<animate attributeName="r" values="18;34;18" dur="2s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{ACCENT}"/>'
            f'<path d="M{px:.1f} {py:.1f} L{lx + (166 if left else 0):.1f} {ly + 24:.1f}" '
            f'stroke="{ACCENT}" stroke-width="1.5" stroke-dasharray="3 3"/>'
            f'<rect x="{lx:.1f}" y="{ly:.1f}" width="166" height="48" rx="10" fill="#0c1228" stroke="{ACCENT}" stroke-opacity=".65"/>'
            f'<text x="{lx + 12:.1f}" y="{ly + 20:.1f}" {MONO} font-size="11.5" fill="{ACCENT}">best day · {day}</text>'
            f'<text x="{lx + 12:.1f}" y="{ly + 39:.1f}" {FONT} font-size="14.5" font-weight="700" fill="#fff">'
            f'{d["peak"]["contributionCount"]} {unit}</text>'
        )
        o.append(appear(inner, b + 1.4, 8))

    o.append(f'<text x="44" y="56" {MONO} font-size="15" fill="{ACCENT}">~/year-in-code</text>')
    o.append(countup(44, 108, d["total"], 0.4, 46, "#ffffff"))
    day_word = "day" if d["active"] == 1 else "days"
    contrib_word = "contribution" if d["total"] == 1 else "contributions"
    o.append(
        appear(
            f'<text x="44" y="136" {FONT} font-size="17" fill="#a9adc6">'
            f'{contrib_word} in the last 12 months · {d["active"]} active {day_word}</text>',
            1.2, 6,
        )
    )

    tiles = [
        ("commits", d["commits"], "12 months"),
        ("pull requests", d["prs"], "12 months"),
        ("stars earned", d["stars"], "all repos"),
        ("forks", d["forks"], "all repos"),
        ("public repos", d["repos"], "owned"),
        ("best streak", d["streak"], "days in a row"),
    ]
    x0, y0, tw, th, gap = 870, 92, 142, 84, 12
    for i, (label, val, sub) in enumerate(tiles):
        x, y = x0 + (i % 2) * (tw + gap), y0 + (i // 2) * (th + gap)
        b = 1.0 + i * 0.15
        inner = (
            f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="14" fill="#090e26" fill-opacity=".72" stroke="#ffffff" stroke-opacity=".14"/>'
            f'<text x="{x + 14}" y="{y + 24}" {FONT} font-size="13" fill="#a9adc6">{label}</text>'
            f'<text x="{x + 14}" y="{y + 74}" {MONO} font-size="10.5" fill="#6d7190">{sub}</text>'
        )
        o.append(appear(inner, b))
        o.append(countup(x + 14, y + 57, val, b + 0.3, 28, ACCENT if i < 2 else "#ffffff"))

    total = sum(v[0] for _, v in d["langs"]) or 1
    top = d["langs"][:5]
    rest = total - sum(v[0] for _, v in top)
    parts = [(nm, v[0], v[1]) for nm, v in top] + ([("Other", rest, "#5b6078")] if rest > 0 else [])
    cx, cy, R = 930, 560, 56
    circ = 2 * math.pi * R
    o.append(
        appear(
            f'<text x="{x0}" y="{cy - 88}" {FONT} font-size="15" font-weight="700" fill="#ffffff">Top languages</text>'
            f'<text x="{x0 + 296}" y="{cy - 88}" {MONO} font-size="10.5" fill="#6d7190" text-anchor="end">by code size</text>',
            2.0, 6,
        )
    )
    seg, acc = [], 0.0
    for i, (nm, size, color) in enumerate(parts):
        ln = size / total * circ
        b = 2.2 + i * 0.18
        seg.append(
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{color}" stroke-width="18" '
            f'stroke-dasharray="0 {circ:.1f}" stroke-dashoffset="{-acc:.1f}">'
            f'<animate attributeName="stroke-dasharray" from="0 {circ:.1f}" to="{max(ln - 2, 0.5):.1f} {circ:.1f}" '
            f'begin="{b:.2f}s" dur=".6s" fill="freeze"/></circle>'
        )
        acc += ln
        ly = cy - 62 + i * 24
        o.append(
            appear(
                f'<circle cx="{x0 + 132}" cy="{ly - 4}" r="5" fill="{color}"/>'
                f'<text x="{x0 + 144}" y="{ly}" {FONT} font-size="13.5" fill="#e8e8ef">{nm}</text>'
                f'<text x="{x0 + 296}" y="{ly}" {MONO} font-size="12.5" fill="#a9adc6" text-anchor="end">{size / total * 100:.1f}%</text>',
                b, 4,
            )
        )
    o.append(
        f'<g transform="rotate(-90 {cx} {cy})"><g>{"".join(seg)}'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" '
        'dur="40s" begin="3.5s" repeatCount="indefinite"/></g></g>'
    )
    o.append(
        f'<text x="{cx}" y="{cy + 6}" {FONT} font-size="17" font-weight="800" fill="#fff" text-anchor="middle">{len(d["langs"])}</text>'
        f'<text x="{cx}" y="{cy + 22}" {FONT} font-size="10" fill="#a9adc6" text-anchor="middle">languages</text>'
    )
    o.append(
        f'<text x="44" y="{H - 28}" {MONO} font-size="11" fill="#6d7190">'
        f'one building per day · taller = more contributions · updated {dt.date.today():%d %b %Y}</text>'
    )
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    args = sys.argv[1:]
    force_public = False
    if "--public" in args:
        force_public = True
        args.remove("--public")
    if "--accent" in args:
        i = args.index("--accent")
        ACCENT = args[i + 1]
        del args[i:i + 2]
    login, out = args[0], args[1]
    token = os.environ.get("GITHUB_TOKEN")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(fetch(login, token=token, force_public=force_public)))
    print(f"wrote {out}")

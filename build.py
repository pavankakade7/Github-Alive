"""Generate animated dark-themed GitHub profile SVG panels and README.md.

Usage:
    python build.py
    python build.py profile.json .
"""
import base64
import html
import json
import math
import pathlib
import sys
import textwrap
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
FONTS_DIR = HERE / "fonts"

CYAN = "#00e5ff"
VIOLET = "#7c6aff"
ORANGE = "#ff7a45"
EMERALD = "#3ddc84"

MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-weight="600"'
BG = (
    '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#111a3e"/>'
    '<stop offset=".55" stop-color="#090f28"/>'
    '<stop offset="1" stop-color="#050814"/>'
    '</linearGradient>'
)
BLUR = (
    '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%">'
    '<feGaussianBlur stdDeviation="60"/></filter>'
)
LINK_COLORS = {
    "instagram": "#ff5c8a",
    "youtube": "#ff4444",
    "linkedin": "#4ea3ff",
    "leetcode": "#ffa116",
    "x": "#e8e8ef",
    "website": CYAN,
    "github": "#e8e8ef",
    "guides": EMERALD,
}


def esc(s):
    return html.escape(str(s), quote=True)


def load_font(name):
    return base64.b64encode((FONTS_DIR / name).read_bytes()).decode("ascii")


def font_styles():
    return (
        "<style>"
        f"@font-face{{font-family:SG;font-weight:700;src:url(data:font/woff2;base64,{load_font('space-grotesk-latin-700-normal.woff2')}) format('woff2')}}"
        f"@font-face{{font-family:SG;font-weight:500;src:url(data:font/woff2;base64,{load_font('space-grotesk-latin-500-normal.woff2')}) format('woff2')}}"
        f"@font-face{{font-family:IN;font-weight:500;src:url(data:font/woff2;base64,{load_font('inter-latin-500-normal.woff2')}) format('woff2')}}"
        ".sg{font-family:SG,'Segoe UI',sans-serif;font-weight:700}"
        ".sg5{font-family:SG,'Segoe UI',sans-serif;font-weight:500}"
        ".in{font-family:IN,'Segoe UI',sans-serif;font-weight:500}"
        "</style>"
    )


def fit(text, size, max_w, em=0.56):
    """Shrink font size when text would overflow max_w."""
    return round(min(size, max_w / max(1, len(text) * em)), 1)


def blob(cx, cy, r, color, dx, dy, dur):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity=".5" filter="url(#blur)">'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx} {dy};0 0" '
        f'dur="{dur}s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/>'
        f'</circle>'
    )


def panel(w, h, title, body, label, accent, fonts):
    head = (
        f'<text x="34" y="44" {MONO} font-size="15" fill="{accent}">{esc(title)}</text>'
        if title else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(label)}">'
        f'{fonts}<defs>{BG}{BLUR}<clipPath id="pc"><rect width="{w}" height="{h}" rx="18"/></clipPath>'
        '<pattern id="pd" width="22" height="22" patternUnits="userSpaceOnUse">'
        '<circle cx="2" cy="2" r="1" fill="#ffffff" fill-opacity=".06"/></pattern></defs>'
        f'<g clip-path="url(#pc)"><rect width="{w}" height="{h}" fill="url(#bg)"/>'
        f'<rect width="{w}" height="{h}" fill="url(#pd)"/>{head}{body}</g>'
        f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="18" '
        'fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/></svg>'
    )


def build_hero(p, accent, fonts):
    w, h = 1200, 400
    name = p["name"]
    ns = fit(name, 92, 800, 0.58)
    role_lines = p.get("roles", [])[:2]
    roles = " / ".join(role_lines)
    if len(role_lines) >= 2:
        l1, l2 = role_lines[0], role_lines[1]
        fs1 = fit(l1, 30, 780, 0.49)
        fs2 = fit(l2, 22, 780, 0.46)
        role_block = (
            f'<text x="64" y="248" class="sg5" font-size="{fs1}" fill="#e2e6f5">{esc(l1)}</text>'
            f'<text x="64" y="280" class="sg5" font-size="{fs2}" fill="#a9b5dc">{esc(l2).replace("·", f"<tspan fill=\"{accent}\">·</tspan>")}</text>'
        )
    else:
        rs = fit(roles, 32, 860, 0.47)
        role_block = f'<text x="64" y="262" class="sg5" font-size="{rs}" fill="#e2e6f5">{esc(roles)}</text>'

    rings = []
    for i, (r, dur, col) in enumerate([(70, 14, accent), (112, 22, "#4ea3ff"), (154, 30, VIOLET), (196, 40, ORANGE)]):
        dash = ' stroke-dasharray="3 9"' if i % 2 else ""
        direction = 360 if i % 2 == 0 else -360
        rings.append(
            f'<g><circle r="{r}" fill="none" stroke="#ffffff" stroke-opacity=".14" stroke-width="1.4"{dash}/>'
            f'<circle cx="{r}" cy="0" r="{7 - i}" fill="{col}">'
            f'<animate attributeName="opacity" values="1;.45;1" dur="2.4s" repeatCount="indefinite" begin="{i * 0.4}s"/>'
            f'</circle><animateTransform attributeName="transform" type="rotate" '
            f'from="{i * 70} 0 0" to="{i * 70 + direction} 0 0" dur="{dur}s" repeatCount="indefinite"/></g>'
        )

    chips, x = [], 64
    for idx, chip in enumerate(p.get("chips", [])[:2]):
        cw = round(len(chip) * 10.6 + (44 if idx == 0 else 66))
        if idx == 0:
            chips.append(
                f'<rect x="{x}" y="300" width="{cw}" height="44" rx="22" fill="{accent}"/>'
                f'<text x="{x + cw / 2}" y="328" text-anchor="middle" fill="#07101f" font-weight="700">{esc(chip)}</text>'
            )
        else:
            chips.append(
                f'<rect x="{x}" y="300" width="{cw}" height="44" rx="22" fill="none" stroke="#ffffff" stroke-opacity=".28"/>'
                f'<circle cx="{x + 24}" cy="322" r="6" fill="{EMERALD}">'
                '<animate attributeName="r" values="6;9;6" dur="1.6s" repeatCount="indefinite"/></circle>'
                f'<text x="{x + 40}" y="328" fill="#e8e8ef">{esc(chip)}</text>'
            )
        x += cw + 14

    cmd = "whoami"
    cmd_w = len(cmd) * 15.4
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(name)}. {esc(roles)}.">'
        f'{fonts}<defs>{BG}{BLUR}<clipPath id="card"><rect width="{w}" height="{h}" rx="22"/></clipPath>'
        '<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        '<circle cx="2" cy="2" r="1.1" fill="#ffffff" fill-opacity=".09"/></pattern>'
        '<linearGradient id="name" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0" stop-color="#ffffff"/><stop offset=".45" stop-color="#ffffff"/>'
        f'<stop offset=".55" stop-color="{accent}"><animate attributeName="offset" values="-.2;1.2" dur="4.5s" repeatCount="indefinite"/></stop>'
        '<stop offset=".65" stop-color="#ffffff"><animate attributeName="offset" values="-.1;1.3" dur="4.5s" repeatCount="indefinite"/></stop>'
        '<stop offset="1" stop-color="#ffffff"/></linearGradient>'
        f'<clipPath id="typed"><rect x="122" y="70" height="40" width="0">'
        f'<animate attributeName="width" values="0;0;{cmd_w};{cmd_w};0" keyTimes="0;.08;.3;.9;1" dur="7s" repeatCount="indefinite"/>'
        '</rect></clipPath></defs>'
        f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="url(#bg)"/>'
        f'{blob(180, 60, 170, VIOLET, 60, 40, 11)}'
        f'{blob(980, 330, 190, "#0b8db8", -70, -30, 13)}'
        f'{blob(620, 420, 150, accent, 50, -50, 9)}'
        f'<rect width="{w}" height="{h}" fill="url(#dots)"/>'
        f'<g {MONO} font-size="25"><text x="64" y="98" fill="{accent}">~ $</text>'
        f'<text x="124" y="98" fill="#e8e8ef" clip-path="url(#typed)">{cmd}</text>'
        f'<rect x="124" y="76" width="13" height="28" fill="{accent}">'
        f'<animate attributeName="x" values="124;124;{126 + cmd_w};{126 + cmd_w};124" keyTimes="0;.08;.3;.9;1" dur="7s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect></g>'
        f'<text x="60" y="204" class="sg" font-size="{ns}" letter-spacing="-2" fill="url(#name)">{esc(name)}</text>'
        f'{role_block}'
        f'<g class="in" font-size="19">{"".join(chips)}</g>'
        f'<g transform="translate(985 205)">{"".join(rings)}<circle r="26" fill="{accent}"/>'
        f'<text y="8" text-anchor="middle" {MONO} font-size="20" fill="#07101f">&lt;/&gt;</text></g></g>'
        f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="22" '
        'fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/></svg>'
    )


def build_about(p, accent, fonts):
    w = 1200
    lines = textwrap.wrap(p["about"], 84)[:5]
    h = 172 + len(lines) * 30 + (60 if p.get("now") else 20)
    heads = p.get("headlines") or [p["roles"][0]]
    step, total_dur = 3.2, 3.2 * len(heads)
    rot = []
    for i, line in enumerate(heads):
        a, b = i * step / total_dur, (i + 1) * step / total_dur
        kt = f"0;{a:.4f};{a + 0.03:.4f};{max(b - 0.03, a + 0.04):.4f};{b:.4f};1"
        anim = ""
        if len(heads) > 1:
            anim = (
                f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{kt}" dur="{total_dur}s" repeatCount="indefinite"/>'
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0 18;0 18;0 0;0 0;0 -14;0 -14" keyTimes="{kt}" dur="{total_dur}s" repeatCount="indefinite"/>'
            )
        rot.append(
            f'<text x="34" y="100" class="sg" font-size="{fit(line, 34, 1120, 0.55)}" '
            f'fill="#ffffff" opacity="{1 if len(heads) == 1 else 0}">{esc(line)}{anim}</text>'
        )
    bar = (
        f'<rect x="34" y="122" width="64" height="4" rx="2" fill="{accent}">'
        f'<animate attributeName="width" values="64;180;64" dur="{step}s" repeatCount="indefinite"/></rect>'
    )
    text_svg = "".join(
        f'<text x="34" y="{172 + i * 30}" class="in" font-size="20" fill="#c9cde6">{esc(t)}</text>'
        for i, t in enumerate(lines)
    )
    now_svg = ""
    if p.get("now"):
        now_svg = (
            f'<rect x="34" y="{h - 52}" width="12" height="12" rx="6" fill="{EMERALD}">'
            '<animate attributeName="opacity" values="1;.35;1" dur="1.6s" repeatCount="indefinite"/></rect>'
            f'<text x="56" y="{h - 41}" class="in" font-size="19" fill="#ffffff">'
            f'<tspan font-weight="700">Right now:</tspan> {esc(p["now"])}</text>'
        )
    body = (
        blob(1060, 40, 160, VIOLET, -40, 30, 12)
        + blob(1150, h, 140, "#0b8db8", -30, -20, 10)
        + "".join(rot) + bar + text_svg + now_svg
    )
    label = " ".join(heads) + " " + p["about"] + (f" Right now: {p['now']}" if p.get("now") else "")
    return panel(w, h, "~/about", body, label, accent, fonts), label


def link_icon(kind, c):
    if kind == "instagram":
        return f'<rect x="-13" y="-13" width="26" height="26" rx="8" fill="none" stroke="{c}" stroke-width="2.6"/><circle r="6" fill="none" stroke="{c}" stroke-width="2.6"/><circle cx="7.5" cy="-7.5" r="1.8" fill="{c}"/>'
    if kind == "youtube":
        return f'<rect x="-15" y="-11" width="30" height="22" rx="7" fill="{c}"/><polygon points="-4,-6 7,0 -4,6" fill="#090f28"/>'
    if kind == "linkedin":
        return f'<rect x="-13" y="-13" width="26" height="26" rx="5" fill="{c}"/><text y="7" text-anchor="middle" class="sg" font-size="17" fill="#090f28">in</text>'
    if kind == "leetcode":
        return (
            f'<path d="M5 -12 L-8 1 L5 13" fill="none" stroke="{c}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M-2 1 H12" fill="none" stroke="#e8e8ef" stroke-width="2.6" stroke-linecap="round"/>'
        )
    if kind == "x":
        return f'<path d="M-10 -11 L10 11 M10 -11 L-10 11" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
    if kind == "website":
        return f'<circle r="13" fill="none" stroke="{c}" stroke-width="2.4"/><ellipse rx="6" ry="13" fill="none" stroke="{c}" stroke-width="2"/><path d="M-13 0 H13" stroke="{c}" stroke-width="2"/>'
    if kind == "guides":
        return f'<path d="M-13 -11 h10 q3 0 3 3 v20 q0 -3 -3 -3 h-10 Z M13 -11 h-10 q-3 0 -3 3 v20 q0 -3 3 -3 h10 Z" fill="none" stroke="{c}" stroke-width="2.4" stroke-linejoin="round"/>'
    return f'<text y="8" text-anchor="middle" {MONO} font-size="20" fill="{c}">&lt;/&gt;</text>'


def build_link(link, accent, fonts, width=585):
    h = 84
    c = LINK_COLORS.get(link["kind"], accent)
    handle = link["handle"]
    body = (
        f'<circle cx="52" cy="{h / 2}" r="26" fill="{c}" fill-opacity=".14">'
        '<animate attributeName="r" values="24;28;24" dur="2.4s" repeatCount="indefinite"/></circle>'
        f'<g transform="translate(52 {h / 2})">{link_icon(link["kind"], c)}</g>'
        f'<text x="94" y="36" class="in" font-size="15" fill="#9aa0c4">{esc(link["label"])}</text>'
        f'<text x="94" y="62" class="sg" font-size="{fit(handle, 22, width - 160, 0.56)}" fill="#ffffff">{esc(handle)}</text>'
        f'<text x="{width - 26}" y="{h / 2 + 7}" {MONO} font-size="20" fill="{c}" text-anchor="end">-&gt;</text>'
    )
    return panel(width, h, "", body, f'{link["label"]} {handle}', accent, fonts)


def build_header(title, sub, accent, fonts):
    w, h = 1200, 64
    body = (
        f'<text x="34" y="40" {MONO} font-size="17" fill="{accent}">{esc(title)}</text>'
        f'<text x="{w - 34}" y="40" class="in" font-size="15" fill="#9aa0c4" text-anchor="end">{esc(sub)}</text>'
        f'<rect y="{h - 3}" width="260" height="3" fill="{accent}" opacity=".75">'
        f'<animate attributeName="x" values="-260;{w}" dur="5s" repeatCount="indefinite"/></rect>'
    )
    return panel(w, h, "", body, f"{title}: {sub}", accent, fonts)


def build_project_card(pr, acc, fonts):
    w, h = 580, 196
    name = pr["repo"]
    lines = textwrap.wrap(pr.get("description", ""), 48)
    if len(lines) > 2:
        lines = [lines[0], textwrap.shorten(" ".join(lines[1:]), 48, placeholder="...")]
    lang, lc = pr.get("language", ""), pr.get("language_color", "#8a8a99")
    desc_svg = "".join(
        f'<text x="30" y="{98 + i * 26}" class="in" font-size="17.5" fill="#b8bdd6">{esc(t)}</text>'
        for i, t in enumerate(lines)
    )
    lang_svg = (
        f'<circle cx="38" cy="166" r="7" fill="{lc}"/>'
        f'<text x="54" y="172" class="in" font-size="16" fill="#d8dce8">{esc(lang)}</text>'
        if lang else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(name)}: {esc(pr.get("description", ""))}">'
        f'{fonts}<defs>{BG}<clipPath id="c"><rect width="{w}" height="{h}" rx="18"/></clipPath>'
        f'<linearGradient id="g" x1="0" x2="1">'
        f'<stop offset="0" stop-color="{acc}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{acc}" stop-opacity=".95"/>'
        f'<stop offset="1" stop-color="{acc}" stop-opacity="0"/></linearGradient></defs>'
        f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="url(#bg)"/>'
        f'<circle cx="{w - 40}" cy="-10" r="120" fill="{acc}" opacity=".14"/>'
        f'<rect y="0" width="220" height="3" fill="url(#g)">'
        f'<animate attributeName="x" values="-220;{w}" dur="3.4s" repeatCount="indefinite"/></rect>'
        f'<text x="30" y="58" class="sg" font-size="{fit(name, 28, 520, 0.56)}" letter-spacing="-.4" fill="#fff">{esc(name)}</text>'
        f'{desc_svg}{lang_svg}'
        f'<text x="{w - 30}" y="172" text-anchor="end" {MONO} font-size="15.5" fill="{acc}">open repo -&gt;</text></g>'
        f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="18" '
        'fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/></svg>'
    )


def build_architecture(accent, fonts):
    w, h = 1200, 466
    # Subtle helper for rounded enterprise boxes
    def box(x, y, bw, bh, tag, title, sub, col, pulse_begin=0.0):
        return (
            f'<g>'
            f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="12" fill="#0b1330" fill-opacity=".92" stroke="{col}" stroke-opacity=".55" stroke-width="1.35"/>'
            f'<rect x="{x}" y="{y}" width="5" height="{bh}" rx="2.5" fill="{col}" fill-opacity=".85"/>'
            f'<circle cx="{x + bw - 16}" cy="{y + 16}" r="3.6" fill="{col}">'
            f'<animate attributeName="opacity" values="1;.3;1" dur="2.4s" begin="{pulse_begin:.2f}s" repeatCount="indefinite"/></circle>'
            f'<text x="{x + 16}" y="{y + 21}" {MONO} font-size="10.5" fill="{col}">{esc(tag)}</text>'
            f'<text x="{x + 16}" y="{y + 42}" class="sg" font-size="15.5" fill="#ffffff">{esc(title)}</text>'
            f'<text x="{x + 16}" y="{y + 60}" class="in" font-size="11.5" fill="#9ea8cc">{esc(sub)}</text>'
            f'</g>'
        )

    def pipe(x1, y1, x2, y2, col, begin=0.0, dur=1.8, dash="4 4"):
        return (
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#ffffff" stroke-opacity=".18" stroke-width="1.7" stroke-dasharray="{dash}"/>'
            f'<circle r="3.8" fill="{col}">'
            f'<animate attributeName="cx" values="{x1};{x2}" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{y1};{y2}" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.12;.88;1" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

    def label_pill(x, y, text, col="#a9b5dc"):
        pw = len(text) * 6.8 + 16
        return (
            f'<rect x="{x - pw / 2:.1f}" y="{y - 10}" width="{pw:.1f}" height="18" rx="9" fill="#070d22" stroke="#ffffff" stroke-opacity=".14"/>'
            f'<text x="{x}" y="{y + 2.5}" text-anchor="middle" {MONO} font-size="9.5" fill="{col}">{esc(text)}</text>'
        )

    parts = [
        f'<text x="{w - 34}" y="44" class="in" font-size="14" fill="#9aa0c4" text-anchor="end">social media platform · distributed architecture</text>',
        # Subtle zone backgrounds
        '<rect x="34" y="66" width="1132" height="86" rx="14" fill="#ffffff" fill-opacity=".02" stroke="#ffffff" stroke-opacity=".06"/>',
        f'<text x="48" y="83" {MONO} font-size="9.5" fill="#6f7aa4">EDGE &amp; GATEWAY</text>',
        '<rect x="34" y="168" width="1132" height="122" rx="14" fill="#00e5ff" fill-opacity=".025" stroke="#00e5ff" stroke-opacity=".16" stroke-dasharray="6 5"/>',
        f'<text x="48" y="186" {MONO} font-size="9.5" fill="{accent}">KUBERNETES CLUSTER · DOCKER MICROSERVICES</text>',
        '<rect x="34" y="306" width="1132" height="106" rx="14" fill="#7c6aff" fill-opacity=".025" stroke="#7c6aff" stroke-opacity=".16"/>',
        f'<text x="48" y="324" {MONO} font-size="9.5" fill="#a89cff">MESSAGING, CACHING &amp; PERSISTENCE</text>',
    ]

    # Row 1: Clients -> Gateway -> Auth -> CDN/S3
    parts.append(box(52, 92, 230, 50, "CLIENT", "Web & Mobile", "HTTP/2 · WebSockets · SSE", "#61dafb", 0.0))
    # wait use full 72px height inside taller row? Adjust height cleanly:
    # Rebuild rows with clean 72px cards
    parts = [
        f'<text x="{w - 34}" y="44" class="in" font-size="14" fill="#9aa0c4" text-anchor="end">social media platform · reference architecture</text>',
        # Zone 1: Edge & Security
        '<rect x="34" y="64" width="1132" height="106" rx="14" fill="#ffffff" fill-opacity=".025" stroke="#ffffff" stroke-opacity=".08"/>',
        f'<text x="48" y="81" {MONO} font-size="9.5" fill="#7e89b3">EDGE, GATEWAY &amp; SECURITY</text>',
        # Zone 2: Compute / Microservices
        '<rect x="34" y="186" width="1132" height="106" rx="14" fill="#00e5ff" fill-opacity=".025" stroke="#00e5ff" stroke-opacity=".18" stroke-dasharray="6 5"/>',
        f'<text x="48" y="203" {MONO} font-size="9.5" fill="{accent}">AWS EKS / KUBERNETES · DOCKER MICROSERVICES</text>',
        # Zone 3: Messaging & Data
        '<rect x="34" y="308" width="1132" height="106" rx="14" fill="#7c6aff" fill-opacity=".03" stroke="#7c6aff" stroke-opacity=".18"/>',
        f'<text x="48" y="325" {MONO} font-size="9.5" fill="#b4a7ff">EVENT STREAMING, CACHE &amp; DATA LAYER</text>',
    ]

    # Row 1 cards (y=90, h=70)
    parts.append(box(50, 90, 240, 70, "01 · CLIENTS", "Web & Mobile Apps", "REST · WebSockets · SSE", "#61dafb", 0.0))
    parts.append(box(350, 90, 250, 70, "02 · API GATEWAY", "Edge & Rate Limiting", "Load Balancer · TLS · Throttling", accent, 0.3))
    parts.append(box(660, 90, 240, 70, "03 · IAM / SECURITY", "Keycloak & OAuth 2.0", "JWT · RBAC · OTP Auth", "#f5b942", 0.6))
    parts.append(box(952, 90, 198, 70, "04 · OBJECT STORAGE", "AWS S3 & CDN", "Media · Assets · Lambda", "#ff9900", 0.9))

    # Row 2 cards (y=212, h=70)
    parts.append(box(50, 212, 330, 70, "05 · CORE BACKEND", "Feed, Social Graph & GDPR", "Java 17 · Spring Boot · Microservices", "#3ddc84", 0.2))
    parts.append(box(435, 212, 330, 70, "06 · REAL-TIME API", "Chat, Stories & Media", "Python 3.11+ · FastAPI · WebSockets", "#4ea3ff", 0.5))
    parts.append(box(820, 212, 330, 70, "07 · AI & NOTIFICATIONS", "Async Workers & AI SaaS", "Spring AI · Push · 50K+ req/day", "#ff7a45", 0.8))

    # Row 3 cards (y=334, h=70)
    parts.append(box(50, 334, 330, 70, "08 · EVENT BUS", "Apache Kafka", "Topics · Fan-out · Async Streams", "#ff7a45", 0.4))
    parts.append(box(435, 334, 330, 70, "09 · IN-MEMORY CACHE", "Redis Cluster", "Feed Cache · Sessions · Pub/Sub", "#ff5c8a", 0.7))
    parts.append(box(820, 334, 330, 70, "10 · PRIMARY DB", "PostgreSQL", "Primary + Read Replica · Sharded", VIOLET, 1.0))

    # Horizontal pipes Row 1
    parts.append(pipe(290, 125, 350, 125, "#61dafb", 0.0, 1.6))
    parts.append(pipe(600, 125, 660, 125, "#f5b942", 0.4, 1.6))
    parts.append(pipe(900, 125, 952, 125, "#ff9900", 0.8, 1.6))

    # Vertical pipes Row 1 -> Row 2
    parts.append(pipe(475, 160, 215, 212, "#3ddc84", 0.2, 2.0))
    parts.append(pipe(475, 160, 600, 212, "#4ea3ff", 0.5, 2.0))
    parts.append(pipe(1051, 212, 1051, 160, "#ff9900", 0.9, 2.0))

    # Horizontal pipes Row 2
    parts.append(pipe(380, 247, 435, 247, accent, 0.3, 1.7))
    parts.append(pipe(765, 247, 820, 247, "#ff7a45", 0.6, 1.7))

    # Vertical pipes Row 2 -> Row 3
    parts.append(pipe(215, 282, 215, 334, "#ff7a45", 0.1, 1.9))
    parts.append(pipe(600, 282, 600, 334, "#ff5c8a", 0.4, 1.9))
    parts.append(pipe(985, 282, 985, 334, VIOLET, 0.7, 1.9))

    # Horizontal pipes Row 3
    parts.append(pipe(380, 369, 435, 369, "#ff5c8a", 0.5, 1.8))
    parts.append(pipe(765, 369, 820, 369, VIOLET, 0.8, 1.8))

    # Flow labels
    parts.append(label_pill(320, 125, "HTTPS"))
    parts.append(label_pill(630, 125, "AUTH"))
    parts.append(label_pill(330, 187, "SYNC REST", "#3ddc84"))
    parts.append(label_pill(550, 187, "WS / SSE", "#4ea3ff"))
    parts.append(label_pill(1051, 187, "MEDIA", "#ff9900"))
    parts.append(label_pill(215, 308, "PRODUCE", "#ff7a45"))
    parts.append(label_pill(600, 308, "CACHE", "#ff5c8a"))
    parts.append(label_pill(985, 308, "SQL R/W", "#b4a7ff"))

    # Bottom DevOps / CI-CD footer bar
    parts.append(
        f'<rect x="34" y="424" width="1132" height="28" rx="8" fill="#090e26" fill-opacity=".8" stroke="#ffffff" stroke-opacity=".08"/>'
        f'<text x="50" y="442" {MONO} font-size="10.5" fill="{accent}">CI/CD &amp; OPS</text>'
        f'<text x="150" y="442" {MONO} font-size="10.5" fill="#9ea8cc">'
        'Jenkins CI/CD  ·  Docker  ·  AWS (EC2, S3, Lambda)  ·  Kubernetes  ·  Zero-Downtime Deploys  ·  Encryption &amp; GDPR</text>'
    )
    return panel(
        w, h, "~/system-design", "".join(parts),
        "Social media platform distributed architecture: Clients, API Gateway with rate limiting, Keycloak OAuth2 JWT, AWS S3, Spring Boot microservices, FastAPI WebSockets, Spring AI, Apache Kafka, Redis, and PostgreSQL",
        accent, fonts,
    )


def build_tools(ids, accent, fonts):
    w = 1200
    n = len(ids)
    per = min(n, 12)
    rows = math.ceil(n / per)
    url = f"https://skillicons.dev/icons?i={','.join(ids)}&perline={per}"
    req = urllib.request.Request(url, headers={"User-Agent": "github-profile-builder"})
    icons_b64 = base64.b64encode(urllib.request.urlopen(req, timeout=30).read()).decode("ascii")
    iw = per * 75
    ih = rows * (iw / per)
    h = 100 + ih + 12
    body = (
        f'<text x="{w - 34}" y="44" class="in" font-size="15" fill="#9aa0c4" text-anchor="end">what I build with</text>'
        f'<image x="{(w - iw) / 2}" y="70" width="{iw}" height="{ih}" '
        f'href="data:image/svg+xml;base64,{icons_b64}"/>'
    )
    return panel(w, h, "~/tools", body, "Tools I use: " + ", ".join(ids), accent, fonts)


def main():
    cfg_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "profile.json"
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
    p = json.loads(cfg_path.read_text(encoding="utf-8"))
    accent = p.get("accent", CYAN)
    user = p["username"]
    fonts = font_styles()

    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "profile").mkdir(parents=True, exist_ok=True)

    (out / "assets/hero.svg").write_text(build_hero(p, accent, fonts), encoding="utf-8")
    about_svg, about_label = build_about(p, accent, fonts)
    (out / "assets/about.svg").write_text(about_svg, encoding="utf-8")

    links = p.get("links", [])[:4]
    link_w = 1200 if len(links) == 1 else (585 if len(links) == 2 else 390)
    for i, link in enumerate(links):
        (out / f"assets/link-{i + 1}.svg").write_text(build_link(link, accent, fonts, width=link_w), encoding="utf-8")

    projects = p.get("projects", [])[:4]
    accents = [accent, "#4ea3ff", VIOLET, ORANGE]
    for i, pr in enumerate(projects):
        (out / f"assets/project-{i + 1}.svg").write_text(build_project_card(pr, accents[i % 4], fonts), encoding="utf-8")

    if projects:
        (out / "assets/header-work.svg").write_text(
            build_header("~/featured-work", p.get("work_subtitle", "selected repositories"), accent, fonts),
            encoding="utf-8",
        )
    if p.get("tools"):
        (out / "assets/tools.svg").write_text(build_tools(p["tools"], accent, fonts), encoding="utf-8")
    (out / "assets/architecture.svg").write_text(build_architecture(accent, fonts), encoding="utf-8")

    md = [
        f'<p align="center">\n  <img src="assets/hero.svg" width="100%" alt="{esc(p["name"])}. {esc(" / ".join(p["roles"]))}.">\n</p>',
        f'<p align="center">\n  <img src="assets/about.svg" width="100%" alt="{esc(about_label)}">\n</p>',
    ]
    if links:
        pct = 100 if len(links) == 1 else (49 if len(links) == 2 else (96 // len(links)))
        md.append(
            '<p align="center">\n'
            + "\n".join(
                f'  <a href="{esc(l["url"])}"><img src="assets/link-{i + 1}.svg" width="{pct}%" alt="{esc(l["label"])} {esc(l["handle"])}"></a>'
                for i, l in enumerate(links)
            )
            + "\n</p>"
        )
    if projects:
        md.append('<p align="center">\n  <img src="assets/header-work.svg" width="100%" alt="Featured work">\n</p>')
        md.append(
            '<p align="center">\n'
            + "\n".join(
                f'  <a href="{esc(pr.get("url") or "https://github.com/" + user + "/" + pr["repo"])}"><img src="assets/project-{i + 1}.svg" width="49%" alt="{esc(pr["repo"])}: {esc(pr.get("description", ""))}"></a>'
                for i, pr in enumerate(projects)
            )
            + "\n</p>"
        )
    if p.get("tools"):
        md.append(
            f'<p align="center">\n  <img src="assets/tools.svg" width="100%" alt="Tools I use: {esc(", ".join(p["tools"]))}">\n</p>'
        )
    md.append(
        '<p align="center">\n  <img src="assets/architecture.svg" width="100%" '
        'alt="System design flow: React and WebSockets to Rate Limiting and JWT Gateway to Spring Boot and FastAPI services to Apache Kafka event bus to Postgres and cache.">\n</p>'
    )
    md.append(
        f'<p align="center">\n  <img src="profile/city-3d.svg" width="100%" '
        f'alt="{esc(user)}\'s last 12 months of contributions as an animated 3D city, one building per day, with commits, pull requests, stars, forks, repos, best streak and top languages. Updated daily.">\n</p>'
    )
    md.append(
        f'<p align="center">\n  <img src="profile/fish.svg" width="100%" '
        f'alt="Fish tank: a fish swims through the empty days of {esc(user)}\'s contribution graph and eats the food in them, while every day with contributions stays. Updated daily.">\n</p>'
    )

    (out / "README.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    print(f"Built {out / 'README.md'} and {len(list((out / 'assets').glob('*.svg')))} SVG panels")


if __name__ == "__main__":
    main()

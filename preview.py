"""Generate a local GitHub-style preview of the profile README.

Usage:
    python preview.py
"""
import html
import json
import os
import pathlib
import subprocess
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent


def fetch_user(login):
    req = urllib.request.Request(
        f"https://api.github.com/users/{login}",
        headers={"User-Agent": "pavankakade7-profile-preview"},
    )
    return json.load(urllib.request.urlopen(req, timeout=30))


def main():
    root = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
    cfg = json.loads((root / "profile.json").read_text(encoding="utf-8"))
    login = cfg["username"]
    accent = cfg.get("accent", "#00e5ff")
    token = os.environ.get("GITHUB_TOKEN")

    for script, target in (("city.py", "profile/city-3d.svg"), ("fish.py", "profile/fish.svg")):
        cmd = [sys.executable, str(root / "scripts" / script), login, str(root / target), "--accent", accent]
        if not token:
            cmd.append("--public")
        subprocess.run(cmd, check=True)

    md = (root / "README.md").read_text(encoding="utf-8")
    body = md.replace('src="assets/', 'src="../assets/').replace('src="profile/', 'src="../profile/')

    try:
        u = fetch_user(login)
    except Exception:
        u = {"avatar_url": f"https://github.com/{login}.png", "name": cfg["name"], "followers": 0, "following": 0, "bio": "", "location": ""}

    display_name = cfg.get("name") or u.get("name") or login
    bio = u.get("bio") or " / ".join(cfg.get("roles", []))
    loc = u.get("location") or ""

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(login)} · Profile Preview</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root {{ --bg:#0d1117; --fg:#f0f6fc; --mu:#9198a1; --bd:#30363d; --card:#0d1117; }}
@media (prefers-color-scheme: light) {{
  :root.auto {{ --bg:#ffffff; --fg:#1f2328; --mu:#59636e; --bd:#d1d9e0; --card:#ffffff; }}
}}
body.light {{ --bg:#ffffff; --fg:#1f2328; --mu:#59636e; --bd:#d1d9e0; --card:#ffffff; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; }}
.topbar {{ border-bottom:1px solid var(--bd); padding:12px 24px; display:flex; align-items:center; justify-content:space-between; }}
.topbar strong {{ font-family:ui-monospace,Menlo,monospace; font-size:13px; color:{accent}; }}
.toggle {{ background:transparent; border:1px solid var(--bd); color:var(--fg); border-radius:6px; padding:6px 12px; cursor:pointer; font-size:12px; }}
.wrap {{ max-width:1280px; margin:0 auto; padding:32px 24px; display:flex; gap:28px; }}
.side {{ width:280px; flex:none; }}
.side img {{ width:280px; height:280px; border-radius:50%; border:1px solid var(--bd); display:block; }}
.side h1 {{ margin:16px 0 0; font-size:24px; line-height:1.25; }}
.login {{ font-size:20px; font-weight:300; color:var(--mu); }}
.bio {{ margin:12px 0; font-size:15px; }}
.meta {{ color:var(--mu); font-size:13px; }}
.main {{ flex:1; min-width:0; }}
.box {{ border:1px solid var(--bd); border-radius:8px; padding:24px; background:var(--card); }}
.hd {{ font-size:12px; color:var(--mu); margin-bottom:16px; font-family:ui-monospace,Menlo,monospace; }}
.readme p {{ margin:0 0 10px 0; }}
.readme img {{ max-width:100%; height:auto; border-radius:10px; }}
.readme a {{ text-decoration:none; }}
.note {{ margin-top:12px; color:var(--mu); font-size:12px; }}
@media (max-width:760px) {{ .wrap {{ flex-direction:column; }} .side {{ width:auto; }} .side img {{ width:96px; height:96px; }} }}
</style>
</head>
<body>
<div class="topbar">
  <strong>LOCAL PREVIEW · {html.escape(login)}/{html.escape(login)}</strong>
  <button class="toggle" onclick="document.body.classList.toggle('light')">Toggle Dark / Light</button>
</div>
<div class="wrap">
  <div class="side">
    <img src="{html.escape(u['avatar_url'])}" alt="{html.escape(login)}">
    <h1>{html.escape(display_name)}<div class="login">{html.escape(login)}</div></h1>
    <div class="bio">{html.escape(bio)}</div>
    <div class="meta">{u.get('followers', 0)} followers · {u.get('following', 0)} following{('<br>' + html.escape(loc)) if loc else ''}</div>
  </div>
  <div class="main">
    <div class="box">
      <div class="hd">{html.escape(login)} / README.md</div>
      <div class="readme">{body}</div>
    </div>
    <div class="note">Local preview before pushing to GitHub. Push this folder to a public repo named <code>{html.escape(login)}/{html.escape(login)}</code> to go live.</div>
  </div>
</div>
</body>
</html>
"""
    preview_dir = root / "preview"
    preview_dir.mkdir(exist_ok=True)
    out_file = preview_dir / "index.html"
    out_file.write_text(page, encoding="utf-8")
    print(f"Preview ready: {out_file}")


if __name__ == "__main__":
    main()
